import { useEffect, useState } from "react";
import { api } from "../api";

type Answer = "correct_it" | "nothing" | "unsure";
interface Case { id: string; groups: { thing: string; facts: { what: string; value: string }[] }[] }
interface Result { id: string; yours: Answer; check: Answer; agrees: boolean | null }
interface Cases {
  available: boolean; why?: string; required?: boolean; looks_at?: string[]; cases?: Case[];
  answers?: Record<string, Answer>; results?: Result[];
}

const SAY: [Answer, string][] = [["correct_it", "Needs a correction"], ["nothing", "Nothing to correct"], ["unsure", "I can't say"]];
const SAID: Record<Answer, string> = { correct_it: "needs a correction", nothing: "nothing to correct", unsure: "cannot say" };

/** May the check be approved, as far as its cases go. */
export type Judged = "no" | "yes";

/** The reviewer judges made up situations before the check's answers are shown (docs/progress/M50). */
export function WorkedCases({ url, clause, canDecide, judged }: {
  url: string; clause: string; canDecide: boolean; judged: (j: Judged) => void;
}) {
  const [data, setData] = useState<Cases | null>(null);
  const [answers, setAnswers] = useState<Record<string, Answer>>({});
  const [results, setResults] = useState<Result[] | null>(null);
  const [working, setWorking] = useState(false);
  const [problem, setProblem] = useState("");

  useEffect(() => {
    let gone = false;
    api<Cases>(`${url}/cases?clause=${encodeURIComponent(clause)}`)
      .then((c) => { if (gone) return; setData(c); setAnswers(c.answers ?? {}); setResults(c.results ?? null); })
      .catch((e: Error) => { if (!gone) setProblem(e.message); });
    return () => { gone = true; };
  }, [url, clause]);

  const wrong = results?.filter((r) => r.agrees === false).length ?? 0;
  const agreed = results?.filter((r) => r.agrees === true).length ?? 0;
  const ready = data ? !data.available || !data.required || (!!results && wrong === 0 && agreed > 0) : false;
  useEffect(() => { judged(ready ? "yes" : "no"); }, [ready, judged]);

  if (problem) return <p className="problem" role="alert">{problem}</p>;
  if (!data) return <p className="muted" role="status">Making worked cases from this check</p>;
  if (!data.available) return <p className="muted">No worked cases: {data.why}. Read the check with care.</p>;

  const cases = data.cases!;
  const answered = cases.filter((c) => answers[c.id]).length;
  async function compare() {
    setWorking(true);
    try {
      const got = await api<{ results: Result[] }>(`${url}/cases`, { method: "POST", json: { clause, answers } });
      setResults(got.results);
      setProblem("");
    } catch (e) { setProblem((e as Error).message); }
    setWorking(false);
  }

  return (
    <div className="worked">
      <h4>You decide first</h4>
      <p className="muted small">Made up situations, made from the check by a program. Say what the requirement asks for in
        each. The check's answers are shown after yours.{" "}
        {data.required ? "The check can be approved when it agrees with you."
          : `This check needs ${cases.length} cases, more than a reviewer can be asked to judge: they are here to help, and
            approving does not wait for them.`}</p>
      <ol>
        {cases.map((c, i) => {
          const got = results?.find((r) => r.id === c.id);
          const stale = got && got.yours !== answers[c.id];
          return (
            <li key={c.id} className={!got || stale ? "" : got.agrees === false ? "differs" : got.agrees ? "agrees" : ""}>
              <fieldset disabled={!canDecide || working}>
                <legend>Case {i + 1}</legend>
                {c.groups.map((g, k) => (
                  <div key={k} className="given">
                    <b>{g.thing}</b>
                    <dl>{g.facts.map((f) => <div key={f.what}><dt>{f.what}</dt><dd>{f.value}</dd></div>)}</dl>
                  </div>
                ))}
                <div className="say">
                  {SAY.map(([key, label]) => (
                    <label key={key}>
                      <input type="radio" name={`${clause}-${c.id}`} checked={answers[c.id] === key}
                        onChange={() => setAnswers((a) => ({ ...a, [c.id]: key }))} />
                      <span>{label}</span>
                    </label>
                  ))}
                </div>
                {got && !stale && got.agrees !== null && (
                  <p className="verdict">{got.agrees ? "The check agrees." : `The check says: ${SAID[got.check]}.`}</p>
                )}
              </fieldset>
            </li>
          );
        })}
      </ol>
      <div className="looks">
        <b>This check looks only at</b>
        <ul>{data.looks_at!.map((l) => <li key={l}>{l}</li>)}</ul>
        <p className="small">If the requirement also asks about something not listed here, the check does not look at it, and
          the cases cannot show that it is missing.</p>
      </div>
      {results && wrong > 0 && (
        <p className="question" role="alert"><b>The check disagrees with you on {wrong} of {cases.length} cases.</b> It cannot{" "}
          {data.required ? "be approved" : "be trusted"}. If the check is wrong, press "This check is wrong". If you misread
          a case, change your answer: the
          change is recorded.</p>
      )}
      {results && wrong === 0 && agreed === 0 && <p className="question">You could not judge any case, so nothing shows this
        check does what the requirement asks.</p>}
      {results && wrong === 0 && agreed > 0 && <p className="settled" role="status">The check agrees on the {agreed} cases you
        judged.</p>}
      {canDecide && (
        <p><button disabled={working || answered < cases.length} onClick={compare}>
          {answered < cases.length ? `Answer every case (${answered} of ${cases.length})` : "Compare with the check"}</button></p>
      )}
    </div>
  );
}
