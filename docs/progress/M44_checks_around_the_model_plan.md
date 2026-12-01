# M44: do the checks around the model keep wrong rules out? (plan, written before any run)

Written 29 November 2026, before any run of this comparison.

## Why

ReviewPulse lets a language model draft a rule from a requirement sentence, and then puts checks around what it wrote: the quote
must be in the clause (a program checks it), and two further questions are put to the model, whether the rule is about what the
sentence measures (grounding) and whether the rule read back still says what the sentence says (round trip). The claim is that
the checks, not the model's skill, are what keep wrong rules away from a reviewer. It has never been measured by taking the
checks away. A second question is what a much larger model adds.

**What I already know:** earlier versions with the checks on, with `qwen2.5:7b`, wrote the right rule for 8 of the 10 lines a
plan can decide, with no wrong one ([M12](M12_checklist_benchmark.md) to [M15](M15_evidence_in_the_drawings.md), other code).

## What is measured

* `scripts/checklist_benchmark.py` on every labelled line of the four public checklists, through the app, with the plan of
  scenario 01. The labels were fixed on 15 November ([who made them](../WHO_GRADED.md)).
* **Models:** `qwen2.5:7b` on the laptop (the product's local model) and `Qwen/Qwen2.5-32B-Instruct` on one cluster GPU.
* **Checks on:** the product as it is. **Checks off:** `REVIEWPULSE_GROUNDING=off` and `REVIEWPULSE_ROUNDTRIP=off`. The quote
  check by program cannot be switched off and stays on both sides. Search for drawing notes is off in all four runs.
* On the cluster the two runs share one answer cache, so the drafts are the same and only the checks differ.
* **Right rules:** of the 10 decidable lines, those with the right numbers and facts (judged by the script).
* **Bad rules:** wrong rules on decidable lines, plus rules about measured facts written for lines that should produce none. A
  rule that only checks that the drawings mention a thing is counted apart, as before. Each unexpected rule is read by an AI
  assistant, which may move it out of the bad ones only when it says exactly what its sentence says; each such case is listed.

## Pass marks, decided now

| | Mark | For |
| --- | --- | --- |
| A. With the checks, bad rules are at most half of those without them | | each model |
| B. The checks cost at most 1 right rule | | each model |
| C. The larger model with checks writes at least 2 more right rules than the small one, with no more bad rules | | across models |

If the runs without checks give fewer than 4 bad rules for a model, A is **inconclusive** for it.

## What this cannot show

Four checklists in English, 10 decidable lines: a difference of one or two right rules is within chance. Bad rules are counted
on a few hundred lines, so that figure is the firmer one. The checklists were used while building the checks.

## Status

29 November: **the laptop half (qwen2.5:7b) has no result.** It was started and stopped after 25 lines, because a run of several
hours on the laptop was not wanted that day. The rows of a stopped run are not scored or reported. Mark C needs this half.
To run this half: `scripts\run_m44_laptop.cmd` (about 5 hours).

## Results for the local model (added 29 November, evening)

The laptop half ran later the same day with `scripts\run_m44_laptop.cmd`, from the first line, about 2 hours for each side. All
301 labelled lines were read on both sides; no model call failed.

| `qwen2.5:7b` | Checks on | Checks off |
| --- | --- | --- |
| Right rules, of 10 decidable lines | 7 | 7 |
| Wrong rules on those lines | 0 | 0 |
| Rules about measured facts where none was expected | 3 | 13 |
| **Bad rules** (after reading each) | **2** | **12** |
| Rules that only check that something is mentioned (counted apart) | 20 | 22 |

| Mark | Needed | Got | |
| --- | --- | --- | --- |
| A. Bad rules with checks at most half of those without | 6 or fewer | 2 | **met** |
| B. The checks cost at most 1 right rule | at most 1 | 0 | **met** |
| C. The larger model adds right rules | needs the cluster half | | not judged yet |

**Reading the unexpected rules** (by an AI assistant, as the plan says). One was moved out of the bad ones: "stairways must be
min. 3' wide" became "every room of type stairs is at least 0.9144 m wide", which is what the sentence says; it is on both
sides, so it does not change the comparison, and mark A is met without moving it too (3 against 13). The other twelve say
something else than their sentence. The most common kind turns a line about a particular dimension, drawing or note (crawl
space size, concrete encased electrodes, exterior finishes) into "the drawing is dimensioned". Others turn a line about stair
arrows, access openings or under stair protection into "every room can be reached".

**What the checks did.** Without any loss of right rules, they stopped 10 of the 12 bad rules. **They do not stop all:** the two
left with the checks on both turn a line about particular dimensions into "the drawing is dimensioned". A person still approves
every rule before it runs, which this test does not count.

**Losses and limits.** 7 of 10 right on both sides is one fewer than earlier versions reached on these lines
([M12](M12_checklist_benchmark.md) to [M15](M15_evidence_in_the_drawings.md), other code); the three missed lines are missed
with and without the checks. The labels and the reading of the unexpected rules are by AI, and the checklists were used while
the checks were being built, so this is not a test on unseen documents.

## Results for the larger model (added 30 November)

`Qwen/Qwen2.5-32B-Instruct` on one cluster GPU, both sides in one job of 45 minutes (job 6078326), sharing one answer cache.
The same 301 lines; no model call failed.

| | `qwen2.5:7b`, checks on | checks off | 32B, checks on | checks off |
| --- | --- | --- | --- | --- |
| Right rules, of 10 | 7 | 7 | 8 | 9 |
| Wrong rules on those lines | 0 | 0 | 0 | 0 |
| **Bad rules** (after reading each) | **2** | **12** | **11** | **92** |
| Rules that only check a mention (counted apart) | 20 | 22 | 18 | 64 |

| Mark | Needed | Got | |
| --- | --- | --- | --- |
| A, 32B: bad rules with checks at most half of without | 46 or fewer | 11 | **met** |
| B, 32B: the checks cost at most 1 right rule | at most 1 | 1 (Berkeley item 2, refused by grounding) | **met** |
| C: 32B with checks writes at least 2 more right rules than the 7B, with no more bad rules | 9 or more, and at most 2 bad | 8 right, 11 bad | **missed** |

All 93 distinct unexpected rules of the 32B were read by an AI assistant. One was moved out of the bad ones, the same stair width
sentence as for the 7B. Examples of the others: "foyers over 60 square feet must have an outlet" became "every entry is larger
than 5.57 square metres"; "75% high efficiency lighting" became "window area is at least 75% of floor area"; a signature
statement of an application form became a rule about the drawing's dimensions.

**What this shows, on these four checklists.**

* **A larger model is not a safer one.** Without the checks it wrote 92 bad rules against 12 for the small model: it was far more
  willing to turn any sentence into some rule.
* **The checks matter more the more capable the model is.** They stopped 81 of the 92 bad rules of the large model and 10 of the
  12 of the small one, at the price of one right rule on the large model and none on the small.
* **The checks are not enough on their own.** 11 bad rules still passed them with the large model, which is why a person approves
  every rule before it runs.
* **The product keeps the small local model.** With checks it wrote one right rule fewer than the large one, and 2 bad rules
  against 11.
