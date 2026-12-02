"""Table cells are made from the page's own words (rules/clauses.py): a decimal comma stays in its number and words stay apart."""

from types import SimpleNamespace

from reviewpulse.rules.clauses import _rows_of


def word(x0, y0, x1, y1, text, block=0, line=0, n=0):
    return (x0, y0, x1, y1, text, block, line, n)


def test_a_cell_keeps_its_words_in_reading_order_with_their_spaces():
    tab = SimpleNamespace(rows=[SimpleNamespace(cells=[(0, 0, 100, 20), None, (100, 0, 200, 20)])])
    # the second number's box sits a little lower, as a low decimal comma makes it
    words = [word(30, 4, 60, 14, "rooflight", n=1), word(5, 4, 28, 14, "Space", n=0), word(105, 6, 130, 19, "0,75", block=1)]

    assert _rows_of(tab, words) == ["Space rooflight | 0,75"]


def test_a_word_belongs_to_the_cell_holding_its_middle_and_an_empty_row_is_left_out():
    tab = SimpleNamespace(rows=[SimpleNamespace(cells=[(0, 0, 100, 20)]), SimpleNamespace(cells=[(0, 20, 100, 40)])])

    assert _rows_of(tab, [word(90, 2, 104, 12, "wall")]) == ["wall"]
