# M57: answer a check's comment by running the check again (plan, written before the code)

Written 1 December 2026. **When this page is committed, the new way of answering and its scorer do not exist.** The marks are
not edited after the first run; any departure is written as one.

## The fault

While building a demonstration I ran two rounds through the app on one made up dwelling: twelve comments sent, most of the
errors repaired in the revision. The comparison ([M27](M27_back_check.md)) answered **all twelve** "changed but not
settled". It read each comment as text. A comment the tool writes from a check quotes the title of the requirement, and the
comparison took the quoted words for a note the applicant must add to the drawing. M27 was measured on comments written like
a reviewer's, not on the comments the app writes. Nothing was wrongly called resolved, and nothing useful was said.
(The checks themselves, run on the revision, raised the four errors left in it and the new one.)

## The change

A comment that comes from a check is answered by **the same check, run on the revised drawings**:

| What the check says about the revision | Answer |
| --- | --- |
| it still raises a failure or a warning | not addressed, or changed but not settled when the place changed |
| it passes, nothing is left unevaluated, **and it passed at least as many things as it had judged before** | looks resolved |
| anything else (not evaluated, or fewer things looked at than before) | cannot tell, with why |

The third condition of "looks resolved" guards against the plainest false pass: a thing the reader no longer finds cannot
fail. A comment that a reviewer wrote or **rewrote** is still read as text, since it may ask for more than the check tests.
The answer remains a reading: it closes nothing.

## The test, decided now

* 40 pairs from this project's generator, seeds 3000 to 3039. The first drawing holds 3 to 8 planted errors drawn at random
  from those that can be combined (not "no exit at all"); the revision, with the same seed, keeps a random part of them, and
  in half the pairs adds one new error. All comments of the first round are accepted unchanged.
* **Truth, from the planted errors only:** a comment of check R is *left* when an error kept in the revision is expected to
  raise R. It is *repaired* when an error removed was expected to raise R and none kept or added is. Other comments (about
  things no planted error stands for) are counted apart.

| Mark | Needed | On |
| --- | --- | --- |
| A. No left comment is answered "looks resolved" | **0** | left comments |
| B. Repaired comments answered "looks resolved" | at least **75%** | repaired comments |
| C. Left comments answered "not addressed" or "changed but not settled" | at least **90%** | left comments |

* Fewer than 40 left or 40 repaired comments: inconclusive.
* **If A is missed**, "looks resolved" is not shown for a check's comment.
* The earlier text reading is run on the same pairs and reported beside it.
* A repaired comment that still fails because the changed drawing breaks the same check somewhere else counts against B.

## What this cannot show

Drawings from one generator, revised by taking errors out, so little else moves. Real revisions redraw more. The same
program draws the plans and was used to build the checks.

## Status

1 December: planned, then built and run the same day. All three marks are met.

## Results

`python scripts/m57_recheck_eval.py reports/m57`, with the code as committed before the run. All 40 pairs were drawn.

| Mark | Needed | The check run again | Read as text (before) |
| --- | --- | --- | --- |
| A. Left comments answered "looks resolved", of 122 | 0 | **0** (met) | 0 |
| B. Repaired comments answered "looks resolved", of 161 | 75% | **133, 83%** (met) | 24, 15% |
| C. Left comments still shown as open, of 122 | 90% | **122, 100%** (met) | 118, 97% |

* **The 28 repaired comments not answered "looks resolved":** 26 "cannot tell" (the check could not be evaluated on all of
  the new drawing, or judged fewer things than before) and 2 "changed but not settled" (the travel distance check still
  raised something). None is a false claim. The guard against a thing that disappears costs real repairs: some are removed
  with the thing itself.
* **224 comments are counted apart:** no planted error stands for them (most are findings that follow from the changed
  shape of a dwelling), so their truth is not known. The new way answered 114 of them "looks resolved" and 94 "cannot
  tell". These answers were not checked against anything.
* Two outputs of the same pairs are compared, so the gain of B is paired. No interval is claimed beyond these 40 made up
  pairs.

**As the plan says:** the app answers a check's comment with the check. A comment a reviewer wrote or rewrote is read as
text, as before.
