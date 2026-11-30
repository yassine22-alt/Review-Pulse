"""Draws the sample of docs/progress/M53: requirements holding a number, from the splitter without the M54 change (commit
b4d7f4b), on CASA and AUTO, up to 60 a document, seed 20261202. The detector is NOT run here: every requirement is judged
first. Run after scripts/m54_split.py (whose cached tables and scanned pages it reuses).

    python scripts/m53_sample.py reports/m53
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
OLD = ROOT / "src/reviewpulse/rules/_m53_before.py"
DOCS = {"CASA": "data/real_docs/m52/CASA.pdf", "AUTO": "data/real_docs/m52/AUTO.pdf"}


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/m53")
    out.mkdir(parents=True, exist_ok=True)
    OLD.write_text(subprocess.run(["git", "show", "b4d7f4b:src/reviewpulse/rules/clauses.py"], cwd=ROOT, capture_output=True,
                                  check=True).stdout.decode("utf-8"), encoding="utf-8")
    try:
        from reviewpulse.app import interpret
        from reviewpulse.rules import _m53_before as before

        real_ocr = before._ocr_if_scanned
        for name, rel in DOCS.items():
            path = ROOT / rel
            digest = hashlib.sha256(path.read_bytes()).hexdigest()[:12]

            def scanned(page, blocks, digest=digest):
                if sum(len(b.strip()) for b in blocks) >= before.SCANNED_MAX_CHARS or not page.get_images(full=True):
                    return blocks
                for folder in ("reports/m54/ocr", "reports/m52/ocr"):
                    kept = ROOT / folder / f"{digest}_{page.number}.json"
                    if kept.is_file():
                        return json.loads(kept.read_text(encoding="utf-8"))
                return real_ocr(page, blocks)

            before._ocr_if_scanned = scanned
            _, clauses = before.split_document(path)
            offered = [c for c in clauses if c.kind not in interpret.SKIP_KINDS and len(c.text.strip()) > 15
                       and not interpret._is_title(c) and re.search(r"\d", c.text)]
            taken = random.Random(f"20261202:{name}").sample(offered, min(60, len(offered)))
            (out / f"sample_{name}.json").write_text(json.dumps(
                [{"n": n, "page": c.page + 1, "text": c.text} for n, c in enumerate(taken, 1)], ensure_ascii=False, indent=1),
                encoding="utf-8")
            print(name, len(offered), "with a number;", len(taken), "drawn", flush=True)
    finally:
        OLD.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
