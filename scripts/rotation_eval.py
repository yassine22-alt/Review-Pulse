"""Does turning the page change what the built in checks find? Every kind of planted error, one per plan, at four page
rotations. A finding counts when its rule is raised as a failure or a warning (the standard of selfcheck.py). No model.

    python scripts/rotation_eval.py reports/rotation [--workers 4]

The plans are made by this project's generator, so this says nothing about real drawings."""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TURNS = (0, 90, 180, 270)


def one(job) -> dict:
    error, turn, out, src = job
    sys.path.insert(0, src)
    from reviewpulse import pipeline
    from reviewpulse.schema import load_findings
    from reviewpulse.synth.make_plan import ERRORS, make_plan

    where = Path(out) / f"{error}_{turn}"
    made = make_plan(where, seed=12, errors=(error,), rotate=turn, png=False, name="plan")
    run, _ = pipeline.run_all(made["pdf"], Path(src) / "reviewpulse/rules/packs/starter", where / "runs")
    raised = {f.rule_id for f in load_findings(run / "findings.json") if f.verdict in ("FAIL", "WARNING")}
    wanted = sorted({rule for rule, _, _ in ERRORS[error]})
    return {"error": error, "turn": turn, "wanted": wanted, "missed": [r for r in wanted if r not in raised],
            "raised": sorted(raised)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--src", default=str(ROOT / "src"))
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    sys.path.insert(0, args.src)
    from reviewpulse.synth.make_plan import ERRORS

    jobs = [(e, t, str(args.out.resolve()), args.src) for e in ERRORS for t in TURNS]
    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(one, jobs))
    upright = {r["error"]: set(r["raised"]) for r in rows if r["turn"] == 0}
    summary = {}
    for t in TURNS:
        mine = [r for r in rows if r["turn"] == t]
        planted = sum(len(r["wanted"]) for r in mine)
        summary[t] = {"planted": planted, "raised": planted - sum(len(r["missed"]) for r in mine),
                      "plans whose set of raised rules differs from the upright page":
                          sum(set(r["raised"]) != upright[r["error"]] for r in mine)}
    (args.out / "rotation.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=1), encoding="utf-8")
    for t, s in summary.items():
        print(t, s)


if __name__ == "__main__":
    main()
