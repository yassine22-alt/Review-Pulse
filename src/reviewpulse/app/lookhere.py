"""Picture search suggestions ("look here"): places where a thing may be drawn, found by a GPU job and imported here.

What allows this, and its limits, is the pass of docs/progress/M41_find_then_verify_plan.md: a place is a suggestion that can be
wrong, never evidence that a requirement is met, and it never enters a verdict or the correction list. So nothing in the check,
the findings, the coverage or the correction list reads this module. A reviewer who sees something there writes their own
correction in the usual way.

The app does not run the models. ``scripts/find_verify_pack.py`` cuts a drawing set into tiles, ``scripts/find_verify_cluster.py``
runs on a GPU machine, and ``rp look-here`` imports what it wrote. The rule that picks the places is the frozen one of M41: of the
first ``TOP`` tiles in the search's order, the first ``FIRST`` the checking model answered "yes" to.

Suggestions are kept beside the one drawing version they were made from. They are attached only after every tile of the pack has
been drawn again from that version and found the same, so places made on one file are never shown on another.
"""

from __future__ import annotations

import json
from pathlib import Path

from ..files import publish, read_whole
from .store import Store, now

FIRST, TOP = 3, 10                         # frozen by M41
FILE = "look_here.json"
MEASURED_MODEL = "Qwen/Qwen3-VL-32B-Instruct"
MEASURED_SETS = ("sj", "ly")               # the two sets of M41's pass marks (benchmarks/find_verify_key.json)
# M41, drawn only queries with a right tile, and queries for a thing the set does not hold
MEASURED = {"sets": 2, "found": "14 of 17", "right": 82, "silent": "21 of 23"}
# a tile counts as the same picture when at most this share of its pixels differ by more than DIFFERS grey levels
DIFFERS, SHARE = 32, 0.0005


def order(scores: dict[str, float]) -> list[str]:
    return sorted(scores, key=lambda i: (-scores[i], i))


def page_box(tile: list[float], box: list) -> tuple[list[float], bool]:
    """A box given from 0 to 1000 of a tile's picture, as fractions of the page (y down). A box that cannot be read gives the
    tile's own area, and says so."""
    x0, y0, x1, y1 = tile
    ok = len(box) == 4 and all(isinstance(v, (int, float)) for v in box) and 0 <= box[0] < box[2] <= 1000 and 0 <= box[1] < box[3] <= 1000
    if not ok:
        return [x0, y0, x1, y1], True
    w, h = x1 - x0, y1 - y0
    return [round(x0 + w * box[0] / 1000, 5), round(y0 + h * box[1] / 1000, 5),
            round(x0 + w * box[2] / 1000, 5), round(y0 + h * box[3] / 1000, 5)], False


def _read_json(path: Path) -> dict:
    if not path.is_file():
        raise ValueError(f"{path.name} is not in {path.parent}")
    return json.loads(path.read_text(encoding="utf-8"))


def build(pack: Path, results: Path, set_name: str) -> dict:
    """The suggestions of one drawing set from a pack and the job's results. Raises when the job did not answer every question
    the rule needs: a missing answer would read as "no place"."""
    work = _read_json(pack / "tasks.json")
    tiles = {t["id"]: t for t in work["tiles"] if t["set"] == set_name}
    queries = [q for q in work["queries"] if q["set"] == set_name]
    if not tiles or not queries:
        raise ValueError(f"the pack has no set called {set_name!r}")
    searched = _read_json(results / "scores.json")
    checker = MEASURED_MODEL
    if (results / "verify_model.json").is_file():
        checker = _read_json(results / "verify_model.json")["model"]
    if checker != MEASURED_MODEL:
        raise ValueError(f"these places were checked by {checker}; the test that allows showing them was passed by "
                         f"{MEASURED_MODEL} only")
    answers_file = results / "answers.jsonl"
    if not answers_file.is_file():
        raise ValueError(f"answers.jsonl is not in {results}")
    answers = {}
    for line in answers_file.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if "error" not in r:
            answers[(r["query"], r["tile"])] = r
    objects = []
    for q in queries:
        scores = searched["scores"].get(q["id"])
        if scores is None or set(scores) != set(tiles):
            raise ValueError(f"the search did not score every tile for {q['what']!r}")
        first = order(scores)[:TOP]
        missing = [t for t in first if (q["id"], t) not in answers]
        if missing:
            raise ValueError(f"the job did not answer {len(missing)} of the questions about {q['what']!r}: run it again first")
        places = []
        for tile in [t for t in first if answers[(q["id"], t)]["visible"] == "yes"][:FIRST]:
            box, whole = page_box(tiles[tile]["on_page"], answers[(q["id"], tile)].get("box") or [])
            places.append({"page": tiles[tile]["page"], "tile": [round(v, 5) for v in tiles[tile]["on_page"]], "box": box,
                           "box_is_tile": whole, "search_rank": first.index(tile) + 1, "tile_id": tile})
        objects.append({"what": q["what"], "places": places})
    return {"set": set_name, "pages": max(t["page"] for t in tiles.values()), "search_model": searched.get("model", ""),
            "check_model": checker, "looked_at": TOP, "shown_at_most": FIRST, "objects": objects}


