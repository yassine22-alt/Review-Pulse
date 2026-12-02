# M43: knowing when to say nothing (plan, written before any run)

Written 29 November 2026, before any model has been asked these questions with its probabilities recorded.

## The idea

A vision model's "yes" is one bit. Its probability of saying yes carries more: how close it came to saying no. A threshold on
that probability, set on questions whose answers were keyed earlier, lets the tool show a place only when the model is sure
enough for a precision chosen in advance, and stay silent otherwise. Selective prediction with a risk bound set on a
calibration set is established work (conformal risk control; for vision models see arXiv 2606.16667, which also reports that
strict targets can force a model to stay silent most of the time).

## What is frozen

* **Calibration questions:** every question of the visual search test of [M35](M35_visual_search_plan.md) (each query against
  every tile of its pool) asked of `Qwen/Qwen3-VL-32B-Instruct`. Their right answers were fixed on 27 and 28 November from the
  two earlier keys, before this idea.
* **Score of an answer:** the model's probability of "yes" against "no" where it chose its answer.
* **The threshold:** the smallest score t such that, among calibration questions scoring at least t, the one sided 90% upper
  bound (Clopper and Pearson) on the share that are wrong is at most **30%**. Thresholds are tried from the strictest down,
  stopping at the first that fails. If none qualifies, the method shows nothing, and that is the result.
* **Use:** on the find then verify answers of [M41](M41_find_then_verify_plan.md), a tile is shown when its score is at least t
  (the first 3 in the search's order). The model's own yes or no is not used.

## Pass marks, decided now

On the same queries as M41:

| | Mark |
| --- | --- |
| A. Shown tiles that are right | at least **70%** |
| B. A right tile is shown | at least **50%** of the drawn only queries with a right tile |
| C. Better than the model's plain yes | precision of shown tiles at least **5 points** higher than M41's, or a miss of M41's mark B or C that is met here |

## What the bound does and does not promise

The bound holds only when calibration questions and new questions are alike. **They are not fully alike here:** calibration
tiles are cuts of areas chosen by hand, the new tiles are cuts of whole pages of other sets. So no guarantee is claimed for the
new sets. The test is whether a threshold set on one pool still keeps its precision on another.

## Change made before any result was seen (29 November)

The threshold rule above cannot work as written: it starts from the strictest threshold and stops at the first that fails, and
the strictest holds only an answer or two, too few for the bound to be reached even when all are right. It would always show
nothing. The rule is now: thresholds are tried from the strictest **that accepts at least as many calibration answers as the
bound needs with none wrong** (7 for 30% at 90%), downwards, stopping at the first that fails. I found this while writing the
scorer, before any result had been brought back. One more weakness I saw then: if nothing is shown at all, mark C can be met
by silence alone. Marks A and B then fail, so the method cannot pass that way.

## Results (added 30 November, after the run)

On the 3276 calibration questions (513 of them right), the rule chose a threshold of 0.037 for the 32B model: 364 answers pass
it, 97 of them wrong.

| Mark | Needed | Got | |
| --- | --- | --- | --- |
| A. Shown tiles that are right | at least 70% | 74% (39 shown) | met |
| B. A right tile shown, drawn only | at least 50% | 88% | met |
| C. Better than the model's plain yes | 5 points more precise, or repairs a miss | 74% against 82%; nothing to repair | **missed** |

**Missed: the threshold stays out.** It showed more right places (88% against 82%) but less precisely, and was less often
silent for absent things (83% against 91%). The model's own yes was already stricter than the bound asked for. Probabilities
of the model's yes were mostly near 0 or 1, and a threshold set on the older, hand chosen areas did not improve on them here.
