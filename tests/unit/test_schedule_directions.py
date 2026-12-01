"""A door and window table is read whatever way its text is written (a turned page, a table drawn sideways)."""

import math
from types import SimpleNamespace

import pytest

from reviewpulse.annotate.schedules import find_schedules
from reviewpulse.schema import Prov, TextItem

CELLS = [["REPERE", "LARGEUR", "HAUTEUR"], ["P1", "0,90", "2,10"], ["P2", "0,80", "2,10"], ["F1", "1,20", "0,80"]]


def table(angle: float, extra: tuple = ()) -> SimpleNamespace:
    """The cells as they lie on a sheet when the whole table is turned by ``angle`` degrees counter-clockwise."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    texts = []
    placed = [(word, 20.0 * col, -5.0 * row, angle) for row, line in enumerate(CELLS) for col, word in enumerate(line)]
    for k, (word, x, y, a) in enumerate([*placed, *extra]):
        cx, cy = 100 + x * c - y * s, 100 + x * s + y * c
        texts.append(TextItem(id=f"t{k}", text=word, bbox=(cx - 1, cy - 1, cx + 1, cy + 1), rotation_deg=a % 360,
                              height=2.0, prov=Prov(source="vector", stage="test")))
    return SimpleNamespace(texts=texts)


@pytest.mark.parametrize("angle", [0, 90, 180, 270, 33, 327])
def test_the_same_rows_are_read_at_any_angle(angle, monkeypatch):
    monkeypatch.setenv("REVIEWPULSE_SHEET_TABLES", "off")
    schedules, _ = find_schedules(table(angle))
    assert len(schedules) == 1
    rows = {r["tag"]: (r["width_m"], r["height_m"]) for r in schedules[0]["rows"]}
    assert rows == {"P1": (0.9, 2.1), "P2": (0.8, 2.1), "F1": (1.2, 0.8)}


def test_text_written_in_another_direction_is_not_taken_into_the_table(monkeypatch):
    monkeypatch.setenv("REVIEWPULSE_SHEET_TABLES", "off")
    # a dimension written upwards beside an upright table must not become a cell of it
    schedules, _ = find_schedules(table(0, extra=(("9,10", 20.0, -7.0, 90),)))
    rows = {r["tag"]: r["width_m"] for r in schedules[0]["rows"]}
    assert rows == {"P1": 0.9, "P2": 0.8, "F1": 1.2}
