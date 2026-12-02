"""Look again, closer (docs/progress/M46): redraw from the PDF each place the checking model pointed at, and ask again.

    python zoom_cluster.py crops <pack> <results> <folder of the PDFs> <out>      # needs pymupdf and pillow
    python zoom_cluster.py ask   <out> --base-url URL                            # needs only a served vision model

Run after the verify stage of find_verify_cluster.py, which must lie beside this file (the question is taken from it, so both
looks are asked in the same words). Writes crops, asks.json and zoom_answers.jsonl; a stopped run goes on where it was.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from find_verify_cluster import TOP, ask, order

GROW, SMALLEST, LONG_SIDE = 3.0, 0.25, 1344
PDFS = {"sj": "sanjose_permit_set.pdf", "ly": "lynnwood_sample_addition.pdf", "austin": "chief_architect_austin.pdf"}


def close_view(on_page: list[float], box: list[int]) -> list[float] | None:
    """The area of the page to redraw, as fractions: the model's box (0 to 1000 of the tile) made ``GROW`` times as wide and
    high, never under ``SMALLEST`` of the tile's side, kept on the page. None for a box that is not one."""
    if len(box) != 4 or box[2] <= box[0] or box[3] <= box[1] or min(box) < 0 or max(box) > 1000:
        return None
    x0, y0, x1, y1 = on_page
    out = []
    for low, high, a, b in ((x0, x1, box[0], box[2]), (y0, y1, box[1], box[3])):
        side = high - low
        centre = low + side * (a + b) / 2000
        half = max(side * (b - a) / 1000 * GROW, side * SMALLEST) / 2
        start = min(max(centre - half, 0.0), max(1.0 - 2 * half, 0.0))
        out.append((start, min(start + 2 * half, 1.0)))
    return [out[0][0], out[1][0], out[0][1], out[1][1]]


def crops(pack: Path, results: Path, pdfs: Path, out: Path) -> None:
    import pymupdf
    from PIL import Image

    work = json.loads((pack / "tasks.json").read_text(encoding="utf-8"))
    tiles = {t["id"]: t for t in work["tiles"]}
    scores = json.loads((results / "scores.json").read_text(encoding="utf-8"))["scores"]
    answers = {(r["query"], r["tile"]): r for r in
               map(json.loads, (results / "answers.jsonl").read_text(encoding="utf-8").splitlines()) if "error" not in r}
    (out / "crops").mkdir(parents=True, exist_ok=True)
    asks, unusable = [], 0
    for q in work["queries"]:
        for tile in order(scores[q["id"]])[:TOP]:
            got = answers[(q["id"], tile)]
            if got["visible"] != "yes":
                continue
            area = close_view(tiles[tile]["on_page"], got.get("box", []))
            if area is None:
                unusable += 1
                continue
            file = f"crops/{len(asks):05d}.png"
            with pymupdf.open(pdfs / PDFS[tiles[tile]["set"]]) as doc:
                page = doc[tiles[tile]["page"] - 1]
                r = page.rect
                clip = pymupdf.Rect(r.width * area[0], r.height * area[1], r.width * area[2], r.height * area[3])
                zoom = LONG_SIDE / max(clip.width, clip.height)
                pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip, alpha=False)
                Image.frombytes("RGB", (pix.width, pix.height), pix.samples).save(out / file)
            asks.append({"id": q["id"], "tile": tile, "what": q["what"], "file": file, "area": [round(v, 5) for v in area]})
    (out / "asks.json").write_text(json.dumps(asks), encoding="utf-8")
    print(f"{len(asks)} close views drawn; {unusable} yes answers had no usable box")


def ask_all(out: Path, base_url: str) -> None:
    asks = json.loads((out / "asks.json").read_text(encoding="utf-8"))
    kept = out / "zoom_answers.jsonl"
    done = set()
    if kept.exists():
        done = {(r["query"], r["tile"]) for r in map(json.loads, kept.read_text(encoding="utf-8").splitlines()) if "error" not in r}
    todo = [a for a in asks if (a["id"], a["tile"]) not in done]
    print(f"{len(todo)} close views to ask about", flush=True)

    def one(a):
        try:
            return {"query": a["id"], "tile": a["tile"], **ask(base_url, out / a["file"], a["what"])}
        except Exception as e:  # noqa: BLE001 - recorded, and asked again by a rerun
            return {"query": a["id"], "tile": a["tile"], "error": f"{type(e).__name__}: {e}"[:200]}

    failed = 0
    with ThreadPoolExecutor(max_workers=16) as pool, kept.open("a", encoding="utf-8") as f:
        for r in pool.map(one, todo):
            failed += "error" in r
            f.write(json.dumps(r) + "\n")
    print(f"{len(todo)} asked, {failed} failed")
    if failed:
        raise SystemExit(1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("crops", "ask"))
    ap.add_argument("paths", type=Path, nargs="+")
    ap.add_argument("--base-url", default="")
    args = ap.parse_args()
    if args.stage == "crops":
        crops(*args.paths)
    else:
        ask_all(args.paths[0], args.base_url)


if __name__ == "__main__":
    main()
