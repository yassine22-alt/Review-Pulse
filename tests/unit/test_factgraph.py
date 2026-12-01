"""The fact graph format: generality (no building assumption), compatibility with the existing adapter, safety."""

import handmade
import pytest

from reviewpulse.annotate.schedules import find_schedules
from reviewpulse.factgraph import FactGraph, to_catalogue, to_graph, to_inputs
from reviewpulse.factgraph import io as fio
from reviewpulse.factgraph.from_building import from_building
from reviewpulse.interpreter.building import building_graph, building_inputs
from reviewpulse.interpreter.runtime import run_program
from reviewpulse.interpreter.schema import Binding, Fact, Program
from reviewpulse.schema import TextItem
from reviewpulse.xeval.synth import binary, fact, lit, setop
from reviewpulse.xeval.world import bindings_of

SRC = [{"clause": "1", "start": 0, "end": 1, "quote": "x"}]


def program(requirement, **extra):
    return Program.model_validate({"id": "p", "title": "p", "document": "d", "requirement": requirement,
                                   "sources": SRC, **extra})


def bridge() -> FactGraph:
    """A subject that is not a building at all: spans of a footbridge, declared by whoever produced the file."""
    def f(value, trusted=True):
        return Fact(value=value, source="survey", trusted=trusted)

    return FactGraph(
        bindings={"depth_m": Binding(kind="number", unit="m", description="Girder depth"),
                  "length_m": Binding(kind="number", unit="m", description="Span length"),
                  "load_class": Binding(kind="number", unit="count", description="Design load class")},
        nodes=[
            {"id": "structure", "kind": "bridge", "role": "whole", "attrs": {"load_class": f(3)}},
            {"id": "sp1", "kind": "span", "attrs": {"depth_m": f(0.45), "length_m": f(9.0)}},
            {"id": "sp2", "kind": "span", "attrs": {"depth_m": f(0.28), "length_m": f(7.5)}},
            {"id": "sp3", "kind": "span", "attrs": {"depth_m": f(None, False), "length_m": f(6.0)}},
        ],
        edges=[{"id": "j1", "a": "sp1", "b": "sp2", "kind": "joint", "trusted": True}],
        inventory={"span": {"complete": True, "trusted": True}})


def test_a_non_building_subject_works_with_no_special_casing():
    inputs = to_inputs(bridge())
    rule = program(setop("forall", "spans", binary("ge", fact("depth_m"), lit(0.3, "m"))))
    # sp2 is too shallow, sp3 unknown: a known failure decides it
    assert run_program(rule, inputs, include_drafts=True)["outcome"] == "VIOLATED"
    only_ok = inputs.model_copy(deep=True)
    only_ok.collections["spans"].items = ["sp1", "sp3"]
    # the unknown depth must not become a pass
    assert run_program(rule, only_ok, include_drafts=True)["outcome"] == "UNRESOLVED"


def test_whole_subject_facts_and_catalogue_for_the_drafter():
    cat = to_catalogue(bridge())
    assert cat["whole"] == "structure" and cat["building"] == ["load_class"]
    assert cat["collections"] == {"spans": {"facts": ["depth_m", "length_m"]}}
    assert set(bindings_of(cat)) == {"depth_m", "length_m", "load_class"}


def test_json_round_trip_and_published_schema(tmp_path):
    fg = bridge()
    assert fio.load(fio.dump(fg, tmp_path / "g.json")) == fg
    assert "nodes" in fio.write_json_schema(tmp_path / "s.json").read_text(encoding="utf-8")


@pytest.mark.parametrize("tier", ["T1", "T2"])
def test_building_producer_matches_the_existing_interpreter_adapter(tier):
    model = handmade.build(tier=tier)
    new, old = to_inputs(from_building(model)), building_inputs(model)
    for entity, facts in old.facts.items():
        for name, fact_ in facts.items():
            if fact_.value is None:
                continue
            assert new.facts[entity][name].value == fact_.value, (entity, name)
            assert new.facts[entity][name].trusted == fact_.trusted, (entity, name, tier)
    for name, coll in old.collections.items():
        assert new.collections[name].items == coll.items
        assert new.collections[name].trusted == coll.trusted
    g_old, g_new = building_graph(model), to_graph(from_building(model))
    assert sorted(g_old.edges(data="kind")) == sorted(g_new.edges(data="kind"))


def test_routes_run_on_the_exported_graph():
    """Bed B can only leave through the bathroom, which a route rule forbids: decided on the new format."""
    model = handmade.build(bed_b_via_bath=True)
    fg = from_building(model, complete=True)
    route = {"node": "path_exists", "origin": "bedB", "destination": "EXIT", "via_edges": ["door"],
             "node_filter": binary("ne", fact("room_type", "$node"), lit("bathroom"))}
    result = run_program(program(route), to_inputs(fg), include_drafts=True, graph=to_graph(fg))
    assert result["outcome"] == "VIOLATED"
    fixed = from_building(handmade.build(bed_b_via_bath=False), complete=True)
    result = run_program(program(route), to_inputs(fixed), include_drafts=True, graph=to_graph(fixed))
    assert result["outcome"] == "SATISFIED"


def test_lower_tier_measurements_are_untrusted_so_a_rule_cannot_fail_on_them():
    fg = from_building(handmade.build(tier="T3"))
    assert all(not f.trusted for n in fg.nodes for name, f in n.attrs.items() if name == "area_m2")
    rule = program(setop("forall", "rooms", binary("ge", fact("area_m2"), lit(100, "m2"))))
    assert run_program(rule, to_inputs(fg), include_drafts=True)["outcome"] == "UNRESOLVED"


