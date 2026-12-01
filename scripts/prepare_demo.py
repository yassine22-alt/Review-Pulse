"""Prepare the demonstration office ahead of time, into data/demo.

    python scripts/prepare_demo.py                  # all submissions
    python scripts/prepare_demo.py --only residence # the five sheet set with known errors (no model needed): a minute
    python scripts/prepare_demo.py --only french    # the small French one: a few minutes with the local model
    python scripts/prepare_demo.py --only austin    # the real US set: reading it and searching ahead takes about 20 minutes
    rp serve --data data/demo                       # then sign in with data/demo/DEMO_LOGIN.txt

The office, the account and the French projects are made up and say so. The five sheet set (scripts/demo_set.py) carries
planted errors on four sheets and none on the third; the built in checks run on it, and its revision is written beside it to
be uploaded during the demonstration. The villa is a generated metric plan with
one planted error, reviewed against the invented French test requirements (docs/requirements_example_fr.md): it is not a real
project and not a regulation. The second submission is a public US sample drawing set and a US checklist, neither committed
to the repository; the "Look here" places are imported from the GPU job of docs/progress/M41 when its folder is given.

Nothing is approved or decided here: that is what the demonstration shows.
"""

from __future__ import annotations

import argparse
import secrets
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from reviewpulse.app import interpret, lookhere, service  # noqa: E402
from reviewpulse.app.auth import Accounts  # noqa: E402
from reviewpulse.app.jobs import JobRunner  # noqa: E402
from reviewpulse.app.store import Store  # noqa: E402
from reviewpulse.synth.make_plan import make_plan  # noqa: E402

OFFICE = "Bureau de contrôle Atlas (démonstration, fictif)"
EMAIL = "salma@atlas.example"
PERSON = "Salma Idrissi (démo)"
FRENCH = "Villa témoin, Rabat (projet fictif)"
RESIDENCE = "Résidence Atlas, Agadir : 5 villas (projet fictif)"
AUSTIN = "Austin sample set (US public sample)"
PLAN = ROOT / "data/real_plans/chief_architect_austin.pdf"
CHECKLIST = ROOT / "data/real_docs/us_stpete_residential_checklist.pdf"
LOOK_PACK = ROOT / "reports/m39/pack"
LOOK_RESULTS = Path.home() / "Downloads/reviewpulse-to-cluster/find_verify"
# requirements of the French document read ahead, so that the worked cases are ready to show
READ_AHEAD = ("Art. 6.1", "Art. 6.4")

started = time.time()


def say(text: str) -> None:
    print(f"[{time.time() - started:6.0f} s] {text}", flush=True)


def finish(jobs: JobRunner, pid: str, rec: dict) -> None:
    last = ""
    while True:
        got = jobs.get(pid, rec["id"])
        if got["status"] in ("done", "failed"):
            break
        if got.get("message") != last:
            last = got.get("message")
            say(f"  {last}")
        time.sleep(2)
    if got["status"] == "failed":
        raise SystemExit(f"{got['kind']} failed: {got.get('error')}")


def submission(store: Store, jobs: JobRunner, org: str, name: str, plan: Path, requirements: Path, use: str, place: str,
               pack: str | None = None):
    existing = next((p for p in store.list() if p.name == name and p.org == org), None)
    if existing and (store.run_dir(existing.id) / "view.json").exists() and existing.requirements:
        say(f"{name}: already prepared")
        return existing.id
    p = existing or store.create(name, pack, PERSON, org, use, place)
    say(f"{name}: reading the drawings")
    store.put_input(store.get(p.id), "plan", plan.name, plan.read_bytes())
    finish(jobs, p.id, jobs.submit(p.id, "analyse", lambda job: service.analyse(store, p.id, job)))
    store.put_input(store.get(p.id), "requirements", requirements.name, requirements.read_bytes())
    finish(jobs, p.id, jobs.submit(p.id, "draft",
                                   lambda job: service.draft(store, p.id, job, service.default_llm, split_only=True)))
    return p.id


def search_ahead(store: Store, pid: str, only: tuple[str, ...] | None = None) -> None:
    ids = [i for i in interpret.searchable_clauses(store, pid) if only is None or i in only]
    for n, clause in enumerate(ids, 1):
        say(f"  searching the drawings for requirement {n} of {len(ids)}")
        interpret.find_parts(store, pid, clause, service.default_llm)


def read_ahead(store: Store, pid: str) -> None:
    done = interpret.load_results(store, pid)
    for clause in READ_AHEAD:
        if clause in done:
            continue
        say(f"  the local model reads {clause}")
        out = interpret.interpret_clause(store, pid, clause, service.default_llm)
        if out["status"] == "DRAFTED":
            say(f"  a second reading of the check for {clause}")
            interpret.review_clause(store, pid, clause, service.default_llm)
        else:
            say(f"  no measured check for {clause}: {out.get('reason', '')[:120]}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=("french", "residence", "austin"))
    ap.add_argument("--data", type=Path, default=ROOT / "data/demo")
    ap.add_argument("--look-results", type=Path, default=LOOK_RESULTS)
    args = ap.parse_args()
    store = Store(args.data)
    accounts = Accounts(args.data / "accounts.sqlite")
    login = args.data / "DEMO_LOGIN.txt"
    if not accounts.has_users():
        password = secrets.token_urlsafe(12)
        accounts.create_organisation(OFFICE, EMAIL, PERSON, password)
        login.write_text(f"Local demonstration account only.\nEmail:    {EMAIL}\nPassword: {password}\n", encoding="utf-8")
    with accounts._db() as db:                                # the demonstration folder holds one organisation
        org = db.execute("SELECT id FROM orgs LIMIT 1").fetchone()["id"]
    model = service.default_llm()
    say("local reading model: " + ("ready" if model is not None else "NOT reachable (start Ollama): rules will not be read"))
    jobs = JobRunner(store, 1)
    try:
        if args.only in (None, "french"):
            made = make_plan(args.data / "inputs" / "french", seed=12, errors=("metric_door_narrow",), png=False,
                             name="villa_temoin")
            pid = submission(store, jobs, org, FRENCH, Path(made["pdf"]), ROOT / "docs/requirements_example_fr.md",
                             "Habitation, un logement", "Rabat (projet fictif)")
            if model is not None:
                read_ahead(store, pid)
                search_ahead(store, pid, READ_AHEAD)
        if args.only in (None, "residence"):
            from demo_set import build

            folder = args.data / "inputs" / "residence"
            build(folder)
            submission(store, jobs, org, RESIDENCE, folder / "residence_atlas_v1.pdf", ROOT / "docs/requirements_example_fr.md",
                       "Habitation, cinq logements", "Agadir (projet fictif)", pack="starter")
        if args.only in (None, "austin"):
            if not PLAN.is_file() or not CHECKLIST.is_file():
                raise SystemExit(f"put the public sample set at {PLAN} and the checklist at {CHECKLIST}")
            pid = submission(store, jobs, org, AUSTIN, PLAN, CHECKLIST, "Residential, one or two homes", "Austin, Texas (sample)")
            if (args.look_results / "answers.jsonl").is_file() and not lookhere.load(store, pid)["available"]:
                say("  importing the picture search places")
                say(f"  {lookhere.attach(store, pid, LOOK_PACK, args.look_results, 'austin', PERSON)}")
            if model is not None:
                search_ahead(store, pid)
    finally:
        jobs.shutdown()
    say("ready. Start it with:  rp serve --data data/demo")
    say(f"sign in with the account in {login}")


if __name__ == "__main__":
    main()
