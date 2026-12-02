"""Part 3 of the Moroccan test (docs/progress/M51): synthetic French metric plans, one for every kind of planted error, checked
as PDF with the built in checks. No model. Mark D: every planted error found. Synthetic plans say nothing about real Moroccan
drawings.

    python scripts/m51_part3.py reports/m51
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reviewpulse import pipeline  # noqa: E402
from reviewpulse.schema import load_findings  # noqa: E402
from reviewpulse.synth.make_plan import ERRORS, make_plan  # noqa: E402


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/m51") / "part3"
    pack = ROOT / "src/reviewpulse/rules/packs/starter"
    rows, planted, found, same_verdict = [], 0, 0, 0
    for error, expected in ERRORS.items():
        made = make_plan(out / error, seed=12, errors=(error,), png=False, name="plan_fr")
        run_dir, _ = pipeline.run_all(made["pdf"], pack, out / error / "runs")
        raised = {(f.rule_id, f.verdict) for f in load_findings(run_dir / "findings.json")}
        wanted = sorted({(rule, verdict) for rule, verdict, _ in expected})
        # the standard of selfcheck.py: the rule is raised as a failure or a warning; the exact verdict is counted too
        flagged = {rule for rule, verdict in raised if verdict in ("FAIL", "WARNING")}
        missed = [rule for rule, _ in wanted if rule not in flagged]
        weaker = [rule for rule, verdict in wanted if rule in flagged and (rule, verdict) not in raised]
        planted += len(wanted)
        found += len(wanted) - len(missed)
        same_verdict += len(wanted) - len(missed) - len(weaker)
        rows.append({"error": error, "expected": [rule for rule, _ in wanted], "missed": missed, "other_verdict": weaker})
        print(f"{error}: {len(wanted) - len(missed)}/{len(wanted)}" + (f" missed {missed}" if missed else "")
              + (f" raised with another verdict {weaker}" if weaker else ""), flush=True)
    result = {"plans": len(rows), "expected_findings": planted, "found": found, "with_the_expected_verdict": same_verdict,
              "by_error": rows}
    (out / "part3.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(f"{found}/{planted} expected findings raised over {len(rows)} plans, {same_verdict} with the expected verdict")


if __name__ == "__main__":
    main()
