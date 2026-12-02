"""The pictures and questions of the cluster job (docs/progress/M39, M41, M42, M43), made where the drawings are.

    python scripts/find_verify_pack.py <out folder>

Writes one picture per tile (every page of every set, 4 by 4 with overlap) and ``tasks.json``. For M42, every legend symbol
of the San Jose set (cut out automatically) is asked about every tile of that set, by name alone and with the symbol's
picture. For M43, the tiles of the earlier test (``reports/m35/pack``) are asked again, so that a threshold can be set on
questions whose answers were already keyed. No answer key is read or written here. ``austin`` is not part of the tests: it is the set of the demonstration, run in the same job. The drawings are
not in the repository and the output is not committed.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from legend_exemplars import exemplars, picture  # noqa: E402

from reviewpulse.interpreter import vision  # noqa: E402

EARLIER = ROOT / "reports" / "m35" / "pack"
LEGEND_SET = "sj"

GRID = 4
SETS = {"sj": "data/real_plans/m39/sanjose_permit_set.pdf", "ly": "data/real_plans/m39/lynnwood_sample_addition.pdf",
        "austin": "data/real_plans/chief_architect_austin.pdf"}
# The phrases of the two earlier keys that ask for a thing that is drawn. Left out by rule: every phrase that asks for
# something written (a value, a note, a name). "windows" and "a window" are one query, as are the two washing machine phrases
# and the two furnace phrases.
THINGS = ["a bathroom exhaust fan", "a bathtub", "a bed", "a car", "a ceiling fan", "a charging point for an electric vehicle",
          "a door that swings open", "a fireplace", "a front entrance door", "a furnace", "a kitchen cooktop or range",
          "a north arrow", "a refrigerator", "a roof slope symbol", "a shower", "a skylight", "a staircase",
          "a table with chairs", "a toilet", "a tree or plant", "a washbasin or sink", "a washer and a dryer", "a water heater",
          "a window", "an electrical light switch", "an electrical panel", "an irrigation control", "electricity and gas meters"]


def main() -> None:
    import pymupdf

    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    args = ap.parse_args()
    (args.out / "tiles").mkdir(parents=True, exist_ok=True)
    tiles = []
    for name, rel in SETS.items():
        pdf = ROOT / rel
        with pymupdf.open(pdf) as doc:
            pages = len(doc)
        for page in range(1, pages + 1):
            for n, box in enumerate(vision.tiles(GRID)):
                tid = f"{name}/p{page:02d}/{n:02d}"
                file = "tiles/" + tid.replace("/", "_") + ".png"
                vision.render_area(pdf, page, list(box)).save(args.out / file)
                with pymupdf.open(pdf) as doc:
                    sheet = doc[page - 1]
                    r = sheet.rect
                    clip = pymupdf.Rect(r.width * box[0], r.height * box[1], r.width * box[2], r.height * box[3])
                    text = " ".join(sheet.get_text("text", clip=clip * sheet.derotation_matrix).split())
                tiles.append({"id": tid, "set": name, "page": page, "on_page": [round(v, 5) for v in box], "file": file,
                              "text": text})
        print(f"{name}: {pages} pages, {sum(t['set'] == name for t in tiles)} tiles", flush=True)
    queries = [{"id": f"{name}/{what}", "set": name, "what": what} for name in SETS for what in THINGS]
    (args.out / "legend").mkdir(exist_ok=True)
    asks, symbols = [], exemplars(ROOT / SETS[LEGEND_SET])
    for k, e in enumerate(symbols):
        e["file"] = f"legend/{LEGEND_SET}_{k:02d}.png"
        picture(ROOT / SETS[LEGEND_SET], e).save(args.out / e["file"])
        for t in tiles:
            if t["set"] == LEGEND_SET:
                asks.append({"id": f"name/{k:02d}", "tile": t["id"], "what": f"the symbol for: {e['words'].lower()}",
                             "legend": None})
                asks.append({"id": f"legend/{k:02d}", "tile": t["id"], "what": e["words"].lower(), "legend": e["file"]})
    earlier = json.loads((EARLIER / "tasks.json").read_text(encoding="utf-8"))
    (args.out / "cal").mkdir(exist_ok=True)
    others = []
    for t in earlier["tiles"]:
        file = "cal/" + Path(t["file"]).name
        shutil.copyfile(EARLIER / t["file"], args.out / file)
        others.append({"id": "cal:" + t["id"], "file": file})
    for query in earlier["queries"]:
        asks += [{"id": "cal:" + query["id"], "tile": "cal:" + i, "what": query["what"], "legend": None} for i in query["pool"]]
    (args.out / "tasks.json").write_text(json.dumps(
        {"tiles": tiles, "queries": queries, "asks": asks, "other_tiles": others, "legend": symbols}, ensure_ascii=False),
        encoding="utf-8")
    print(f"{len(tiles)} tiles, {len(queries)} queries, {len(symbols)} legend symbols")
    print(f"questions listed: {len(asks)} (legend test {sum(a['id'].startswith(('name/', 'legend/')) for a in asks)}, "
          f"calibration {sum(a['id'].startswith('cal:') for a in asks)}); plus {len(queries) * 10} from the search")


if __name__ == "__main__":
    main()
