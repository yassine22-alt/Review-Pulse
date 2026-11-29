import { useEffect, useState } from "react";
import type { ItemActions } from "./Findings";
import type { Item } from "./types";

export interface Answer {
  statements: { text: string; quote: string; source: { id: string; kind: string; label: string } }[];
  held_back: number; disagrees: boolean; said: string;
}

/** Ask about one finding. Every sentence shown carries the words it rests on; the assistant cannot change the finding. */
export function Assistant({ item, actions }: { item: Item; actions: ItemActions }) {
  const [question, setQuestion] = useState("");
  const [objects, setObjects] = useState(false);
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  useEffect(() => { setAnswer(null); setQuestion(""); setObjects(false); setProblem(""); }, [item.key]);
  return (
    <details className="assistant">
      <summary>Ask about this finding</summary>
      <form className="why" onSubmit={async (e) => {
        e.preventDefault();
        setBusy(true);
        setProblem("");
        try { setAnswer(await actions.ask(item, question, objects)); } catch (x) { setProblem((x as Error).message); }
        setBusy(false);
      }}>
        <label>Your question
          <small className="muted">Answered only from this finding, its requirement and notes on the drawings. It cannot change the finding.</small>
          <input required maxLength={600} value={question} onChange={(e) => setQuestion(e.target.value)} /></label>
        <label className="check"><input type="checkbox" checked={objects} onChange={(e) => setObjects(e.target.checked)} />
          I think this finding is wrong: keep my words as a note for the reviewer</label>
        <div className="row"><button className="primary" disabled={busy || !question.trim()}>{busy ? "Reading the records" : "Ask"}</button></div>
      </form>
      {problem && <p className="notice-line" role="alert">{problem}</p>}
      {answer && (
        <div className="answer" role="status">
          {answer.said && <p>{answer.said}</p>}
          <ul className="facts">
            {answer.statements.map((s, i) => (
              <li key={i}><span>{s.text}</span><small>{s.source.label}: “{s.quote}”</small></li>
            ))}
          </ul>
          {answer.held_back > 0 && <p className="muted small">{answer.held_back} sentence{answer.held_back === 1 ? " was" : "s were"} held
            back because the records did not support {answer.held_back === 1 ? "it" : "them"}.</p>}
        </div>
      )}
      {(item.objections?.length ?? 0) > 0 && (
        <>
          <h4>Notes for the reviewer</h4>
          <ul className="facts">{item.objections!.map((o, i) => <li key={i}><span>{o.text}</span><small>{o.by}</small></li>)}</ul>
        </>
      )}
    </details>
  );
}
