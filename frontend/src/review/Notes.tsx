import type { Evidence, NoteRef, SheetView } from "./types";
import { t } from "../i18n";

const RESULT: Record<string, string> = {
  agrees: "meets", contradicts: "does not meet",
};

/** What the written notes of the drawing set say about a requirement. It points a reviewer to a place; it decides nothing. */
export function Notes({ evidence, sheets, onShow, onUse, picked }: {
  evidence: Evidence; sheets: SheetView[]; onShow: (n: NoteRef) => void; onUse?: (n: NoteRef) => void; picked?: NoteRef | null;
}) {
  const chosen = evidence.chosen;
  const others = (evidence.candidates ?? []).filter((c) => !chosen || c.text !== chosen.text || c.sheet !== chosen.sheet);
  const sheetName = (id: string) => {
    const found = sheets.find((s) => s.id === id);
    return found ? t("Sheet {n}", { n: found.index + 1 }) : t("A sheet");
  };
  const card = (n: NoteRef, key: string) => {
    const canShow = !!n.box && sheets.some((s) => s.id === n.sheet && s.affine);
    return (
      <li key={key} className={picked && picked.text === n.text && picked.sheet === n.sheet ? "is-picked" : ""}>
        <span>{n.text}</span>
        <small>{sheetName(n.sheet)}
          {canShow && <button className="link" onClick={() => onShow(n)}>{t("Show on the drawing")}</button>}
          {onUse && <button className="link" onClick={() => { onUse(n); if (canShow) onShow(n); }}>{t("Use as my evidence")}</button>}</small>
      </li>
    );
  };
  if (!chosen && !others.length) return <p className="muted">{t("No written note on the drawings was found for this requirement.")}</p>;
  return (
    <div className="notes-found">
      {chosen && (
        <>
          <h4>{t("A note that seems to be about this")}</h4>
          <ul className="facts">{card(chosen, "chosen")}</ul>
          {evidence.checks?.map((c, i) => c.stated && (
            <p key={i} className="where">{t("The note has the figure {stated}; the limit is {required}. Check first that both are about the same thing. Only if they are, the figure {result} the limit.",
              { stated: c.stated, required: c.required, result: t(RESULT[c.result] ?? c.result) })}</p>
          ))}
          <p className="muted small">{t("Found by search and picked by the model. It is not a finding: read it on the sheet.")}</p>
        </>
      )}
      {others.length > 0 && (
        <details open={!chosen}>
          <summary>{chosen ? t("Other notes that came close") : t("Closest notes on the drawings, found by search only")} ({others.length})</summary>
          <ul className="facts">{others.map((n, i) => card(n, String(i)))}</ul>
        </details>
      )}
    </div>
  );
}
