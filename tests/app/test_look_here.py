"""Picture search suggestions (app/lookhere.py): the frozen rule of M41, attached only to the drawing they were made from, and
read by nothing that decides."""

import json
from pathlib import Path

import pytest

from reviewpulse.app import lookhere
from reviewpulse.app.store import Store
from reviewpulse.interpreter import vision

pymupdf = pytest.importorskip("pymupdf")


def drawing(path: Path, marked_page: int = 1) -> bytes:
    doc = pymupdf.open()
    for n in range(2):
        page = doc.new_page(width=600, height=400)
        for k in range(6):
            page.draw_rect(pymupdf.Rect(30 + 90 * k, 40 + 25 * n, 90 + 90 * k, 120 + 25 * n))
        if n == marked_page:
            page.draw_circle((150, 300), 40, fill=(0, 0, 0))
    doc.save(path)
    return path.read_bytes()


def make_job(tmp: Path, pdf: Path, yes: dict[str, list]) -> tuple[Path, Path]:
    """A pack and results for one set "s" of two pages, 2 by 2 tiles. ``yes``: tile id -> the box the checker gave. The search
    orders tiles by their id."""
    pack, results = tmp / "pack", tmp / "results"
    (pack / "tiles").mkdir(parents=True)
    results.mkdir()
    tiles = []
    for page in (1, 2):
        for n, box in enumerate(vision.tiles(2)):
            tid = f"s/p{page}/{n}"
            file = "tiles/" + tid.replace("/", "_") + ".png"
            vision.render_area(pdf, page, list(box)).save(pack / file)
            tiles.append({"id": tid, "set": "s", "page": page, "on_page": list(box), "file": file, "text": ""})
    queries = [{"id": "s/a window", "set": "s", "what": "a window"}, {"id": "s/a car", "set": "s", "what": "a car"}]
    (pack / "tasks.json").write_text(json.dumps({"tiles": tiles, "queries": queries}), encoding="utf-8")
    scores = {q["id"]: {t["id"]: float(len(tiles) - k) for k, t in enumerate(tiles)} for q in queries}
    (results / "scores.json").write_text(json.dumps({"model": "search", "scores": scores}), encoding="utf-8")
    with (results / "answers.jsonl").open("w", encoding="utf-8") as f:
        for q in queries:
            for t in tiles:
                said = q["what"] == "a window" and t["id"] in yes
                f.write(json.dumps({"query": q["id"], "tile": t["id"], "visible": "yes" if said else "no",
                                    "box": yes[t["id"]] if said else []}) + "\n")
    return pack, results


@pytest.fixture
def project(tmp_path):
    pdf = tmp_path / "plan.pdf"
    store = Store(tmp_path / "data")
    p = store.create("Suggestions")
    store.put_input(p, "plan", "plan.pdf", drawing(pdf))
    return store, p.id, pdf


def test_the_first_three_yes_in_search_order_with_their_boxes_on_the_page(project, tmp_path):
    store, pid, pdf = project
    yes = {"s/p1/1": [0, 0, 500, 500], "s/p1/3": [900, 900, 100, 100], "s/p2/0": [100, 100, 200, 300], "s/p2/2": [0, 0, 10, 10]}
    pack, results = make_job(tmp_path, pdf, yes)

    got = lookhere.attach(store, pid, pack, results, "s", "Reviewer")

    assert got == {"objects": 2, "objects_with_places": 1, "places": 3}          # the fourth yes is not shown
    shown = lookhere.load(store, pid)
    window, car = shown["objects"]
    assert car["places"] == []
    assert [p["sheet"] for p in window["places"]] == [0, 0, 1]
    tile = vision.tiles(2)[1]
    first = window["places"][0]
    assert first["box_is_tile"] is False
    assert first["box"][0] == pytest.approx(tile[0], abs=1e-4)
    assert first["box"][2] == pytest.approx(tile[0] + (tile[2] - tile[0]) / 2, abs=1e-4)
    backwards = window["places"][1]                                             # an unreadable box: the area searched
    assert backwards["box_is_tile"] is True
    assert backwards["box"] == pytest.approx(list(vision.tiles(2)[3]), abs=1e-4)
    assert shown["measured"]["on_this_set"] is False and shown["measured"]["right"] == 82


def test_places_made_on_another_file_are_refused(project, tmp_path):
    store, pid, pdf = project
    other = tmp_path / "other.pdf"
    drawing(other, marked_page=0)                                               # same size and page count, one shape moved
    pack, results = make_job(tmp_path, other, {"s/p1/1": [0, 0, 500, 500]})

    with pytest.raises(ValueError, match="not made from this drawing"):
        lookhere.attach(store, pid, pack, results, "s", "Reviewer")
    assert lookhere.load(store, pid) == {"available": False}


def test_a_new_drawing_version_shows_no_old_places(project, tmp_path):
    store, pid, pdf = project
    pack, results = make_job(tmp_path, pdf, {"s/p1/1": [0, 0, 500, 500]})
    lookhere.attach(store, pid, pack, results, "s", "Reviewer")

    store.put_input(store.get(pid), "plan", "plan.pdf", drawing(tmp_path / "v2.pdf", marked_page=0))

    assert lookhere.load(store, pid) == {"available": False}


def test_an_unanswered_question_is_refused_and_never_read_as_no_place(project, tmp_path):
    store, pid, pdf = project
    pack, results = make_job(tmp_path, pdf, {})
    lines = (results / "answers.jsonl").read_text(encoding="utf-8").splitlines()
    (results / "answers.jsonl").write_text("\n".join(lines[1:]), encoding="utf-8")

    with pytest.raises(ValueError, match="did not answer 1"):
        lookhere.build(pack, results, "s")


def test_a_checking_model_that_did_not_pass_the_test_is_refused(project, tmp_path):
    _, _, pdf = project
    pack, results = make_job(tmp_path, pdf, {})
    (results / "verify_model.json").write_text(json.dumps({"model": "Qwen/Qwen3-VL-8B-Instruct"}), encoding="utf-8")

    with pytest.raises(ValueError, match="passed by"):
        lookhere.build(pack, results, "s")


def test_the_measured_sets_are_the_sets_of_the_answer_key():
    key = json.loads((Path(__file__).parents[2] / "benchmarks" / "find_verify_key.json").read_text(encoding="utf-8"))
    assert set(lookhere.MEASURED_SETS) == set(key["sets"])
    assert lookhere.MEASURED["sets"] == len(key["sets"])


def test_nothing_that_decides_reads_the_suggestions():
    """M41 allows suggestions only: no module outside the API and the command line may import them."""
    src = Path(lookhere.__file__).parents[1]
    users = {p.relative_to(src).as_posix() for p in src.rglob("*.py")
             if p.name != "lookhere.py" and "lookhere" in p.read_text(encoding="utf-8")}
    assert users == {"app/api.py", "cli.py"}
