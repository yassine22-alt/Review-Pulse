"""What a requirement needs beside it to be read, taken from the page layout (docs/progress/M54).

PyMuPDF's layout model labels the blocks of a page: list items, section headings, running text, page headers and footers. From
those labels, and not from punctuation, this finds the heading a requirement sits under and the text that introduces its list.
A requirement that starts with a word pointing back ("Celui-ci", "This declaration") is given the sentence before it. The
requirement's own words and positions never change: all of this is context shown beside it.

The model runs on the processor. A page it cannot label is read as before."""

from __future__ import annotations

import os
import re
import warnings
from dataclasses import dataclass

FURNITURE = ("page-header", "page-footer")
HEADINGS = ("section-header", "title")
MIN_PAGE_CHARS = 25              # a page with less text than this is a scan or a picture: there is nothing to label
INTRO_CHARS, HEADING_CHARS, BEFORE_CHARS = 300, 120, 240
POINTING = re.compile(
    r"^\s*(?:[-*•\u2013▪●○]\s*)?(?:Celui-ci|Celle-ci|Ceux-ci|Celles-ci|Ils?\b|Elles?\b|Cette\b|Ces\b|Cet\b|Ce dernier|Cette dernière|"
    r"This\b|These\b|Those\b|It\b|They\b|Such\b)")


@dataclass(frozen=True)
class Box:
    x0: float
    y0: float
    x1: float
    y1: float
    kind: str
    text: str


def squash(text: str) -> str:
    """Letters and digits only, in one case: what two readings of the same words share whatever their line breaks."""
    return "".join(c for c in text.casefold() if c.isalnum())


def enabled() -> bool:
    """On unless REVIEWPULSE_LAYOUT=off."""
    return os.environ.get("REVIEWPULSE_LAYOUT", "on") != "off"


def page_boxes(page) -> list[Box] | None:
    """The labelled blocks of a page in the model's reading order, or None when it cannot be labelled."""
    import pymupdf

    if not hasattr(page, "get_layout") or len(page.get_text("text").strip()) < MIN_PAGE_CHARS:
        return None
    try:
        page.get_layout()
        labelled = page.layout_information or []
    except Exception as exc:  # noqa: BLE001 - labelling is an addition: without it the page is read as before
        warnings.warn(f"page {page.number + 1}: layout could not be read ({type(exc).__name__}: {str(exc)[:80]})", stacklevel=2)
        return None
    out = []
    for got in labelled:
        x0, y0, x1, y1, kind = got[:5]
        text = " ".join(page.get_textbox(pymupdf.Rect(x0, y0, x1, y1)).split())
        if text:
            out.append(Box(x0, y0, x1, y1, str(kind), text))
    return out or None


def without_furniture(blocks: list, boxes: list[Box] | None) -> list:
    """The text blocks of a page, without those whose middle lies in a block labelled page header or footer."""
    rims = [b for b in boxes or [] if b.kind in FURNITURE]
    if not rims:
        return blocks

    def inside(block) -> bool:
        x, y = (block[0] + block[2]) / 2, (block[1] + block[3]) / 2
        return any(r.x0 - 1 <= x <= r.x1 + 1 and r.y0 - 1 <= y <= r.y1 + 1 for r in rims)

    return [b for b in blocks if not inside(b)]


def _cut(text: str, most: int) -> str:
    return text if len(text) <= most else text[:most].rsplit(" ", 1)[0] + " …"


def block_contexts(pages: list[list[Box] | None]) -> list[list[tuple[str, str]]]:
    """For each page, (squashed words of a block, what introduces it): the heading above, and for a list item also the text
    before the first item of its run. The heading and an open list carry on to the next page."""
    out: list[list[tuple[str, str]]] = []
    heading, before, intro, listing = "", "", "", False
    for boxes in pages:
        here: list[tuple[str, str]] = []
        if boxes is None:                               # an unlabelled page ends what was open
            heading, before, intro, listing = "", "", "", False
            out.append(here)
            continue
        for b in boxes:
            if b.kind in FURNITURE:
                continue
            if b.kind in HEADINGS:
                heading, before, intro, listing = b.text, "", "", False
                continue
            if b.kind == "list-item":
                if not listing:
                    intro, listing = before, True
                parts = [_cut(heading, HEADING_CHARS), _cut(intro, INTRO_CHARS)]
            else:
                parts = [_cut(heading, HEADING_CHARS)]
                listing = False
                if b.kind == "text":
                    before = b.text
            here.append((squash(b.text), " › ".join(p for p in parts if p)))
        out.append(here)
    return out


def sentence_before(full: str, start: int) -> str:
    """The sentence that ends just before position ``start``."""
    window = " ".join(full[max(0, start - 3 * BEFORE_CHARS):start].split())
    if not window:
        return ""
    pieces = [p for p in re.split(r"(?<=[.!?:;])\s+(?=[A-ZÀ-Ý•\-])", window) if p.strip()]
    got = pieces[-1].strip() if pieces else ""
    return got if len(got) <= BEFORE_CHARS else "… " + got[-BEFORE_CHARS:].split(" ", 1)[-1]


def contexts_for(clauses: list, full: str, pages: list[list[Box] | None]) -> dict[str, str]:
    """{clause id: context}. A clause is found in the block of its page that holds its first words."""
    labelled = block_contexts(pages)
    out: dict[str, str] = {}
    for c in clauses:
        key = squash(c.text)[:48]
        context = ""
        if 0 <= c.page < len(labelled) and len(key) >= 8:
            context = next((found for words, found in labelled[c.page] if key in words or (len(words) >= 8 and words[:48] in key)), "")
        parts = [p for p in context.split(" › ") if p and squash(p)[:48] not in squash(c.text) and squash(c.text)[:48] not in squash(p)]
        if POINTING.match(c.text):
            previous = sentence_before(full, c.start)
            if previous and squash(previous) not in squash(" ".join(parts)) and squash(previous)[:48] not in squash(c.text):
                parts.append(previous)
        if parts:
            out[c.id] = " › ".join(parts)
    return out
