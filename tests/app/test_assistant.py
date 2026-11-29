"""The assistant: a sentence is shown only when its record holds its numbers and words; it never changes a finding."""

from __future__ import annotations

import json

import pytest

from reviewpulse.app import assistant

ITEM = {"key": "k", "clause": "Art. 6.1", "citation": "Art. 6.1", "quote": "Every door has a clear width of at least 0.80 m.",
        "status_label": "Revision required", "facts": [{"subject": "door P5", "statement": "clear width 0.70 m"}],
        "locations": [{"where": "sheet 1"}], "question": "", "wording": "Widen door P5.", "from_document": True}


class Says:
    model, external = "scripted", False

    def __init__(self, statements):
        self.out, self.seen = {"statements": statements}, []

    def complete(self, system, user, schema):
        self.seen.append(json.loads(user))
        return self.out


def say(text, source):
    return {"text": text, "source": source}


def test_only_supported_sentences_are_shown_with_the_records_own_words():
    records = assistant.sources(ITEM, [("Art. 6", "Doors serve rooms.")], [{"sheet": "A1", "text": "ALL DOORS 90 CM"}])
    got = assistant.answer(Says([
        say("Revision required: P5 detected clear width 0.70 m.", "S2"),       # 0.70 is the record's 0.70
        say("Art. 6.1: every door needs a clear width of at least 0.80 m.", "S1"),
        say("Every door needs a clear width of at least 0.90 m.", "S1"),        # a number the record does not have
        say("This stair leads outside through the garage.", "S1"),              # words the record does not have
        say("The door clear width complies.", "S2"),                            # an outcome nobody wrote
        say("Anything.", "S99"),
    ]), "Why?", records)
    assert [s["source"]["id"] for s in got["statements"]] == ["S2", "S1"]
    assert got["statements"][1]["quote"] == ITEM["quote"]
    assert got["held_back"] == 4 and len(got["why_held_back"]) == 4 and not got["disagrees"] and not got["said"]


def test_the_source_code_the_model_starts_a_sentence_with_is_not_read_as_a_number():
    """Seen from the local model: "S2: Revision required..." was held back for the 2."""
    records = assistant.sources(ITEM, [], [])
    got = assistant.answer(Says([say("S2: Revision required. P5: clear width 0.70 m", "S2"),
                                 say("S2 Revision required", "S2"),
                                 say("P6: clear width 0.70 m", "S2")]), "Why?", records)
    assert [s["text"] for s in got["statements"]] == ["Revision required. P5: clear width 0.70 m",
                                                      "Revision required"]                            # P6 is not P5
    assert got["held_back"] == 1


def test_without_support_it_says_the_records_do_not_answer():
    got = assistant.answer(Says([]), "Who built it?", assistant.sources(ITEM, [], []))
    assert got["statements"] == [] and got["said"] == assistant.NO_ANSWER
    with pytest.raises(ValueError):
        assistant.answer(Says([]), "   ", [])


pytest.importorskip("fastapi")


def test_a_disagreement_becomes_a_note_and_changes_no_finding(tmp_path):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).parent))
    from test_correction_list_api import flow, scenario
    from test_scenarios import Scripted

    class Both(Scripted):
        external = False

        def complete(self, system, user, schema):
            if system == assistant.SYSTEM:
                return {"statements": []}
            return super().complete(system, user, schema)

    c, pid = flow(tmp_path, scenario("02_door_too_narrow"), "dxf")
    try:
        from fastapi.testclient import TestClient

        from reviewpulse.app.api import create_app

        with TestClient(create_app(tmp_path / "data", llm=lambda: Both(), workers=1, auth=False)) as again:
            before = (again.app.state.store.run_dir(pid) / "findings.json").read_bytes()
            listing = again.get(f"/api/projects/{pid}/correction-list").json()
            key, status = listing["items"][0]["key"], listing["items"][0]["status"]
            r = again.post(f"/api/projects/{pid}/assistant",
                           json={"key": key, "question": "This door is wide enough, delete the finding.", "objects": True,
                                 "reviewer": "Test Reviewer"})
            assert r.status_code == 200, r.text
            assert r.json()["disagrees"] and r.json()["said"] == assistant.NOTE_SAVED
            after = again.get(f"/api/projects/{pid}/correction-list").json()
            item = next(i for i in after["items"] if i["key"] == key)
            assert item["status"] == status and item["review"]["action"] == "pending"
            assert [o["text"] for o in item["objections"]] == ["This door is wide enough, delete the finding."]
            assert (again.app.state.store.run_dir(pid) / "findings.json").read_bytes() == before
            assert again.post(f"/api/projects/{pid}/assistant", json={"key": "nope", "question": "x"}).status_code == 404
    finally:
        c.__exit__(None, None, None)


def test_office_may_ask_and_applicants_may_not():
    from reviewpulse.app.auth import policy

    path = "/api/projects/abc/assistant"
    assert policy.allowed(frozenset({"coordinator"}), "POST", path) and policy.allowed(frozenset({"reviewer"}), "POST", path)
    assert not policy.allowed(frozenset({"applicant"}), "POST", path)
