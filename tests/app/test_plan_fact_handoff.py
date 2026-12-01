"""Preview and execution must consume the same saved review evidence."""
import handmade
from fastapi.testclient import TestClient

from reviewpulse import pipeline
from reviewpulse.app import interpret
from reviewpulse.app.api import create_app
from reviewpulse.app.store import Store
from reviewpulse.interpreter.runtime import run_program
from reviewpulse.interpreter.schema import Program
from reviewpulse.schema import Scale


def project_model(tmp_path, *, tier="T1"):
    store = Store(tmp_path)
    project = store.create("Synthetic evidence handoff")
    model = handmade.build(tier=tier)
    run = store.run_dir(project.id)
    run.mkdir(parents=True)
    (run / "building_0.json").write_text(model.model_dump_json(), encoding="utf-8")
    return store, project, model, run


def test_preview_uses_explicit_inventory_review_and_keeps_stairs_incomplete(tmp_path):
    store, project, _, _ = project_model(tmp_path)
    project.inventory_reviewed = True
    store.save(project)
    _, inputs, _ = interpret._plan(store, project.id)
    assert inputs.collections["rooms"].complete
    assert not inputs.collections["stairs"].complete


def test_preview_uses_saved_rejections_and_confirmations(tmp_path):
    store, project, _, run = project_model(tmp_path, tier="T2")
    pipeline.save_triage(run, confirm=["d1"], dismiss=[], reject=["d2"])
    _, inputs, graph = interpret._plan(store, project.id)
    assert "d2" not in inputs.collections["doors"].items
    assert inputs.facts["d1"]["width_m"].trusted
    assert all(data.get("via") != "d2" for _, _, data in graph.edges(data=True))


def test_explicit_room_review_reaches_classification_and_scaled_geometry(tmp_path):
    store, project, model, run = project_model(tmp_path, tier="T2")
    pipeline.save_triage(run, confirm=["bedA"], dismiss=[])
    _, inputs, _ = interpret._plan(store, project.id)
    for name in ("room_type", "area_m2", "min_width_m"):
        assert inputs.facts["bedA"][name].trusted, name
    assert not inputs.facts["bedB"]["area_m2"].trusted
    assert not inputs.facts["bedA"]["exit_distance_m"].trusted
    # Confirmation of a room cannot establish the drawing scale.
    model.sheet.scale = Scale(method="none")
    (run / "building_0.json").write_text(model.model_dump_json(), encoding="utf-8")
    _, inputs, _ = interpret._plan(store, project.id)
    assert inputs.facts["bedA"]["room_type"].trusted
    assert not inputs.facts["bedA"]["area_m2"].trusted


def test_room_review_does_not_confirm_inferred_geometry_or_unknown_class(tmp_path):
    store, project, model, run = project_model(tmp_path, tier="T2")
    model.rooms[0].type = None
    model.rooms[0].prov.evidence["boundary"] = "inferred_from_labels"
    (run / "building_0.json").write_text(model.model_dump_json(), encoding="utf-8")
    pipeline.save_triage(run, confirm=["bedA"], dismiss=[])
    _, inputs, _ = interpret._plan(store, project.id)
    assert "room_type" not in inputs.facts["bedA"]
    assert not inputs.facts["bedA"]["area_m2"].trusted


def test_rejected_room_and_its_connections_leave_both_paths(tmp_path):
    store, project, _, run = project_model(tmp_path)
    pipeline.save_triage(run, confirm=[], dismiss=[], reject=["bath"])
    _, inputs, graph = interpret._plan(store, project.id)
    assert "bath" not in inputs.collections["rooms"].items
    assert "bath" not in graph


def test_preview_and_execution_agree_after_review(tmp_path):
    store, project, _, run = project_model(tmp_path)
    project.inventory_reviewed = True
    store.save(project)
    rule = Program.model_validate({"id": "area", "title": "Synthetic area boundary", "document": "fixture",
        "status": "approved", "approved_by": "Test fixture",
        "sources": [{"clause": "q", "start": 0, "end": 1, "quote": "x"}],
        "requirement": {"node": "forall", "collection": "rooms", "variable": "$r", "body": {
            "node": "ge", "left": {"node": "fact", "entity": "$r", "name": "area_m2"},
            "right": {"node": "literal", "value": 1, "unit": "m2"}}}})
    _, inputs, routes = interpret._plan(store, project.id)
    preview = run_program(rule, inputs, graph=routes)
    model = handmade.build()
    results = []
    pipeline._run_programs(model, [rule], project.inventory_reviewed, results)
    assert preview["outcome"] == results[0]["outcome"] == "SATISFIED"


def test_assisted_http_route_preserves_the_configured_fallback(tmp_path, monkeypatch):
    store = Store(tmp_path)
    project = store.create("Fallback wiring")
    def fallback():
        return None
    captured = []

    def draft(store, pid, clause, primary, alternative, **kwargs):
        captured.append((alternative, kwargs))
        return {"status": "UNRESOLVED"}

    monkeypatch.setattr(interpret, "interpret_clause", draft)
    with TestClient(create_app(tmp_path, llm=lambda: None, fallback=fallback)) as client:
        assert client.post(f"/api/projects/{project.id}/assisted/interpret/q").status_code == 200
    assert captured == [(fallback, {"assisted": True})]


def test_check_without_active_rules_is_rejected_before_creating_a_failed_job(tmp_path):
    store, project, _, run = project_model(tmp_path)
    project.plan = "fixture.svg"
    store.save(project)
    (run / "view.json").write_text("{}", encoding="utf-8")
    with TestClient(create_app(tmp_path, llm=lambda: None, fallback=lambda: None)) as client:
        response = client.post(f"/api/projects/{project.id}/check")
        assert response.status_code == 409 and "No active rules" in response.json()["detail"]
        assert client.get(f"/api/projects/{project.id}/jobs").json() == []
