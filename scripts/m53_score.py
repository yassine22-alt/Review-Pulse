"""Scores the warning of docs/progress/M53 against the judgements committed before it ran. The rule given to the detector holds
no condition at all (a bare fact, with the default applicability and exemption), so the test asks only whether the warning finds
the sentences that state a condition.

    python scripts/m53_score.py reports/m53
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reviewpulse.interpreter.conditions import missing_conditions  # noqa: E402
from reviewpulse.interpreter.schema import Program  # noqa: E402

BARE = Program.model_validate({"id": "r", "title": "t", "document": "d",
                               "sources": [{"clause": "1", "start": 0, "end": 1, "quote": "x"}],
                               "requirement": {"node": "fact", "entity": "building", "name": "ok"}})


def main() -> None:
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/m53")
    judged = json.loads((ROOT / "benchmarks/missing_condition_m53_judgements.json").read_text(encoding="utf-8"))
    totals = {"positives": 0, "found": 0, "warned": 0, "right": 0}
    per_document = {}
    for name, positives in judged["has_condition"].items():
        sample = json.loads((folder / f"sample_{name}.json").read_text(encoding="utf-8"))
        assert len(sample) == judged["sampled"][name], "the sample is not the one that was judged"
        warned = {e["n"]: missing_conditions(e["text"], BARE) for e in sample}
        warned = {n: found for n, found in warned.items() if found}
        right = sorted(set(warned) & set(positives))
        per_document[name] = {"positives": len(positives), "found": len(right), "warned": len(warned),
                              "missed": sorted(set(positives) - set(warned)),
                              "warned_without_a_condition": sorted(set(warned) - set(positives)),
                              "words": {str(n): [f["words"] for f in found] for n, found in sorted(warned.items())}}
        for key, value in (("positives", len(positives)), ("found", len(right)), ("warned", len(warned)), ("right", len(right))):
            totals[key] += value
    recall = totals["found"] / totals["positives"] if totals["positives"] else None
    precision = totals["right"] / totals["warned"] if totals["warned"] else None
    result = {"totals": totals, "recall": recall, "precision": precision, "documents": per_document}
    (folder / "score.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"A recall {totals['found']}/{totals['positives']} = {recall:.1%} (needs 80%)")
    print(f"B precision {totals['right']}/{totals['warned']} = {precision:.1%} (needs 60%)")
    for name, d in per_document.items():
        print(name, "missed", d["missed"], "| warned without a condition", d["warned_without_a_condition"])


if __name__ == "__main__":
    main()
