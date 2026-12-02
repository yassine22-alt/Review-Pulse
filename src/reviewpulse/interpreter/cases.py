"""Worked cases of a rule, for a person to judge before the rule is approved (docs/progress/M50). No model is used.

A case is a small made up situation, such as "a door whose clear width is 0.89 m". Its answer is what the same engine that
checks drawings says about it. The cases are chosen as in modified condition and decision coverage: for everything the rule
looks at, a situation is found where changing only that thing changes the answer, and each value just below, at and just above
a limit is shown in it.

Nothing here knows any building rule. Rules about routes and connections get no cases (``None``): a picture of rooms and doors
cannot be put in a few lines of words."""

from __future__ import annotations

import hashlib
import itertools
import math
import random
from dataclasses import dataclass

from .runtime import run_program
from .schema import (
    BinaryExpr,
    Binding,
    Collection,
    Fact,
    FactExpr,
    Inputs,
    LinkExpr,
    LiteralExpr,
    LogicExpr,
    PathExpr,
    Program,
    SetExpr,
    walk,
)

COMPARISONS = ("eq", "ne", "lt", "le", "gt", "ge")
# What a person says about a case: whether it needs a correction. "Met" and "does not apply" are one answer, since neither asks
# for anything and people rightly differ on which word fits a case outside the rule. "unsure" is also accepted and judges nothing.
ANSWERS = ("correct_it", "nothing")
SEARCHED = 3000                                      # situations tried; all of them when there are no more
MOST_THINGS = 1000                                   # a rule counting more things than this gets no cases
SECOND = "#2"                                        # the owner of a second thing of the same kind


@dataclass(frozen=True)
class Variable:
    """One thing a situation says: a fact of an owner, how many things of a kind there are, or whether there is a second one."""
    kind: str                                        # "fact", "many" or "second"
    owner: str                                       # an entity, a collection, or a collection's second thing
    name: str = ""                                   # the fact's name


@dataclass
class Space:
    variables: list[Variable]
    values: list[list]                               # the values tried, per variable, in order
    collections: list[str]


class NoCases(ValueError):
    """Why a rule gets no worked cases, in words for the reviewer."""


def _expressions(program: Program):
    return (program.applicability, program.exemption, program.requirement)


def _step(value: float, count: bool) -> float:
    if count:
        return 1
    text = format(abs(value), ".10f").rstrip("0")
    decimals = len(text.split(".")[1]) if "." in text else 0
    if abs(value) < 100:
        decimals = max(decimals, 2)
    return 10 ** -decimals


def _around(value: float, count: bool) -> list:
    step = _step(value, count)
    near = [value - step, value, value + step]
    if value >= 0:
        near = [v for v in near if v >= 0]
    if count:
        return [round(v) for v in near]
    return [round(v, 10) for v in near]


