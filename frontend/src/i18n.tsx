import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { FR } from "./fr";

export type Lang = "fr" | "en";
const KEY = "reviewpulse.lang";

/** French unless the person chose English: the choice is kept in this browser. */
const kept = (): Lang => {
  try { return localStorage.getItem(KEY) === "en" ? "en" : "fr"; } catch { return "fr"; }
};

let current: Lang = kept();
export const language = () => current;

/** The words of the interface, written in English in the code and looked up for French. {name} marks a value put in. A text
 *  with no French entry shows in English; a test fails when that happens (tests/unit/test_french.py). */
export function t(text: string, values: Record<string, string | number> = {}): string {
  const said = current === "fr" ? FR[text] ?? text : text;
  return said.replace(/\{(\w+)\}/g, (whole, name) => (name in values ? String(values[name]) : whole));
}

/** One or many: both English forms are keys. French counts none as one. */
export const tn = (n: number, one: string, many: string, values: Record<string, string | number> = {}) =>
  t((current === "fr" ? n < 2 : n === 1) ? one : many, { n, ...values });

const Context = createContext<{ lang: Lang; choose: (l: Lang) => void }>({ lang: current, choose: () => {} });

export function Language({ children }: { children: ReactNode }) {
  const [lang, setLang] = useState<Lang>(current);
  current = lang;
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);
  const choose = (l: Lang) => {
    try { localStorage.setItem(KEY, l); } catch { /* a private window: the choice lasts as long as the page */ }
    current = l;
    setLang(l);
  };
  // the whole tree is made again on a change, so every text is looked up again
  return <Context.Provider value={{ lang, choose }}><div key={lang} className="lang-root">{children}</div></Context.Provider>;
}

export function LanguageSwitch() {
  const { lang, choose } = useContext(Context);
  return (
    <div className="langswitch" role="group" aria-label="Langue / Language">
      <button aria-pressed={lang === "fr"} onClick={() => choose("fr")} lang="fr">FR</button>
      <button aria-pressed={lang === "en"} onClick={() => choose("en")} lang="en">EN</button>
    </div>
  );
}
