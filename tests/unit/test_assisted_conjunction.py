"""Source-backed numeric conjunctions; ambiguous slots need explicit reviewer decisions."""
import pytest
from test_assisted_product import context

from reviewpulse.factgraph.from_building import BINDINGS
from reviewpulse.interpreter.assisted import classify_scope, compile_assisted, numeric_frame
from reviewpulse.interpreter.runtime import run_program
from reviewpulse.interpreter.schema import Inputs


def catalogue():
    return {"whole": "building", "building": [], "collections": {"rooms": {"facts": ["area", "width", "kind"]}},
        "bindings": {"area": BINDINGS["area_m2"].model_dump(),
                     "width": BINDINGS["min_width_m"].model_dump(),
                     "kind": {"kind": "string", "unit": "1", "description": "Room classification"}},
        "kinds": {"kind": ["kitchen", "bedroom"]},
        "kind_labels": {"kind": {"kitchen": ["kitchens"], "bedroom": ["bedrooms"]}}}


def choices(category="kitchen"):
    return {"subject": {"owner": "rooms", "category_fact": "kind", "categories": [category]},
        "choices": [{"measurement": "m0", "fact": "area", "operator": "ge"},
                    {"measurement": "m1", "fact": "width", "operator": "ge"}]}


def compile_review(text="Kitchens should be 3.00 square meters with at least a dimension of 1.50 meters.", selection=None):
    ctx = context(text)
    return compile_assisted(classify_scope(ctx, catalogue()), selection or choices(), ctx, catalogue(), reviewed=True)[0]


@pytest.mark.parametrize("text,values", [
    ("Room for human habitations should be 6.00 square meters with at least a dimension of 2.00 meters.", [6, 2]),
    ("Kitchens should be 3.00 square meters with at least a dimension of 1.50 meters.", [3, 1.5]),
    ("Bath & Toilet 1.20 square meters with at least dimension of 0.90 meters.", [1.2, .9]),
    ("Bedrooms should be 8.50 square meters with at least a dimension of 2.40 meters.", [8.5, 2.4]),
])
def test_real_numeric_shapes_preserve_both_quantities_without_inventing_area_comparison(text, values):
    ctx = context(text)
    scope = classify_scope(ctx, catalogue())
    measurements = scope["frame"]["measurements"]
    assert [m["value"] for m in measurements] == values
    assert [m["unit"] for m in measurements] == ["m2", "m"]
    assert [m["operator"] for m in measurements] == [None, "ge"]
    assert not scope["in_scope"] and scope["reviewable"]
    for m in measurements:
        span = m["source"]
        assert ctx.text[span["start"]:span["end"]] == span["quote"]
    with pytest.raises(ValueError, match="confirm_comparator"):
        compile_assisted(scope, choices(), ctx, catalogue())


@pytest.mark.parametrize("area,width,kind,complete,trusted,expected", [
    (3.1, 1.6, "kitchen", True, True, "SATISFIED"),
    (2.9, 1.6, "kitchen", True, True, "VIOLATED"),
    (3.1, 1.4, "kitchen", True, True, "VIOLATED"),
    (3.1, None, "kitchen", True, True, "UNRESOLVED"),
    (2.9, None, "kitchen", False, True, "VIOLATED"),
    (3.1, 1.6, "kitchen", False, True, "UNRESOLVED"),
    (3.1, 1.6, None, True, True, "SATISFIED"),
    (2.9, 1.6, None, True, True, "UNRESOLVED"),
    (3.1, 1.6, "kitchen", True, False, "UNRESOLVED"),
])
def test_both_requirements_share_scope_and_existing_uncertainty_semantics(area, width, kind, complete, trusted, expected):
    rule = compile_review()
    assert rule.status == "draft" and rule.approved_by is None
    assert rule.requirement.node == "forall" and rule.requirement.body.node == "all"
    inputs = Inputs.model_validate({"bindings": catalogue()["bindings"],
        "facts": {"r": {name: {"value": value, "trusted": trusted, "source": "synthetic boundary"}
                         for name, value in {"area": area, "width": width, "kind": kind}.items()}},
        "collections": {"rooms": {"items": ["r"], "trusted": True, "complete": complete}}})
    assert run_program(rule, inputs, include_drafts=True)["outcome"] == expected


