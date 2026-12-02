# ReviewPulse

![ReviewPulse](docs/brand/reviewpulse-mark.svg)

**Reviews plans against the requirements that apply to them, and shows its evidence.**

The interface is in French with an English switch. The product does not know or certify Moroccan law, and its measured results come from English
language drawing sets and documents ([the first run on Moroccan documents](docs/progress/M51_moroccan_documents_plan.md) missed its marks).

An architect, engineer or reviewer gives ReviewPulse a plan (a vector PDF, DXF, DWG, SVG or a supported scan) and the documents
that set the requirements (a building code, a brief, a client specification, in PDF, Word, Markdown or text). ReviewPulse reads
both, proposes the checks, lets a person approve them, runs them, and reports every finding on the drawing itself, with the measured
value, the limit and the clause it comes from. A finding it cannot support is reported as "cannot be determined", never guessed.

## How it works, in three steps

1. **Read the plan.** Scale, walls, doors, windows, stairs and rooms are found from the drawing, and each is marked with how
   sure the tool is. Text drawn as outlines is read by OCR.
2. **Read the requirements.** The document is split into its clauses (numbered, lettered, in tables, or plain paragraphs). A
   language model proposes one checkable rule per clause. A set of programs then tests the rule against the sentence (the numbers,
   the direction of the limit, what is measured) and rejects what does not match. A person approves each rule before it runs.
3. **Check and report.** Approved rules run with no model, on the facts found in the plan. The report shows each result on the
   plan, with a coverage page that accounts for every clause: checked, not checkable from a plan (and why), or waiting for a person.

## What can be trusted today

See **[docs/SCOPE.md](docs/SCOPE.md)**: what ReviewPulse does well, what it does with caveats, and what it does not do yet, each
backed by a measurement. You can check the plan reading yourself on real drawings: `python scripts/review_pack.py` writes a report
a reviewer can open in a browser (see [docs/RUNBOOK.md](docs/RUNBOOK.md)).

## Where to start

| If you want to | Read |
| --- | --- |
| **understand the research and reasoning behind each design choice** | **[docs/RESEARCH_AND_DESIGN.md](docs/RESEARCH_AND_DESIGN.md)** |
| read the definitions, the properties, the algorithms and how the results are measured | [docs/METHOD.md](docs/METHOD.md) |
| install it and see it work | [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md) |
| watch the demonstration, change it or record it again | [docs/demo/](docs/demo/README.md) |
| know what it covers and what it does not | [docs/SCOPE.md](docs/SCOPE.md) |
| run the commands yourself | [docs/RUNBOOK.md](docs/RUNBOOK.md) |
| understand how rules are written and checked | [docs/regulation_interpreter.md](docs/regulation_interpreter.md) |
| see what was measured and why decisions were taken | [docs/progress/](docs/progress/) and [docs/DECISIONS.md](docs/DECISIONS.md) |
| work on the code | [docs/rule_interpreter_handoff.md](docs/rule_interpreter_handoff.md) |

## Repository map

```text
src/reviewpulse/   the Python package (plan reading, rule interpreter, web app, checks)
tests/             automated tests
docs/              guides, scope, design decisions and measured results
scripts/           evaluation and maintenance commands
schemas/           data contracts (generated from the code)
data/              mappings; local data and models (real drawings and documents used for testing are never committed)
legacy/            an archived earlier prototype, kept for reference
```

Install and run everything from the repository root.

## Quickstart: the web app

```
pip install -e ".[app]"                  # the web service
cd frontend && npm ci && npm run build   # the web pages (needs Node 22)
cd ..
ollama pull qwen2.5:7b                   # optional: the local model that drafts rules from the requirements
rp create-admin                          # once: your office and the first account (there is no default account)
rp serve                                 # http://127.0.0.1:8000  (projects stored in data/app)
```

or, with Docker (the app and the drafting model in two containers):

```
docker compose up --build        # http://localhost:8000 ; first start downloads qwen2.5:7b (~4.7 GB)
docker compose exec app rp create-admin --data /data
```

The app has accounts, roles and a review desk; see
[docs/progress/M28_product_app_foundation.md](docs/progress/M28_product_app_foundation.md) for its screens, security design and
limits. I have not built or run the Docker image since adding them.

**The older single user pages** run with `rp serve --no-accounts` (this machine only). They still hold some things the new app
does not: confirming single rooms and doors on the drawing, and dismissing findings. In those pages: create a project, drop the plan (PDF, DXF, SVG, PNG/JPG scan) and the source documents to
review (PDF, scanned PDF or photo of a page, Word, Excel or csv checklist, web page, Markdown, text). New projects do not apply a built-in rule pack by default: the
user-supplied documents define the review criteria. The Requirements tab reads clauses into checked
interpretations; a reviewer approves or rejects each interpretation before it runs. Built-in packs remain
available as an explicit optional choice. The Results tab shows the plan with each finding drawn on it,
filters by verdict and severity, and lets the reviewer confirm or reject detected elements and dismiss
findings with a reason; every change re-runs the check. Annotated PDF, HTML, CSV and JSON reports
download from the same page.

`python scripts/demo.py` runs that whole flow through the HTTP API on a generated plan with planted
errors and prints what was found. The API is documented at `/docs` on a running server (with accounts, an administrator only).

## How it works