def _collect(programs: list[Program], bindings: dict[str, Binding]):
    """The facts each rule reads, who owns them, and the limits each fact and count is compared with."""
    facts: dict[tuple[str, str], set] = {}           # (owner, name) -> limits or strings it is compared with
    counts: dict[str, set] = {}                      # collection -> limits its count is compared with
    summed: set[str] = set()                         # collections that are aggregated
    arithmetic: set[tuple[str, str]] = set()
    collections: list[str] = []

    def visit(node, bound: dict[str, str]):
        if isinstance(node, (PathExpr, LinkExpr)):
            raise NoCases("this check is about routes or connections between rooms, which cannot be put in a few lines")
        if isinstance(node, FactExpr):
            if node.name == "id":
                raise NoCases("this check names one particular element")
            facts.setdefault((bound.get(node.entity, node.entity), node.name), set())
        elif isinstance(node, LogicExpr):
            for arg in node.args:
                visit(arg, bound)
        elif isinstance(node, SetExpr):
            if node.collection not in collections:
                collections.append(node.collection)
            if node.node in ("count", "sum", "min", "max"):
                summed.add(node.collection)
            inner = {**bound, node.variable: node.collection}
            for child in (node.where, node.body):
                if child is not None:
                    visit(child, inner)
        elif isinstance(node, BinaryExpr):
            visit(node.left, bound)
            visit(node.right, bound)
            if node.node in COMPARISONS:
                compare(node, bound)

    def below(node, bound):
        """(facts, collections counted or aggregated, whether arithmetic) under one side of a comparison."""
        found, counted, sums = [], [], False
        stack = [(node, bound)]
        while stack:
            n, scope = stack.pop()
            if isinstance(n, FactExpr):
                found.append((scope.get(n.entity, n.entity), n.name))
            elif isinstance(n, BinaryExpr):
                sums = sums or n.node not in COMPARISONS
                stack += [(n.left, scope), (n.right, scope)]
            elif isinstance(n, SetExpr):
                if n.node == "count":
                    counted.append(n.collection)
                elif n.body is not None:
                    sums = sums or n.node == "sum"
                    stack.append((n.body, {**scope, n.variable: n.collection}))
        return found, counted, sums

    def compare(node, bound):
        literals = [s.value for s in (node.left, node.right) if isinstance(s, LiteralExpr)]
        left, right = below(node.left, bound), below(node.right, bound)
        found, counted, sums = left[0] + right[0], left[1] + right[1], left[2] or right[2]
        if not literals:                             # two measured things against each other: a few shared sizes
            literals = [10] if found and bindings[found[0][1]].kind == "number" else []
        for collection in counted:
            counts.setdefault(collection, set()).update(v for v in literals if not isinstance(v, (bool, str)))
        for key in found:
            facts.setdefault(key, set()).update(literals)
            if sums:
                arithmetic.add(key)

    for program in programs:
        for expr in _expressions(program):
            visit(expr, {})
    return facts, counts, summed, arithmetic, collections


def space(programs: list[Program], bindings: dict[str, Binding]) -> Space:
    """The situations that matter to one rule, or to several rules compared with each other."""
    facts, counts, summed, arithmetic, collections = _collect(programs, bindings)
    variables: list[Variable] = []
    values: list[list] = []
    for collection in collections:
        limits = counts.get(collection, set())
        if limits:
            if max(limits) > MOST_THINGS:
                raise NoCases("this check counts more things than a case can show")
            many = sorted({n for limit in limits for n in _around(math.floor(limit), True)} | {1})
            variables.append(Variable("many", collection))
            values.append(many)
        variables.append(Variable("second", collection))
        values.append([False, True])
    owned = [(owner, name) for owner, name in facts]
    owned += [(owner + SECOND, name) for owner, name in facts if owner in collections]
    for owner, name in owned:
        key = (owner.removesuffix(SECOND), name)
        spec = bindings[name]
        compared = facts[key]
        if spec.kind == "boolean":
            tried = [True, False]
        elif spec.kind == "string":
            tried = sorted(str(v) for v in compared) + ["something else"]
        else:
            numbers = sorted(v for v in compared if not isinstance(v, (bool, str)))
            tried = {n for v in numbers for n in _around(v, spec.unit == "count")}
            if key in arithmetic:                    # parts of a sum or a ratio: also shares of a round whole
                tried |= {100} | {round(100 * n, 8) for v in numbers for n in _around(v, False) if 0 < n <= 1}
            if not numbers:
                tried |= {1, 10}
            tried = sorted(tried)
        variables.append(Variable("fact", owner, name))
        values.append(tried)
    if not variables:
        raise NoCases("this check reads nothing from the plan")
    return Space(variables, values, collections)


def _kind(outcome: str) -> str | None:
    return {"SATISFIED": "nothing", "VIOLATED": "correct_it", "NOT_APPLICABLE": "nothing", "EXEMPT": "nothing"}.get(outcome)


