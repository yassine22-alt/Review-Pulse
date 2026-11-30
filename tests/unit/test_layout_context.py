"""Context from the page layout (rules/layout.py, M54), on labelled blocks given directly: the model itself is not needed."""

from types import SimpleNamespace

from reviewpulse.rules.layout import Box, block_contexts, contexts_for, sentence_before, without_furniture


def box(kind, text, y=0.0):
    return Box(0, y, 100, y + 10, kind, text)


def clause(cid, text, page=0, start=0):
    return SimpleNamespace(id=cid, text=text, page=page, start=start)


PAGE = [box("section-header", "Étapes de l'immatriculation foncière"), box("text", "Le propriétaire procède comme suit"),
        box("list-item", "1. Demande d'immatriculation auprès de la conservation"),
        box("list-item", "2. Paiement des droits de la conservation foncière"),
        box("text", "Le bornage est une opération topographique obligatoire."), box("page-footer", "19")]


def test_a_list_item_carries_its_heading_and_the_text_before_the_list_without_any_colon():
    got = contexts_for([clause("a", "2. Paiement des droits de la conservation foncière")], "", [PAGE])
    assert got["a"] == "Étapes de l'immatriculation foncière › Le propriétaire procède comme suit"


def test_text_after_the_list_keeps_the_heading_only():
    got = contexts_for([clause("b", "Le bornage est une opération topographique obligatoire.")], "", [PAGE])
    assert got["b"] == "Étapes de l'immatriculation foncière"


def test_an_open_list_carries_on_to_the_next_page_and_an_unlabelled_page_ends_it():
    more = [box("list-item", "3. Publication d'un extrait au Bulletin Officiel")]
    carried = block_contexts([PAGE[:4], more])
    assert carried[1][0][1] == "Étapes de l'immatriculation foncière › Le propriétaire procède comme suit"
    assert block_contexts([PAGE[:4], None, more])[2][0][1] == ""


def test_a_sentence_that_points_back_is_given_the_sentence_before_it():
    full = "La déclaration finale porte sur les coûts. Cette déclaration doit être souscrite avant le 31 janvier."
    start = full.index("Cette")
    got = contexts_for([clause("c", full[start:], start=start)], full, [None])
    assert got["c"] == "La déclaration finale porte sur les coûts."
    assert sentence_before(full, 0) == ""


def test_text_of_page_headers_and_footers_is_left_out():
    blocks = [(0, 0, 100, 10, "AGENCE URBAINE DE CASABLANCA 11"), (0, 100, 100, 110, "Le stationnement est assuré.")]
    boxes = [Box(0, 0, 100, 12, "page-header", "AGENCE URBAINE DE CASABLANCA 11")]
    assert [b[4] for b in without_furniture(blocks, boxes)] == ["Le stationnement est assuré."]
    assert without_furniture(blocks, None) == blocks
