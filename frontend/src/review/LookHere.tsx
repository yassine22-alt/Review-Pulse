import { useEffect, useRef } from "react";
import type { LookHere as Data, Suggested } from "./types";
import { t } from "../i18n";

/** The thing asked about, as a short label. */
export const thing = (what: string) => what.replace(/^(a|an) /, "");

export const sorted = (objects: Suggested[]) =>
  [...objects].sort((a, b) => Number(!a.places.length) - Number(!b.places.length) || thing(a.what).localeCompare(thing(b.what)));

/** Picture search suggestions. Always labelled as such: they are not findings and nothing here changes the review. */
export function LookHerePanel({ data, object, place, pick }: {
  data: Data; object: string | null; place: number; pick: (what: string, place: number) => void;
}) {
  const found = useRef<HTMLDivElement>(null);
  // the list of things is long: the places of the one chosen are brought into view
  useEffect(() => { found.current?.scrollIntoView({ block: "nearest" }); }, [object]);
  const measured = data.measured!;
  const chosen = data.objects!.find((o) => o.what === object);
  return (
    <div className="lookhere">
      <p className="suggestion-note" role="note"><b>{t("Suggestions only.")}</b> {t("A picture search proposes places where a thing may be drawn, and a second model looks at each one. It can be wrong, and a place may be in a 3D picture, a schedule or a legend instead of the plan. It is never evidence that a requirement is met, and nothing here enters a check or the correction list.")}</p>
      <p className="muted small">{measured.on_this_set
        ? t("This is one of the {sets} drawing sets the method was measured on.", { sets: measured.sets })
        : t("Measured on {sets} other drawing sets, not on this one.", { sets: measured.sets })}{" "}
        {t("There, {right}% of the places shown were right, a right place was shown for {found} drawn things, and nothing was shown for {silent} things a set did not contain.",
          { right: measured.right, found: measured.found, silent: measured.silent })}</p>
      <h4>{t("What to look for")}</h4>
      <div className="things" role="group" aria-label={t("What to look for")}>
        {sorted(data.objects!).map((o) => (
          <button key={o.what} aria-pressed={o.what === object} className={o.places.length ? "" : "none"}
            onClick={() => pick(o.what, 0)}>
            {t(thing(o.what))}<span className="count">{o.places.length}</span>
          </button>
        ))}
      </div>
      <div className="found" ref={found}>
        {chosen && !chosen.places.length && (
          <p className="empty-places" role="status"><b>{t("No place suggested.")}</b> {t("That does not mean there is none.")}</p>
        )}
        {chosen && chosen.places.length > 0 && (
          <ol className="places" aria-label={t("Places suggested for {thing}", { thing: t(thing(chosen.what)) })}>
            {chosen.places.map((p, i) => (
              <li key={i}>
                <button aria-current={i === place} onClick={() => pick(chosen.what, i)}>
                  <b>{t("Sheet {n}", { n: p.sheet + 1 })}</b>
                  <small>{p.box_is_tile ? t("no box was given: the area that was looked at") : t("look at the dashed box")}</small>
                </button>
              </li>
            ))}
          </ol>
        )}
      </div>
      {!chosen && <p className="muted">{t("Choose a thing to see the suggested places.")}</p>}
      <p className="muted small">{t("The picture search can propose up to {most} places for each thing, from the {looked} areas it ranks first. Computed outside the app; models: {search}, {check}.",
        { most: data.shown_at_most ?? 3, looked: data.looked_at ?? 10, search: data.search_model ?? "", check: data.check_model ?? "" })}</p>
    </div>
  );
}
