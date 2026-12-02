import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, type Project, type User } from "../api";
import { t, tn } from "../i18n";
import { stage, type Lane } from "../stage";
import { Field, Problem, Spinner, when } from "../ui";
import { AboutFields, type Details } from "./About";

interface Mine {
  project: string; project_name: string; key: string; n: number; citation: string; wording: string; due: string | null; by: string;
}
export interface Figures {
  requirements: number; settled: number; later: number; comments: number; to_review: number; unresolved: number;
  signed: number; to_sign: number; score: number | null;
}

const lanes = (): { key: Lane; title: string; empty: string }[] => [
  { key: "review", title: t("Ready for you"), empty: t("Nothing is waiting for your review.") },
  { key: "working", title: t("Being read"), empty: t("No files are being read.") },
  { key: "waiting", title: t("Missing something"), empty: t("No submission is missing a file.") },
];

/** How far a review has come. Progress of the review, never a judgement of the plans. */
export function Readiness({ f }: { f: Figures }) {
  if (f.score === null) return <span className="readiness none">{t("No requirements yet")}</span>;
  const count = t("{settled} of {total} requirements", { settled: f.settled, total: f.requirements });
  return (
    <span className="readiness">
      <span className="ring" style={{ ["--share" as string]: f.score }} aria-hidden="true" />
      <span><strong>{t("{score}% reviewed", { score: f.score })}</strong><small>{count}</small></span>
    </span>
  );
}