def situation_inputs(sp: Space, chosen: tuple, bindings: dict[str, Binding]) -> Inputs:
    """The inputs the engine reads for one situation (``chosen``: one value index per variable)."""
    said = {v: sp.values[i][chosen[i]] for i, v in enumerate(sp.variables)}
    facts: dict[str, dict[str, Fact]] = {}
    collections: dict[str, Collection] = {}
    for collection in sp.collections:
        many = said.get(Variable("many", collection), 1)
        items = [collection] + [f"{collection}~{k}" for k in range(1, many)] if many else []
        if said[Variable("second", collection)]:
            items.append(collection + SECOND)
        collections[collection] = Collection(items=items, complete=True, trusted=True)
    for v, value in said.items():
        if v.kind == "fact":
            facts.setdefault(v.owner, {})[v.name] = Fact(value=value, source="worked case", trusted=True)
    for collection in sp.collections:
        for item in collections[collection].items:
            if "~" in item:                          # more things like the first
                facts[item] = facts.get(collection, {})
    return Inputs.model_construct(bindings=bindings, facts=facts, collections=collections, graph_complete=True)


def covered_part(program: Program) -> Program:
    """The rule as the cases run it: the parts it never checks are listed beside the cases, so they must not hide every pass."""
    return program.model_copy(update={"unresolved": [], "not_checked": []})


def answer_of(program: Program, sp: Space, chosen: tuple, bindings: dict[str, Binding]) -> str | None:
    result = run_program(covered_part(program), situation_inputs(sp, chosen, bindings), include_drafts=True)
    return _kind(result["outcome"])


def canonical(sp: Space, chosen: tuple) -> tuple:
    """A second thing that is not there says nothing: its values are fixed, so equal situations are one."""
    here = {v.owner for i, v in enumerate(sp.variables) if v.kind == "second" and sp.values[i][chosen[i]]}
    return tuple(0 if v.owner.endswith(SECOND) and v.owner.removesuffix(SECOND) not in here else c
                 for v, c in zip(sp.variables, chosen, strict=True))


def situations(sp: Space, seed: str, most: int) -> list[tuple]:
    sizes = [len(v) for v in sp.values]
    if math.prod(sizes) <= most:
        every = itertools.product(*(range(n) for n in sizes))
    else:
        rng = random.Random(seed)
        every = (tuple(rng.randrange(n) for n in sizes) for _ in range(most))
    return list(dict.fromkeys(canonical(sp, s) for s in every))


def _seed(program: Program) -> str:
    return hashlib.sha256(program.model_dump_json(exclude={"status", "approved_by"}).encode()).hexdigest()


def choose(program: Program, bindings: dict[str, Binding], sp: Space) -> list[tuple[tuple, str]]:
    """The cases as (situation, answer). For each variable: a context where it changes the answer, and every one of its values
    in that context. Contexts that reuse cases already chosen are preferred, so a reviewer answers few."""
    seed = _seed(program)
    known: dict[tuple, str | None] = {}

    def answer(s: tuple) -> str | None:
        if s not in known:
            known[s] = answer_of(program, sp, s, bindings)
        return known[s]

    pool = situations(sp, seed, SEARCHED)
    chosen: dict[tuple, str] = {}

    def line(context: tuple, i: int) -> list[tuple]:
        return list(dict.fromkeys(canonical(sp, context[:i] + (k,) + context[i + 1:]) for k in range(len(sp.values[i]))))

    # facts of the first thing first; counts next; a second thing last, since one pair of cases covers it
    order = sorted(range(len(sp.variables)), key=lambda i: (
        {"fact": 0, "many": 1, "second": 2}[sp.variables[i].kind], i))
    for i in order:
        v = sp.variables[i]
        if v.owner.endswith(SECOND):
            continue
        best, best_score = None, None
        contexts = list(chosen) + pool
        for context in contexts:
            if v.kind == "second":
                context = context[:i] + (1,) + context[i + 1:]
            cases = line(context, i)
            if len(cases) < 2:
                continue
            got = [answer(c) for c in cases]
            if None in got:
                continue
            changes = sum(a != b for a, b in itertools.pairwise(got))
            if v.kind == "second":                   # the two things must differ where it matters
                changes = int(len(set(got)) > 1)
            if not changes:
                continue
            new = sum(c not in chosen for c in cases)
            score = (changes, len(set(got)), -new)
            if best_score is None or score > best_score:
                best, best_score = list(zip(cases, got, strict=True)), score
            if new <= len(cases) - 1 and changes >= (len(cases) - 1 if len(cases) == 2 else 1) and context in chosen:
                break
        if best:
            chosen.update(best)
    for wanted in ANSWERS:                              # every answer the rule can give appears at least once
        if wanted not in chosen.values():
            found = next((s for s in pool if answer(s) == wanted), None)
            if found is not None:
                chosen[found] = wanted
    return list(chosen.items())


