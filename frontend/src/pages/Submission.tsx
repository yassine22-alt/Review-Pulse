import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, type Job, type Project, type User } from "../api";
import { t, tn } from "../i18n";
import { stage } from "../stage";
import { Problem, Spinner, when } from "../ui";
import { AboutFields, type Details } from "./About";
import { Readiness, type Figures } from "./MyWork";

const PLAN_TYPES = ".pdf,.dxf,.dwg,.svg,.png,.jpg,.jpeg,.tif,.tiff";
const REQ_TYPES = ".pdf,.md,.txt,.docx,.xlsx,.xlsm,.csv,.tsv,.html,.htm,.png,.jpg,.jpeg,.tif,.tiff";
const jobName = (kind: string): string => {
  const names: Record<string, string> = {
    analyse: t("Reading the drawings"), draft: t("Reading the requirements"), check: t("Running the checks"),
    interpret: t("Reading each requirement"), backcheck: t("Comparing with the earlier version"),
  };
  return names[kind] ?? kind;
};

export function Submission({ user }: { user: User }) {
  const { id = "" } = useParams();
  const [project, setProject] = useState<Project | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [figures, setFigures] = useState<Figures | null>(null);
  const [problem, setProblem] = useState("");
  const [sending, setSending] = useState("");

  const load = useCallback(async () => {
    try {
      // jobs first: asked beside the project, a job ending between the two answers left the page showing the old state for good
      const j = await api<Job[]>(`/api/projects/${id}/jobs`);
      const p = await api<Project>(`/api/projects/${id}`);
      setProject(p);
      setJobs(j);
    } catch (e) { setProblem((e as Error).message); }
  }, [id]);
  useEffect(() => { load(); }, [load]);
  const running = jobs.filter((j) => j.status === "queued" || j.status === "running");
  useEffect(() => {
    if (!running.length) return;
    const timer = setInterval(load, 2000);
    return () => clearInterval(timer);
  }, [running.length, load]);
  useEffect(() => {
    api<Record<string, Figures>>("/api/overview").then((all) => setFigures(all[id] ?? null)).catch(() => {});
  }, [id, running.length, project?.updated]);

  async function upload(kind: "plan" | "requirements", file: File) {
    const form = new FormData();
    form.append("file", file);
    setSending(kind);
    setProblem("");
    try {
      await api(`/api/projects/${id}/${kind}`, { method: "POST", form });
      await load();
    } catch (e) { setProblem((e as Error).message); }
    setSending("");
  }

  if (!project) return problem ? <Problem text={problem} /> : <Spinner label={t("Opening the submission")} />;
  const s = stage(project);
  // newest first: a failure that a later run of the same job made good is no longer the reviewer's concern
  const failed = jobs.filter((j, i) => j.status === "failed" && !jobs.slice(0, i).some((k) => k.kind === j.kind && k.status === "done"));
  const reviewable = project.analysed && !!project.requirements && running.length === 0;
  const settledAll = !!figures && figures.requirements > 0 && figures.settled === figures.requirements && figures.to_review === 0;
  const signedAll = !!figures && figures.signed > 0 && figures.to_sign === 0;
  const steps = [
    { title: t("Drawings"), done: !!project.plan },
    { title: t("Requirements"), done: !!project.requirements },
    { title: t("Files read"), done: reviewable },
    { title: t("Review"), done: reviewable && settledAll },
    { title: t("Sign off"), done: reviewable && signedAll },
  ];
  const now = steps.findIndex((step) => !step.done);
  return (
    <>
      <p className="crumb"><Link to="/">{t("My work")}</Link></p>
      <header className="pagehead">
        <div>
          <h1>{project.name}</h1>
          <p className="muted">{t("Updated {date}.", { date: when(project.updated) })} {s.next}</p>
        </div>
        <span className={`chip ${s.lane}`}>{s.label}</span>
      </header>
      <ol className="stepper" aria-label={t("Steps of this review")}>
        {steps.map((step, i) => (
          <li key={step.title} className={step.done ? "done" : i === now ? "now" : ""} aria-current={i === now ? "step" : undefined}>
            <b aria-hidden="true">{step.done ? "✓" : i + 1}</b><span>{step.title}</span>
            {step.done && <span className="sr">{t("done")}</span>}
          </li>
        ))}
      </ol>
      <Problem text={problem} />
      <Building project={project} save={async (v) => {
        try {
          await api(`/api/projects/${id}`, { method: "PATCH", json: { occupancy: v.occupancy, location: v.location,
            ...(v.base_pack ? { base_pack: v.base_pack } : { clear_base_pack: true }) } });
          setProblem("");
          await load();
        } catch (e) { setProblem((e as Error).message); }
      }} />
      <div className="grid">
        <Drop title={t("Plan set")} file={project.plan} accept={PLAN_TYPES} sending={sending === "plan"}
          disabled={running.length > 0} help={t("Vector PDF or DXF reads best. Scans are read with less certainty.")}
          onFile={(f) => upload("plan", f)} />
        <Drop title={t("Code or checklist")} file={project.requirements} accept={REQ_TYPES} sending={sending === "requirements"}
          disabled={running.length > 0} help={t("The document this submission is reviewed against.")}
          onFile={(f) => upload("requirements", f)} />
      </div>
      {running.map((j) => (
        <div className="card job" key={j.id} role="status">
          <strong>{jobName(j.kind)}</strong>
          <progress max={1} value={j.progress} />
          <span className="muted small">{j.message || t("Waiting to start")}. {t("Large drawing sets can take many minutes. You can leave this page.")}</span>
        </div>
      ))}
      {failed.length > 0 && running.length === 0 && (
        <Problem text={t("{job} did not finish: {error}", { job: jobName(failed[0].kind), error: failed[0].error ?? "" })} />
      )}
      {reviewable && (
        <section className="card cta">
          <div>
            <h2>{t("Review desk")}</h2>
            <p className="muted">{t("The drawings beside each requirement: approve the checks, then decide each finding.")}</p>
            {figures && (
              <div className="figures">
                <Readiness f={figures} />
                <span className="figure"><strong>{figures.to_review}</strong>
                  <small>{tn(figures.to_review, "finding to decide", "findings to decide")}</small></span>
                {figures.signed + figures.to_sign > 0 && (
                  <span className="figure"><strong>{figures.signed}<em>/{figures.signed + figures.to_sign}</em></strong>
                    <small>{t("disciplines signed")}</small></span>
                )}
              </div>
            )}
          </div>
          <Link className="button primary" to={`/submissions/${project.id}/review`}>{t("Open the review desk")}</Link>
        </section>
      )}
      {reviewable && (
        <section className="card">
          <h2>{t("Correction list")}</h2>
          <p className="muted">{t("It holds the findings of the checks a reviewer has approved. An empty list does not mean the plans comply.")}</p>
          <div className="actions">
            <a className="button" href={`/api/projects/${project.id}/correction-list?format=html`} target="_blank"
              rel="noreferrer">{t("Open the list")}</a>
            <a className="button" href={`/api/projects/${project.id}/correction-list?format=pdf`} target="_blank"
              rel="noreferrer">{t("Marked up drawings")}</a>
            <a className="button" href={`/api/projects/${project.id}/correction-list?format=csv`}>{t("Download as CSV")}</a>
          </div>
          {!user.roles.includes("reviewer") && <p className="muted small">{t("Only a reviewer can approve checks and sign off.")}</p>}
        </section>
      )}
    </>
  );
}

