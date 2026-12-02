"""The cluster job's results against the pass marks of docs/progress/M39, M41, M42 and M43. Written and committed before any
result was brought back from the cluster.

    python scripts/find_verify_score.py <pack folder> <results folder> [--out report.json] [--no-text]

``<results folder>`` holds scores.json and answers.jsonl. The text search of M39 needs the app's embedding model and
reranker; ``--no-text`` skips it (mark C of M39 is then not judged).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from visual_score import app_search, drawn, text_hit  # noqa: E402

FIRST, TOP = 3, 10
ALPHA, DELTA = 0.30, 0.10                     # M43: at most 30% wrong, with a one sided 90% bound
TESTED = ("sj", "ly")


def mean(xs: list) -> float | None:
    return round(sum(xs) / len(xs), 3) if xs else None


def cases(work: dict, key: dict) -> list[dict]:
    """One per (set, object): its pool (unclear tiles left out), right tiles, and whether it is present, named or absent.
    An object of which only unclear places are known is neither present nor absent and is left out."""
    out = []
    for q in work["queries"]:
        if q["set"] not in TESTED:
            continue
        got = key["sets"][q["set"]]
        right = set(got["right"].get(q["what"], []))
        unclear = set(got["unclear"].get(q["what"], []))
        if not right and unclear:
            continue
        pool = [t["id"] for t in work["tiles"] if t["set"] == q["set"] and t["id"] not in unclear]
        kind = "absent" if not right else "named" if q["what"] in got["named"] else "drawn"
        out.append({"id": q["id"], "set": q["set"], "what": q["what"], "pool": pool, "right": sorted(right), "kind": kind})
    return out


def ordered(case: dict, scores: dict) -> list[str]:
    s = scores[case["id"]]
    return sorted(case["pool"], key=lambda i: (-s[i], i))


def searched(case: dict, scores: dict) -> list[str]:
    """The first 10 tiles of the search over all tiles of the set (as the job asked them), without the unclear ones."""
    s = scores[case["id"]]
    keep = set(case["pool"])
    return [i for i in sorted(s, key=lambda i: (-s[i], i))[:TOP] if i in keep]


def shown_figures(rows: list[dict]) -> dict:
    """rows: {kind, right, shown}. The figures of M41 and M43."""
    present = [r for r in rows if r["kind"] == "drawn"]
    absent = [r for r in rows if r["kind"] == "absent"]
    tiles = [t in r["right"] for r in present + absent for t in r["shown"]]
    return {"drawn only queries": len(present), "absent queries": len(absent),
            "A right tile shown (drawn only)": mean([any(t in r["right"] for t in r["shown"]) for r in present]),
            "B shown tiles that are right": mean(tiles), "shown tiles": len(tiles),
            "C nothing shown (absent)": mean([not r["shown"] for r in absent])}


def upper_bound(wrong: int, n: int, delta: float = DELTA) -> float:
    """The one sided Clopper and Pearson upper bound on a share, from ``wrong`` of ``n``."""
    from scipy.stats import beta

    return 1.0 if wrong >= n else float(beta.ppf(1 - delta, wrong + 1, n - wrong))


def threshold(pairs: list[tuple[float, bool]], alpha: float = ALPHA) -> float | None:
    """The smallest score t whose answers scoring at least t have a bound of at most ``alpha`` on the share wrong. Thresholds
    are tried from the strictest that holds enough answers for the bound to be reachable at all (with none wrong), downwards,
    stopping at the first that fails. None: no threshold, so nothing is shown."""
    needed = next(n for n in range(1, 10_000) if upper_bound(0, n) <= alpha)
    best = None
    for t in sorted({s for s, _ in pairs}, reverse=True):
        taken = [right for s, right in pairs if s >= t]
        if len(taken) < needed:
            continue
        if upper_bound(sum(not r for r in taken), len(taken)) > alpha:
            break
        best = t
    return best


def score_of(answer: dict) -> float:
    return answer["p_yes"] if answer.get("p_yes") is not None else float(answer["visible"] == "yes")


def legend_arm(arm: str, key: dict, work: dict, answers: dict) -> dict:
    per, tp, fp, fn = [], 0, 0, 0
    tiles = [t["id"] for t in work["tiles"] if t["set"] == "sj"]
    for k, symbol in enumerate(work["legend"]):
        right, unclear = set(key["legend"][k]["right"]), set(key["legend"][k]["unclear"])
        if not right:
            continue
        said = {t for t in tiles if t not in unclear and answers[(f"{arm}/{k:02d}", t)]["visible"] == "yes"}
        a, b, c = len(said & right), len(said - right), len(right - said)
        tp, fp, fn = tp + a, fp + b, fn + c
        per.append({"symbol": symbol["words"], "right": len(right), "found": a, "wrong yes": b})
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {"precision": round(precision, 3), "recall": round(recall, 3),
            "f1": round(2 * precision * recall / (precision + recall), 3) if precision + recall else 0.0,
            "right pairs": tp + fn, "per symbol": per}


def mark(got, needed, at_least: bool = True) -> dict:
    return {"got": got, "needed": needed, "met": got is not None and (got >= needed - 1e-9 if at_least else got <= needed + 1e-9)}


def ocr_text(pack: Path, work: dict, cache: Path) -> dict[str, str]:
    """The words of each tile of a set that has none to select, read by the app's text reader."""
    from reviewpulse.rules.readers import ocr_image_text

    have = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    for t in work["tiles"]:
        if t["set"] == "ly" and t["id"] not in have:
            have[t["id"]] = " ".join(ocr_image_text(pack / t["file"]).split())
    cache.write_text(json.dumps(have, ensure_ascii=False), encoding="utf-8")
    return have


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("pack", type=Path)
    ap.add_argument("results", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--no-text", action="store_true")
    args = ap.parse_args()
    work = json.loads((args.pack / "tasks.json").read_text(encoding="utf-8"))
    key = json.loads((ROOT / "benchmarks" / "find_verify_key.json").read_text(encoding="utf-8"))
    scores = json.loads((args.results / "scores.json").read_text(encoding="utf-8"))["scores"]
    answers = {}
    for r in map(json.loads, (args.results / "answers.jsonl").read_text(encoding="utf-8").splitlines()):
        if "error" not in r:
            answers[(r["query"], r["tile"])] = r
    todo = cases(work, key)
    out: dict = {}

    # M39: the search alone
    search = None
    text = {t["id"]: t["text"] for t in work["tiles"]}
    if not args.no_text:
        text.update(ocr_text(args.pack, work, args.results / "ly_ocr.json"))
        search = app_search()
    rows = []
    for c in todo:
        if c["kind"] == "absent":
            continue
        order = ordered(c, scores)
        row = {"id": c["id"], "kind": c["kind"], "pool": len(c["pool"]), "right": len(c["right"]),
               "chance": drawn(len(c["pool"]), len(c["right"])),
               **{f"hit{n}": float(any(t in c["right"] for t in order[:n])) for n in (3, 5, 10)}}
        if search is not None:
            row["text"] = text_hit({"what": c["what"], "pool": c["pool"], "right": c["right"]}, text, search)
        rows.append(row)
    groups = {}
    for kind in ("drawn", "named"):
        mine = [r for r in rows if r["kind"] == kind]
        groups[kind] = {"queries": len(mine), **{f: mean([r[f] for r in mine]) for f in
                        ("hit3", "hit5", "hit10", "chance", *(["text"] if search is not None else []))}}
    d = groups["drawn"]
    m39 = {"A right tile in the first 3": mark(d["hit3"], 0.50),
           "B above chance": mark(round(d["hit3"] - d["chance"], 3), 0.25),
           "C above the text search": mark(round(d["hit3"] - d["text"], 3), 0.25) if search is not None else "not judged"}
    out["M39"] = {"groups": groups, "marks": m39, "inconclusive": d["queries"] < 10, "queries": rows}

    # M41: find then verify
    def rows_for(pick) -> list[dict]:
        return [{"id": c["id"], "kind": c["kind"], "right": set(c["right"]),
                 "shown": [t for t in searched(c, scores) if pick(answers[(c["id"], t)])][:FIRST]} for c in todo]

    plain = shown_figures(rows_for(lambda a: a["visible"] == "yes"))
    alone = mean([any(t in c["right"] for t in ordered(c, scores)[:FIRST]) for c in todo if c["kind"] == "drawn"])
    m41 = {"A": mark(plain["A right tile shown (drawn only)"], 0.50), "B": mark(plain["B shown tiles that are right"], 0.70),
           "C": mark(plain["C nothing shown (absent)"], 0.70),
           "D not more than 10 points under the search alone": mark(plain["A right tile shown (drawn only)"], round(alone - 0.10, 3))}
    out["M41"] = {**plain, "search alone, first 3": alone, "marks": m41,
                  "inconclusive": plain["drawn only queries"] < 10 or plain["absent queries"] < 5}

    # M43: the threshold from the earlier test, then used on the new sets
    earlier = json.loads((ROOT / "reports" / "m35" / "pack" / "tasks.json").read_text(encoding="utf-8"))
    pairs = [(score_of(answers[("cal:" + q["id"], "cal:" + t)]), t in q["right"]) for q in earlier["queries"] for t in q["pool"]]
    t = threshold(pairs)
    cut = shown_figures(rows_for(lambda a: t is not None and score_of(a) >= t))
    precision = cut["B shown tiles that are right"]
    plain_precision = plain["B shown tiles that are right"]
    better = precision is not None and plain_precision is not None and precision >= plain_precision + 0.05 - 1e-9
    repairs = (not m41["B"]["met"] and mark(precision, 0.70)["met"]) or (
        not m41["C"]["met"] and mark(cut["C nothing shown (absent)"], 0.70)["met"])
    taken = [right for s, right in pairs if t is not None and s >= t]
    out["M43"] = {"threshold": t, "calibration": {"answers": len(pairs), "right ones": sum(r for _, r in pairs),
                                                 "taken": len(taken), "wrong among taken": sum(not r for r in taken)},
                  **cut, "marks": {"A": mark(precision, 0.70), "B": mark(cut["A right tile shown (drawn only)"], 0.50),
                                   "C better than the plain yes": {"met": bool(better or repairs)}}}

    # M46: look again, closer (when that job's answers are there)
    zoomed = args.results / "zoom_answers.jsonl"
    if zoomed.exists():
        close = {(r["query"], r["tile"]): r for r in map(json.loads, zoomed.read_text(encoding="utf-8").splitlines())
                 if "error" not in r}
        both = shown_figures([{"id": c["id"], "kind": c["kind"], "right": set(c["right"]),
                               "shown": [t for t in searched(c, scores) if answers[(c["id"], t)]["visible"] == "yes"
                                         and close.get((c["id"], t), {}).get("visible") == "yes"][:FIRST]} for c in todo])
        a, b = both["B shown tiles that are right"], both["A right tile shown (drawn only)"]
        silent = both["C nothing shown (absent)"]
        out["M46"] = {**both, "marks": {
            "A shown tiles right, 10 points higher": mark(a, round((plain_precision or 0) + 0.10, 3)),
            "B right tile shown, at most 10 points lower": mark(b, round(plain["A right tile shown (drawn only)"] - 0.10, 3)),
            "C silence not lower": mark(silent, plain["C nothing shown (absent)"])}}

    # M42: the legend as the example
    name, legend = legend_arm("name", key, work, answers), legend_arm("legend", key, work, answers)
    out["M42"] = {"name": name, "legend": legend, "inconclusive": legend["right pairs"] < 20,
                  "marks": {"A F1 at least 10 points higher": mark(round(legend["f1"] - name["f1"], 3), 0.10),
                            "B recall": mark(legend["recall"], 0.60), "C precision": mark(legend["precision"], 0.50)}}
    if args.out:
        args.out.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    brief = {k: {a: b for a, b in v.items() if a not in ("queries",)} for k, v in out.items()}
    for arm in ("name", "legend"):
        brief["M42"][arm] = {a: b for a, b in out["M42"][arm].items() if a != "per symbol"}
    print(json.dumps(brief, indent=1))


if __name__ == "__main__":
    main()
