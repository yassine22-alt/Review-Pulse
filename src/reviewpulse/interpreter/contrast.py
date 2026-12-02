"""Cases that show where a rival reading of a sentence would answer differently (docs/progress/M55). No model is used here.

A rival is another valid rule drafted for the same sentence. It is never shown, approved or counted as a vote: it only points
at a situation worth asking the reviewer about. The case then reads like any worked case, and its answer is the answer of the
rule under review, kept from the reviewer until they have given their own.

Nothing here knows any building rule."""

from __future__ import annotations

import hashlib

from . import cases
from .schema import Binding, Program

MOST_EXTRA = 3


def _space(programs: list[Program], bindings: dict[str, Binding]):
    try:
        return cases.space(programs, bindings)
    except cases.NoCases:                            # routes, one named element, or too many things: no case in words
        return None


def _differing(first: Program, second: Program, sp, bindings, seed: str):
    """The situations on which the two rules give two different answers."""
    for s in cases.situations(sp, seed, cases.SEARCHED):
        a = cases.answer_of(first, sp, s, bindings)
        if a is None:
            continue
        b = cases.answer_of(second, sp, s, bindings)
        if b is not None and a != b:
            yield s, a


def _size(sp, s: tuple) -> int:
    """How much there is to read: the number of things a situation speaks of."""
    total = 0
    for i, v in enumerate(sp.variables):
        value = sp.values[i][s[i]]
        if v.kind == "second":
            total += int(value)
        elif v.kind == "many":
            total += int(value)
    return total


def as_case(sp, s: tuple, answer: str, bindings: dict[str, Binding]) -> dict:
    groups = cases.describe(sp, s, bindings)
    return {"id": hashlib.sha256(repr(groups).encode()).hexdigest()[:10], "groups": groups, "answer": answer}


def witnesses(program: Program, rivals: list[Program], bindings: dict[str, Binding], most: int = MOST_EXTRA,
              known: set[str] = frozenset()) -> list[dict]:
    """At most ``most`` cases, each where a rival with a behaviour of its own answers otherwise than ``program``. Among the
    situations that show a difference, the one with the fewest things is taken. A case already asked (``known``) is not
    repeated. Each item: {case, space, situation}."""
    seed = cases._seed(program)
    used: list[Program] = []
    out: list[dict] = []
    seen = set(known)
    for rival in rivals:
        if len(out) >= most:
            break
        sp = _space([program, rival], bindings)
        if sp is None:
            continue
        if any((pair := _space([other, rival], bindings)) is not None
               and next(_differing(other, rival, pair, bindings, seed), None) is None for other in used):
            continue                                 # behaves as a rival already looked at
        found = list(_differing(program, rival, sp, bindings, seed))
        if not found:
            continue
        used.append(rival)
        for s, answer in sorted(found, key=lambda x: _size(sp, x[0])):
            case = as_case(sp, s, answer, bindings)
            if case["id"] not in seen:
                seen.add(case["id"])
                out.append({"case": case, "space": sp, "situation": s})
                break
    return out
