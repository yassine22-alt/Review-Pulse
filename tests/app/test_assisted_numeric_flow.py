"""A source-backed reviewer decision becomes an executed uploaded rule, not a starter finding."""
import json

import handmade
from fastapi.testclient import TestClient

from reviewpulse import pipeline
from reviewpulse.app import interpret
from reviewpulse.app.api import create_app
from reviewpulse.app.store import Store
from reviewpulse.interpreter.assisted import classify_scope
from reviewpulse.interpreter.context import ContextBundle
from reviewpulse.rules.clauses import Clause


def test_review_numeric_slots_approve_and_execute_without_starter_pack(tmp_path, monkeypatch):
    store = Store(tmp_path)
    project = store.create("Numeric source review")
    model = handmade.build()
    model.rooms[0].type = "kitchen"
    model.rooms[0].label = "Kitchen"
    model.rooms[0].area_m2 = 2.9
    model.rooms[0].min_width_m = 1.6
    run = store.run_dir(project.id)
    run.mkdir(parents=True, exist_ok=True)
    (run / "building_0.json").write_text(model.model_dump_json(), encoding="utf-8")
    text = "Kitchens should be 3.00 square meters with at least a dimension of 1.50 meters."
    context = ContextBundle(document="uploaded.txt", text=text, target="q", clauses=[
        Clause(id="q", heading="", text=text, page=0, start=0, end=len(text))])
    from reviewpulse.interpreter.checked import catalogue_from

    graph, inputs, _ = interpret._plan(store, project.id)
    scope = classify_scope(context, catalogue_from(inputs, graph))
    interpret._save(store, project.id, {"q": {"arm": "assisted", "status": "UNRESOLVED", "program": None,
        "scope": scope, "queue": "reviewer_formalization", "reason": scope["reason"],
        "numeric_proposal": {"selections": {"choices": []}, "status": "NEEDS_REVIEW"}}})
    monkeypatch.setattr(interpret, "_context", lambda *args: context)
    monkeypatch.setattr(interpret, "document", lambda *args: {"name": "uploaded.txt", "clauses": [{"id": "q", "text": text}]})

    def forbidden():
        raise AssertionError("numeric review must not call a model")

    with TestClient(create_app(tmp_path, llm=forbidden)) as client:
        base = f"/api/projects/{project.id}"
        coverage = client.get(base + "/coverage").json()
        assert coverage["summary"]["approved"] == coverage["summary"]["executed"] == 0
        session = client.post(base + "/assisted/session", json={"clause": "q", "reviewer": "Test reviewer",
                                                               "actor_type": "test"}).json()
        assert session["before"] is None
        assert [m["operator"] for m in session["numeric_review"]["frame"]["measurements"]] == [None, "ge"]
        numeric = {"subject": {"owner": "rooms", "category_fact": "room_type", "categories": ["kitchen"]},
            "choices": [{"measurement": "m0", "fact": "area_m2", "operator": "ge"},
                        {"measurement": "m1", "fact": "min_width_m", "operator": "ge"}]}
        refused = client.post(base + "/assisted/session/save", json={"session_id": session["id"], "numeric": numeric}).json()
        assert not refused["saved"] and "confirm" in refused["reason"]
        numeric["confirm_proposal"] = True
        saved = client.post(base + "/assisted/session/save", json={"session_id": session["id"], "numeric": numeric,
                                                                  "input_events": 4}).json()
        assert saved["saved"], saved
        assert saved["entry"]["program"]["status"] == "draft"
        assert saved["entry"]["preview"]["outcome"] == "VIOLATED"
        assert interpret.approved_programs(store, project.id) == []
        decision = {"clause": "q", "action": "approve", "reviewer": "Test reviewer", "acknowledge": True}
        assert client.post(base + "/assisted/approve", json=decision).status_code == 200
        programs = interpret.approved_programs(store, project.id)
        assert len(programs) == 1 and programs[0].requirement.body.node == "all"
        pipeline.check(run, [], programs=programs, reports=False)
        findings = json.loads((run / "findings.json").read_text(encoding="utf-8"))
        assert findings and all(f["evidence"]["interpreted"] for f in findings)
        assert findings[0]["source"]["doc"] == "uploaded.txt" and findings[0]["verdict"] == "FAIL"
        coverage = client.get(base + "/coverage").json()
        assert coverage["summary"]["approved"] == coverage["summary"]["executed"] == 1
        assert coverage["clauses"][0]["status"] == "violated"
        assert client.get(base).json()["base_pack"] is None
        assert client.get(base + "/assisted/effort").json()["observed_sessions"] == 0
