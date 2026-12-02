# M56: door and window tables on turned pages

Written 1 December 2026. This fault was found while building a harder demonstration: a set of five sheets with known errors,
two of them turned. It is a repair with a measurement before and after, **not a test planned in advance**.

## The fault

On two turned sheets, three kinds of planted error were not raised. The checks that need the door and window table said
"not evaluated: it needs a door or window schedule", so nothing passed in silence, but the table was there. The reader looked
only for a heading written left to right with its rows below. On a turned page, or beside a table drawn sideways, it found
none.

## The repair

`annotate/schedules.py` now looks for a table in each direction text is written in: the places of the cells are first turned
into the reading direction of the heading, and only text written in that direction can be a cell. Nothing is specific to 90
degrees; the tests read the same table at 0, 90, 180, 270, 33 and 327 degrees (`tests/unit/test_schedule_directions.py`).
For an upright table the rows are read as before, except that text written in another direction can no longer enter them.

## Measured

`python scripts/rotation_eval.py`: each of the 25 kinds of planted error on its own made up plan (seed 12), at four page
turns, 100 plans. An expected finding counts when its check is raised as a failure or a warning. The earlier code was run on
the same plans.

| Page turned by | Expected findings raised, before | after | Plans whose set of raised checks differs from the upright page, before | after |
| --- | --- | --- | --- | --- |
| 0 degrees | 36 of 36 | 36 of 36 | | |
| 90 degrees | 28 of 36 | 36 of 36 | 8 | 0 |
| 180 degrees | 28 of 36 | 36 of 36 | 8 | 0 |
| 270 degrees | 28 of 36 | 36 of 36 | 8 | 1 |

The 24 findings missed before were all from checks that read the table (daylight 12, escape window 6, table widths 3,
tags 3).

**A loss, kept:** on one plan turned by 270 degrees the app now raises a false failure: it measures a small bathroom window
as 0.30 m wide where 0.60 m is drawn and listed. Before, the table was not read, so the comparison never ran. The fault is in
measuring the opening, not in reading the table, and it is not repaired.

## What this does not show

The plans are made by this project's generator, which turns the whole page. Real turned sheets, scans and tables in other
layouts were not measured.
