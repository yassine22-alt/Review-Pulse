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
To run this half: `scriptsun_m44_laptop.cmd` (about 5 hours).