@pytest.mark.parametrize("area,expected", [(9.0, "UNRESOLVED"), (.9, "VIOLATED")])
def test_reviewed_members_can_fail_without_claiming_complete_inventory(area, expected):
    model = handmade.build(tier="T2")
    for room in model.rooms:
        room.prov.evidence.update(membership_confirmed_by="Test reviewer", membership_confirmed_source="Synthetic entity review")
    bathroom = next(r for r in model.rooms if r.type == "bathroom")
    bathroom.prov.evidence["confirmed_by"] = "user"
    bathroom.area_m2 = area
    fg = from_building(model, complete=False)
    assert fg.inventory["room"].trusted and not fg.inventory["room"].complete
    rule = program(setop("forall", "rooms", binary("ge", fact("area_m2"), lit(1.2, "m2")),
                         where=binary("eq", fact("room_type"), lit("bathroom"))))
    assert run_program(rule, to_inputs(fg), include_drafts=True)["outcome"] == expected


def test_partial_or_uncited_member_review_does_not_promote_a_collection():
    model = handmade.build(tier="T2")
    for room in model.rooms:
        room.prov.evidence["membership_confirmed_by"] = "Test reviewer"
    assert not from_building(model).inventory["room"].trusted
    for room in model.rooms[:-1]:
        room.prov.evidence["membership_confirmed_source"] = "Synthetic entity review"
    assert not from_building(model).inventory["room"].trusted


@pytest.mark.parametrize("width,expected", [(.7, "VIOLATED"), (1.1, "UNRESOLVED")])
def test_reviewed_stair_membership_never_claims_complete_stair_detection(width, expected, monkeypatch):
    from reviewpulse.schema import Element, Prov

    # This is a reviewed measurement, not raw stair-detector feature output.
    monkeypatch.setattr("reviewpulse.perception.stairs.calibrated", lambda _: None)
    model = handmade.build(tier="T2")
    model.elements.append(Element(id="reviewed_stair", cls="stair", geom=handmade.rect(0, 0, width, 2), prov=Prov(
        source="user", stage="test", evidence={"width_m": width, "trusted": True,
            "membership_confirmed_by": "Test reviewer", "membership_confirmed_source": "Synthetic stair review"})))
    fg = from_building(model, complete=True)
    assert fg.inventory["stair"].trusted and not fg.inventory["stair"].complete
    rule = program(setop("forall", "stairs", binary("ge", fact("stair_width_m"), lit(.8, "m"))))
    assert run_program(rule, to_inputs(fg), include_drafts=True)["outcome"] == expected


@pytest.mark.parametrize("tier,unit,duplicate_height,expected", [
    ("T1", "cm", None, "VIOLATED"),
    ("T2", "cm", None, "UNRESOLVED"),
    ("T1", None, None, "UNRESOLVED"),
    ("T1", "cm", 1.9, "UNRESOLVED"),
    ("T1", "cm", 2.1, "UNRESOLVED"),
])
def test_schedule_height_is_separate_evidence(tier, unit, duplicate_height, expected):
    model = handmade.build(tier=tier)
    door = next(el for el in model.elements if el.cls == "door" and el.tag)
    header = f"Height ({unit})" if unit else "Height"
    model.sheet.texts = [
        TextItem(id=str(i), text=text, bbox=(x, y, x + 3, y + 2), prov=door.prov)
        for i, (text, x, y) in enumerate([("Tag", 0, 10), (header, 10, 10), (door.tag, 0, 6), ("190", 10, 6)])
    ]
    model.schedules, _ = find_schedules(model.sheet)
    if duplicate_height is not None:
        rows = model.schedules[0]["rows"]
        rows.append({**rows[0], "height_m": duplicate_height})
    graph = from_building(model)
    inputs = to_inputs(graph)
    # A catalogue may declare a needed fact even when this drawing cannot supply it.
    inputs.bindings.setdefault("scheduled_height_m", Binding(kind="number", unit="m"))
    rule = program(binary("ge", fact("scheduled_height_m", door.id), lit(2, "m")))
    result = run_program(rule, inputs, include_drafts=True)
    assert result["outcome"] == expected
    if expected == "VIOLATED":
        assert ":schedule:" in inputs.facts[door.id]["scheduled_height_m"].source
    if duplicate_height is not None:
        assert "height_m" not in inputs.facts[door.id]
    inputs.bindings["clear_height_m"] = Binding(kind="number", unit="m")
    clear = program(binary("ge", fact("clear_height_m", door.id), lit(1.8, "m")))
    assert run_program(clear, inputs, include_drafts=True)["outcome"] == "UNRESOLVED"


def test_the_format_rejects_inconsistent_files():
    base = bridge().model_dump()
    with pytest.raises(ValueError, match="unknown node"):
        FactGraph.model_validate({**base, "edges": [{"id": "x", "a": "sp1", "b": "nowhere", "kind": "joint"}]})
    bad = bridge().model_dump()
    bad["nodes"][1]["attrs"]["secret"] = {"value": 1, "source": "s"}
    with pytest.raises(ValueError, match="not declared"):
        FactGraph.model_validate(bad)
    wrong = bridge().model_dump()
    wrong["nodes"][1]["attrs"]["depth_m"]["value"] = "deep"
    with pytest.raises(ValueError, match="should be number"):
        FactGraph.model_validate(wrong)
