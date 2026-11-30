"""Requirements that can be read on their own (rules/clauses.py, docs/progress/M52): items carry their introducing sentence, table
rows their column names, and contents pages are not requirements."""

from reviewpulse.rules.clauses import _columns, _contents_pages, split_text

DOC = """Art. 6 Les portes intérieures accessibles doivent avoir :

- une largeur de passage de 0,90 m ;

- une poignée préhensible.

Dimensions minimales des sanitaires :

- un diamètre de 1,50 m.

Remarques diverses :

Art. 7 Les ascenseurs doivent desservir chaque niveau.
"""


def test_each_item_carries_the_sentence_that_introduces_its_list():
    clauses = split_text(DOC)
    items = [c for c in clauses if c.kind == "subitem"]
    assert len(items) == 3
    assert "portes intérieures accessibles doivent avoir" in items[0].lead and items[0].lead == items[1].lead
    assert "Dimensions minimales des sanitaires" in items[2].lead      # an introduction with no word of obligation


def test_a_short_introduction_is_not_offered_as_a_requirement_of_its_own():
    clauses = split_text(DOC)
    assert [c.introduces for c in clauses if c.text.rstrip().endswith(":")] == [True, True]
    assert not any("Remarques diverses" in c.text and c.kind == "paragraph" for c in clauses)     # nothing under it


def test_a_table_row_carries_its_column_names():
    assert _columns("Zone | U toiture", "Z1 | 0,75") == "Zone: Z1; U toiture: 0,75"
    assert _columns("Zone | U toiture | U mur", "Z1 | 0,75") == "[Zone | U toiture | U mur]"


def test_a_contents_page_is_found_by_its_rising_page_numbers():
    contents = [["Sommaire", "1. Parking ........ 10", "2. Rampe ........ 12", "3. Escaliers ........ 17",
                 "4. Portes ........ 21", "5. Sanitaires ........ 27", "6. Cuisine ........ 31"]]
    schedule = [["Les largeurs des portes sont indiquées.", "La porte P1 mesure 2", "La porte P2 mesure 1",
                 "Les fenêtres sont décrites au tableau."]]
    assert _contents_pages(contents, [], 40) == {0}
    assert _contents_pages(schedule, [], 40) == set()
    rows = [(0, 0, k, f"A | Rampe {k} | {10 + k}", None) for k in range(8)]
    assert _contents_pages([["x"]], rows, 60) == {0}
    communes = [(0, 0, k, f"Tata | Aguinane | 10 | 2 | {(k % 3) + 1}", None) for k in range(12)]
    assert _contents_pages([["x"]], communes, 60) == set()
