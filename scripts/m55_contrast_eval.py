"""Do rival drafts choose better worked cases? The test of docs/progress/M55.

    python scripts/m55_contrast_eval.py collect [--n 400] [--seed 20261201] [--split test]   # asks the local model; resumable
    python scripts/m55_contrast_eval.py score                                                # no model

The reviewer in the score is a program that answers as the reference rule would.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from worked_cases_eval import differs  # noqa: E402

from reviewpulse.interpreter import cases, contrast  # noqa: E402
from reviewpulse.interpreter.schema import Binding, Program  # noqa: E402

FORMS = ("expr_slots", "expr_limits", "expr_relation", "expr_verify")
RESAMPLES, TEMPERATURE = (1, 2, 3), 0.7
DRAWS = 20                                   # the random control is averaged over this many draws
HIDDEN_TRIES = 40                            # fillings of the facts a case does not show


# ---- collect: the model's drafts ---------------------------------------------------------------------------------------


def drafts_of(item, client) -> dict:
    from reviewpulse.interpreter.checked import _attempt, clause_body
    from reviewpulse.interpreter.grounding import check_concern, check_measured
    from reviewpulse.interpreter.roundtrip import compare
    from reviewpulse.xeval.arms import draft_arm
    from reviewpulse.xeval.drafters import context_for
    from reviewpulse.xeval.terms import document_groups, with_default_groups

    context = context_for(item)
    catalogue = dict(item.catalogue)
    defined = document_groups(context.text, catalogue.get("kinds", {}), catalogue.get("kind_labels", {}))
    catalogue["groups"] = with_default_groups(defined, catalogue.get("kinds", {}))
    body = clause_body(context)
    quote = next(c.text for c in context.clauses if c.id == context.target)
    ns = SimpleNamespace(id=context.target, text=body, catalogue=catalogue, lang=None, ctx=context, quote=quote)
    client.temperature, client.seed = 0.0, 42
    # the first draft without the two checks, then the checks, as checked._attempt applies them
    os.environ["REVIEWPULSE_GROUNDING"] = os.environ["REVIEWPULSE_ROUNDTRIP"] = "off"
    first = _attempt(context, catalogue, body, client)
    row = {"first": None, "arm": first["arm"], "refused_by": None, "forms": [], "resamples": []}
    if first["status"] != "DRAFTED" or first["program"] is None:
        return row
    row["first"] = first["program"]
    requirement, bindings = first["program"]["requirement"], catalogue.get("bindings", {})
    if check_measured(client, body, requirement, bindings) or check_concern(client, body, requirement, bindings):
        row["refused_by"] = "grounding"
    elif compare(client, body, first.get("plain") or first["readback"], first["program"].get("not_checked") or []) == "different":
        row["refused_by"] = "round trip"
    for arm in FORMS:
        if arm == first["arm"]:
            continue
        got = draft_arm(arm, ns, client)
        if got.program is not None:
            row["forms"].append({"arm": arm, "program": got.program.model_dump(mode="json")})
    for seed in RESAMPLES:
        client.temperature, client.seed = TEMPERATURE, seed
        got = draft_arm(first["arm"], ns, client)
        if got.program is not None:
            row["resamples"].append({"arm": first["arm"], "seed": seed, "program": got.program.model_dump(mode="json")})
    client.temperature, client.seed = 0.0, 42
    return row


def collect(args) -> None:
    from reviewpulse.xeval.drafters import BoundedOllama
    from reviewpulse.xeval.synth import build_corpus

    args.out.mkdir(parents=True, exist_ok=True)
    kept = args.out / "drafts.jsonl"
    done = set()
    if kept.exists():
        done = {r["id"] for r in map(json.loads, kept.read_text(encoding="utf-8").splitlines()) if "error" not in r}
    items = build_corpus(args.n, args.seed, args.split)
    client = BoundedOllama()
    started = time.time()
    with kept.open("a", encoding="utf-8") as f:
        for k, item in enumerate(items):
            if item.id in done:
                continue
            try:
                row = drafts_of(item, client)
            except Exception as exc:  # noqa: BLE001 - recorded, and asked again by a rerun
                row = {"error": f"{type(exc).__name__}: {exc}"[:300]}
            row = {"id": item.id, "family": item.family, "lang": item.lang, "text": item.text,
                   "reference": item.program, "bindings": item.catalogue["bindings"], **row}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f"{k + 1}/{len(items)} {item.id} {row.get('arm', '-')} first={bool(row.get('first'))} "
                  f"forms={len(row.get('forms', []))} resamples={len(row.get('resamples', []))} "
                  f"{row.get('error', '')[:80]} [{time.time() - started:.0f} s]", flush=True)


# ---- score: what a reviewer answering as the reference would catch ------------------------------------------------------


def answers_as(reference: Program, wrong: Program, everything, sp, s: tuple, said: str, bindings, seed: str) -> bool:
    """Whether the reference's answer on the shown case differs from the rule's, whatever the facts not shown are."""
    shown = {v: sp.values[i][s[i]] for i, v in enumerate(sp.variables)}
    for collection in sp.collections:                # "the only door" and "a door" say there is one
        shown.setdefault(cases.Variable("many", collection), 1)
    fixed = [everything.values[i].index(shown[v]) if v in shown and shown[v] in everything.values[i] else None
             for i, v in enumerate(everything.variables)]
    rng = random.Random(seed)
    answers = set()
    for _ in range(1 if None not in fixed else HIDDEN_TRIES):
        full = cases.canonical(everything, tuple(rng.randrange(len(everything.values[i])) if f is None else f
                                                 for i, f in enumerate(fixed)))
        answers.add(cases.answer_of(reference, everything, full, bindings))
    return len(answers) == 1 and None not in answers and said not in answers


def usable(programs: list[Program], rule: Program, reference: Program, bindings) -> list[Program]:
    """The rivals that can be put into words together with the rule and the reference."""
    out: list[Program] = []
    for p in programs:
        try:
            cases.space([reference, rule, *out, p], bindings)
        except cases.NoCases:
            continue
        out.append(p)
    return out


def score_one(job) -> dict:
    raw, = job
    bindings = {k: Binding.model_validate(v) for k, v in raw["bindings"].items()}
    reference, rule = Program.model_validate(raw["reference"]), Program.model_validate(raw["first"])
    out = {"id": raw["id"], "lang": raw["lang"], "family": raw["family"], "checked": raw["refused_by"] is None}
    try:
        sp_own = cases.space([rule], bindings)
        wrong = differs(reference, rule, bindings)
        chosen = cases.choose(rule, bindings, sp_own)
    except cases.NoCases as e:
        return {**out, "no cases": str(e)}
    out["wrong"] = wrong
    own = {contrast.as_case(sp_own, s, a, bindings)["id"] for s, a in chosen}
    out["own cases"] = len(own)
    for arm in ("forms", "resamples"):
        rivals = usable([Program.model_validate(r["program"]) for r in raw[arm]], rule, reference, bindings)
        everything = cases.space([reference, rule, *rivals], bindings)
        seed = f"m55:{raw['id']}"

        def hit(sp, s, a):
            return answers_as(reference, rule, everything, sp, s, a, bindings, seed)

        by_own = wrong and any(hit(sp_own, s, a) for s, a in chosen)
        extra = contrast.witnesses(rule, rivals, bindings, known=own)
        by_contrast = by_own or (wrong and any(hit(w["space"], w["situation"], w["case"]["answer"]) for w in extra))
        # the control: as many extra cases, picked at random from the situations of the rule and its rivals
        by_random = float(by_own)
        if wrong and not by_own and extra:
            sp = cases.space([rule, *rivals], bindings)
            pool = []
            for s in cases.situations(sp, seed, cases.SEARCHED):
                a = cases.answer_of(rule, sp, s, bindings)
                if a is not None and contrast.as_case(sp, s, a, bindings)["id"] not in own:
                    pool.append((s, a))
            rng = random.Random(seed + arm)
            got = {}
            total = 0
            for _ in range(DRAWS):
                drawn = rng.sample(range(len(pool)), min(len(extra), len(pool)))
                for i in drawn:
                    if i not in got:
                        got[i] = hit(sp, *pool[i])
                total += any(got[i] for i in drawn)
            by_random = total / DRAWS
        differs_somewhere = bool(extra) or any(
            (pair := contrast._space([rule, r], bindings)) is not None
            and next(contrast._differing(rule, r, pair, bindings, seed), None) is not None for r in rivals)
        out[arm] = {"rivals": len(rivals), "extra": len(extra), "own": bool(by_own), "contrast": bool(by_contrast),
                    "random": float(by_random), "a rival differs": differs_somewhere,
                    "extra cases": [w["case"] for w in extra]}
    return out


def figures(rows: list[dict], arm: str) -> dict:
    wrong = [r for r in rows if r["wrong"]]
    right = [r for r in rows if not r["wrong"]]

    def share(values):
        return round(sum(values) / len(values), 4) if values else None

    return {"rules": len(rows), "wrong": len(wrong), "right": len(right),
            "caught by own": share([r[arm]["own"] for r in wrong]),
            "caught by contrast": share([r[arm]["contrast"] for r in wrong]),
            "caught by random": share([r[arm]["random"] for r in wrong]),
            "caught counts (own, contrast, random)": [sum(r[arm]["own"] for r in wrong), sum(r[arm]["contrast"] for r in wrong),
                                                      round(sum(r[arm]["random"] for r in wrong), 2)],
            "right rules given an extra case": share([r[arm]["extra"] > 0 for r in right]),
            "extra cases, mean (wrong, right)": [share([r[arm]["extra"] for r in wrong]), share([r[arm]["extra"] for r in right])],
            "a rival differs (wrong, right)": [share([r[arm]["a rival differs"] for r in wrong]),
                                               share([r[arm]["a rival differs"] for r in right])],
            "own cases, median": statistics.median([r["own cases"] for r in rows]) if rows else None}


def score(args) -> None:
    raw = {}
    for line in (args.out / "drafts.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if "error" not in r:
            raw[r["id"]] = r
    jobs = [(r,) for r in raw.values() if r.get("first")]
    with ProcessPoolExecutor(args.workers) as pool:
        got = list(pool.map(score_one, jobs, chunksize=2))
    scored = [r for r in got if "no cases" not in r]
    checked = [r for r in scored if r["checked"]]
    summary = {"sentences": len(raw), "with a first draft": len(jobs), "without cases": len(got) - len(scored),
               "checked rules, other forms": figures(checked, "forms"),
               "checked rules, resamples": figures(checked, "resamples"),
               "every first draft, other forms": figures(scored, "forms"),
               "every first draft, resamples": figures(scored, "resamples")}
    main = summary["checked rules, other forms"]

    def over(a, b):
        return None if main[a] is None or main[b] is None else round(100 * (main[a] - main[b]), 1)

    summary["marks"] = {
        "inconclusive for A and B (fewer than 20 wrong rules)": main["wrong"] < 20,
        "A contrast over own, points (needs 25)": over("caught by contrast", "caught by own"),
        "B contrast over random, points (needs 15)": over("caught by contrast", "caught by random"),
        "C right rules given an extra case (at most 0.30)": main["right rules given an extra case"]}
    (args.out / "scored.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in got), encoding="utf-8")
    (args.out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("collect", "score"))
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--seed", type=int, default=20261201)
    ap.add_argument("--split", default="test", choices=("dev", "test"))
    ap.add_argument("--out", type=Path, default=ROOT / "reports" / "m55")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    args = ap.parse_args()
    (collect if args.stage == "collect" else score)(args)


if __name__ == "__main__":
    main()