def _words(bindings: dict[str, Binding], name: str) -> str:
    spec = bindings[name]
    return (spec.description or name.replace("_", " ")).rstrip(". ")


def _value(value, unit: str) -> str:
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = f"{value:g}" if isinstance(value, float) else str(value)
    return text if unit in ("1", "count") or isinstance(value, str) else f"{text} {unit.replace('m2', 'm²')}"


def _one(collection: str) -> str:
    return collection[:-1] if collection.endswith("s") and not collection.endswith("ss") else collection


def describe(sp: Space, chosen: tuple, bindings: dict[str, Binding]) -> list[dict]:
    """The situation in words: one group per thing, each with what the plan would show about it."""
    said = {v: sp.values[i][chosen[i]] for i, v in enumerate(sp.variables)}
    owners: dict[str, list[dict]] = {}
    for v, value in said.items():
        if v.kind == "fact":
            owners.setdefault(v.owner, []).append({"what": _words(bindings, v.name),
                                                   "value": _value(value, bindings[v.name].unit)})
    groups = []
    for collection in sp.collections:
        many = said.get(Variable("many", collection))
        second = said[Variable("second", collection)]
        name = _one(collection).replace("_", " ")
        first_facts = owners.pop(collection, [])
        other = owners.pop(collection + SECOND, [])
        if many == 0 and not second:
            groups.append({"thing": f"No {collection.replace('_', ' ')} at all", "facts": []})
            continue
        if many == 0:
            groups.append({"thing": f"Only one {name}", "facts": other})
            continue
        if many is None or many == 1:
            first = f"A {name}" if second else f"The only {name}"
        else:
            first = f"{many} {collection.replace('_', ' ')}, all alike"
        groups.append({"thing": first, "facts": first_facts})
        if second:
            groups.append({"thing": f"And one more {name}", "facts": other})
    return [{"thing": "The " + owner.replace("_", " "), "facts": facts} for owner, facts in owners.items()] + groups


def looks_at(program: Program, bindings: dict[str, Binding]) -> list[str]:
    """Everything the rule reads, in words: what is not listed here, the rule does not look at."""
    out = []
    for expr in _expressions(program):
        for node in walk(expr):
            if isinstance(node, FactExpr) and node.name != "id":
                text = _words(bindings, node.name)
            elif isinstance(node, SetExpr):
                text = f"which {node.collection.replace('_', ' ')} there are"
            else:
                continue
            if text not in out:
                out.append(text)
    return out


def worked_cases(program: Program, bindings: dict[str, Binding]) -> list[dict]:
    """The cases of a rule, in a fixed mixed order: {id, groups, answer}. Raises ``NoCases`` with the reason."""
    sp = space([program], bindings)
    chosen = choose(program, bindings, sp)
    if not chosen:
        raise NoCases("no made up situation changes what this check says")
    out = []
    for s, answer in chosen:
        groups = describe(sp, s, bindings)
        key = hashlib.sha256(repr(groups).encode()).hexdigest()[:10]
        out.append({"id": key, "groups": groups, "answer": answer})
    # shown in an order that says nothing about the answers
    return sorted({c["id"]: c for c in out}.values(), key=lambda c: c["id"])