export function MyWork({ user }: { user: User }) {
  const [projects, setProjects] = useState<Project[] | null>(null);
  const [figures, setFigures] = useState<Record<string, Figures>>({});
  const [problem, setProblem] = useState("");
  const [name, setName] = useState("");
  const [about, setAbout] = useState<Details>({ occupancy: "", location: "", base_pack: "" });
  const [opening, setOpening] = useState(false);
  const [search, setSearch] = useState("");
  const [mine, setMine] = useState<Mine[]>([]);
  useEffect(() => { api<Mine[]>("/api/my-items").then(setMine).catch(() => setMine([])); }, []);
  const navigate = useNavigate();

  const load = useCallback(() => api<Project[]>("/api/projects")
    .then((p) => { setProjects(p); setProblem(""); }).catch((e: Error) => setProblem(e.message)), []);
  useEffect(() => { load(); }, [load]);
  const busy = !!projects?.some((p) => p.active_jobs.length);
  useEffect(() => {
    if (!busy) return;
    const timer = setInterval(load, 3000);
    return () => clearInterval(timer);
  }, [busy, load]);
  // the figures come after the list, which must not wait for them; asked again when a reading ends
  useEffect(() => { api<Record<string, Figures>>("/api/overview").then(setFigures).catch(() => {}); }, [busy, projects?.length]);

  async function create(e: FormEvent) {
    e.preventDefault();
    try {
      const p = await api<Project>("/api/projects",
        { method: "POST", json: { name, ...about, base_pack: about.base_pack || null } });
      navigate(`/submissions/${p.id}`);
    } catch (err) { setProblem((err as Error).message); }
  }

  const shown = (projects ?? []).filter((p) => p.name.toLowerCase().includes(search.trim().toLowerCase()));
  const all = Object.values(figures);
  const sum = (key: "to_review" | "unresolved" | "settled" | "requirements") => all.reduce((n, f) => n + f[key], 0);
  const ready = (projects ?? []).filter((p) => stage(p).lane === "review").length;
  return (
    <>
      <header className="pagehead">
        <div>
          <h1>{t("My work")}</h1>
          <p className="muted">{t("Hello {name}. These are your office's submissions.", { name: user.name.split(" ")[0] })}</p>
        </div>
        <button className="primary" onClick={() => setOpening((o) => !o)} aria-expanded={opening}>{t("New submission")}</button>
      </header>
      {opening && (
        <form className="card inline" onSubmit={create}>
          <Field label={t("Name of the submission")} hint={t("For example the address and the permit number.")}>
            <input autoFocus required maxLength={140} value={name} onChange={(e) => setName(e.target.value)} />
          </Field>
          <AboutFields value={about} onChange={setAbout} />
          <button className="primary">{t("Open it")}</button>
        </form>
      )}
      <Problem text={problem} />
      {!projects && !problem && <Spinner label={t("Loading submissions")} />}
      {projects && projects.length === 0 && (
        <section className="empty welcome">
          <h2>{t("No submissions yet")}</h2>
          <p>{t("Open a new submission, then add the plan set and the code or checklist it is reviewed against.")}</p>
          <ol className="steps3">
            <li><b>1</b><span><strong>{t("Add the plan set")}</strong>{t("A vector PDF or DXF reads best.")}</span></li>
            <li><b>2</b><span><strong>{t("Add the requirements")}</strong>{t("The code, brief or checklist it is reviewed against.")}</span></li>
            <li><b>3</b><span><strong>{t("Review at the desk")}</strong>{t("Approve checks, decide findings, sign off.")}</span></li>
          </ol>
        </section>
      )}
      {projects && projects.length > 0 && (
        <div className="tiles">
          <div><span>{t("Ready for you")}</span><strong>{ready}<em>/{projects.length}</em></strong>
            <small>{t("submissions with their files read")}</small></div>
          <div><span>{t("Requirements settled")}</span><strong>{sum("settled")}<em>/{sum("requirements")}</em></strong>
            <small>{t("by a reviewer or an approved check")}</small></div>
          <div className={sum("to_review") ? "attention" : ""}><span>{t("Findings to decide")}</span>
            <strong>{sum("to_review")}</strong><small>{t("proposed, not yet accepted or dismissed")}</small></div>
          <div><span>{t("Open comments")}</span><strong>{sum("unresolved")}</strong><small>{t("not yet marked resolved")}</small></div>
        </div>
      )}
      {mine.length > 0 && (
        <section className="lane review assigned">
          <h2>{t("Comments assigned to you")} <span className="count">{mine.length}</span></h2>
          <ul className="queue">
            {mine.map((m) => (
              <li key={`${m.project}/${m.key}`}>
                <Link to={`/submissions/${m.project}/review`}>
                  <span className="title"><span className="words">{m.wording}</span>
                    <small>{t("{project}, comment {n}, {citation}", { project: m.project_name, n: m.n, citation: m.citation })}</small></span>
                  <span className="chip review">{m.due ? t("Due {date}", { date: m.due }) : t("No due date")}</span>
                  <span className="next">{t("Assigned by {name}", { name: m.by })}</span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
      {projects && projects.length > 0 && (
        <>
          <input className="search" type="search" placeholder={t("Find a submission")} aria-label={t("Find a submission")}
            value={search} onChange={(e) => setSearch(e.target.value)} />
          {lanes().map((lane) => {
            const rows = shown.filter((p) => stage(p).lane === lane.key);
            return (
              <section key={lane.key} className={`lane ${lane.key}`}>
                <h2>{lane.title} <span className="count">{rows.length}</span></h2>
                {rows.length === 0 ? <p className="muted small">{lane.empty}</p> : (
                  <ul className="queue board">
                    {rows.map((p) => {
                      const s = stage(p);
                      const f = figures[p.id];
                      return (
                        <li key={p.id}>
                          <Link to={`/submissions/${p.id}`}>
                            <span className="title">{p.name}<small>{p.plan ?? t("no drawings yet")}</small></span>
                            {f ? <Readiness f={f} /> : <span />}
                            <span className="next">
                              {f && f.to_review > 0 && <b>{tn(f.to_review, "{n} finding to decide", "{n} findings to decide")}</b>}
                              {s.next}
                            </span>
                            <span className={`chip ${lane.key}`}>{s.label}</span>
                            <time dateTime={p.updated}>{when(p.updated)}</time>
                          </Link>
                        </li>
                      );
                    })}
                  </ul>
                )}
              </section>
            );
          })}
          <p className="muted small footnote">{t("Review progress counts the requirements a reviewer settled or an approved check covers. It says nothing about whether the plans comply.")}</p>
        </>
      )}
    </>
  );
}
