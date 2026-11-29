"""The symbols a drawing set's own legend defines, cut out as pictures (docs/progress/M42): found automatically, none drawn
or chosen by hand.

A legend row is kept as an example when its drawn symbol is compact (both sides between 8 and 90 points) and made of at least
15 drawn paths: a table cell or a list mark is wider or is a few lines.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

MIN_SIDE, MAX_SIDE, MIN_PATHS, LONG_SIDE, PAD = 8, 90, 15, 224, 3


def exemplars(pdf: Path) -> list[dict]:
    """[{page (from 1), words, box (page points)}], one per distinct wording."""
    from reviewpulse.drawingset import build_from_pdf

    kept: dict[str, dict] = {}
    for e in build_from_pdf(pdf).legend:
        b = e.symbol_bbox
        if b is None or e.n_paths < MIN_PATHS:
            continue
        if not (MIN_SIDE <= b[2] - b[0] <= MAX_SIDE and MIN_SIDE <= b[3] - b[1] <= MAX_SIDE):
            continue
        kept.setdefault(e.words, {"page": e.sheet + 1, "words": e.words, "box": [round(v, 2) for v in b]})
    return list(kept.values())


def picture(pdf: Path, entry: dict):
    import pymupdf
    from PIL import Image

    with pymupdf.open(pdf) as doc:
        page = doc[entry["page"] - 1]
        b = entry["box"]
        clip = pymupdf.Rect(b[0] - PAD, b[1] - PAD, b[2] + PAD, b[3] + PAD) * page.rotation_matrix
        zoom = LONG_SIDE / max(clip.width, clip.height)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip, alpha=False)
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
