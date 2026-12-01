"""Ambiguity can reach a model without making its guesses executable."""
import json

from test_assisted_conjunction import catalogue
from test_assisted_product import context

from reviewpulse.interpreter.assisted import assisted_draft
from reviewpulse.llm.openai_compat import APIUnavailable


class Proposal:
    model = "test-model"

    def complete(self, system, user, schema):
        payload = json.loads(user)
        assert payload["measurements"][0]["operator"] is None
        assert "value" not in schema["properties"]["choices"]["items"]["properties"]
        assert len(payload["subjects"]) == 1
        return {"subject": payload["subjects"][0]["id"], "explanation": "Minimum area is an assumption to review",
                "choices": [{"measurement": "m0", "fact": "area", "operator": "ge"},
                            {"measurement": "m1", "fact": "width", "operator": "ge"}]}


TEXT = "Kitchens should be 3 square meters with at least a dimension of 1.5 meters."


def test_ambiguous_slots_receive_suggestions_but_never_a_program():
    result = assisted_draft(context(TEXT), catalogue(), Proposal())
    assert result["status"] == "UNRESOLVED" and result["program"] is None
    proposed = result["numeric_proposal"]
    assert proposed["status"] == "NEEDS_REVIEW"
    assert proposed["selections"]["subject"]["categories"] == ["kitchen"]
    assert proposed["raw"]["choices"][0]["operator"] == "ge"


def test_explicit_source_comparison_cannot_be_changed_by_a_proposal():
    class Wrong(Proposal):
        def complete(self, *args):
            raw = super().complete(*args)
            raw["choices"][1]["operator"] = "le"
            return raw
    result = assisted_draft(context(TEXT), catalogue(), Wrong())
    assert result["program"] is None
    assert result["numeric_proposal"]["raw"]["choices"][1]["operator"] == "le"
    assert "selections" not in result["numeric_proposal"]
    assert result["numeric_proposal"]["error"]


def test_local_style_wrong_unit_binding_is_preserved_but_not_prefilled():
    class Wrong(Proposal):
        def complete(self, *args):
            raw = super().complete(*args)
            raw["choices"][0]["fact"] = "width"
            return raw
    result = assisted_draft(context(TEXT), catalogue(), Wrong())
    assert result["numeric_proposal"]["raw"]["choices"][0]["fact"] == "width"
    assert "selections" not in result["numeric_proposal"]
    assert result["program"] is None


def test_api_unavailability_uses_local_fallback_and_records_failure():
    class Offline:
        model = "offline-hosted"
        last = {}

        def complete(self, *args):
            raise APIUnavailable("RETRY_EXHAUSTED", 429, 3)
    result = assisted_draft(context(TEXT), catalogue(), Offline(), Proposal())
    assert result["numeric_proposal"]["model"] == "test-model"
    assert result["proposal_attempts"][0]["model"] == "offline-hosted"
    assert result["program"] is None


def test_conditions_remain_queued_without_model_requests():
    class Forbidden:
        def complete(self, *args):
            raise AssertionError("conditional veto must not be bypassed")
    result = assisted_draft(context("If new, " + TEXT), catalogue(), Forbidden())
    assert "numeric_proposal" not in result and result["program"] is None
