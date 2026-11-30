import { useEffect, useState } from "react";
import { api } from "../api";
import { t } from "../i18n";

type Answer = "correct_it" | "nothing" | "unsure";
interface Case { id: string; groups: { thing: string; facts: { what: string; value: string }[] }[] }
interface Result { id: string; yours: Answer; check: Answer; agrees: boolean | null }
interface Cases {
  available: boolean; why?: string; required?: boolean; looks_at?: string[]; cases?: Case[];
  answers?: Record<string, Answer>; results?: Result[];
}

const SAY: Answer[] = ["correct_it", "nothing", "unsure"];
const sayIt = (a: Answer) => ({ correct_it: t("Needs a correction"), nothing: t("Nothing to correct"), unsure: t("I can't say") }[a]);
const said = (a: Answer) => ({ correct_it: t("needs a correction"), nothing: t("nothing to correct"), unsure: t("cannot say") }[a]);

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
  if (!data) return <p className="muted" role="status">{t("Making worked cases from this check")}</p>;
  if (!data.available) return <p className="muted">{t("No worked cases: {why}. Read the check with care.", { why: data.why ?? "" })}</p>;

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
      <h4>{t("You decide first")}</h4>
      <p className="muted small">{t("Made up situations, made from the check by a program. Say what the requirement asks for in each. The check's answers are shown after yours.")}{" "}
        {data.required ? t("The check can be approved when it agrees with you.")
          : t("This check needs {n} cases, more than a reviewer can be asked to judge: they are here to help, and approving does not wait for them.", { n: cases.length })}</p>
      <ol>
        {cases.map((c, i) => {
          const got = results?.find((r) => r.id === c.id);
          const stale = got && got.yours !== answers[c.id];
          return (
            <li key={c.id} className={!got || stale ? "" : got.agrees === false ? "differs" : got.agrees ? "agrees" : ""}>
              <fieldset disabled={!canDecide || working}>
                <legend>{t("Case {n}", { n: i + 1 })}</legend>
                {c.groups.map((g, k) => (
                  <div key={k} className="given">
                    <b>{g.thing}</b>
                    <dl>{g.facts.map((f) => <div key={f.what}><dt>{f.what}</dt><dd>{f.value}</dd></div>)}</dl>
                  </div>
                ))}
                <div className="say">
                  {SAY.map((key) => (
                    <label key={key}>
                      <input type="radio" name={`${clause}-${c.id}`} checked={answers[c.id] === key}
                        onChange={() => setAnswers((a) => ({ ...a, [c.id]: key }))} />
                      <span>{sayIt(key)}</span>
                    </label>
                  ))}
                </div>
                {got && !stale && got.agrees !== null && (
                  <p className="verdict">{got.agrees ? t("The check agrees.") : t("The check says: {answer}.", { answer: said(got.check) })}</p>
                )}
              </fieldset>
            </li>
          );
        })}
      </ol>
      <div className="looks">
        <b>{t("This check looks only at")}</b>
        <ul>{data.looks_at!.map((l) => <li key={l}>{l}</li>)}</ul>
        <p className="small">{t("If the requirement also asks about something not listed here, the check does not look at it, and the cases cannot show that it is missing.")}</p>
      </div>
      {results && wrong > 0 && (
        <p className="question" role="alert"><b>{t("The check disagrees with you on {wrong} of {total} cases.", { wrong, total: cases.length })}</b>{" "}
          {data.required ? t("It cannot be approved.") : t("It cannot be trusted.")}{" "}
          {t("If the check is wrong, press \"This check is wrong\". If you misread a case, change your answer: the change is recorded.")}</p>
      )}
      {results && wrong === 0 && agreed === 0 && <p className="question">{t("You could not judge any case, so nothing shows this check does what the requirement asks.")}</p>}
      {results && wrong === 0 && agreed > 0 && <p className="settled" role="status">{t("The check agrees on the {n} cases you judged.", { n: agreed })}</p>}
      {canDecide && (
        <p><button disabled={working || answered < cases.length} onClick={compare}>
          {answered < cases.length ? t("Answer every case ({done} of {total})", { done: answered, total: cases.length }) : t("Compare with the check")}</button></p>
      )}
    </div>
  );
}
