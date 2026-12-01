"""A linked numeric introduction reaches review without bypassing scope gates."""
import json

import pytest
from test_assisted_conjunction import catalogue, choices
from test_assisted_product import context

from reviewpulse.interpreter.assisted import assisted_draft, classify_scope, compile_assisted
from reviewpulse.interpreter.context import assemble_context
from reviewpulse.rules.clauses import Clause, split_text


def linked(intro, text="Kitchens should be 3 square meters with at least a dimension of 1.5 meters."):
    ctx = context(text)
    ctx.text = intro + "\n" + text
    ctx.clauses[0].start = len(intro) + 1
    ctx.clauses[0].end = len(ctx.text)
    ctx.clauses[0].parent = "intro"
    ctx.clauses.insert(0, Clause(id="intro", heading="", text=intro, page=0, start=0, end=len(intro)))
    return type(ctx).model_validate(ctx.model_dump())


@pytest.mark.parametrize("bound,operator", [("Minimum", "ge"), ("Maximum", "le")])
def test_numeric_introduction_is_review_only_and_both_sources_are_preserved(bound, operator):
    ctx = linked(f"{bound} sizes and dimensions shall be as follows:")
    scope = classify_scope(ctx, catalogue())
    assert not scope["in_scope"] and scope["reviewable"] and scope["context_review"]
    assert [m["operator"] for m in scope["frame"]["measurements"]] == [operator, "ge"]
    assert scope["frame"]["measurements"][0]["comparison_source"]["clause"] == "intro"
    selected = choices()
    selected["choices"][0]["operator"] = operator
    with pytest.raises(ValueError):
        compile_assisted(scope, selected, ctx, catalogue())
    rule, _ = compile_assisted(scope, selected, ctx, catalogue(), reviewed=True)
    assert {s.clause for s in rule.sources} == {"intro", "q"}
    assert rule.sources[0].clause == ctx.target
    for source in rule.sources:
        ctx.check_span(source)


def test_model_receives_context_but_never_creates_an_executable_approval():
    class Model:
        model = "test-only"

        def complete(self, system, user, schema):
            payload = json.loads(user)
            assert payload["context"][0]["text"].startswith("Minimum")
            return {"subject": "s0", "explanation": "Comparison derives from the supplied introduction",
                    "choices": choices()["choices"]}

    result = assisted_draft(linked("Minimum sizes and dimensions shall be as follows:"), catalogue(), Model())
    assert result["numeric_proposal"]["selections"]
    assert result["program"] is None and result["status"] == "UNRESOLVED"


@pytest.mark.parametrize("intro", [
    "Minimum sizes in residential buildings shall be as follows:",
    "Minimum sizes for buildings if occupied shall be as follows:",
    "Minimum sizes except extensions shall be as follows:",
    "Minimum sizes for 3 storeys shall be as follows:",
    "Minimum sizes for residential buildings shall be as follows:",
    "Minimum widths and maximum heights shall be as follows:",
    "Only applies to the declared project class.",
])
def test_restricted_or_numeric_context_remains_in_formalization_queue(intro):
    assert not classify_scope(linked(intro), catalogue()).get("reviewable")


def test_unlinked_introduction_cannot_supply_meaning():
    ctx = linked("Minimum sizes and dimensions shall be as follows:")
    ctx.clauses[-1].parent = None
    assert not classify_scope(ctx, catalogue()).get("reviewable")


def test_real_splitter_and_context_links_preserve_the_numbered_introduction():
    text = "1. Minimum sizes and dimensions shall be as follows:\na) Kitchens should be 3 square meters with at least a dimension of 1.5 meters."
    clauses = split_text(text)
    target = next(c for c in clauses if c.parent)
    ctx = assemble_context("numbered.txt", text, clauses, target.id)
    scope = classify_scope(ctx, catalogue())
    assert scope["context_review"] and scope["reviewable"]
    rule, _ = compile_assisted(scope, choices(), ctx, catalogue(), reviewed=True)
    assert len(rule.sources) == 2


def test_wrong_model_comparison_conflicts_with_cited_introduction():
    class Wrong:
        model = "test-only"

        def complete(self, *args):
            selected = choices()
            selected["choices"][0]["operator"] = "eq"
            return {"subject": "s0", "explanation": "Wrong exact area", "choices": selected["choices"]}

    result = assisted_draft(linked("Minimum sizes and dimensions shall be as follows:"), catalogue(), Wrong())
    assert result["program"] is None
    assert "selections" not in result["numeric_proposal"]
    scope = result["scope"]
    selected = choices()
    selected["choices"][0]["operator"] = "eq"
    with pytest.raises(ValueError, match="explicit source"):
        compile_assisted(scope, selected, linked("Minimum sizes and dimensions shall be as follows:"), catalogue(), reviewed=True)