def test_category_swap_changes_filter_and_wrong_scope_or_unit_cannot_compile():
    rule = compile_review("Bedrooms should be 8 square meters with at least a dimension of 2.4 m.", choices("bedroom"))
    assert rule.requirement.where.right.value == "bedroom"
    for selection in [choices("bedroom"), {**choices(), "subject": {"owner": "rooms"}}]:
        with pytest.raises(ValueError):
            compile_review(selection=selection)
    wrong = choices()
    wrong["choices"][1]["fact"] = "area"
    with pytest.raises(ValueError, match="compatible"):
        compile_review(selection=wrong)


def test_no_lost_duplicate_or_changed_explicit_constraint():
    for selections in [choices()["choices"][:1], [choices()["choices"][0]] * 2]:
        with pytest.raises(ValueError, match="per measurement"):
            compile_review(selection={**choices(), "choices": selections})
    changed = choices()
    changed["choices"][1]["operator"] = "le"
    with pytest.raises(ValueError, match="explicit source"):
        compile_review(selection=changed)


@pytest.mark.parametrize("text", [
    "Kitchens have area at least 3 m2 or width at least 1.5 m.",
    "If new, kitchens have area at least 3 m2 and width at least 1.5 m.",
    "Kitchens have area at least 3 m2 except extensions with width 1.5 m.",
])
def test_explicit_review_cannot_bypass_alternatives_conditions_or_exceptions(text):
    ctx = context(text)
    scope = classify_scope(ctx, catalogue())
    assert not scope.get("reviewable")
    with pytest.raises(ValueError):
        compile_assisted(scope, choices(), ctx, catalogue(), reviewed=True)


def test_comparison_does_not_leak_past_a_previous_quantity():
    frame = numeric_frame(context("Width at least 2 m with area 6 m2."))
    assert [m["operator"] for m in frame["measurements"]] == ["ge", None]


def test_compatible_unit_does_not_establish_fact_meaning():
    cat = catalogue()
    cat["bindings"]["travel"] = BINDINGS["exit_distance_m"].model_dump()
    cat["collections"]["rooms"]["facts"].append("travel")
    selected = choices()
    selected["choices"][1]["fact"] = "travel"
    ctx = context("Kitchens should be 3 square meters with at least a dimension of 1.5 m.")
    with pytest.raises(ValueError, match="never mentions"):
        compile_assisted(classify_scope(ctx, cat), selected, ctx, cat, reviewed=True)


def test_joint_named_categories_are_preserved_without_broadening_to_all_rooms():
    cat = catalogue()
    cat["kinds"]["kind"] += ["bathroom", "wc"]
    cat["kind_labels"]["kind"].update(bathroom=["bath"], wc=["toilet"])
    ctx = context("Bath & Toilet 1.20 square meters with at least dimension of 0.90 meters.")
    selected = choices()
    selected["subject"]["categories"] = ["bathroom", "wc"]
    rule, _ = compile_assisted(classify_scope(ctx, cat), selected, ctx, cat, reviewed=True)
    assert rule.requirement.where.node == "any"
    assert [node.right.value for node in rule.requirement.where.args] == ["bathroom", "wc"]
    assert [node.right.value for node in rule.requirement.body.args] == [1.2, .9]
    selected["subject"]["categories"] = ["bathroom"]
    with pytest.raises(ValueError, match="no condition"):
        compile_assisted(classify_scope(ctx, cat), selected, ctx, cat, reviewed=True)


def test_explicit_conjunction_reuses_compiler_without_reviewer_overrides():
    ctx = context("The building height must be at least 4 m and depth must be at least 5 m.")
    cat = {"whole": "building", "subject_aliases": ["building"], "building": ["height", "depth"],
           "collections": {}, "bindings": {name: {"kind": "number", "unit": "m", "description": name}
                                          for name in ("height", "depth")}}
    scope = classify_scope(ctx, cat)
    assert scope["in_scope"]
    rule, _ = compile_assisted(scope, {"choices": [{"measurement": f"m{i}", "fact": fact}
                               for i, fact in enumerate(("height", "depth"))]}, ctx, cat)
    assert [node.right.value for node in rule.requirement.args] == [4, 5]
