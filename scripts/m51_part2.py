"""Part 2 of the Moroccan test (docs/progress/M51): 20 clauses of the accessibility guide that hold a number with a unit,
drawn with seed 20261130, read by the app with the local model and all its checks on a synthetic French metric plan. Nothing
is judged here: the drafted rules, their notes and their worked cases are written out to be read.

    python scripts/m51_part2.py reports/m51
"""

from __future__ import annotations

import json
import random
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reviewpulse.app import interpret, service  # noqa: E402
from reviewpulse.app.jobs import JobRunner  # noqa: E402
from reviewpulse.app.store import Store  # noqa: E402
from reviewpulse.synth.make_plan import make_plan  # noqa: E402

NUMBER_UNIT = re.compile(r"\d+(?:[.,]\s?\d+)?\s*(?:mm|cm|m²|m2|m\b|%)")


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/m51")
    out.mkdir(parents=True, exist_ok=True)
    document = ROOT / "data/real_docs/morocco/ACC.pdf"
    client = service.default_llm()
    if client is None:
        raise SystemExit("the local model is not reachable: start Ollama")
    store = Store(out / "part2_data")
    jobs = JobRunner(store, 1)
    done_file = out / "part2.json"
    done = json.loads(done_file.read_text(encoding="utf-8")) if done_file.is_file() else {}
    try:
        project = next(iter(store.list()), None)
        if project is None or not (store.run_dir(project.id) / "view.json").exists():
            project = store.create("M51 part 2")
            made = make_plan(out / "part2_plan", seed=12, errors=("metric_door_narrow",), png=False, name="plan_fr")
            plan = Path(made["pdf"])
            store.put_input(store.get(project.id), "plan", plan.name, plan.read_bytes())
            rec = jobs.submit(project.id, "analyse", lambda job: service.analyse(store, project.id, job))
            while jobs.get(project.id, rec["id"])["status"] not in ("done", "failed"):
                time.sleep(1)
            store.put_input(store.get(project.id), "requirements", document.name, document.read_bytes())
        clauses = interpret.document(store, project.id)["clauses"]
        numbered = [c for c in clauses if NUMBER_UNIT.search(c["text"])]
        taken = random.Random("20261130:ACC:part2").sample(numbered, min(20, len(numbered)))
        print(len(numbered), "clauses hold a number with a unit;", len(taken), "drawn", flush=True)
        for k, c in enumerate(taken, 1):
            if c["id"] in done:
                continue
            began = time.time()
            try:
                got = interpret.interpret_clause(store, project.id, c["id"], service.default_llm)
                entry = {"text": c["text"], "status": got["status"], "arm": got.get("arm"), "reason": got.get("reason"),
                         "plain": got.get("plain"), "readback": got.get("readback"), "program": got.get("program")}
                if got["status"] == "DRAFTED":
                    entry["worked_cases"] = interpret.worked_cases(store, project.id, c["id"])
            except Exception as e:  # noqa: BLE001 - one failed clause is recorded; the others go on
                entry = {"text": c["text"], "error": f"{type(e).__name__}: {e}"[:300]}
            entry["seconds"] = round(time.time() - began)
            done[c["id"]] = entry
            done_file.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"{k} of {len(taken)}: {entry.get('status', 'error')} in {entry['seconds']} s", flush=True)
    finally:
        jobs.shutdown()


if __name__ == "__main__":
    main()
