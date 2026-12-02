"""Does one more caption on the page change what the built in checks find? Every kind of planted error, one per plan, as
made and with a line of title block words added in the lower left corner, away from the drawing's own title block. No model.

    python scripts/caption_eval.py reports/caption [--src <folder holding reviewpulse>] [--workers 4]

The plans are made by this project's generator, so this says nothing about real drawings."""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAPTION = "PROJET FICTIF   FEUILLE A-101   INDICE A"


def one(job) -> dict:
    error, out, src = job
    sys.path.insert(0, src)
    import pymupdf

    from reviewpulse import pipeline
    from reviewpulse.schema import load_findings
    from reviewpulse.synth.make_plan import ERRORS, make_plan

    where = Path(out) / error
    made = make_plan(where, seed=12, errors=(error,), png=False, name="plan")
    captioned = where / "captioned.pdf"
    with pymupdf.open(made["pdf"]) as doc:
        page = doc[0]
        page.insert_text((36, page.rect.height - 24), CAPTION, fontsize=9, fontname="helv")
        doc.save(captioned)
    got = {}
    for name, path in (("as made", made["pdf"]), ("captioned", captioned)):
        run, _ = pipeline.run_all(path, Path(src) / "reviewpulse/rules/packs/starter", where / name.replace(" ", "_"))
        got[name] = sorted({(f.rule_id, f.verdict) for f in load_findings(run / "findings.json")
                            if f.verdict in ("FAIL", "WARNING")})
    wanted = sorted({rule for rule, _, _ in ERRORS[error]})
    return {"error": error, "wanted": wanted, "changed": got["as made"] != got["captioned"],
            "missed": {name: [r for r in wanted if r not in {a for a, _ in found}] for name, found in got.items()}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--src", default=str(ROOT / "src"))
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    sys.path.insert(0, args.src)
    from reviewpulse.synth.make_plan import ERRORS

    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(one, [(e, str(args.out.resolve()), args.src) for e in ERRORS]))
    planted = sum(len(r["wanted"]) for r in rows)
    summary = {"plans": len(rows), "expected findings": planted,
               **{f"raised, {n}": planted - sum(len(r["missed"][n]) for r in rows) for n in ("as made", "captioned")},
               "plans whose findings the caption changes": sum(r["changed"] for r in rows)}
    (args.out / "caption.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
