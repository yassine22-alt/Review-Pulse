import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, type Job, type Project, type User } from "../api";
import { Logo, Problem, Spinner } from "../ui";
import type { Answer } from "./Assistant";
import { Findings, toneOf, type ItemActions } from "./Findings";
import { Requirements, undecided } from "./Requirements";
import { SheetCanvas, type Layer, type Mark } from "./SheetCanvas";
import { LookHerePanel, thing } from "./LookHere";
import { Resubmission } from "./Resubmission";
import { SignOffDrawer } from "./SignOff";
import { noteShape, shapesOf, suggestedShape, type LookHere, type BackCheck, type Clause, type CorrectionList, type Determination, type NoteRef, type Reading, type View } from "./types";
import { LanguageSwitch, t } from "../i18n";

interface Data {
  project: Project; view: View | null; list: CorrectionList;
  clauses: Clause[]; readings: Record<string, Reading>; decisions: Record<string, Determination>; jobs: Job[];
  rounds: BackCheck | null; look: LookHere | null;
}

/** Said wherever the reviewer is, not only in the "What was read" view: without the trained model, much is missed. */
function ReadWarning({ sheets }: { sheets: View["sheets"] }) {
  const without = sheets.filter((s) => s.reader?.kind === "rules").length;
  if (!without) return null;
  return (
    <p className="notice-line" role="note">{without === sheets.length ? t("These drawings were read without the trained drawing model.")
      : t("{n} of {total} sheets were read without the trained drawing model.", { n: without, total: sheets.length })}{" "}
      {t("Checks that count or measure doors and windows can miss many of them. Ask your administrator to install the model and upload the drawings again.")}</p>
  );
}

