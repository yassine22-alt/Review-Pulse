# M55: let rival drafts choose what the reviewer is asked (plan, written before the code)

Written 1 December 2026. **When this page is committed, no code for this and no scorer exists.** The marks below are not edited
after the first run; any departure is written as one.

## Why

* [M50](M50_worked_cases_plan.md) makes worked cases from the rule under review. They catch a comparison turned round or a
  changed limit, and **none of the removed conditions**: nothing in a wrong rule is left to make a case from. They were not
  tested on a rule that measures the wrong quantity.
* A second rule for the same sentence may still hold what the first one lost. Where two drafts answer differently, a case
  can be made that shows the difference, and the reviewer, not a vote, says which answer is right.
* [ClarifyGPT](https://dl.acm.org/doi/10.1145/3660810) samples several programs and asks the user only where they behave
  differently. [VeriMed](https://arxiv.org/html/2605.13817v1) samples several formal readings of one requirement and uses a
  solver's counterexample to ask which was meant. A [preprint of October 2026](https://arxiv.org/html/2610.30059) argues that
  voting among drafts fails because their errors are **correlated**, and that drafts written in **different forms** share fewer
  of them.
* Our drafter already has four forms of asking (single limits, several limits, connections, free expression). The product
  stops at the first that writes a rule. The others are never asked.

## The method

1. The rule under review is the product's: the first form that writes a rule, with the grounding and round trip checks.
2. **Rivals, other forms:** every other form is asked about the same sentence. A rival that is a valid rule is kept, without
   the two checks: a rival is never shown as a rule and never approved. It only helps choose cases.
3. A program searches for situations where a rival and the rule under review give different answers (needs a correction, or
   nothing to correct). It adds **at most 3** such cases to the worked cases of M50, each for a different rival behaviour.
4. The reviewer answers them like any other case, before seeing what the rule says. No model decides, and no vote is taken.

## The test, decided now

* **Sentences:** 400 from `reviewpulse.xeval.synth`, split `test` (each has a concept no development sentence had), seed
  20261201, English and French. The reference rule of each sentence is known by construction. **This generator was used while
  the drafting forms were built;** the seed has not been used, the sentence patterns have.
* **Model:** `qwen2.5:7b` on the laptop, temperature 0, except where said.
* **Wrong rule:** a rule under review that answers differently from the reference on some situation tried around the limits of
  both (the test M50 used for planted errors). **Right rule:** no such situation is found.
* **Reviewer:** a program that answers every case as the reference would. A case counts only when the reference gives one
  answer whatever the facts not shown are. This is the most the cases can do, not what a person does.
* **Compared on the same wrong rules:**
  * **own:** the worked cases of M50.
  * **contrast:** own and the cases chosen by the rivals.
  * **random:** own and **the same number** of extra cases picked at random from the situations of the rule and its rivals.
    This separates the choice by disagreement from simply asking more, and from knowing which facts the rivals read.

| Mark | Needed | On |
| --- | --- | --- |
| A. contrast catches more than own | at least **25 points** more | wrong rules |
| B. contrast catches more than random | at least **15 points** more | wrong rules |
| C. right rules are rarely bothered | at most **30%** get any extra case | right rules |

* **Fewer than 20 wrong rules:** A and B are **inconclusive**.
* A perfect reviewer never blocks a right rule: that holds by construction and is not a result.
* **If A, B and C are met:** the app adds these cases. **Otherwise** it does not, and this page keeps the result.

**Reported without a mark:**

* **Do different forms matter?** The same measure with rivals that are **3 resamples** of the form that wrote the rule
  (temperature 0.7, seeds 1 to 3), against the other forms. The preprint above predicts the forms do better. The product, if
  anything is adopted, uses the other forms whatever this comparison says; a change would need a new test.
* **Disagreement as a warning:** the share of wrong and of right rules for which some rival behaves differently.
* **The same figures on every first draft**, including those the two checks refuse. There are more wrong rules there.

A pilot on at most 15 sentences of the **dev** split (seed 1) is allowed, to find faults in the code and to time it.

## What this cannot show

Made up sentences from fixed patterns are easier than real checklists. One small model. A person may answer worse than the
program. Rules about routes and connections get no cases and are left out. If every draft shares a mistake, no case about it
is made.

## Status

1 December: planned; the code was committed after a pilot on 12 development sentences. The test run was stopped after 13 of
400 sentences, because the laptop was needed for other work. **No result:** the stopped run is not scored.
