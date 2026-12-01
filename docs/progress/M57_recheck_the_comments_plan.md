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

1 December: planned. Not run.