export function ReviewDesk({ user }: { user: User }) {
  const { id = "" } = useParams();
  const [data, setData] = useState<Data | null>(null);
  const [problem, setProblem] = useState("");
  const [tab, setTab] = useState<"corrections" | "requirements" | "resubmission" | "lookhere" | null>(null);
  const [looking, setLooking] = useState<{ what: string; place: number } | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [opened, setOpened] = useState<Set<string>>(new Set());
  const [sheet, setSheet] = useState(0);
  const [focus, setFocus] = useState(0);
  const [editing, setEditing] = useState(false);
  const [dismissing, setDismissing] = useState(false);
  const [people, setPeople] = useState<string[]>([]);
  useEffect(() => { api<{ name: string }[]>("/api/people").then((p) => setPeople(p.map((x) => x.name))).catch(() => {}); }, []);
  const [layer, setLayer] = useState<Layer>("corrections");
  const [signing, setSigning] = useState(false);
  const [note, setNote] = useState<{ sheet: number; mark: Mark } | null>(null);
  const canDecide = user.roles.includes("reviewer");

  const load = useCallback(async () => {
    const url = `/api/projects/${id}`;
    try {
      // the jobs are asked for first, on their own: asked beside the rest, a job that ended between two answers left the list
      // new and the drawing old, with no job running to make the desk ask again (a correction with no pin on the sheet)
      const jobs = await api<Job[]>(`${url}/jobs`);
      const [project, view, list, doc, readings, decisions, rounds, look] = await Promise.all([
        api<Project>(url),
        api<View>(`${url}/view`).catch(() => null),
        api<CorrectionList>(`${url}/correction-list`),
        api<{ clauses: Clause[] }>(`${url}/document`).catch(() => ({ clauses: [] as Clause[] })),
        api<Record<string, Reading>>(`${url}/interpreted`),
        api<Record<string, Determination>>(`${url}/clause-states`),
        api<BackCheck>(`${url}/back-check`).catch(() => null),
        api<LookHere>(`${url}/look-here`).catch(() => null),
      ]);
      setData({ project, view, list, clauses: doc.clauses, readings, decisions, jobs, rounds, look });
      // a resubmission starts with what was asked last time
      setTab((t) => t ?? (rounds?.available ? "resubmission" : list.items.length ? "corrections" : "requirements"));
    } catch (e) { setProblem((e as Error).message); }
  }, [id]);
  useEffect(() => { load(); }, [load]);

  const running = data?.jobs.filter((j) => j.status === "queued" || j.status === "running") ?? [];
  useEffect(() => {
    if (!running.length) return;
    const t = setInterval(load, 2000);
    return () => clearInterval(t);
  }, [running.length, load]);

  const places = useMemo(() => new Map((data?.list.items ?? []).map((i) =>
    [i.key, shapesOf(i, data!.view)])), [data]);
  const located = useMemo(() => new Set([...places].filter(([, p]) => p.length).map(([k]) => k)), [places]);

  const select = useCallback((key: string | null) => {
    setSelected(key);
    setEditing(false);
    setDismissing(false);
    setNote(null);
    if (!key) return;
    setLayer("corrections");
    setTab("corrections");
    setOpened((o) => new Set(o).add(key));
    const first = places.get(key)?.[0];
    if (first) setSheet((s) => (places.get(key)!.some((p) => p.sheet === s) ? s : first.sheet));
    setFocus((f) => f + 1);
  }, [places]);

  const actions: ItemActions = useMemo(() => {
    const run = async (work: () => Promise<unknown>) => {
      try { await work(); setProblem(""); await load(); } catch (e) { setProblem((e as Error).message); }
    };
    const url = `/api/projects/${id}`;
    return {
      decide: async (item, action, wording, reason) => {
        await run(() => api(`${url}/correction-list/items/${encodeURIComponent(item.key)}`,
          { method: "PUT", json: { action, wording, reason } }));
      },
      follow: (item, change) => run(() => api(`${url}/correction-list/follow-up/${encodeURIComponent(item.key)}`,
        { method: "PUT", json: change })),
      setAside: (item, state, note) => run(() => api(`${url}/clause-states`,
        { method: "PUT", json: { clause: item.clause, state, note } })),
      restore: (clause) => run(() => api(`${url}/clause-states`, { method: "PUT", json: { clause, state: "reset" } })),
      ask: async (item, question, objects) => {
        const got = await api<Answer>(`${url}/assistant`, { method: "POST", json: { key: item.key, question, objects } });
        if (got.disagrees) await load();                 // the note now stands on the item
        return got;
      },
    };
  }, [id, load]);

  useEffect(() => {
    const keys = (e: KeyboardEvent) => {
      if (!data || signing || tab !== "corrections" || e.ctrlKey || e.metaKey || e.altKey) return;
      if ((e.target as Element).closest("input, textarea, select")) return;
      const items = data.list.items;
      const at = items.findIndex((i) => i.key === selected);
      const item = items[at];
      const k = e.key.toLowerCase();
      if (k === "j" || k === "k") {
        const next = items[Math.min(items.length - 1, Math.max(0, at + (k === "j" ? 1 : -1)))];
        if (next) select(next.key);
      } else if (k === "escape") select(null);
      else if (k === "enter" && item && !(e.target as Element).closest("button, a")) setFocus((f) => f + 1);
      else if (item && canDecide && item.review.action === "pending") {
        if (k === "a" && (opened.has(item.key) || !located.has(item.key))) actions.decide(item, "accept");
        else if (k === "d") { e.preventDefault(); setDismissing(true); }
        else if (k === "e") { e.preventDefault(); setEditing(true); }
      }
    };
    window.addEventListener("keydown", keys);
    return () => window.removeEventListener("keydown", keys);
  }, [data, selected, tab, signing, canDecide, opened, located, actions, select]);

  if (!data) {
    return <div className="centre">{problem ? <><Problem text={problem} /><Link to="/">{t("Back to my work")}</Link></>
      : <Spinner label={t("Opening the review desk")} />}</div>;
  }
  const { project, view, list } = data;
  const current = view?.sheets.find((s) => s.index === sheet) ?? view?.sheets[0];
  const marks: Mark[] = list.items.filter((i) => !i.dropped).map((i) => ({
    key: i.key, label: String(i.n ?? ""), tone: toneOf(i),
    shapes: (places.get(i.key) ?? []).filter((p) => p.sheet === current?.index).map((p) => p.shape),
  })).filter((m) => m.shapes.length);
  const total = data.clauses.length;
  const done = total - undecided(data.clauses, data.readings, data.decisions).length;
  const waiting = list.items.filter((i) => i.review.action === "pending").length;
  if (note && note.sheet === current?.index) marks.push(note.mark);
  // the picture search view shows its suggestions alone: they are never drawn among the corrections
  const suggested = (tab === "lookhere" && data.look?.objects?.find((o) => o.what === looking?.what)?.places) || [];
  const hints: Mark[] = suggested.flatMap((p, i) => (current && p.sheet === current.index
    ? [{ key: `hint:${i}`, label: "", tone: "hint", shapes: [suggestedShape(current, p.box)] }] : []));

  function pickPlace(what: string, place: number) {
    setSelected(null);
    setNote(null);
    setLayer("corrections");
    setLooking({ what, place });
    const found = data?.look?.objects?.find((o) => o.what === what)?.places[place];
    if (found) setSheet(found.sheet);
    setFocus((f) => f + 1);
  }

  function showNote(ref: NoteRef) {
    const target = view?.sheets.find((s) => s.id === ref.sheet);
    const shape = target && ref.box ? noteShape(target, ref.box) : null;
    if (!target || !shape) return;
    setSelected(null);
    setLayer("corrections");
    setNote({ sheet: target.index, mark: { key: "note", label: "", tone: "note", shapes: [shape] } });
    setSheet(target.index);
    setFocus((f) => f + 1);
  }

  async function startJob(path: string) {
    try { await api(`/api/projects/${id}/${path}`, { method: "POST" }); setProblem(""); await load(); }
    catch (e) { setProblem((e as Error).message); }
  }

  return (
    <div className="desk">
      <header className="deskbar">
        <Link to={`/submissions/${project.id}`} className="back" aria-label={t("Back to the submission")}><Logo /></Link>
        <div className="what"><strong>{project.name}</strong><small>{project.plan} · {t("round {n}", { n: list.cycle })}</small></div>
        <div className="progressline">
          {total > 0 && <><progress max={total} value={done} />
            <span>{t("{settled} of {total} requirements", { settled: done, total })}{waiting > 0 && `, ${t("{n} comments to review", { n: waiting })}`}</span></>}
        </div>
        <Link to="/">{t("My work")}</Link>
        <LanguageSwitch />
        <button className="primary" onClick={() => setSigning(true)}>{t("Sign off and export")}</button>
      </header>
      <div className="stagearea">
        {current ? (
          <SheetCanvas key={current.index} project={project.id} sheet={current} marks={tab === "lookhere" ? hints : marks}
            selected={tab === "lookhere" ? (looking && suggested[looking.place]?.sheet === current.index ? `hint:${looking.place}` : null)
              : selected ?? (note && note.sheet === current.index ? "note" : null)}
            focus={focus} onSelect={tab === "lookhere" ? () => {} : select} layer={layer} setLayer={setLayer}
            marksLabel={tab === "lookhere" ? t("Suggestions") : undefined}
            caption={tab === "lookhere" && looking && hints.length
              ? t("Picture search suggestion for {thing}. It can be wrong.", { thing: t(thing(looking.what)) }) : undefined} />
        ) : <div className="canvas none"><p>{t("The drawings have not been read yet.")}</p></div>}
        {view && view.sheets.length > 1 && (
          <nav className="filmstrip" aria-label={t("Sheets")}>
            {view.sheets.map((s) => {
              const n = tab === "lookhere" ? suggested.filter((p) => p.sheet === s.index).length
                : list.items.filter((i) => !i.dropped && places.get(i.key)?.some((p) => p.sheet === s.index)).length;
              return (
                <button key={s.index} aria-current={s.index === current?.index} onClick={() => setSheet(s.index)}>
                  <img src={`/api/projects/${project.id}/sheets/${s.index}/backdrop.png`} alt="" loading="lazy" />
                  <span>{t("Sheet {n}", { n: s.index + 1 })}</span>{n > 0 && <b className={tab === "lookhere" ? "hint" : undefined}>{n}</b>}
                </button>
              );
            })}
          </nav>
        )}
        {running.map((j) => (
          <div className="floating" key={j.id} role="status">
            <progress max={1} value={j.progress} /><span>{j.message || t("Working")}</span>
          </div>
        ))}
      </div>
      <aside className="inspector">
        <div className="tabs" role="tablist">
          <button role="tab" aria-selected={tab === "corrections"} onClick={() => setTab("corrections")}>
            {t("Corrections")} <span className="count">{list.items.length}</span></button>
          <button role="tab" aria-selected={tab === "requirements"} onClick={() => setTab("requirements")}>
            {t("Requirements")} <span className="count">{data.clauses.length}</span></button>
          {data.rounds?.available && (
            <button role="tab" aria-selected={tab === "resubmission"} onClick={() => setTab("resubmission")}>
              {t("Resubmission")} <span className="count">{data.rounds.comments}</span></button>
          )}
          {data.look?.available && (
            <button role="tab" aria-selected={tab === "lookhere"} onClick={() => setTab("lookhere")}>{t("Look here")}</button>
          )}
        </div>
        <div className="scroll">
          <Problem text={problem} />
          <ReadWarning sheets={view?.sheets ?? []} />
          {tab === "lookhere" && data.look?.available ? (
            <LookHerePanel data={data.look} object={looking?.what ?? null} place={looking?.place ?? 0} pick={pickPlace} />
          ) : tab === "resubmission" && data.rounds?.available ? (
            <Resubmission data={data.rounds} sheets={view?.sheets ?? []} onShow={showNote} canDecide={canDecide}
              busy={running.length > 0} compare={() => startJob("back-check")} />
          ) : tab === "corrections" ? (
            <Findings view={view} list={list} located={located} selected={selected} opened={opened} canDecide={canDecide}
              people={people} dismissing={dismissing} setDismissing={setDismissing} editing={editing} setEditing={setEditing} onSelect={(k) => select(selected === k ? null : k)}
              onZoom={() => selected && select(selected)} actions={actions} />
          ) : (
            <Requirements sheets={view?.sheets ?? []} viewing={current} onShowNote={showNote} project={project} clauses={data.clauses}
              readings={data.readings} decisions={data.decisions} canDecide={canDecide} busy={running.length > 0} reload={load}
              onError={setProblem} startJob={startJob} />
          )}
        </div>
        {tab === "corrections" && list.items.length > 0 && (
          <footer className="keys"><kbd>J</kbd><kbd>K</kbd> {t("move")} <kbd>Enter</kbd> {t("zoom")} <kbd>A</kbd> {t("accept")} <kbd>E</kbd> {t("edit")}
            <kbd>D</kbd> {t("dismiss")} <kbd>Esc</kbd> {t("whole sheet")}</footer>
        )}
      </aside>
      {signing && <SignOffDrawer project={project.id} list={list} canSign={canDecide} close={() => setSigning(false)} reload={load} />}
    </div>
  );
}
