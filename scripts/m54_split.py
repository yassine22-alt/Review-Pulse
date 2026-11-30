"""The test of context from the page layout (docs/progress/M54): the splitter before the change and after it.

    python scripts/m54_split.py reports/m54

For each held out document it writes ``mixed_<name>.json``: 30 requirements of each splitter in one mixed list, as a reviewer
is shown them, without saying which splitter made each; ``key_<name>.json`` says which, and is not opened before every entry is
judged. Mark C (nothing lost, leaving out words found only in page headers and footers) is computed for every document. Tables
and scanned pages are read once and given to both splitters. A held out document longer than 80 pages is cut to its first 80
pages before any splitting.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

BEFORE_COMMIT = "b4d7f4b"          # the splitter before this change
OLD_FILE = ROOT / "src/reviewpulse/rules/_m52_before.py"      # git ignores it
SEED, SAMPLE, MOST_PAGES = 20261203, 30, 80
HELD_OUT = {"IE": "data/real_docs/m54/IE.pdf", "PLU": "data/real_docs/m54/PLU.pdf"}
DEVELOPMENT = {"AUTO": "data/real_docs/m52/AUTO.pdf", "CASA": "data/real_docs/m52/CASA.pdf"}


def words(text: str) -> set[str]:
    text = unicodedata.normalize("NFKC", text).casefold().replace("­", "")
    return set(re.findall(r"[^\W_]{2,}", text))


def shown(c) -> str:
    return f"{c.lead}\n{c.text}" if getattr(c, "lead", "") else c.text


def offered(module, clauses) -> list:
    """The clauses a reviewer is offered as requirements, by the app's own conditions."""
    from reviewpulse.app import interpret

    keep = []
    for c in clauses:
        if c.kind in interpret.SKIP_KINDS or getattr(c, "introduces", False) or interpret._is_title(c):
            continue
        if len(c.text.strip()) > (6 if getattr(c, "lead", "") else 15):
            keep.append(c)
    return keep


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/m52")
    out.mkdir(parents=True, exist_ok=True)
    OLD_FILE.write_text(subprocess.run(["git", "show", f"{BEFORE_COMMIT}:src/reviewpulse/rules/clauses.py"], cwd=ROOT,
                                       capture_output=True, check=True).stdout.decode("utf-8"), encoding="utf-8")
    try:
        from reviewpulse.rules import _m52_before as before
        from reviewpulse.rules import clauses as after

        real_find, real_ocr = after._find_tables, after._ocr_if_scanned
        summary = {}
        # the scanned document is read last: reading its pages by OCR takes much longer than everything else together
        order = {**HELD_OUT, **DEVELOPMENT}
        order = {**{k: v for k, v in order.items() if k != "CASA"}, **({"CASA": order["CASA"]} if "CASA" in order else {})}
        for name, rel in order.items():
            path = ROOT / rel
            if not path.is_file():
                summary[name] = {"downloaded": False}
                continue
            if name in HELD_OUT:
                import pymupdf

                with pymupdf.open(path) as doc:
                    if len(doc) > MOST_PAGES:
                        short = out / f"{name}_first{MOST_PAGES}.pdf"
                        if not short.is_file():
                            doc.select(range(MOST_PAGES))
                            doc.save(short)
                        path = short
            started = time.time()
            kept = out / f"tables_{name}_{hashlib.sha256(path.read_bytes()).hexdigest()[:12]}.json"

            def tables(p, ruled, kept=kept):
                if kept.is_file():
                    got = json.loads(kept.read_text(encoding="utf-8"))
                else:
                    rows, late = real_find(p, ruled)
                    got = {"rows": rows, "late": late}
                    kept.write_text(json.dumps(got, ensure_ascii=False), encoding="utf-8")
                return [tuple(r) for r in got["rows"]], got["late"]

            before._find_tables = after._find_tables = tables
            digest = hashlib.sha256(path.read_bytes()).hexdigest()[:12]

            def scanned(page, blocks, digest=digest, name=name):
                """A scanned page is read once, for both splitters (their OCR is the same), and kept for a rerun."""
                if sum(len(b.strip()) for b in blocks) >= after.SCANNED_MAX_CHARS or not page.get_images(full=True):
                    return blocks
                file = out / "ocr" / f"{digest}_{page.number}.json"
                if file.is_file():
                    return json.loads(file.read_text(encoding="utf-8"))
                began = time.time()
                got = real_ocr(page, blocks)
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(json.dumps(got, ensure_ascii=False), encoding="utf-8")
                print(f"  {name}: scanned page {page.number + 1} read in {time.time() - began:.0f} s", flush=True)
                return got

            before._ocr_if_scanned = after._ocr_if_scanned = scanned
            print(f"{name}: splitting before and after (the first may take many minutes)", flush=True)
            _, old = before.split_document(path)
            _, new = after.split_document(path)
            old_offered, new_offered = offered(before, old), offered(after, new)
            have = set().union(*(words(shown(c)) for c in new)) if new else set()
            # words found only in page headers and footers are meant to go: they are not counted as lost
            import pymupdf

            from reviewpulse.rules import layout

            rim, body = set(), set()
            with pymupdf.open(path) as doc:
                for p in doc:
                    for box in layout.page_boxes(p) or []:
                        (rim if box.kind in layout.FURNITURE else body).update(words(box.text))
            was = set().union(*(words(c.text) for c in old)) if old else set()
            counted = was - (rim - body)
            kept_share = len(counted & have) / len(counted) if counted else 1.0
            summary[name] = {"clauses before": len(old), "after": len(new), "offered before": len(old_offered),
                             "offered after": len(new_offered), "offered with context": sum(bool(c.lead) for c in new_offered),
                             "C words kept": round(kept_share, 4), "lost examples": sorted(counted - have)[:30],
                             "seconds": round(time.time() - started)}
            if name in HELD_OUT:
                rng = random.Random(f"{SEED}:{name}")
                entries = []
                for arm, got in (("before", old_offered), ("after", new_offered)):
                    entries += [(arm, c) for c in rng.sample(got, min(SAMPLE, len(got)))]
                rng.shuffle(entries)
                (out / f"mixed_{name}.json").write_text(json.dumps(
                    [{"n": n, "page": c.page + 1, "shown": shown(c)} for n, (_, c) in enumerate(entries, 1)],
                    ensure_ascii=False, indent=1), encoding="utf-8")
                (out / f"key_{name}.json").write_text(json.dumps({n: arm for n, (arm, _) in enumerate(entries, 1)}),
                                                      encoding="utf-8")
            print(name, {k: v for k, v in summary[name].items() if k != "lost examples"}, flush=True)
            (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    finally:
        OLD_FILE.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
