"""The answer key of the whole set tests (docs/progress/M39, M41, M42), written by an AI assistant from renders of the pages
with the 16 tile grid drawn on them. No person has checked it. No model's answer was seen when it was written.

    python scripts/find_verify_key.py         writes benchmarks/find_verify_key.json

For each object: per page, the tiles that hold it (``right``) and the tiles where it cannot be told (``unclear``, left out of
that object's pool). A thing cut by a tile border is right where a clear part of it shows and unclear where only a sliver does.
``a door that swings open`` is right where the swing arc of a plan is drawn; doors seen from the front (elevations, 3D views)
do not show how they swing and are unclear. A thing that appears only as a legend symbol or a schedule drawing is unclear.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# {set: {object: {page: [right tiles]}}} and the same for unclear
RIGHT: dict[str, dict] = {"ly": {}, "sj": {}}
UNCLEAR: dict[str, dict] = {"ly": {}, "sj": {}}


def add(table: dict, name: str, thing: str, page: int, *tiles: int) -> None:
    table[name].setdefault(thing, {}).setdefault(page, set()).update(tiles)


def right(name: str, page: int, **things) -> None:
    for key, tiles in things.items():
        add(RIGHT, name, WORDS[key], page, *tiles)


def unclear(name: str, page: int, **things) -> None:
    for key, tiles in things.items():
        add(UNCLEAR, name, WORDS[key], page, *tiles)


WORDS = {"exhaust": "a bathroom exhaust fan", "bathtub": "a bathtub", "bed": "a bed", "car": "a car",
         "ceiling_fan": "a ceiling fan", "ev": "a charging point for an electric vehicle", "swing": "a door that swings open",
         "fireplace": "a fireplace", "entrance": "a front entrance door", "furnace": "a furnace",
         "cooktop": "a kitchen cooktop or range", "north": "a north arrow", "fridge": "a refrigerator",
         "slope": "a roof slope symbol", "shower": "a shower", "skylight": "a skylight", "stair": "a staircase",
         "table": "a table with chairs", "toilet": "a toilet", "tree": "a tree or plant", "sink": "a washbasin or sink",
         "washer": "a washer and a dryer", "heater": "a water heater", "window": "a window",
         "switch": "an electrical light switch", "panel": "an electrical panel", "irrigation": "an irrigation control",
         "meters": "electricity and gas meters"}

# ---- the Lynnwood set (9 pages) ------------------------------------------------------------------------------------------------
right("ly", 1, north=[9])
right("ly", 2, window=[2, 6, 9, 10], slope=[9])
unclear("ly", 2, window=[1, 5], swing=[2, 6, 8, 9], entrance=[2, 6, 8, 9], fireplace=[1, 5])
right("ly", 3, north=[11], heater=[1, 2], swing=[0, 1, 2, 5, 6], window=[0, 1, 2, 3, 5, 10], shower=[5, 6], toilet=[10],
      sink=[9, 10], exhaust=[10])
unclear("ly", 3, shower=[9, 10])
right("ly", 4, swing=[0, 1, 2, 5], window=[1, 2, 5, 6], toilet=[5, 6], sink=[5])
unclear("ly", 4, swing=[6])
right("ly", 5, slope=[1, 10])
right("ly", 7, slope=[2, 9])
unclear("ly", 7, window=[5, 6, 9, 10])
right("ly", 8, swing=[1], window=[1, 2, 6], toilet=[9, 10], sink=[9], north=[15])
unclear("ly", 8, shower=[5, 9])
right("ly", 9, slope=[1, 4, 5, 6, 8, 9, 10, 13, 14], toilet=[13], sink=[13], north=[15])


# ---- the San Jose set (25 pages; 17, 18 and 22 to 25 hold details and forms with none of these things) ------------------------
right("sj", 1, tree=[8, 9, 10, 11, 12, 15], window=[8, 9, 10, 14])
unclear("sj", 1, tree=[6, 7, 13], window=[12, 13], fireplace=[10, 14], swing=[9, 10, 13, 14], entrance=[9, 10, 13, 14])
right("sj", 2, tree=[10, 11, 14, 15])
unclear("sj", 2, north=[0], swing=[0], car=[10, 11, 14, 15])
right("sj", 3, north=[15], tree=[9, 13])
unclear("sj", 3, meters=[2, 6])
right("sj", 4, north=[1, 3, 8])
right("sj", 5, window=[6, 9, 10, 13, 14], swing=[9, 10, 13, 14], sink=[9, 10], toilet=[9], shower=[9], cooktop=[9, 10],
      washer=[9], stair=[10])
unclear("sj", 5, fridge=[10], fireplace=[10])
right("sj", 6, window=[1, 4, 5, 8, 9, 10, 14], swing=[4, 5, 10, 14], toilet=[4, 10], sink=[4, 10], bathtub=[4, 10],
      stair=[5, 10, 14], north=[15])
unclear("sj", 6, cooktop=[4], fireplace=[5, 11, 15])
right("sj", 7, window=[1, 4, 5, 10, 14], swing=[4, 5, 10, 14], toilet=[4, 10], sink=[4], stair=[5, 10, 14], north=[15])
unclear("sj", 7, window=[8, 9], sink=[10], bathtub=[4, 10], fireplace=[5, 11, 15], cooktop=[4], furnace=[4])
right("sj", 8, table=[4, 5, 8], toilet=[4, 10], sink=[4, 5, 10], cooktop=[4, 5], shower=[4, 10], washer=[4], stair=[5, 10],
      swing=[4, 5, 8, 9, 10, 14], window=[1, 4, 5, 8, 9, 10, 14], bed=[10], north=[15])
unclear("sj", 8, fridge=[5], fireplace=[5, 11, 15], table=[9], bed=[14])
right("sj", 9, window=[0, 1, 5, 8, 9, 13], entrance=[9])
unclear("sj", 9, fireplace=[0], swing=[0, 5, 6, 9], entrance=[0, 1])
right("sj", 10, window=[10], stair=[14], table=[14])
unclear("sj", 10, swing=[9, 13, 14])
right("sj", 11, washer=[0], swing=[0, 4, 8], window=[4, 7], shower=[2, 3, 4, 5, 11, 12, 13], toilet=[0, 2, 4, 11, 12],
      sink=[0, 2, 3, 4, 8, 9, 10, 12], fridge=[6], cooktop=[8], switch=[0, 4, 9, 12])
unclear("sj", 11, toilet=[3], window=[0, 9, 11, 13], fridge=[8], cooktop=[6])
right("sj", 12, window=[0, 1, 4, 5, 6, 8, 9, 10, 12, 13, 14])
unclear("sj", 12, fireplace=[6, 10], swing=[5, 6, 12, 13, 14], entrance=[5, 6, 12, 13, 14])
right("sj", 13, window=[1, 4, 5, 9, 10, 11, 13, 14])
unclear("sj", 13, swing=[5, 11, 15])
unclear("sj", 14, swing=[2], window=[2, 6, 10])
right("sj", 15, exhaust=[0, 2], switch=[4, 5, 6, 8], cooktop=[4, 9], sink=[4, 6, 9], toilet=[4, 6], shower=[4, 6], washer=[4],
      swing=[4, 6, 8, 9], window=[8, 9, 10], bed=[8, 10], table=[4, 8])
unclear("sj", 15, cooktop=[1], fridge=[1], switch=[9, 12])
right("sj", 16, cooktop=[0, 1, 8, 9], sink=[0, 1, 2, 6, 8, 9], toilet=[0, 2, 6, 8], washer=[0], window=[0, 4, 6, 8, 9, 10],
      swing=[0, 2, 8], table=[0, 8], bed=[6, 8, 10])
unclear("sj", 16, shower=[0, 2, 6, 8], bed=[0, 2, 4])
unclear("sj", 19, window=[0, 1, 4, 5, 8, 9], swing=[0, 1, 4, 5, 8, 9])
unclear("sj", 20, window=[1, 2, 5, 6, 9, 10], swing=[1, 2, 5, 6, 9, 10])
unclear("sj", 21, slope=[1, 5], window=[5, 9])

# ---- M42: where each symbol of the San Jose legend is drawn, in the order the legend reader gives them -------------------------
# recessed light, smoke and CO detector, hanging light, bathroom fan, light switch, outlet, ground fault outlet
LEGEND_RIGHT = [{15: [0, 1, 2, 6]}, {15: [0, 1]}, {15: [1, 5]}, {15: [0, 2]}, {15: [4, 5, 6, 8], 11: [0, 4, 9, 12]},
                {15: [4, 6, 8, 9, 10]}, {15: [4, 5, 6, 9], 11: [0, 4, 9, 12]}]
# left out: tiles that hold the legend itself (page 15, tile 12), and places where it cannot be told which symbol is drawn
LEGEND_UNCLEAR = [{15: [12]}, {15: [12]}, {15: [12]}, {15: [12]}, {15: [9, 12]}, {15: [5, 12], 11: [0, 4, 9, 12]},
                  {15: [8, 10, 12]}]


# objects whose name is written beside at least one place they are drawn ("NEW SHOWER", "WH", "TRUE NORTH"): their queries count
# with the named ones, not with the drawn only ones. A room's name ("BED ROOM", "LAUNDRY") does not name the thing in it, and
# letters or values that are not the name ("W" on a washer, "UP" on stairs, "3:12" on a roof) do not either.
NAMED = {"ly": ["heater", "shower", "window", "swing"], "sj": ["window", "swing", "entrance", "shower", "north"]}


def build() -> dict:
    out = {"what": __doc__.split("\n\n")[0].replace("\n", " "), "sets": {}, "legend": []}
    for right_pages, unclear_pages in zip(LEGEND_RIGHT, LEGEND_UNCLEAR):
        have = {f"sj/p{page:02d}/{t:02d}" for page, ts in right_pages.items() for t in ts}
        out["legend"].append({"right": sorted(have), "unclear": sorted(
            {f"sj/p{page:02d}/{t:02d}" for page, ts in unclear_pages.items() for t in ts} - have)})
    for name in RIGHT:
        out["sets"][name] = {
            "named": sorted(WORDS[k] for k in NAMED[name]),
            "right": {thing: sorted(f"{name}/p{page:02d}/{t:02d}" for page, ts in pages.items() for t in ts)
                      for thing, pages in sorted(RIGHT[name].items())},
            "unclear": {thing: sorted(f"{name}/p{page:02d}/{t:02d}" for page, ts in pages.items() for t in ts
                                      if t not in RIGHT[name].get(thing, {}).get(page, set()))
                        for thing, pages in sorted(UNCLEAR[name].items())},
        }
    return out


if __name__ == "__main__":
    (ROOT / "benchmarks" / "find_verify_key.json").write_text(json.dumps(build(), indent=1), encoding="utf-8", newline="\n")
    for name, got in build()["sets"].items():
        print(name, {t: len(v) for t, v in got["right"].items()})
