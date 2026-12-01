"""Two rounds through the app on made up drawing pairs with known repairs: the test of docs/progress/M57. No model.

    python scripts/m57_recheck_eval.py reports/m57 [--pairs 40]

The truth comes from the planted errors only: a comment of a check is "left" when an error kept in the revision is expected
to raise that check, and "repaired" when a removed error was expected to raise it and nothing kept or added is."""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIRST_SEED = 3000
# the planted errors that can stand on one plan together: no exit at all removes what the others are about, and two others
# use the same room as one already here
POOL = ("topo_exit_via_bath", "topo_garage_bedroom", "metric_door_narrow", "metric_corridor_pinch", "metric_room_small",
        "metric_window_small", "metric_travel_far", "metric_escape_window", "cons_chain_off", "cons_written_vs_drawn",
        "cons_schedule_width", "cons_area_text", "comp_unlabelled_room", "comp_tag_missing", "comp_door_untagged",
        "coord_swing_overlap", "comp_title_incomplete")


def one(job) -> dict:
    n, out = job
    sys.path.insert(0, str(ROOT / "src"))
    from fastapi.testclient import TestClient

    from reviewpulse.app.api import create_app
    from reviewpulse.backcheck import back_check
    from reviewpulse.backcheck.comments import from_dict
    from reviewpulse.synth.make_plan import ERRORS, make_plan

    seed = FIRST_SEED + n
    rng = random.Random(seed)
    first = rng.sample(POOL, rng.randint(3, 8))
    kept = rng.sample(first, rng.randint(0, len(first) - 1))
    added = [rng.choice([e for e in POOL if e not in first])] if rng.random() < 0.5 else []
    where = Path(out) / f"pair_{n:02d}"
    try:
        v1 = make_plan(where / "v1", seed=seed, errors=tuple(first), png=False, name="plan_v1")
        v2 = make_plan(where / "v2", seed=seed, errors=tuple(kept + added), png=False, name="plan_v2")
    except Exception as e:  # noqa: BLE001 - a combination the generator cannot draw is recorded, not hidden
        return {"pair": n, "not drawn": f"{type(e).__name__}: {e}"[:200], "first": first, "kept": kept, "added": added}

    def wait(c, pid, job):
        while True:
            rec = c.get(f"/api/projects/{pid}/jobs/{job['id']}").json()
            if rec["status"] in ("done", "failed"):
                assert rec["status"] == "done", rec.get("error")
                return
            time.sleep(0.2)

    requirements = ROOT / "docs/requirements_example_fr.md"
    with TestClient(create_app(where / "data", llm=lambda: None, workers=1, auth=False)) as c:
        pid = c.post("/api/projects", json={"name": f"pair {n}", "curator": "t", "base_pack": "starter"}).json()["id"]
        for kind, path in (("plan", Path(v1["pdf"])), ("requirements", requirements)):
            with open(path, "rb") as f:
                wait(c, pid, c.post(f"/api/projects/{pid}/{kind}", files={"file": (path.name, f)}).json())
        listed = c.get(f"/api/projects/{pid}/correction-list").json()
        for item in listed["items"]:
            assert c.put(f"/api/projects/{pid}/correction-list/items/{item['key']}",
                         json={"action": "accept", "reviewer": "t"}).status_code == 200
        with open(v2["pdf"], "rb") as f:
            wait(c, pid, c.post(f"/api/projects/{pid}/plan", files={"file": ("plan_v2.pdf", f)}).json())
        wait(c, pid, c.post(f"/api/projects/{pid}/back-check").json())
        new = c.get(f"/api/projects/{pid}/back-check").json()
    kept_comments = json.loads(next((where / "data").rglob("comments.json")).read_text(encoding="utf-8"))["comments"]
    # the earlier way on the same two files and comments: each comment read as text
    old = back_check(v1["pdf"], v2["pdf"], [from_dict(d, k) for k, d in enumerate(kept_comments)])
    old_status = {v.comment.id: v.status for v in old.verdicts}

    def rules(errors):
        return {rule for e in errors for rule, _, _ in ERRORS[e]}

    left, repaired = rules(kept), rules(set(first) - set(kept)) - rules(kept + added)
    answers = []
    for a in new["answers"]:
        rule = (a["code"] or "").replace("built-in rule", "").strip()
        truth = "left" if rule in left else "repaired" if rule in repaired else "other"
        answers.append({"rule": rule, "truth": truth, "new": a["status"], "old": old_status.get(a["id"]), "reason": a["reason"]})
    return {"pair": n, "first": first, "kept": kept, "added": added, "answers": answers}


def figures(rows: list[dict], way: str) -> dict:
    every = [a for r in rows for a in r.get("answers", [])]
    left = [a for a in every if a["truth"] == "left"]
    repaired = [a for a in every if a["truth"] == "repaired"]
    return {"left": len(left), "repaired": len(repaired), "other": len(every) - len(left) - len(repaired),
            "A left answered resolved": sum(a[way] == "RESOLVED" for a in left),
            "B repaired answered resolved": sum(a[way] == "RESOLVED" for a in repaired),
            "C left answered still open": sum(a[way] in ("NOT ADDRESSED", "CHANGED BUT NOT SETTLED") for a in left),
            "repaired answers": dict(Counter(a[way] for a in repaired)), "left answers": dict(Counter(a[way] for a in left)),
            "other answers": dict(Counter(a[way] for a in every if a["truth"] == "other"))}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--pairs", type=int, default=40)
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    started = time.time()
    rows = []
    with ProcessPoolExecutor(args.workers) as pool:
        for row in pool.map(one, [(n, str(args.out.resolve())) for n in range(args.pairs)]):
            rows.append(row)
            print(f"pair {row['pair']}: {row.get('not drawn') or str(len(row['answers'])) + ' comments'} "
                  f"[{time.time() - started:.0f} s]", flush=True)
    summary = {"pairs": len(rows), "not drawn": sum("not drawn" in r for r in rows), "check run again": figures(rows, "new"),
               "read as text": figures(rows, "old")}
    new = summary["check run again"]
    summary["marks"] = {
        "inconclusive (fewer than 40 left or repaired)": new["left"] < 40 or new["repaired"] < 40,
        "A left answered resolved (needs 0)": new["A left answered resolved"],
        "B share of repaired answered resolved (needs 0.75)":
            round(new["B repaired answered resolved"] / max(1, new["repaired"]), 4),
        "C share of left answered still open (needs 0.90)": round(new["C left answered still open"] / max(1, new["left"]), 4)}
    (args.out / "m57.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
