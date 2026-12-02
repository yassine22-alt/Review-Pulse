"""R5 - Layout and sheet type (vector).

Frame (largest closed rectangle covering >= 90% of the page), title block
(text block with title keywords), plan box (extent of walls), tables (R12),
and the sheet type by regex over title-block and large text.
"""

from __future__ import annotations

import math
import re

from ..schema import Element, Layout, Sheet
from .text_classify import normalise

SHEET_TYPES = [  # precedence order
    ("schedule", r"tableau|nomenclature|menuiseries|schedule"),
    ("structural", r"coffrage|ferraillage|fondations|structural|framing"),
    ("site", r"plan de masse|situation|site plan|cadastre"),
    ("floor_plan", r"\bplan\b|rez.de.chaussee|\brdc\b|etage|niveau|floor plan|ground floor"),
]


def _frame(sheet: Sheet) -> tuple | None:
    page = sheet.width * sheet.height
    if page <= 0 or sheet.coord_unit != "paper_mm":
        return None
    best = None
    for p in sheet.primitives:
        if p.kind == "polygon" and len(p.pts) == 4:
            xs, ys = [q[0] for q in p.pts], [q[1] for q in p.pts]
            a = (max(xs) - min(xs)) * (max(ys) - min(ys))
            if a >= 0.9 * page * 0.81 and (best is None or a > best[0]):   # >= 90% of each side
                best = (a, (min(xs), min(ys), max(xs), max(ys)))
    return best[1] if best else None


BLOCK_GAP = 3.0     # texts of one title block lie within this many character heights of each other


def _gap(a: tuple, b: tuple) -> float:
    """The distance between two boxes (0 when they touch)."""
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0.0), max(a[1] - b[3], b[1] - a[3], 0.0))


def title_block_boxes(sheet: Sheet) -> list[tuple]:
    """One box for each group of title block words that lie together; the group with the most words first.

    A single box around all such words is wrong when they stand in two places (a caption in one corner, the title block in
    another): the box then covers the drawing between them, and its walls are left out."""
    tb = [t for t in sheet.texts if t.kind == "title_block"]
    if not tb:
        return []
    pad = max((t.height or 0) for t in tb) * 2 or 1.0
    near = max((t.height or 0) for t in tb) * BLOCK_GAP or 1.0
    groups: list[list] = []
    for t in tb:
        touching = [g for g in groups if any(_gap(t.bbox, o.bbox) <= near for o in g)]
        for g in touching:
            groups.remove(g)
        groups.append([t, *(o for g in touching for o in g)])
    groups.sort(key=len, reverse=True)
    return [(min(t.bbox[0] for t in g) - pad, min(t.bbox[1] for t in g) - pad,
             max(t.bbox[2] for t in g) + pad, max(t.bbox[3] for t in g) + pad) for g in groups]


def title_block_box(sheet: Sheet) -> tuple | None:
    """The sheet's title block: the largest group of its words."""
    boxes = title_block_boxes(sheet)
    return boxes[0] if boxes else None


def title_blob(sheet: Sheet) -> str:
    """The words that name a sheet: its title block and its largest text."""
    texts = [t for t in sheet.texts if t.kind == "title_block"]
    if sheet.texts:
        hmax = max((t.height or 0) for t in sheet.texts)
        texts += [t for t in sheet.texts if (t.height or 0) >= 0.8 * hmax]
    return " ".join(normalise(t.text) for t in texts)


def sheet_type(sheet: Sheet, walls: list[Element]) -> str:
    from .sheet_kind import SHEET_TYPE, from_words

    blob = title_blob(sheet)
    kind = from_words(blob)
    if kind is not None and kind != "floor_plan":
        return SHEET_TYPE[kind]
    for name, pat in SHEET_TYPES:
        if re.search(pat, blob):
            return name
    n_walls = sum(1 for w in walls if w.cls == "wall")
    return "floor_plan" if n_walls >= 4 else "unknown"


def classify_sheet_text(blob: str) -> str:
    t = normalise(blob)
    for name, pat in SHEET_TYPES:
        if re.search(pat, t):
            return name
    return "other"


def build_layout(sheet: Sheet, walls: list[Element], tables: list[tuple]) -> Layout:
    plan_box = None
    ws = [w for w in walls if w.cls == "wall"]
    if ws:
        xs = [p[0] for w in ws for p in w.geom]
        ys = [p[1] for w in ws for p in w.geom]
        plan_box = (min(xs), min(ys), max(xs), max(ys))
    return Layout(frame=_frame(sheet), plan_box=plan_box, title_block=title_block_box(sheet), tables=list(tables))
