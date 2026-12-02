# M49: "Look here" in the app, and a check of its places on the demonstration set

Written 30 November 2026.

## What was built

[M41](M41_find_then_verify_plan.md) passed all four of its marks, so its plan lets the app show the places as suggestions. The
review desk now has a **Look here** view:

* one button for each thing the job was asked about, with the number of places;
* a dashed violet box on the sheet, never the colours of a finding, and shown only in this view;
* "No place suggested. That does not mean there is none." when there is no place;
* the standing note that a place can be wrong, may be in a 3D picture, a schedule or a legend, is never evidence that a
  requirement is met, and enters no check and no correction list;
* the measured figures, with "not on this one" unless the set is one of the two that were measured.

The app does not run the models. A GPU job runs `scripts/find_verify_cluster.py`, and `rp look-here` imports its answers with
the frozen rule of M41. The import is refused when:

* any area of the job's pictures, drawn again from the submission's own file, looks different (places made on one file are
  never shown on another);
* a question the rule needs has no answer (a missing answer would read as "no place");
* the job says it used another checking model than the one that passed (M45 did not accept a smaller one).

The places belong to one drawing version. A new upload shows none. A test checks that no module that decides anything imports
the suggestions.

**Limit of the import.** The job run of 29 November did not record its checking model. The import accepts such a run as the
measured one. Runs made with the script from today write the name.

## The check on the demonstration set

The demonstration set (the Austin sample set) was in the same job and counted for nothing. All 28 things got places there, 71 in
all, while on the two test sets the method mostly said nothing for things a set did not hold. So before any demonstration I drew
all 71 boxes from the PDF and looked at each one.

**Who checked and how.** An AI assistant, with the thing asked for written above each picture, so not blind. No person checked
it. It had no pass mark. It is a check, not a measurement, and it is not comparable with M41's 82%. Each verdict is in
`benchmarks/look_here_austin_check.json`.

| The dashed box is | Places |
| --- | --- |
| on the thing asked for | 56 of 71 |
| on something else | 9 |
| unclear (a legend symbol, a desk or lounge chairs for "a table with chairs", an appliance that may be a refrigerator) | 6 |

* 24 of the 28 things have at least one box on the right thing. The four without are the bathroom exhaust fan, the table with
  chairs, the washbasin or sink, and the light switch. The washbasins and exhaust fans are in the set: the boxes missed them.
  So most of what was asked for is really in this set, which explains most of "every thing got a place".
* 5 of the 56 right boxes are on the words that name the thing and point to it, not on its drawing.
* 15 of the 71 places are in 3D pictures marked "for illustration only" (13 of them on the right thing). They help nobody
  check a plan.

**Something M41's marks did not show.** M41 scored areas (tiles), not boxes. In 4 of the 9 wrong boxes the thing asked for was
elsewhere in the same area (a box on a mirror above a sink, a box on a sink beside a gas range), so an area score would have
counted them right. **The 82% of M41 says how often the area is right. It does not say how often the box is.** A next test of
this feature has to score boxes, and has to say whether a place is in a plan, a schedule or a picture.

No place was removed or reordered by hand.

## Screens

Checked in the browser on a project holding the real drawing, the imported places and the sheet pictures (no analysis): the
box of the vehicle charging point on sheet 19 lies on the charger's symbol, and the wrong exhaust fan box lies on the ceiling
fan, as in the pictures drawn straight from the PDF. So page and position are mapped correctly. No script errors, and no
sideways scrolling at phone width.
