"""Scale edits reuse the existing rebuild and invalidate stale plan evidence."""
import json

import handmade
import pytest
from fastapi.testclient import TestClient

from reviewpulse.app import interpret, service
from reviewpulse.app import store as store_module
from reviewpulse.app.api import create_app
from reviewpulse.app.store import Store
from reviewpulse.schema import BuildingModel


class Job:
    def progress(self, *_):
        pass


def setup(tmp_path):
    store = Store(tmp_path)
    project = store.create("Synthetic calibration review")
    project.inventory_reviewed = True
    store.save(project)
    run = store.run_dir(project.id)
    run.mkdir()
    model = handmade.build()
    (run / "sheet_0.json").write_text(model.sheet.model_dump_json(), encoding="utf-8")
    (run / "building_0.json").write_text(model.model_dump_json(), encoding="utf-8")
    (run / "triage.json").write_text(json.dumps({"confirmed": ["d1"], "rejected": ["d2"], "dismissed": {"x": "old"}}))
    (run / "findings.json").write_text("[]")
    return store, project, run


def reference():
    return {"points": [[0, 0], [10, 0]], "metres": 5, "source": "Synthetic written dimension",
            "reviewer": "Test reviewer", "acknowledge": True}


def fake_rebuild(staged, *, calibrate, images):
    assert not images
    model = handmade.build(tier="T2")
    from reviewpulse.annotate.scale import _calibrated

    model.sheet.scale, _ = _calibrated(calibrate)
    for room in model.rooms:
        room.area_m2 *= model.sheet.scale.metres_per_unit ** 2
        room.min_width_m *= model.sheet.scale.metres_per_unit
    (staged / "building_0.json").write_text(model.model_dump_json(), encoding="utf-8")


def test_rebuild_changes_measurements_clears_stale_evidence_and_keeps_history(tmp_path, monkeypatch):
    store, project, run = setup(tmp_path)
    original = (run / "building_0.json").read_bytes()
    replace = store_module.replace

    def publish(source, destination):
        if destination == run / "building_0.json":
            assert source.parent == run  # Inherit project access, not private staging-folder permissions.
        replace(source, destination)

    monkeypatch.setattr(store_module, "replace", publish)
    monkeypatch.setattr(service.pipeline, "build", fake_rebuild)
    service.calibrate(store, project.id, reference(), Job())
    model = BuildingModel.model_validate_json((run / "building_0.json").read_text())
    assert model.sheet.scale.metres_per_unit == .5 and model.rooms[0].area_m2 == 2.25
    assert not store.get(project.id).inventory_reviewed
    assert store.get(project.id).notes["calibration"]["reviewer"] == "Test reviewer"
    triage = service.pipeline.load_triage(run)
    assert triage["confirmed"] == triage["rejected"] == [] and triage["dismissed"] == {}
    history = next((store.dir(project.id) / "calibration-history").iterdir())
    assert (history / "building_0.json").read_bytes() == original
    assert (history / "findings.json").exists() and not (run / "findings.json").exists()
    assert (run / "view.json").exists()


def test_failed_rebuild_preserves_existing_measurements_and_reviews(tmp_path, monkeypatch):
    store, project, run = setup(tmp_path)
    original = (run / "building_0.json").read_bytes()

    def failed(*args, **kwargs):
        raise RuntimeError("test rebuild failure")

    monkeypatch.setattr(service.pipeline, "build", failed)
    with pytest.raises(RuntimeError, match="test rebuild failure"):
        service.calibrate(store, project.id, reference(), Job())
    assert (run / "building_0.json").read_bytes() == original
    assert store.get(project.id).inventory_reviewed
    assert service.pipeline.load_triage(run)["confirmed"] == ["d1"]


def test_calibration_keeps_approved_meaning_and_rechecks_without_old_preview(tmp_path, monkeypatch):
    store, project, run = setup(tmp_path)
    program = {"id": "approved", "document": "fixture", "title": "Reviewed source meaning", "status": "approved",
        "approved_by": "Original reviewer", "requirement": {"node": "literal", "value": True},
        "sources": [{"clause": "q", "start": 0, "end": 1, "quote": "x"}]}
    interpret._save(store, project.id, {"q": {"program": program, "approved_program": program,
        "decision": {"state": "approved"}, "preview": {"outcome": "SATISFIED"}}})
    monkeypatch.setattr(service.pipeline, "build", fake_rebuild)
    checked = []

    def check(*args):
        checked.append(True)
        assert not store.get(project.id).inventory_reviewed
        return {"summary": {"PASS": 0}}

    monkeypatch.setattr(service, "check", check)
    service.calibrate(store, project.id, reference(), Job())
    entry = interpret.load_results(store, project.id)["q"]
    assert entry["approved_program"] == program and "preview" not in entry and checked


@pytest.mark.parametrize("change", [
    {"acknowledge": False}, {"reviewer": " "}, {"source": " "}, {"metres": 0},
    {"metres": -1}, {"points": [[1, 1], [1, 1]]},
])
def test_invalid_reference_cannot_start_a_rebuild(tmp_path, change):
    store, project, _ = setup(tmp_path)
    with TestClient(create_app(tmp_path, llm=lambda: None, fallback=lambda: None)) as client:
        response = client.post(f"/api/projects/{project.id}/calibration", json=reference() | change)
    assert response.status_code in (409, 422)
    assert store.get(project.id).inventory_reviewed


def test_multiple_sheets_are_not_calibrated_with_one_reference(tmp_path):
    store, project, run = setup(tmp_path)
    (run / "sheet_1.json").write_bytes((run / "sheet_0.json").read_bytes())
    with pytest.raises(ValueError, match="single-sheet"):
        service.validate_calibration(store, project.id, reference())


def test_view_exposes_a_reversible_pixel_transform(tmp_path):
    _, _, run = setup(tmp_path)
    service.write_view(run)
    sheet = json.loads((run / "view.json").read_text())["sheets"][0]
    a, b, c, d, e, f = sheet["calibration_to_sheet"]
    point = sheet["rooms"][0]["poly"][0]
    assert [a*point[0] + b*point[1] + c, d*point[0] + e*point[1] + f] == pytest.approx([0, 5], abs=.02)


def test_raster_calibration_uses_source_pixels_instead_of_ocr_redrawing(tmp_path):
    from PIL import Image

    _, _, run = setup(tmp_path)
    source = tmp_path / "source.png"
    Image.new("L", (200, 100), 255).save(source, dpi=(300, 300))
    model = BuildingModel.model_validate_json((run / "building_0.json").read_text())
    model.sheet.source_file, model.sheet.mode = str(source), "raster"
    (run / "building_0.json").write_text(model.model_dump_json())
    service.write_view(run)
    sheet = json.loads((run / "view.json").read_text())["sheets"][0]
    assert sheet["calibration_width"] == 200 and sheet["calibration_height"] == 100
    assert Image.open(run / "calibration_0.png").size == (200, 100)


def test_new_plan_does_not_inherit_inventory_review_or_scale_reference(tmp_path):
    store, project, _ = setup(tmp_path)
    project.notes["calibration"] = reference()
    project.notes["calibration_proposal"] = reference()
    store.save(project)
    store.put_input(project, "plan", "new.svg", b'<svg xmlns="http://www.w3.org/2000/svg"/>')
    current = store.get(project.id)
    assert not current.inventory_reviewed and "calibration" not in current.notes
    assert "calibration_proposal" not in current.notes
