"""The engine's soundness under missing information (docs/METHOD.md).

Rules are evaluated in a three valued logic: a fact that is missing or not trusted is unknown, and a list of elements that may be
incomplete holds possible unknown members. The property is about the decision an outcome carries: a correction is needed
(VIOLATED), nothing is to be corrected (SATISFIED, EXEMPT, NOT_APPLICABLE), or it is not determined (UNRESOLVED). Taking
information away can make a decision undetermined and can never turn it into the opposite one: a violation never becomes a pass,
and a pass never becomes a violation, because something was not read.

The finer labels are not preserved: when the fact that decided an exception is lost and the requirement itself is known to hold,
EXEMPT becomes SATISFIED. This test first stated the property over the five outcomes and found that case.

It is checked on made up rules over the operators the random rules use (comparisons, and, or, not, every, at least one, counts,
exceptions, conditions of application). Rules about routes and connections are not covered."""

import importlib.util
import random
from pathlib import Path

from reviewpulse.interpreter import cases
from reviewpulse.interpreter.runtime import run_program
from reviewpulse.interpreter.schema import Collection, Fact, Inputs, Program

ROOT = Path(__file__).resolve().parents[2]
RULES, SITUATIONS, DEGRADATIONS = 300, 8, 6


def generator():
    spec = importlib.util.spec_from_file_location("worked_cases_eval", ROOT / "scripts" / "worked_cases_eval.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def degrade(inputs: Inputs, rng: random.Random) -> Inputs:
    """The same situation seen less well: some facts unread or untrusted, some lists possibly incomplete and shorter."""
    facts = {}
    for owner, named in inputs.facts.items():
        facts[owner] = {}
        for name, fact in named.items():
            draw = rng.random()
            if draw < 0.2:
                continue                                                   # never read
            if draw < 0.3:
                fact = Fact(value=None, source=fact.source, trusted=False)  # read, no value
            elif draw < 0.4:
                fact = fact.model_copy(update={"trusted": False})
            facts[owner][name] = fact
    collections = {}
    for name, got in inputs.collections.items():
        if rng.random() < 0.5:
            kept = [item for item in got.items if rng.random() < 0.7]     # elements the reader missed
            got = Collection(items=kept, complete=False, trusted=got.trusted)
        collections[name] = got
    return Inputs.model_construct(bindings=inputs.bindings, facts=facts, collections=collections, graph_complete=False)


DECISION = {"VIOLATED": "correct", "SATISFIED": "nothing", "EXEMPT": "nothing", "NOT_APPLICABLE": "nothing",
            "UNRESOLVED": "open"}


def test_taking_information_away_never_reverses_a_decision():
    made = generator()
    rng = random.Random(20261201)
    compared = determined = 0
    for n in range(RULES):
        program = Program.model_validate(made.random_rule(rng, n))
        space = cases.space([program], made.BINDINGS)
        for situation in cases.situations(space, f"s{n}", 4000)[:: 7][:SITUATIONS]:
            full = cases.situation_inputs(space, situation, made.BINDINGS)
            before = run_program(program, full, include_drafts=True)["outcome"]
            for _ in range(DEGRADATIONS):
                after = run_program(program, degrade(full, rng), include_drafts=True)["outcome"]
                compared += 1
                determined += before != "UNRESOLVED"
                if before != "UNRESOLVED":
                    assert DECISION[after] in (DECISION[before], "open"), (program.model_dump(mode="json"), situation, before, after)
    assert compared > 5000 and determined > 4000          # the property was really exercised
