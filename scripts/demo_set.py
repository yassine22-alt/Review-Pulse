"""The demonstration's drawing set: five made up villa sheets with known planted errors, and the revision that answers them.

    python scripts/demo_set.py data/demo/inputs/residence

Writes residence_atlas_v1.pdf, residence_atlas_v2.pdf and truth.json (what is planted on each sheet of each version).
The dwellings are made by this project's generator and are not real projects. Sheet 3 has no planted error in either
version: whatever is raised there would be a false alarm. Sheets 2 and 5 are turned pages.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

HIDDEN = ("topo_exit_via_bath", "metric_corridor_pinch", "metric_travel_far", "metric_escape_window",
          "cons_written_vs_drawn", "cons_schedule_width", "cons_area_text", "coord_swing_overlap", "topo_garage_bedroom")
# sheet: (what the first version holds, how the page is made)
FIRST = [
    ("A-101", dict(seed=12, errors=HIDDEN)),
    ("A-102", dict(seed=14, rotate=90, denominator=50,
                   errors=("topo_bedroom_via_bedroom", "metric_door_narrow", "metric_window_small"))),
    ("A-103", dict(seed=11, errors=())),
    ("A-104", dict(seed=16, errors=("topo_dead_end_no_window", "comp_unlabelled_room", "comp_door_untagged",
                                    "metric_room_small"))),
    ("A-105", dict(seed=19, rotate=270, errors=("topo_isolated_room", "comp_title_incomplete", "comp_tag_missing",
                                                "metric_kitchen_small"))),
]
# the architect's revision: most of sheet 1 repaired but not the route, the walk or the stated area, and one new fault;
# sheets 2 and 4 repaired; sheet 5 sent back unchanged
REVISED = {"A-101": ("topo_exit_via_bath", "metric_travel_far", "cons_area_text", "comp_door_untagged"),
           "A-102": (), "A-104": ()}


def label(page, sheet: str, n: int, version: int) -> None:
    """A line naming the sheet, written upright for the reader whatever way the page is turned."""
    import pymupdf

    at = pymupdf.Point(36, page.rect.height - 24) * page.derotation_matrix    # a place on the page as it is displayed
    text = f"VILLA {n} (PROJET FICTIF)   FEUILLE {sheet}   INDICE {'AB'[version - 1]}"
    page.insert_text(at, text, fontsize=9, fontname="helv", rotate=page.rotation)


def build(out: Path) -> dict:
    import pymupdf

    from reviewpulse.synth.make_plan import make_plan

    out.mkdir(parents=True, exist_ok=True)
    truth: dict = {}
    for version in (1, 2):
        whole = pymupdf.open()
        for n, (sheet, how) in enumerate(FIRST, 1):
            errors = how["errors"] if version == 1 else REVISED.get(sheet, how["errors"])
            made = make_plan(out / f"v{version}" / sheet, png=False, name=sheet, **{**how, "errors": errors})
            with pymupdf.open(made["pdf"]) as one:
                label(one[0], sheet, n, version)
                whole.insert_pdf(one)
            truth.setdefault(sheet, {})[f"v{version}"] = list(errors)
        path = out / f"residence_atlas_v{version}.pdf"
        whole.save(path)
        whole.close()
    (out / "truth.json").write_text(json.dumps(truth, indent=1), encoding="utf-8")
    return truth


if __name__ == "__main__":
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "reports" / "demo_set")
    build(folder)
    print("wrote", folder / "residence_atlas_v1.pdf", "and residence_atlas_v2.pdf")
