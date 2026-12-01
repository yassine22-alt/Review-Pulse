"""A yes/no fact required on its own is checked against the sentence like the same fact compared with true."""

from reviewpulse.interpreter.grounding import check_concern, concerns

FACT = {"node": "fact", "entity": "$d", "name": "fire_rated"}
TRUE = {"node": "literal", "value": True, "unit": "1"}
BINDINGS = {"fire_rated": {"kind": "boolean", "description": "the door is fire rated"},
            "external": {"kind": "boolean", "description": "the door leads outside"},
            "width_m": {"kind": "number", "description": "clear width"}}


def doors(body, where=None):
    return {"node": "forall", "collection": "doors", "variable": "$d", "where": where, "body": body}


def test_the_two_ways_of_writing_it_state_the_same_thing():
    compared = doors({"node": "eq", "left": FACT, "right": TRUE})
    for rule in (doors(FACT), doors({"node": "all", "args": [FACT]}), doors({"node": "not", "args": [FACT]}), compared):
        assert concerns(rule) == ["fire_rated"], rule


def test_a_fact_that_only_chooses_which_things_is_not_a_requirement():
    wide = {"node": "ge", "left": {"node": "fact", "entity": "$d", "name": "width_m"},
            "right": {"node": "literal", "value": 0.9, "unit": "m"}}
    chosen = doors(wide, where={"node": "fact", "entity": "$d", "name": "external"})
    assert concerns(chosen) == []


def test_a_bare_fact_the_sentence_does_not_state_is_refused():
    class Elsewhere:
        """Answers every multiple choice with "none"."""

        def complete(self, system, user, schema):
            return {"fact": "none"}

    why = check_concern(Elsewhere(), "The ride has a clearance of two metres.", doors(FACT), BINDINGS)
    assert why and "does not state that" in why
    assert check_concern(Elsewhere(), "The ride has a clearance of two metres.",
                         doors(FACT, where={"node": "fact", "entity": "$d", "name": "external"}), BINDINGS)