### Compound regulation interpreter (opt-in)

`rp interpret demo runs/interpreter-demo` runs three compound examples offline. The new
`rp interpret` commands and `/api/interpreter` endpoints support source context, drafting,
independent semantic review, explicit approval, and deterministic checking with evidence traces.
They handle nested conditions, exemptions, quantifiers, aggregates, and filtered routes using the
existing building model. See [the interpreter guide](docs/regulation_interpreter.md) for the workflow,
input contract, tests, and current boundaries. Compound results are separate from the legacy Rules
tab and finding exports while those interfaces are migrated.

```
file ──R1──> sheets.json ──R2/R3──> sheet_<n>.json ──R5-R14──> building_<n>.json ──J1-J7──> findings + report
             (inspect)              (what was drawn)            (what it means)              (what is wrong)
                                                                        ▲
requirement document ──I3──> clauses ──I4──> draft rules ──I5 curator──> approved rule pack
```

| Folder | Role | Plan steps |
|---|---|---|
| `src/reviewpulse/ingest/` | file type and mode, PDF and DXF extraction | R1-R3 |
| `src/reviewpulse/core/` | ids, geometry, drawing-style normalisation, tiers | A1, R14 |
| `src/reviewpulse/annotate/` | text classes, scale, layout, dimensions, schedules | R5-R7, R11, R12 |
| `src/reviewpulse/perception/` | walls, openings, rooms and room graph | R8-R10 |
| `src/reviewpulse/rules/` | rule format, vocabulary, function registry, packs, rule tester | I1, I2, I5, I6 |
| `src/reviewpulse/engine/` | context, verdict policy, traversal / metric / consistency / swing checks | J1-J6 |
| `src/reviewpulse/report/` | annotated PDF, HTML report, CSV, debug images | J7 |
| `src/reviewpulse/eval/` | matching, metrics, oracle attribution, randomised generality test | E1-E4 |
| `src/reviewpulse/synth/` | synthetic plans with exact truth and planted errors | T1 |
| `src/reviewpulse/app/` | web service (FastAPI), background jobs, project store, single-page UI | product |
| `tests/` | unit, golden (end to end), generality | T2, T3 |
| `docs/` | decisions register, example requirement document, progress reports | |

## Install (Windows, PowerShell)

```
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -e ".[dev,draw]"
pytest -q -m "not slow"
rp --help
```

## Use

```
rp check plan.pdf                         # whole pipeline with the starter rule pack
rp check plan.dxf --rules path/to/pack    # another pack
rp check runs/<id> --confirm <element_id> --dismiss <finding_id>:<reason>   # triage, logged in triage.json

rp inspect plan.pdf ; rp extract runs/<id> ; rp build runs/<id> ; rp check runs/<id>   # stage by stage
rp synth out/ --errors topo_exit_via_bath --errors metric_door_narrow           # test plans with truth
rp rules validate ; rp rules test                                                # rule pack checks
rp rules draft requirements.pdf ; rp rules review drafts/<doc>.drafts.yaml --pack <dir>   # LLM drafts, curator approves
rp eval drafting                                                                 # score the LLM on 30 gold clauses
rp eval random --n 60 ; rp eval findings --n 60 ; rp eval scale                  # evaluation reports
```

Outputs land in `runs/<id>/`: `sheet_0.json`, `building_0.json`, `scale_report_0.json`,
`rooms_0.png`, `findings.json`, `findings.csv`, `report.pdf`, `report.html`.

## Rule drafting with a local LLM (free)

Drafting uses an open-source model on your own machine, so nothing leaves it and nothing is billed:

```
winget install Ollama.Ollama        # or the installer from ollama.com
ollama pull qwen2.5:7b              # Apache-2.0, ~4.7 GB, fits a 6 GB GPU
rp rules draft docs/requirements_example.md
```

`--backend claude` switches to the hosted Claude API (needs `pip install -e ".[llm]"` and credentials).

## Scans and photos (raster path, optional)

`rp check plan.png` and scanned PDFs work without extras (rule-based walls, rooms, no OCR). For
the learned wall/door/window model and OCR:

```
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126   # GPU build
pip install -e ".[raster]"
pip install paddlepaddle==3.2.0 -i https://www.paddlepaddle.org.cn/packages/stable/cpu/
python scripts/prepare_cubicasa_seg.py ; python scripts/train_raster_seg.py       # model -> data/models/raster_seg
rp eval raster --n 100 --method all                                                # rules vs model vs fusion
```

Scans are never better than tier T2 (T3 without a readable dimension chain). The model is trained
on CubiCasa5K (CC BY-NC 4.0): non-commercial use only.

## Verdicts are honest

FAIL needs exact geometry (tier T1) or elements a user confirmed; a metric rule on an estimated
scale gives at most WARNING; a rule whose inputs are missing returns NOT_EVALUATED naming them.
Thresholds live in the rule pack and cite a clause of the uploaded document
(`docs/requirements_example.md` is a test fixture until the real regulation is supplied).

## Status

See `docs/progress/` for milestone reports with screenshots and numbers, `NOTES.md` for the
experiment log and `docs/DECISIONS.md` for the decisions register.

CI: `/.github/workflows/reviewpulse-ci.yml` (at the repository root) runs the linter, the fast
tests and `rp doctor` on every push and pull request.
