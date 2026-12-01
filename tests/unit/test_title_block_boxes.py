"""Title block words in two places must not become one box over the drawing between them."""

from types import SimpleNamespace

from reviewpulse.annotate.layout import title_block_box, title_block_boxes
from reviewpulse.schema import Prov, TextItem


def words(*placed) -> SimpleNamespace:
    return SimpleNamespace(texts=[
        TextItem(id=f"t{k}", text=text, bbox=(x, y, x + 25, y + 2.5), height=2.5, kind="title_block",
                 prov=Prov(source="vector", stage="test")) for k, (text, x, y) in enumerate(placed)])


def test_lines_that_lie_together_are_one_block():
    boxes = title_block_boxes(words(("PLAN", 240, 45), ("PROJET", 240, 41), ("ECHELLE 1:100", 240, 37), ("INDICE A", 240, 33)))
    assert len(boxes) == 1
    x0, y0, x1, y1 = boxes[0]
    assert x0 < 240 and y0 < 33 and x1 > 265 and y1 > 47.5


def test_a_caption_far_away_gets_its_own_box_and_the_drawing_stays_outside():
    sheet = words(("PLAN", 240, 45), ("PROJET", 240, 41), ("ECHELLE 1:100", 240, 37), ("FEUILLE A-101", 13, 8))
    boxes = title_block_boxes(sheet)
    assert len(boxes) == 2
    middle = (120.0, 30.0)                                   # a point of the drawing, between the two
    assert not any(b[0] <= middle[0] <= b[2] and b[1] <= middle[1] <= b[3] for b in boxes)
    assert title_block_box(sheet)[0] > 200                    # the block with the most words is the sheet's title block


def test_no_title_words_no_box():
    assert title_block_boxes(SimpleNamespace(texts=[])) == [] and title_block_box(SimpleNamespace(texts=[])) is None
