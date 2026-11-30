"""Worked cases (interpreter/cases.py): made by a program from the rule, answered by the engine, shown before a person
approves (docs/progress/M50)."""

import pytest

from reviewpulse.interpreter import cases
from reviewpulse.interpreter.schema import Binding, Program

BINDINGS = {"width_m": Binding(kind="number", unit="m", description="Clear width of the door"),
            "is_external": Binding(kind="boolean", description="The door leads outside")}


def fact(name):
    return {"node": "fact", "entity": "$door", "name": name}


def rule(**parts):
    return Program.model_validate({"id": "r", "title": "t", "document": "d",
                                   "sources": [{"clause": "1", "start": 0, "end": 1, "quote": "x"}], **parts})


def every_external_door(op="ge", limit=0.9):
    return rule(requirement={"node": "forall", "collection": "doors", "variable": "$door", "where": fact("is_external"),
                             "body": {"node": op, "left": fact("width_m"),
                                      "right": {"node": "literal", "value": limit, "unit": "m"}}})


def flat(case):
    return [(g["thing"], f["what"], f["value"]) for g in case["groups"] for f in g["facts"]]


def test_the_limit_is_shown_just_below_at_and_just_above():
    made = cases.worked_cases(every_external_door(), BINDINGS)
    widths = {value for case in made for _, what, value in flat(case) if what == "Clear width of the door"}
    assert {"0.89 m", "0.9 m", "0.91 m"} <= widths
    assert {c["answer"] for c in made} == {"correct_it", "nothing"}
    assert len(made) <= 8


def test_a_second_door_tells_every_from_at_least_one():
    made = cases.worked_cases(every_external_door(), BINDINGS)
    assert any(len(case["groups"]) == 2 for case in made)


def test_the_cases_are_the_same_every_time():
    assert cases.worked_cases(every_external_door(), BINDINGS) == cases.worked_cases(every_external_door(), BINDINGS)


def test_parts_the_rule_never_checks_do_not_hide_its_passes():
    program = every_external_door().model_copy(update={"not_checked": ["the handle height"]})
    assert "nothing" in {c["answer"] for c in cases.worked_cases(program, BINDINGS)}


def test_what_the_rule_looks_at_is_listed_in_words():
    assert cases.looks_at(every_external_door(), BINDINGS) == [
        "which doors there are", "The door leads outside", "Clear width of the door"]


def test_a_rule_about_routes_gets_no_cases_and_says_why():
    program = rule(requirement={"node": "path_exists", "origin": "room1"})
    with pytest.raises(cases.NoCases, match="routes or connections"):
        cases.worked_cases(program, BINDINGS)


def test_a_wrong_limit_is_exposed_by_some_case():
    """A reviewer who knows the limit is 0.9 m answers differently from a rule that says 0.8 m on at least one case."""
    wrong = every_external_door(limit=0.8)
    right = every_external_door()
    sp = cases.space([wrong], BINDINGS)
    both = cases.space([right, wrong], BINDINGS)
    disagreements = 0
    for situation, said in cases.choose(wrong, BINDINGS, sp):
        shown = {v: sp.values[i][situation[i]] for i, v in enumerate(sp.variables)}
        same = tuple(both.values[i].index(shown[v]) for i, v in enumerate(both.variables))
        disagreements += cases.answer_of(right, both, same, BINDINGS) != said
    assert disagreements >= 1
