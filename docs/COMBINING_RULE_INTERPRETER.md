# Combining `rule-interpreter` with the main line

1 December 2026. For my teammate and me, for the day we put the two branches together. Nothing here has been merged yet.

## Where things stand

I checked these with trial merges (`git merge-tree`), which change no file. The figures are for `rule-interpreter` at
`7b041d9`.

| Step | Result |
| --- | --- |
| `product-app` into `main` | No conflict |
| `rule-interpreter` on top of that, as one merge | 15 files conflict |

[M37](progress/M37_teammate_branch.md) says what we had already brought over from her branch, one fix at a time, and why the
rest was left out.

## Do not resolve it as one big merge

* The two lines have grown apart for some time. In `app/api.py`, `app/interpret.py` and `app/service.py` our side added several
  hundred lines each, and hers changed the same files.
* **A merge also adds files without asking.** Files that exist only on her branch (the assisted reader, its documents, tests,
  scripts and result files under `reports/`) come in with no conflict, while the code that connects them sits in the files that
  conflict. Resolving those towards our side would leave code that nothing calls and tests that may fail.
* Taking one whole side of a conflicting file silently drops the other side's fixes.

## How to combine

Work on a new branch from `main`. Leave `rule-interpreter` as it is.

1. Pick one change from the list below.
2. Bring its test first and run it on our code. If it passes, we already have the behaviour. If it fails, it shows what is
   missing.
3. Bring the smallest code that makes it pass.
4. Run the fast tests. For anything that touches verdicts, check that the planted errors are still all found and that no new
   pass appears without a person's confirmation.
5. Commit that one change. Then take the next.

## Her commit of 1 December (`7b041d9`)

"Compared" comes from reading both versions of the code. I did not run her tests. Only the first line was tested, with our own
test.

| Change | Compared with ours | Next step |
| --- | --- | --- |
| A new drawing withdraws "every room, door and window was found" | Ours kept it, and an unreviewed drawing got a pass | **Done** in our own code, with a test (`tests/app/test_closed_loop.py`) |
| Rule previews and worked cases use the reviewer's corrections and that confirmation | Only our final check does | Take |
| A rejected room is removed; a confirmed room is trusted | A rejection removes doors and links through the element, not a room; confirming a room changes nothing | Take, with a screen in the new web app |
| Scale set by two points, a distance and its source (one sheet, old pages) | Not in our app | Take the checks on the input; the screen has to be built again |
| "Run check" refused at once when no rule is active | Ours fails once the job has started | Small, optional |
| Coverage counts approved and run rules | Not shown by us | Small, optional |
| Assisted drafting: joined figures, a comparison taken from a list's introduction, suggestions a person confirms | We do not have the assisted reader | Needs measured results first, on documents not used to build it, against our reader |
| A script that compares rule behaviour between versions | Reads files under `reports/` | Check that those files are committed, then decide |

## Older work on the branch

[M37](progress/M37_teammate_branch.md) lists it. "Not taken" there is a statement about this release and can be looked at again
with new measurements. One change needs a proof first: the new way of bounding counts must be shown unable to pass an "at least
N" requirement on detections that nobody confirmed.

## The 15 files that conflict in one merge

`.gitignore`, `README.md`, `pyproject.toml`, `app/api.py`, `app/interpret.py`, `app/service.py`, `app/static/app.js`,
`app/store.py`, `engine/policy.py`, `engine/run.py`, `factgraph/from_building.py`, `interpreter/checked.py`,
`interpreter/schema.py`, `xeval/cues.yaml`, `tests/unit/test_evidence_policy.py` (paths under `src/reviewpulse/` where not at
the top).

The list will change as either branch moves. To get it again, once `product-app` is in `main`:

```
git fetch origin
git merge-tree --write-tree --name-only origin/main origin/rule-interpreter
```
