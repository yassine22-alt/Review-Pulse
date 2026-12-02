import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import type { CorrectionList } from "./types";
import { t } from "../i18n";

const EXPORTS = [
  { format: "html", label: "Correction letter", hint: "Opens in the browser, ready to print", open: true },
  { format: "pdf", label: "Marked up drawings", hint: "PDF with a numbered cloud at each place", open: true },
  { format: "coverage", label: "Review record", hint: "Every requirement, with who decided it and why", open: true },
  { format: "csv", label: "Spreadsheet", hint: "CSV, one line per comment", open: false },
  { format: "bcf", label: "BCF issues", hint: "For design tools that read BCF", open: false },
];

export function SignOffDrawer({ project, list, canSign, close, reload }: {
  project: string; list: CorrectionList; canSign: boolean; close: () => void; reload: () => Promise<void>;
}) {
  const [results, setResults] = useState<string[]>([]);
  const [choice, setChoice] = useState<Record<string, string>>({});
  const [problem, setProblem] = useState("");
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    api<{ signoff_results: string[] }>("/api/reviewer-states").then((s) => setResults(s.signoff_results))
      .catch((e: Error) => setProblem(e.message));
    box.current?.focus();
  }, []);
  const left = list.edit_burden.unreviewed;

  async function sign(discipline: string, result: string) {
    try {
      await api(`/api/projects/${project}/signoffs`, { method: "POST", json: { discipline, result, cycle: list.cycle } });
      await reload();
    } catch (e) { setProblem((e as Error).message); }
  }

  return (
    <div className="scrim" onClick={close}>
      <div className="drawer" role="dialog" aria-modal="true" aria-label={t("Sign off and export")} tabIndex={-1} ref={box}
        onClick={(e) => e.stopPropagation()} onKeyDown={(e) => e.key === "Escape" && close()}>
        <header><h2>{t("Sign off and export")}</h2><button onClick={close}>{t("Close")}</button></header>
        <p className="muted">{t("Review round {n}. Proposed overall result:", { n: list.cycle })} <strong>{t(list.overall.label)}</strong>.</p>
        {problem && <p className="problem" role="alert">{problem}</p>}
        {left > 0 && <p className="notice-line">{t("{n} comments have no decision from you yet. They are exported as proposed.", { n: left })}</p>}
        {list.uncovered_clauses > 0 && (
          <p className="notice-line">{t("{n} requirements are still undecided. No check or reviewer has covered them.", { n: list.uncovered_clauses })}</p>
        )}
        {(list.shown?.length ?? 0) > 0 && <p className="muted">{t("{n} requirements recorded as shown on the plans by a reviewer.", { n: list.shown.length })}</p>}
        <h3>{t("By discipline")}</h3>
        {Object.keys(list.disciplines).length === 0 && <p className="muted">{t("There is nothing to sign yet.")}</p>}
        {Object.entries(list.disciplines).map(([id, d]) => (
          <div className="signrow" key={id}>
            <div><strong>{t(d.label)}</strong>
              <small>{d.signed ? t("Signed \"{result}\" by {name}", { result: t(d.signed.result), name: d.signed.reviewer }) : t("Proposed: {result}", { result: t(d.proposed) })}</small></div>
            {canSign && (
              <>
                <select aria-label={t("Result for {discipline}", { discipline: t(d.label) })} value={choice[id] ?? d.signed?.result ?? d.proposed}
                  onChange={(e) => setChoice({ ...choice, [id]: e.target.value })}>
                  {[...new Set([d.proposed, ...results])].map((r) => <option key={r} value={r}>{t(r)}</option>)}
                </select>
                <button className="primary" onClick={() => sign(id, choice[id] ?? d.signed?.result ?? d.proposed)}>
                  {d.signed ? t("Sign again") : t("Sign")}</button>
              </>
            )}
          </div>
        ))}
        <h3>{t("Export")}</h3>
        <div className="exports">
          {EXPORTS.map((x) => (
            <a key={x.format} href={x.format === "coverage" ? `/api/projects/${project}/coverage.html`
              : `/api/projects/${project}/correction-list?format=${x.format}`}
              {...(x.open ? { target: "_blank", rel: "noreferrer" } : {})}>
              <strong>{t(x.label)}</strong><small>{t(x.hint)}</small>
            </a>
          ))}
        </div>
      </div>
    </div>
  );
}
