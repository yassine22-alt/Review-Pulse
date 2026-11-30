"""What My work shows about each submission (FR-21): how far its review has come and what is open.

The score is review progress: the share of the document's requirements that a reviewer has settled or an approved check covers.
It says nothing about whether the plans comply, and no verdict is read into it."""

from __future__ import annotations

from . import interpret, service, workflow
from .store import Project, Store

SETTLED = ("shown", "correction", "not_applicable")       # "deferred" is a decision to decide later: it settles nothing


def submission(store: Store, p: Project) -> dict:
    out = {"requirements": 0, "settled": 0, "later": 0, "comments": 0, "to_review": 0, "unresolved": 0, "signed": 0,
           "to_sign": 0, "score": None}
    try:
        clauses = interpret.document(store, p.id)["clauses"]
    except ValueError:
        return out
    readings = interpret.load_results(store, p.id)
    held = workflow.holding(store, p.id, {c["id"]: c["text"] for c in clauses})
    for c in clauses:
        mine = held.get(c["id"])
        if mine and not mine.get("stale"):
            out["settled" if mine["state"] in SETTLED else "later"] += 1
        elif (readings.get(c["id"], {}).get("decision") or {}).get("state") == "approved":
            out["settled"] += 1
    out["requirements"] = len(clauses)
    out["score"] = out["settled"] * 100 // len(clauses) if clauses else None        # rounded down: 100 means every one
    if any(store.run_dir(p.id).glob("building_*.json")):
        try:
            built = service.correction_list(store, p.id)
        except ValueError:
            return out
        items = [i for i in built["items"] if not i["dropped"]]
        out["comments"] = len(items)
        out["to_review"] = sum(i["review"]["action"] == "pending" for i in items)
        out["unresolved"] = sum(not ((i.get("followup") or {}).get("resolved") or {}) for i in items)
        disciplines = built["disciplines"].values()
        out["signed"] = sum(bool(d["signed"]) for d in disciplines)
        out["to_sign"] = len(built["overall"]["unsigned_disciplines"])
    return out


def office(store: Store, projects: list[Project]) -> dict:
    """{project id: its figures}. A submission that cannot be summed up is left out rather than shown with guessed figures."""
    out = {}
    for p in projects:
        try:
            out[p.id] = submission(store, p)
        except (ValueError, KeyError, OSError):
            continue
    return out
