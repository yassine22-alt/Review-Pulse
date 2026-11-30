import { useEffect, useRef } from "react";
import type { LookHere as Data, Suggested } from "./types";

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
      <p className="suggestion-note" role="note"><b>Suggestions only.</b> A picture search proposes places where a thing may
        be drawn, and a second model looks at each one. It can be wrong, and a place may be in a 3D picture, a schedule or a
        legend instead of the plan. It is never evidence that a requirement is met, and
        nothing here enters a check or the correction list.</p>
      <p className="muted small">{measured.on_this_set
        ? `This is one of the ${measured.sets} drawing sets the method was measured on.`
        : `Measured on ${measured.sets} other drawing sets, not on this one.`} There, {measured.right}% of the places shown
        were right, a right place was shown for {measured.found} drawn things, and nothing was shown for {measured.silent} things
        a set did not contain.</p>
      <h4>What to look for</h4>
      <div className="things" role="group" aria-label="What to look for">
        {sorted(data.objects!).map((o) => (
          <button key={o.what} aria-pressed={o.what === object} className={o.places.length ? "" : "none"}
            onClick={() => pick(o.what, 0)}>
            {thing(o.what)}<span className="count">{o.places.length}</span>
          </button>
        ))}
      </div>
      <div className="found" ref={found}>
        {chosen && !chosen.places.length && (
          <p className="empty-places" role="status"><b>No place suggested.</b> That does not mean there is none.</p>
        )}
        {chosen && chosen.places.length > 0 && (
          <ol className="places" aria-label={`Places suggested for ${thing(chosen.what)}`}>
            {chosen.places.map((p, i) => (
              <li key={i}>
                <button aria-current={i === place} onClick={() => pick(chosen.what, i)}>
                  <b>Sheet {p.sheet + 1}</b>
                  <small>{p.box_is_tile ? "no box was given: the area that was looked at" : "look at the dashed box"}</small>
                </button>
              </li>
            ))}
          </ol>
        )}
      </div>
      {!chosen && <p className="muted">Choose a thing to see the suggested places.</p>}
      <p className="muted small">The picture search can propose up to {data.shown_at_most} places for each thing, from the
        {" "}{data.looked_at} areas it ranks first. Computed outside the app; models: {data.search_model}, {data.check_model}.</p>
    </div>
  );
}