function Building({ project, save }: { project: Project; save: (v: Details) => Promise<void> }) {
  const [editing, setEditing] = useState<Details | null>(null);
  const said = [project.occupancy, project.location,
    project.base_pack && t("with the {name} rule set", { name: project.base_pack })].filter(Boolean);
  if (!editing) {
    return (
      <div className="facts-line">
        <span>{said.length ? said.join(" · ") : t("No building use or location recorded.")}</span>
        <button onClick={() => setEditing({ occupancy: project.occupancy ?? "", location: project.location ?? "",
          base_pack: project.base_pack ?? "" })}>{t("Edit details")}</button>
      </div>
    );
  }
  return (
    <form className="card inline" onSubmit={async (e) => { e.preventDefault(); await save(editing); setEditing(null); }}>
      <AboutFields value={editing} onChange={setEditing} />
      <button className="primary">{t("Save")}</button>
      <button type="button" onClick={() => setEditing(null)}>{t("Cancel")}</button>
    </form>
  );
}

function Drop({ title, file, accept, help, sending, disabled, onFile }: {
  title: string; file: string | null; accept: string; help: string; sending: boolean; disabled: boolean;
  onFile: (f: File) => void;
}) {
  const input = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);
  const take = (f?: File) => { if (f && !disabled && !sending) onFile(f); };
  return (
    <section className={`card drop ${over ? "over" : ""} ${file ? "filled" : ""}`}
      onDragOver={(e) => { e.preventDefault(); setOver(true); }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); take(e.dataTransfer.files[0]); }}>
      <h2>{title}</h2>
      <p className={file ? "filename" : "muted"}>{file ?? t("Nothing uploaded yet. Drop a file here.")}</p>
      <p className="muted small">{help}</p>
      <input ref={input} type="file" accept={accept} hidden
        onChange={(e) => { take(e.target.files?.[0]); e.target.value = ""; }} />
      <button className={file ? "" : "primary"} disabled={disabled || sending}
        onClick={() => {
          if (!file || window.confirm(t("Replacing this file clears the results made from it. Continue?"))) input.current?.click();
        }}>
        {sending ? t("Uploading") : file ? t("Replace file") : t("Choose file")}
      </button>
    </section>
  );
}
