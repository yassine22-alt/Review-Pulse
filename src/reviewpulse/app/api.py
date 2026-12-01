"""HTTP API and the single-page UI. ``create_app(data_dir)``; ``rp serve`` runs it with uvicorn."""

from __future__ import annotations

import time
from collections.abc import Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, FiniteFloat

from ..interpreter.api import interpreter_router
from . import interpret as interpretation
from . import service
from .jobs import JobRunner
from .store import PLAN_TYPES, REQ_TYPES, Store

STATIC = Path(__file__).parent / "static"
MAX_UPLOAD_MB = 200
LLM_STATUS_TTL_S = 30
DOWNLOADS = {"report.pdf": "application/pdf", "report.html": "text/html", "findings.json": "application/json",
             "findings.csv": "text/csv", "triage.json": "application/json"}


class ReviewSession(BaseModel):
    clause: str
    reviewer: str
    actor_type: str = "human"


class ReviewSave(BaseModel):
    session_id: str
    text: str = Field(default="", max_length=200000)
    input_events: int = Field(default=0, ge=0)
    numeric: dict | None = None


class ReviewPause(BaseModel):
    session_id: str
    paused: bool


class NewProject(BaseModel):
    name: str
    base_pack: str | None = None
    curator: str = ""


class Settings(BaseModel):
    name: str | None = None
    base_pack: str | None = None
    curator: str | None = None
    inventory_reviewed: bool | None = None
    external_consent: bool | None = None
    clear_base_pack: bool = False


class ClauseRef(BaseModel):
    clause: str


class Decision(ClauseRef):
    action: str                       # approve | reject | reset
    reviewer: str = ""
    note: str = ""
    acknowledge: bool = False         # the reviewer read the second reader's notes and approves anyway


class Approve(BaseModel):
    curator: str = ""
    rule_yaml: str | None = None


class Decide(BaseModel):
    curator: str = ""


class ContextLinks(BaseModel):
    links: dict[str, list[str]]


class Triage(BaseModel):
    confirm: list[str] = []
    reject: list[str] = []
    unset: list[str] = []
    dismiss: list[str] = []          # "<finding_id>:<reason>"
    restore: list[str] = []
    recheck: bool = True


class Calibration(BaseModel):
    points: tuple[tuple[FiniteFloat, FiniteFloat], tuple[FiniteFloat, FiniteFloat]]
    metres: FiniteFloat = Field(gt=0)
    source: str = Field(min_length=1, max_length=2000)
    reviewer: str = Field(min_length=1, max_length=200)
    acknowledge: bool = False


