"""The note about a condition the sentence states and the rule does not hold (interpreter/conditions.py, M53)."""

from reviewpulse.interpreter.conditions import missing_conditions, note
from reviewpulse.interpreter.schema import Program


def rule(**parts):
    return Program.model_validate({"id": "r", "title": "t", "document": "d",
                                   "sources": [{"clause": "1", "start": 0, "end": 1, "quote": "x"}],
                                   "requirement": {"node": "fact", "entity": "building", "name": "ok"}, **parts})


def test_an_exception_the_rule_lacks_is_quoted_in_english_and_french():
    found = missing_conditions("Every door is 0.9 m wide, except doors to cupboards.", rule())
    assert [f["kind"] for f in found] == ["exception"]
    assert found[0]["words"] == "except doors to cupboards"
    french = missing_conditions("Toute porte a 0,90 m de largeur, sauf les portes de placard.", rule())
    assert french[0]["words"] == "sauf les portes de placard" and "exception" in note(french[0])


def test_a_condition_of_application_is_quoted():
    found = missing_conditions("Lorsque le bâtiment dépasse trois étages, un ascenseur est requis.", rule())
    assert [(f["kind"], f["words"]) for f in found] == [("application", "Lorsque le bâtiment dépasse trois étages")]


def test_a_rule_that_holds_the_condition_gets_no_note():
    fact = {"node": "fact", "entity": "building", "name": "tall"}
    assert missing_conditions("Where the building is tall, a lift is required.", rule(applicability=fact)) == []
    filtered = rule(requirement={"node": "forall", "collection": "doors", "variable": "$d",
                                 "where": {"node": "fact", "entity": "$d", "name": "external"},
                                 "body": {"node": "fact", "entity": "$d", "name": "ok"}})
    assert missing_conditions("Doors are 0.9 m wide when external.", filtered) == []
    assert missing_conditions("Doors are wide, unless sliding.", rule(exemption=fact)) == []


def test_words_listed_as_not_checked_are_not_raised_and_ordinary_words_do_not_match():
    sentence = "Doors are 0.9 m wide, unless the door is a sliding door."
    assert missing_conditions(sentence, rule(not_checked=["unless the door is a sliding door"])) == []
    assert missing_conditions("La surface utile suffit. Les siphons sont posés. Quantité suffisante.", rule()) == []
