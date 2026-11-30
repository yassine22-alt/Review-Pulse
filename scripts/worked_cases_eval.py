"""The planted error test of the worked cases (docs/progress/M50). The reviewer here answers as the intended rule would.

    python scripts/worked_cases_eval.py [--rules 600] [--out reports/m50/worked_cases.json]
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import random
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reviewpulse.interpreter import cases  # noqa: E402
from reviewpulse.interpreter.examples import demonstrations  # noqa: E402
from reviewpulse.interpreter.schema import Binding, Program  # noqa: E402

SEED = 20261130
EQUIVALENCE = 4000                       # situations tried to decide whether a planted error changes any answer
KINDS = {1: "comparison turned round", 2: "at least / more than swapped", 3: "limit changed", 4: "and / or swapped",
         5: "not added or removed", 6: "every / at least one swapped", 7: "exception removed", 8: "applies when removed",
         9: "one condition removed"}

NUMBERS = {"clear_width": ("mm", [800, 850, 900, 1200]), "floor_area": ("m2", [6, 7.5, 9, 12]),
           "sill_height": ("m", [0.9, 1.1, 1.4]), "travel_distance": ("m", [18, 30, 45]),
           "seats": ("count", [2, 4, 50]), "slope": ("1", [0.05, 0.083, 0.12])}
YES_NO = ["is_external", "has_handrail", "is_fire_rated", "opens_outward", "is_bedroom", "is_ground_floor"]
BINDINGS = {**{n: Binding(kind="number", unit=u, description=n.replace("_", " ")) for n, (u, _) in NUMBERS.items()},
            **{n: Binding(kind="boolean", description=n.replace("_", " ")) for n in YES_NO}}


def fact(name, entity):
    return {"node": "fact", "entity": entity, "name": name}


def condition(rng, entity, used: set) -> dict:
    free_yes = [n for n in YES_NO if n not in used]
    free_numbers = [n for n in NUMBERS if n not in used]
    if free_yes and (rng.random() < 0.3 or not free_numbers):
        name = rng.choice(free_yes)
        used.add(name)
        return fact(name, entity)
    name = rng.choice(free_numbers)
    used.add(name)
    unit, limits = NUMBERS[name]
    return {"node": rng.choice(["ge", "le", "gt", "lt"]), "left": fact(name, entity),
            "right": {"node": "literal", "value": rng.choice(limits), "unit": unit}}


def expression(rng, entity, used, size: int) -> dict:
    if size == 1:
        got = condition(rng, entity, used)
        return {"node": "not", "args": [got]} if rng.random() < 0.15 else got
    first = rng.randrange(1, size)
    return {"node": rng.choice(["all", "any"]),
            "args": [expression(rng, entity, used, first), expression(rng, entity, used, size - first)]}


def random_rule(rng, n: int) -> dict:
    used: set = set()
    size = rng.choice([1, 1, 2, 2, 3, 4])
    shape = rng.random()
    entity = "building"
    if shape < 0.45:
        entity = "$thing"
    requirement = expression(rng, entity, used, size)
    rule = {"id": f"r{n}", "title": f"rule {n}", "document": "made up",
            "sources": [{"clause": "1", "start": 0, "end": 1, "quote": "x"}]}
    extra = {}
    if rng.random() < 0.25 and len(used) < 6:
        extra["applicability"] = condition(rng, entity, used)
    if rng.random() < 0.2 and len(used) < 6:
        extra["exemption"] = condition(rng, entity, used)
    if entity == "building":
        if rng.random() < 0.15:                       # a rule that counts things
            where = condition(rng, "$thing", used)
            counted = {"node": "count", "collection": "doors", "variable": "$thing", "where": where}
            count = {"node": rng.choice(["ge", "le"]), "left": counted,
                     "right": {"node": "literal", "value": rng.choice([1, 2, 3]), "unit": "count"}}
            requirement = count if size == 1 else {"node": "all", "args": [requirement, count]}
        return {**rule, "requirement": requirement, **extra}
    quantifier = {"node": rng.choice(["forall", "forall", "exists"]), "collection": "doors", "variable": "$thing"}
    if "applicability" in extra:
        quantifier["where"] = extra.pop("applicability")
    if "exemption" in extra:
        requirement = {"node": "any", "args": [requirement, extra.pop("exemption")]}
    return {**rule, "requirement": {**quantifier, "body": requirement}}


def places(node, test, path=()):
    """Every (path) in a rule whose node passes ``test``."""
    if isinstance(node, dict):
        if test(node):
            yield path
        for key, value in node.items():
            yield from places(value, test, (*path, key))
    elif isinstance(node, list):
        for k, value in enumerate(node):
            yield from places(value, test, (*path, k))


def changed(rule: dict, path, change) -> dict:
    out = copy.deepcopy(rule)
    if not path:
        return change(out)
    parent = out
    for key in path[:-1]:
        parent = parent[key]
    parent[path[-1]] = change(parent[path[-1]])
    return out


def planted(rule: dict, rng) -> dict[int, dict]:
    """One erroneous rule of each kind that applies."""
    out: dict[int, dict] = {}
    expressions = {k: rule[k] for k in ("applicability", "exemption", "requirement") if k in rule}

    def one(kind, test, change):
        found = [(k, p) for k, e in expressions.items() for p in places(e, test)]
        if found:
            k, p = rng.choice(found)
            out[kind] = {**rule, k: changed(rule[k], p, change)}

    ordered = ("ge", "le", "gt", "lt")
    one(1, lambda n: n.get("node") in ordered, lambda n: {**n, "node": {"ge": "le", "le": "ge", "gt": "lt", "lt": "gt"}[n["node"]]})
    one(2, lambda n: n.get("node") in ordered, lambda n: {**n, "node": {"ge": "gt", "gt": "ge", "le": "lt", "lt": "le"}[n["node"]]})

    def limit(n):
        value, unit = n["right"]["value"], n["right"].get("unit", "1")
        step = cases._step(value, unit == "count")
        other = rng.choice([value * 2, max(1, value // 2) if unit == "count" else value / 2, value + step, value - step])
        other = round(other) if unit == "count" else round(other, 10)
        if other == value:
            other = value + step
        return {**n, "right": {**n["right"], "value": other}}

    one(3, lambda n: n.get("node") in ordered and n.get("right", {}).get("node") == "literal", limit)
    one(4, lambda n: n.get("node") in ("all", "any"), lambda n: {**n, "node": "any" if n["node"] == "all" else "all"})
    boolean = (*ordered, "all", "any")
    one(5, lambda n: n.get("node") == "not" or n.get("node") in boolean,
        lambda n: n["args"][0] if n["node"] == "not" else {"node": "not", "args": [n]})
    one(6, lambda n: n.get("node") in ("forall", "exists"),
        lambda n: {**n, "node": "exists" if n["node"] == "forall" else "forall"})
    if "exemption" in rule:
        out[7] = {k: v for k, v in rule.items() if k != "exemption"}
    if "applicability" in rule:
        out[8] = {k: v for k, v in rule.items() if k != "applicability"}
    else:
        found = list(places(rule["requirement"], lambda n: n.get("node") in ("forall", "exists") and "where" in n))
        if found:
            out[8] = {**rule, "requirement": changed(rule["requirement"], found[0],
                                                     lambda n: {k: v for k, v in n.items() if k != "where"})}
    one(9, lambda n: n.get("node") == "all" and len(n["args"]) > 1,
        lambda n: n["args"][0] if len(n["args"]) == 2 else {**n, "args": n["args"][1:]})
    return out


def differs(intended: Program, wrong: Program, bindings) -> bool:
    """Whether the two rules give different answers on any situation tried around the limits of both."""
    both = cases.space([intended, wrong], bindings)
    for s in cases.situations(both, f"{SEED}:{wrong.model_dump_json()}", EQUIVALENCE):
        if cases.answer_of(intended, both, s, bindings) != cases.answer_of(wrong, both, s, bindings):
            return True
    return False


def caught(intended: Program, wrong: Program, bindings) -> tuple[bool, int]:
    """Cases are made from the rule under review (the wrong one); a reviewer answers as the intended rule does."""
    sp = cases.space([wrong], bindings)
    chosen = cases.choose(wrong, bindings, sp)
    # the intended rule may read things the shown cases do not mention: those stay unsaid, so a case counts only when the
    # intended rule gives the same answer whatever they are
    both = cases.space([intended, wrong], bindings)
    rng = random.Random(f"{SEED}:{intended.model_dump_json()}")
    for s, said in chosen:
        shown = {v: sp.values[i][s[i]] for i, v in enumerate(sp.variables)}
        fixed = [both.values[i].index(shown[v]) if v in shown and shown[v] in both.values[i] else None
                 for i, v in enumerate(both.variables)]
        answers = set()
        for _ in range(1 if None not in fixed else 40):
            full = cases.canonical(both, tuple(rng.randrange(len(both.values[i])) if f is None else f
                                               for i, f in enumerate(fixed)))
            answers.add(cases.answer_of(intended, both, full, bindings))
        if len(answers) == 1 and None not in answers and said not in answers:
            return True, len(chosen)
    return False, len(chosen)


def one_rule(job) -> dict:
    n, raw, described = job
    bindings = {k: Binding.model_validate(v) for k, v in described.items()}
    intended = Program.model_validate(raw)
    try:
        count = len(cases.worked_cases(intended, bindings))
    except cases.NoCases as e:
        return {"no cases": str(e)}
    errors = []
    for kind, bad in planted(intended.model_dump(mode="json", exclude_defaults=True), random.Random(f"{SEED}:{n}")).items():
        wrong = Program.model_validate(bad)
        if not differs(intended, wrong, bindings):
            errors.append((kind, None, None))
            continue
        try:
            got, _ = caught(intended, wrong, bindings)
        except cases.NoCases:
            got = False
        errors.append((kind, got, None if got else {"intended": intended.model_dump(mode="json", exclude_defaults=True),
                                                   "wrong": bad}))
    return {"shown": count, "errors": errors}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rules", type=int, default=600)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--out", type=Path, default=ROOT / "reports" / "m50" / "worked_cases.json")
    args = ap.parse_args()
    rng = random.Random(SEED)
    corpus = [(random_rule(rng, n), BINDINGS) for n in range(args.rules)]
    for demo in demonstrations():
        program = Program.model_validate(demo["program"])
        bindings = {k: Binding.model_validate(v) for k, v in demo["inputs"]["bindings"].items()}
        corpus.append((program.model_dump(mode="json", exclude_defaults=True), bindings))
    started = time.time()
    tally = {k: {"errors": 0, "change nothing": 0, "caught": 0, "missed": []} for k in KINDS}
    shown, no_cases = [], {}
    jobs = [(n, raw, {k: v.model_dump(mode="json") for k, v in bindings.items()}) for n, (raw, bindings) in enumerate(corpus)]
    # every rule has its own seeds, so the processes change how long it takes and nothing else
    with ProcessPoolExecutor(args.workers) as pool:
        for n, got in enumerate(pool.map(one_rule, jobs, chunksize=2)):
            if "no cases" in got:
                no_cases[got["no cases"]] = no_cases.get(got["no cases"], 0) + 1
                continue
            shown.append(got["shown"])
            for kind, result, example in got["errors"]:
                if result is None:
                    tally[kind]["change nothing"] += 1
                    continue
                tally[kind]["errors"] += 1
                tally[kind]["caught"] += result
                if not result and len(tally[kind]["missed"]) < 5:
                    tally[kind]["missed"].append(example)
            if n % 100 == 99:
                print(f"{n + 1} rules, {time.time() - started:.0f} s", flush=True)
    shares = {k: round(t["caught"] / t["errors"], 4) if t["errors"] else None for k, t in tally.items()}
    ordered = sorted(shown)
    median, p95 = statistics.median(ordered), ordered[min(len(ordered) - 1, int(0.95 * len(ordered)))]
    out = {"seed": SEED, "rules": len(corpus), "rules with cases": len(shown), "no cases": no_cases,
           "cases a reviewer answers": {"median": median, "95 in 100 at most": p95, "most": ordered[-1]},
           "kinds": {KINDS[k]: {"errors that change an answer": t["errors"], "change nothing": t["change nothing"],
                                "caught": t["caught"], "share caught": shares[k], "examples missed": t["missed"]}
                     for k, t in tally.items()},
           "marks": {"A": all(shares[k] is not None and shares[k] >= 0.95 for k in range(1, 6)),
                     "B": shares[6] is not None and shares[6] >= 0.95, "C": median <= 6 and p95 <= 10},
           "seconds": round(time.time() - started)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1), encoding="utf-8")
    brief = {**out, "kinds": {k: {a: b for a, b in v.items() if a != "examples missed"} for k, v in out["kinds"].items()}}
    print(json.dumps(brief, indent=1))


if __name__ == "__main__":
    main()