def create_app(data_dir: str | Path = "data/app", llm: Callable[[], object | None] | None = None,
               workers: int = 2, fallback: Callable[[], object | None] | None = None) -> FastAPI:
    store = Store(data_dir)
    jobs = JobRunner(store, workers)
    llm = llm or service.default_llm
    fallback = fallback if fallback is not None else service.default_fallback
    @asynccontextmanager
    async def lifespan(_app):
        yield
        jobs.shutdown()

    app = FastAPI(title="ReviewPulse", version="0.1.0", lifespan=lifespan,
                  description="Automated review of architectural plans against requirement documents")
    app.state.store, app.state.jobs = store, jobs
    app.include_router(interpreter_router(llm))

    def project(pid: str):
        try:
            return store.get(pid)
        except KeyError:
            raise HTTPException(404, f"no project {pid}") from None

    def payload(p) -> dict:
        d = dict(p.__dict__)
        d["active_jobs"] = jobs.active(p.id)
        d["analysed"] = (store.run_dir(p.id) / "view.json").exists()
        d["checked"] = (store.run_dir(p.id) / "findings.json").exists()
        d["has_drafts"] = any(store.drafts_dir(p.id).glob("*.drafts.yaml"))
        # what the plan reader looks for, in words: the screens say what a person confirms, from the data
        from ..factgraph.from_building import LOOKED_FOR
        from ..report.coverage import _every

        d["looked_for"] = _every([k + "s" if not k.endswith("s") else k for k in LOOKED_FOR])
        try:
            d["rules"] = service.rules_summary(store, p)
        except ValueError as e:
            d["rules"] = {"error": str(e)}
        return d

    async def read_upload(f: UploadFile) -> bytes:
        data = await f.read()
        if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
            raise HTTPException(413, f"file larger than {MAX_UPLOAD_MB} MB")
        if not data:
            raise HTTPException(400, "empty file")
        return data

    # -- service --------------------------------------------------------------
    llm_cache: dict = {}

    @app.get("/api/health")
    def health():
        # probing the model server takes seconds; the answer is kept for LLM_STATUS_TTL_S
        if time.time() - llm_cache.get("at", 0) > LLM_STATUS_TTL_S:
            llm_cache.update(at=time.time(), status=service.llm_status(llm), hosted=service.llm_status(fallback))
        return {"ok": True, "llm": llm_cache["status"], "hosted": llm_cache["hosted"], "plan_types": sorted(PLAN_TYPES),
                "requirement_types": sorted(REQ_TYPES)}

    @app.get("/api/packs")
    def packs():
        return service.base_packs()

    # -- projects -------------------------------------------------------------
    @app.get("/api/projects")
    def list_projects():
        return [payload(p) for p in store.list()]

    @app.post("/api/projects", status_code=201)
    def create_project(body: NewProject):
        if body.base_pack and body.base_pack not in {p["name"] for p in service.base_packs()}:
            raise HTTPException(400, f"unknown base pack {body.base_pack!r}")
        return payload(store.create(body.name, body.base_pack, body.curator))

    @app.get("/api/projects/{pid}")
    def get_project(pid: str):
        return payload(project(pid))

    @app.patch("/api/projects/{pid}")
    def update_project(pid: str, body: Settings):
        p = project(pid)
        if body.name is not None:
            p.name = body.name.strip() or p.name
        if body.curator is not None:
            p.curator = body.curator.strip()
        if body.inventory_reviewed is not None:
            p.inventory_reviewed = body.inventory_reviewed
        if body.external_consent is not None:
            p.external_consent = body.external_consent
        if body.clear_base_pack:
            p.base_pack = None
        elif body.base_pack is not None:
            if body.base_pack not in {x["name"] for x in service.base_packs()}:
                raise HTTPException(400, f"unknown base pack {body.base_pack!r}")
            p.base_pack = body.base_pack
        return payload(store.save(p))

    @app.delete("/api/projects/{pid}", status_code=204)
    def delete_project(pid: str):
        project(pid)
        store.delete(pid)

    # -- uploads and jobs -------------------------------------------------------

    @app.post("/api/projects/{pid}/calibration", status_code=202)
    def calibrate(pid: str, body: Calibration):
        project(pid)
        try:
            service.validate_calibration(store, pid, body.model_dump())
        except ValueError as error:
            raise HTTPException(409, str(error)) from None
        return jobs.submit(pid, "calibrate", lambda job: service.calibrate(store, pid, body.model_dump(), job))
    @app.post("/api/projects/{pid}/plan", status_code=202)
    async def upload_plan(pid: str, file: UploadFile = File(...)):
        p = project(pid)
        try:
            store.put_input(p, "plan", file.filename or "plan", await read_upload(file))
        except ValueError as e:
            raise HTTPException(400, str(e)) from None
        return jobs.submit(pid, "analyse", lambda job: service.analyse(store, pid, job))

    @app.post("/api/projects/{pid}/requirements", status_code=202)
    async def upload_requirements(pid: str, file: UploadFile = File(...)):
        p = project(pid)
        try:
            store.put_input(p, "requirements", file.filename or "requirements", await read_upload(file))
        except ValueError as e:
            raise HTTPException(400, str(e)) from None
        return jobs.submit(pid, "draft", lambda job: service.draft(store, pid, job, llm))

    @app.post("/api/projects/{pid}/assisted/requirements", status_code=202)
    async def upload_assisted_requirements(pid: str, file: UploadFile = File(...)):
        p = project(pid)
        try:
            store.put_input(p, "requirements", file.filename or "requirements", await read_upload(file))
        except ValueError as e:
            raise HTTPException(400, str(e)) from None
        return jobs.submit(pid, "interpret", lambda job: {"clauses": len(interpretation.document(store, pid)["clauses"]),
                                                          "status": "SOURCE_READY_NO_MODEL_CALLED"})

    @app.post("/api/projects/{pid}/draft", status_code=202)
    def redraft(pid: str):
        p = project(pid)
        if not p.requirements:
            raise HTTPException(400, "upload a requirement document first")
        return jobs.submit(pid, "draft", lambda job: service.draft(store, pid, job, llm))

    @app.post("/api/projects/{pid}/check", status_code=202)
    def run_check(pid: str):
        p = project(pid)
        if not p.plan:
            raise HTTPException(400, "upload a plan first")
        if not (store.run_dir(pid) / "view.json").exists():
            return jobs.submit(pid, "analyse", lambda job: service.analyse(store, pid, job))
        if not service.packs_for(store, p) and not interpretation.approved_programs(store, pid):
            raise HTTPException(409, "No active rules: resolve and approve a rule in Requirements before running the check.")
        return jobs.submit(pid, "check", lambda job: service.check(store, pid, job))

    @app.get("/api/projects/{pid}/jobs")
    def list_jobs(pid: str):
        project(pid)
        return jobs.list(pid)

    @app.get("/api/projects/{pid}/jobs/{jid}")
    def get_job(pid: str, jid: str):
        project(pid)
        try:
            return jobs.get(pid, jid)
        except KeyError:
            raise HTTPException(404, f"no job {jid}") from None

    # -- requirements and the review queue -------------------------------------
    @app.get("/api/projects/{pid}/clauses")
    def get_clauses(pid: str):
        project(pid)
        return service.clauses(store, pid)

    @app.get("/api/projects/{pid}/document")
    def get_document(pid: str):
        project(pid)
        try:
            return interpretation.document(store, pid)
        except ValueError as e:
            raise HTTPException(409, str(e)) from None

    @app.put("/api/projects/{pid}/context-links")
    def put_context_links(pid: str, body: ContextLinks):
        project(pid)
        return {"links": interpretation.set_context_links(store, pid, body.links)}

    @app.get("/api/projects/{pid}/interpreted")
    def get_interpreted(pid: str):
        project(pid)
        return interpretation.load_results(store, pid)

    @app.post("/api/projects/{pid}/interpret/{clause_id:path}")
    def interpret_one(pid: str, clause_id: str):
        project(pid)
        try:
            return interpretation.interpret_clause(store, pid, clause_id, llm, fallback)
        except ValueError as e:
            raise HTTPException(409, str(e)) from None

    @app.post("/api/projects/{pid}/review")
    def review_one(pid: str, body: ClauseRef):
        project(pid)
        try:
            return interpretation.review_clause(store, pid, body.clause, llm)
        except ValueError as e:
            raise HTTPException(409, str(e)) from None

    @app.post("/api/projects/{pid}/decision")
    def decide_one(pid: str, body: Decision):
        project(pid)
        try:
            return interpretation.decide_clause(store, pid, body.clause, body.action, body.reviewer, body.note,
                                                body.acknowledge, llm)
        except ValueError as e:
            raise HTTPException(409, str(e)) from None

    @app.post("/api/projects/{pid}/assisted/interpret/{clause_id:path}")
    def assisted_one(pid: str, clause_id: str):
        project(pid)
        try:
            return interpretation.interpret_clause(store, pid, clause_id, llm, fallback, assisted=True)
        except ValueError as e:
            raise HTTPException(409, str(e)) from None

    @app.post("/api/projects/{pid}/assisted/interpret", status_code=202)
    def assisted_all(pid: str):
        project(pid)
        return jobs.submit(pid, "interpret", lambda job: interpretation.interpret_all(store, pid, job, llm, fallback, assisted=True))

    def review_action(pid, operation, *args):
        project(pid)
        try:
            return operation(store, pid, *args)
        except (ValueError, KeyError) as e:
            raise HTTPException(409, str(e)) from None

    @app.post("/api/projects/{pid}/assisted/session")
    def assisted_start(pid: str, body: ReviewSession):
        from .assisted_review import start
        return review_action(pid, start, body.clause, body.reviewer, body.actor_type)

    @app.post("/api/projects/{pid}/assisted/session/pause")
    def assisted_pause(pid: str, body: ReviewPause):
        from .assisted_review import pause
        return review_action(pid, pause, body.session_id, body.paused)

    @app.post("/api/projects/{pid}/assisted/session/save")
    def assisted_save(pid: str, body: ReviewSave):
        from .assisted_review import save
        return review_action(pid, save, body.session_id, body.text, body.input_events, body.numeric)

    @app.post("/api/projects/{pid}/assisted/approve")
    def assisted_approve(pid: str, body: Decision):
        from .assisted_review import approve
        return review_action(pid, approve, body.clause, body.reviewer, body.acknowledge)

    @app.get("/api/projects/{pid}/assisted/effort")
    def assisted_effort(pid: str):
        from .assisted_review import report
        return review_action(pid, report)

    @app.get("/api/projects/{pid}/coverage")
    def get_coverage(pid: str):
        project(pid)
        try:
            return interpretation.coverage(store, pid)
        except ValueError as e:
            raise HTTPException(409, str(e)) from None

    @app.get("/api/projects/{pid}/coverage.html", include_in_schema=False)
    def get_coverage_html(pid: str):
        from fastapi.responses import HTMLResponse

        from ..report.coverage import render_html

        project(pid)
        try:
            return HTMLResponse(render_html(interpretation.coverage(store, pid)))
        except ValueError as e:
            raise HTTPException(409, str(e)) from None

    @app.post("/api/projects/{pid}/interpret", status_code=202)
    def interpret_everything(pid: str):
        project(pid)
        return jobs.submit(pid, "interpret", lambda job: interpretation.interpret_all(store, pid, job, llm, fallback))

    @app.get("/api/projects/{pid}/drafts")
    def get_drafts(pid: str):
        project(pid)
        return service.drafts(store, pid)

    @app.post("/api/projects/{pid}/drafts/{index}/approve")
    def approve(pid: str, index: int, body: Approve):
        project(pid)
        try:
            return service.approve_draft(store, pid, index, body.curator, body.rule_yaml)
        except KeyError:
            raise HTTPException(404, f"no draft {index}") from None
        except ValueError as e:
            raise HTTPException(400, str(e)) from None

    @app.post("/api/projects/{pid}/drafts/{index}/reject")
    def reject(pid: str, index: int, body: Decide):
        project(pid)
        try:
            return service.reject_draft(store, pid, index, body.curator)
        except KeyError:
            raise HTTPException(404, f"no draft {index}") from None

    @app.post("/api/projects/{pid}/drafts/{index}/reset")
    def reset(pid: str, index: int, body: Decide):
        project(pid)
        try:
            return service.reject_draft(store, pid, index, body.curator, reset=True)
        except KeyError:
            raise HTTPException(404, f"no draft {index}") from None

    # -- results -------------------------------------------------------------------
    @app.get("/api/projects/{pid}/findings")
    def get_findings(pid: str):
        project(pid)
        return service.findings(store, pid)

    @app.get("/api/projects/{pid}/view")
    def get_view(pid: str):
        project(pid)
        f = store.run_dir(pid) / "view.json"
        if not f.exists():
            raise HTTPException(404, "not analysed yet")
        return FileResponse(f, media_type="application/json")

    @app.get("/api/projects/{pid}/sheets/{index}/backdrop.png")
    def backdrop(pid: str, index: int):
        project(pid)
        f = store.run_dir(pid) / f"backdrop_{index}.png"
        if not f.exists():
            raise HTTPException(404, "no such sheet")
        return FileResponse(f, media_type="image/png")

    @app.get("/api/projects/{pid}/sheets/{index}/calibration.png")
    def calibration_image(pid: str, index: int):
        project(pid)
        f = store.run_dir(pid) / f"calibration_{index}.png"
        if not f.exists():
            f = store.run_dir(pid) / f"backdrop_{index}.png"
        if not f.exists():
            raise HTTPException(404, "no source image for scale review")
        return FileResponse(f, media_type="image/png")

    @app.post("/api/projects/{pid}/triage")
    def post_triage(pid: str, body: Triage):
        project(pid)
        try:
            t = service.triage(store, pid, body.confirm, body.reject, body.unset, body.dismiss, body.restore)
        except ValueError as e:
            raise HTTPException(400, str(e)) from None
        job = jobs.submit(pid, "check", lambda job: service.check(store, pid, job)) if body.recheck else None
        return {"triage": t, "job": job}

    @app.get("/api/projects/{pid}/files/{name}")
    def download(pid: str, name: str):
        project(pid)
        if name not in DOWNLOADS:
            raise HTTPException(404, "unknown file")
        f = store.run_dir(pid) / name
        if not f.exists():
            raise HTTPException(404, "not produced yet: run a check")
        # reports open in the browser tab; data files download
        inline = name.endswith((".pdf", ".html"))
        return FileResponse(f, media_type=DOWNLOADS[name], filename=f"{pid}_{name}",
                            content_disposition_type="inline" if inline else "attachment")

    # -- UI ------------------------------------------------------------------------
    @app.exception_handler(Exception)
    async def unexpected(_req, exc):  # pragma: no cover - last-resort JSON error
        return JSONResponse({"detail": f"{type(exc).__name__}: {exc}"}, status_code=500)

    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(STATIC / "index.html")

    return app