def differing_tiles(drawing: Path, pack: Path, set_name: str) -> list[str]:
    """The tiles of the pack that do not look like the same area of ``drawing`` drawn again."""
    from PIL import Image, ImageChops

    from ..interpreter import vision

    tiles = [t for t in _read_json(pack / "tasks.json")["tiles"] if t["set"] == set_name]
    differ = []
    for t in tiles:
        fresh = vision.render_area(drawing, t["page"], t["on_page"]).convert("L")
        with Image.open(pack / t["file"]) as kept:
            same = kept.size == fresh.size
            if same:
                counts = ImageChops.difference(kept.convert("L"), fresh).histogram()
                same = sum(counts[DIFFERS + 1:]) <= SHARE * fresh.width * fresh.height
        if not same:
            differ.append(t["id"])
    return differ


def attach(store: Store, pid: str, pack: Path, results: Path, set_name: str, by: str) -> dict:
    """Import the suggestions of ``set_name`` for the drawing now under review in project ``pid``."""
    import pymupdf

    from . import workflow

    p = store.get(pid)
    drawing = store.plan_path(p)
    if drawing is None or not drawing.is_file() or not p.plan_version or drawing.suffix.lower() != ".pdf":
        raise ValueError("this submission has no PDF drawing to attach the places to")
    made = build(pack, results, set_name)
    with pymupdf.open(drawing) as doc:
        pages = len(doc)
    if pages != made["pages"]:
        raise ValueError(f"the places were made on a set of {made['pages']} pages; {p.plan} has {pages}")
    differ = differing_tiles(drawing, pack, set_name)
    if differ:
        raise ValueError(f"the places were not made from this drawing: {len(differ)} of its areas look different "
                         f"(first: {differ[0]})")
    made.update(drawing=p.plan_version, drawing_name=p.plan, imported=now(), imported_by=by)
    publish(store.version_dir(pid, p.plan_version) / FILE, json.dumps(made, ensure_ascii=False, indent=1).encode("utf-8"))
    count = sum(len(o["places"]) for o in made["objects"])
    workflow.log(store, pid, by, "picture search suggestions imported",
                 {"drawing": p.plan_version, "objects": len(made["objects"]), "places": count})
    return {"objects": len(made["objects"]), "objects_with_places": sum(bool(o["places"]) for o in made["objects"]),
            "places": count}


def load(store: Store, pid: str) -> dict:
    """What the review desk shows: the places of the drawing now under review, or that there are none."""
    p = store.get(pid)
    kept = store.version_dir(pid, p.plan_version) / FILE if p.plan_version else None
    if kept is None or not kept.is_file():
        return {"available": False}
    data = json.loads(read_whole(kept))
    return {"available": True, "imported": data["imported"], "search_model": data["search_model"],
            "check_model": data["check_model"], "looked_at": data["looked_at"], "shown_at_most": data["shown_at_most"],
            "measured": {**MEASURED, "on_this_set": data["set"] in MEASURED_SETS},
            "objects": [{"what": o["what"], "places": [{"sheet": q["page"] - 1, "box": q["box"], "box_is_tile": q["box_is_tile"]}
                                                      for q in o["places"]]} for o in data["objects"]]}
