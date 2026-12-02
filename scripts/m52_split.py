"""The test of requirements that can be read on their own (docs/progress/M52): the splitter before the change and after it
on the same documents.

    python scripts/m52_split.py reports/m52

For each held out document it writes ``mixed_<name>.json``: 30 clauses of each splitter in one mixed list, as a reviewer is
shown them, WITHOUT saying which splitter made each; ``key_<name>.json`` says which, and is not to be opened before every
entry is judged. Mark C (nothing lost) is computed by the program for all six documents. The tables of a document are read once
and given to both splitters (their table reading is the same), and kept in the output folder, so a rerun is quick.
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

BEFORE_COMMIT = "55141a7"          # the splitter before this change
OLD_FILE = ROOT / "src/reviewpulse/rules/_m52_before.py"
SEED, SAMPLE = 20261201, 30
HELD_OUT = {"CASA": "data/real_docs/m52/CASA.pdf", "AUTO": "data/real_docs/m52/AUTO.pdf"}
DEVELOPMENT = {n: f"data/real_docs/morocco/{n}.pdf" for n in ("ACC", "RGC", "RTCM", "RPS")}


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
            # words of contents pages are meant to go: they are not counted as lost
            import pymupdf

            with pymupdf.open(path) as doc:
                per_page = [after._mark_indented_items(after.reading_order(p.get_text("blocks", sort=True), p.rect.width))
                            for p in doc]
            rows = tables(path, [])[0]
            contents = after._contents_pages(per_page, rows, len(per_page))
            gone_on_purpose = set()
            for i in contents:
                gone_on_purpose |= words(" ".join(per_page[i]) + " " + " ".join(r[3] for r in rows if r[0] == i))
            was = set().union(*(words(c.text) for c in old)) if old else set()
            counted = was - gone_on_purpose
            kept_share = len(counted & have) / len(counted) if counted else 1.0
            summary[name] = {"clauses before": len(old), "after": len(new), "offered before": len(old_offered),
                             "offered after": len(new_offered), "contents pages": sorted(i + 1 for i in contents),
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
