"""Part 1 of the test on official Moroccan documents (docs/progress/M51): split each with the app's splitter, draw 30
clauses a document and write them with the text of their page, to be read. Also checks that each sampled clause's words are on
its page (mark B).

    python scripts/morocco_split.py data/real_docs/morocco reports/m51
"""

from __future__ import annotations

import json
import random
import re
import sys
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reviewpulse.rules.clauses import split_cached  # noqa: E402

SEED, SAMPLE = 20261130, 30
DOCS = ("ACC", "RGC", "RTCM", "RPS")


def words(text: str) -> list[str]:
    text = unicodedata.normalize("NFKC", text).casefold().replace("­", "")
    return re.findall(r"[^\W_]+", text)


def on_page(clause, pages: list[str]) -> float:
    """The share of the clause's words found on its page or the next (a clause may run over), hyphens joined."""
    first = max(0, clause.page - 1)
    near = " ".join(pages[max(0, first - 1):first + 3])
    there = set(words(near)) | set(words(re.sub(r"-\s*\n\s*", "", near)))
    mine = words(clause.text)
    return sum(w in there for w in mine) / len(mine) if mine else 1.0


def main() -> None:
    import pymupdf

    folder, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    summary = {}
    for name in DOCS:
        path = folder / f"{name}.pdf"
        if not path.is_file():
            summary[name] = {"downloaded": False}
            continue
        with pymupdf.open(path) as doc:
            pages = [p.get_text("text") for p in doc]
        started = time.time()
        _, clauses = split_cached(path, out / "cache")
        taken = random.Random(f"{SEED}:{name}").sample(clauses, min(SAMPLE, len(clauses)))
        taken.sort(key=lambda c: c.start)
        rows = [{"n": n, "id": c.id, "page": c.page, "kind": c.kind, "heading": c.heading, "parent": c.parent,
                 "words_on_page": round(on_page(c, pages), 3), "text": c.text} for n, c in enumerate(taken, 1)]
        (out / f"{name}_sample.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        summary[name] = {"downloaded": True, "pages": len(pages), "pages_without_text": sum(not p.strip() for p in pages),
                         "clauses": len(clauses), "sampled": len(rows),
                         "sampled_with_every_word_on_page": sum(r["words_on_page"] == 1 for r in rows),
                         "seconds": round(time.time() - started)}
        print(name, summary[name], flush=True)
    (out / "split.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
