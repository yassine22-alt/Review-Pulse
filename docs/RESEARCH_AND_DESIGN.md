# Why ReviewPulse is built the way it is

This is the entry point to our design reasoning. For each choice that shapes the product we give the problem we measured, what
published work says, what else we could have done, what we built, how we tested it and what came out, including what failed.
The detail pages hold the full numbers and limits; formal definitions, a tested soundness property, the algorithms, confidence
intervals and threats to validity are in [METHOD.md](METHOD.md).

**How we test.** For the questions that decide what goes into the product, we write the pass marks down and push them to the
repository **before** the run, so the git history shows the order. We keep the misses on the same pages as the passes.
Hand made answer keys and by-eye readings were made by an AI assistant and checked by no person
([who graded](WHO_GRADED.md)), so scores against them are leads, not accuracy that a plan reviewer confirmed.

## The idea in one paragraph

A plan reviewer cannot use a tool that is confidently wrong. Language and vision models are useful and unreliable, and a larger
model is not automatically safer: we measured that. So in ReviewPulse **no model ever decides pass or fail.** A model only
*proposes*: a rule from a sentence, a place where something may be drawn. Programs check what it proposes, a person judges
concrete cases before a rule may run, and approved rules run with no model on facts measured from the drawing. Our work is in
making each of those barriers real, and measuring what still gets through.

## 1. Keep models away from verdicts

**Problem.** A model that reads a plan and answers "compliant" cannot show why, and cannot be audited.

**What the work says.** Benchmarks of vision models on plans report that they read printed text well and the drawing itself
badly, symbols especially ([AECV-Bench, 120 plans](https://arxiv.org/abs/2601.04819)). Recent compliance frameworks converge on
extracting a building model, encoding provisions as machine readable rules and running them
([residential floor plan framework](https://arxiv.org/pdf/2607.00015)).

**Alternatives we rejected.** Asking a model for the verdict (no audit trail). Letting a model write checking code that runs on
the plan ([as some BIM systems do](https://arxiv.org/pdf/2506.20551)): the code would need the same review as a rule, by someone
who can read code.

**What we built.** Rules in a small, finite expression language with no generated code, quotes tied to the words of the source,
units checked by dimensional analysis, and an engine that answers "cannot be determined" when a fact is missing or not trusted
([regulation interpreter](regulation_interpreter.md)). Geometry is measured by our own pipeline, not by a language model.

## 2. Checks around the drafting model, not a bigger model

**Problem.** A model turns many sentences into a rule that says something else ("75% high efficiency lighting" became "window
area is at least 75% of floor area").

**Alternatives.** Use a larger model; trust the checks; or both.

**Test ([M44](progress/M44_checks_around_the_model_plan.md)), pass marks first.** The same 301 checklist lines with the checks on
and off, with a 7B and a 32B model.

| Bad rules | 7B | 32B |
| --- | --- | --- |
| Checks off | 12 | 92 |
| Checks on | **2** | **11** |
| Right rules lost to the checks (of 10 decidable lines) | 0 | 1 |

**Result.** The checks stopped most bad rules at little cost (met). The larger model with checks was **not** better: 1 more
right rule, 11 bad ones against 2 (mark **missed**). **Decision:** keep the small local model, which also keeps clause text on
the office's own machine. **Left open:** 11 bad rules still passed with the larger model, which led to section 3.
**Limit:** these checklists were used while the checks were being built.

## 3. The reviewer decides cases before seeing the answer

**Problem.** Approval was the weakest barrier: a rule shown in words with a button invites a yes.

**What the work says.** [ARCHER](https://arxiv.org/pdf/2607.25566) tests generated compliance checkers against pass and fail
examples labelled by experts, and says how reliably experts do this remains to be studied. For choosing test cases there is a
long established standard, modified condition and decision coverage (used for safety critical software): show each condition
changing the result on its own.

**Alternatives.** A second model's opinion (we have it, and it can be wrong with the first). Showing the rule's formula (few
reviewers read formulas). Showing examples with their answers (a person tends to agree with what is shown).

**What we built.** A program, with no model, makes situations from the rule using coverage of each condition, with values just
below, at and just above each limit, and with two things where "every" and "at least one" differ. The same engine that checks
drawings answers them. **The answers are not sent to the browser until the reviewer has given theirs.** A disagreement blocks
approval; every attempt, and any answer changed after seeing the rule's, is kept with the person's name.

**Test ([M50](progress/M50_worked_cases_plan.md)), pass marks first,** on planted errors in 603 rules, with a reviewer who
always answers as the intended rule would:

| Planted error | Caught | Mark |
| --- | --- | --- |
| Comparison turned round, limit changed, "at least" for "more than", and/or, not | 99.8% to 100% | met |
| "Every" for "at least one" | 100% | met |
| Cases to answer: median 6 needed, 95 in 100 at most 10 | 6, but **12** | **missed** |
| A condition **removed** | **0%** (as we predicted in the plan) | no mark |

**Decisions that follow from the result.** As the plan had said, cases gate approval only for rules needing at most 10. Because
a missing condition can never be caught this way, the screen lists **everything the rule looks at**, and we then built a warning
about conditions the sentence has and the rule lacks (section 6). **What this does not show:** how well real people answer.

## 4. Where a thing is drawn and not written: find, then verify

**Problem.** Much of what a checklist asks is drawn without a word. Text search found drawn things poorly.

**What the work says.** Visual search finds the right sheet well while reading what is on it is the weak part
([PlanSightRAG](https://arxiv.org/abs/2608.26091)); general vision models count doors and windows badly
([AECV-Bench](https://arxiv.org/abs/2601.04819)).

**The path, with its failures.**

1. Two vision models agreeing, tested on drawings it had not seen: found only 30% of drawn things. **Missed; not used**
   ([M33](progress/M33_vision_held_out.md)).
2. A visual search model ordering areas: a right area in the first 3 for 96% against 62% for text search
   ([M35](progress/M35_visual_search_plan.md)), and on whole sheets of two new sets 71% against 35% (chance 8%)
   ([M39](progress/M39_visual_search_whole_sheets_plan.md)). **Met.** But it always answers, even for things that are absent.
3. So search proposes and a second model checks each of the first 10 areas ([M41](progress/M41_find_then_verify_plan.md)): a right
   place for 82% of drawn things, 82% of shown places right, and **silent for 91% of absent things**. **All four met.**
4. A confidence threshold, as in selective prediction with a risk bound
   ([an instance for vision models](https://arxiv.org/abs/2606.16667)): **less precise than the model's plain yes. Missed; left
   out** ([M43](progress/M43_calibrated_silence_plan.md)).
5. A smaller checking model, for offices without a large GPU: passes find then verify but finds 18 points fewer. **Not "small
   enough" by the mark set** ([M45](progress/M45_small_verifier_plan.md)).
6. **The drawing teaches the checker:** every set has its own symbol language and states it in its legend. The app cuts the
   legend symbols out and shows one beside the question, with no training and no labels. F1 0.63 against 0.32 with the symbol's
   name alone ([M42](progress/M42_legend_as_example_plan.md)), **met, on one legend of one set only** (one example shown at the
   time of asking has also been tested on other engineering drawings, BlueprintSymVL, 2025).

**How it is allowed into the product.** Only as labelled suggestions with a box, never in a verdict or the correction list, with
a test that no deciding module reads them. Before showing it on our demonstration set we drew all 71 boxes and checked them:
56 on the thing, 9 wrong, 6 unclear. This exposed something our own marks had not measured: **M41 scored areas, not boxes**
([M49](progress/M49_look_here_in_the_app.md)). The next test of this feature must score boxes.

## 5. Requirements that can be read on their own

**Problem, found by testing on documents from another country and language.** On four official Moroccan documents only 7% to
53% of sampled clauses were usable ([M51](progress/M51_moroccan_documents_plan.md), all marks missed). The same run exposed a
serious fault that was **not** about French: table cells damaged decimals (`0,75` came out as `075 ,`), which a rule could have
taken for 75. We fixed it by building cells from the page's own words; the same fault had gone unnoticed in an English volume.

**What the work says.** Turning regulations into rules splits each list item into its own requirement **with the introducing
phrase attached** ([building regulation parsing](https://www.sciencedirect.com/science/article/pii/S1474034624003835)); passing
each passage the path of its parents restores what it refers to ([Hi-SCCG](https://www.nature.com/articles/s41598-026-58930-z.pdf));
models recover table facts better when related cells sit close together ([table serialization](https://arxiv.org/html/2610.24798)).

**What we tried.** List items carried their introducing sentence, table rows their column names, and contents pages were
recognised by page numbers that rise near the front, with the original words and positions unchanged.

**Test ([M52](progress/M52_self_contained_requirements_plan.md)):** pass marks pushed first; two documents we had not opened;
the old and new splitter's samples mixed, judged (the blinding only partial, as written before the run), and the judgements
committed before the keys were opened. Usable: 60% against 57%, and 67% against 63%. **Missed, and, by the rule set before
the run, removed.** Nothing had been lost (every word kept on six documents). Reading the failures showed why: most were lists
introduced without a colon, sentences pointing back to something not shown, and page headers inside clauses. Punctuation is not
where the structure is.

**Second attempt: take the structure from the page layout** ([M54](progress/M54_layout_context_plan.md)). Layout analysis models
label list items, headings, headers and footers. We wrote down the same marks before testing on two further documents. Usable
went from 30% to 40% on an Irish accessibility guide and from 47% to 73% on a French planning regulation. **Not kept:** the model
called a real requirement line a page header and the change deleted it, which an existing test caught. Our "nothing lost" count
had missed it, because it left out whatever the model itself had labelled as header or footer. The lesson is a design rule:
**a model may add context, and may never remove the source's words.**

**Drafting rules from the French guide** ([M51](progress/M51_moroccan_documents_plan.md), part 2). Of 20 clauses with a number,
18 got no rule, with the reason shown, and 2 reached approval. **Both were wrong**: one measured the opening height where the
sentence limits the sill height, and one asked for *at least one* wide corridor where the sentence means *every* corridor.
Drafting on this guide is not usable today. The second fault is the kind worked cases are built for: one case shows corridors of
1.19 m and 1.20 m, the rule accepts them, and a reviewer reading the sentence blocks it. The first would likely pass them,
because only the name of the measured quantity gives it away.

## 6. What we are working on next, and why

| Weakness we measured | What published work suggests | Our plan |
| --- | --- | --- |
| A rule that measures the **wrong quantity** looks right | [ClarifyGPT](https://dl.acm.org/doi/10.1145/3660810) samples several programs, runs them on the same inputs and asks only where they differ (their Pass@1 for GPT-4: 71% to 81%) | Draft each rule several times, run all on shared worked cases, ask the reviewer where they disagree. To be tested with the local model: **not built** |
| A **missing condition** is invisible to cases | Turning a rule back into words and re-formalizing cannot see an omission made both times, as its authors note ([roundtrip verification](https://arxiv.org/html/2604.25031)) | Check the sentence: when it says "unless", "except", "where", "sauf" and the rule holds nothing for it, show those words before approval. **Built** after a test with marks set first ([M53](progress/M53_missing_condition_warning_plan.md)): 92% of its warnings were right (mark 60%), but it found only 48% of sentences with a condition (mark 80%, missed). Shown with that limit written on the screen |
| A review saves time only when it covers enough | [Seattle's evaluation of an AI pre-screening tool](https://www.seattle.gov/documents/Departments/Performance/Publications/2026CivCheckEvaluationReport.pdf): 92% agreement on plan review checks, and broader coverage is what removes review cycles | Report coverage per requirement, as the product already does, and widen what can be checked |

## How much of each source we read

We read the abstracts and relevant passages that our searches returned for most papers, and fetched the main text of ARCHER and
the Seattle report. We have not reproduced anyone's results. Figures from other work are theirs, on their data, and are not
comparable with ours. Earlier notes on related work: [related_work.md](related_work.md).

## The record

| Test | Question | Outcome |
| --- | --- | --- |
| [M33](progress/M33_vision_held_out.md) | Two vision models agreeing | missed |
| [M35](progress/M35_visual_search_plan.md) | Visual search on chosen areas | met |
| [M39](progress/M39_visual_search_whole_sheets_plan.md) | Visual search on whole sets | met |
| [M41](progress/M41_find_then_verify_plan.md) | Find, then verify | met |
| [M42](progress/M42_legend_as_example_plan.md) | The legend as example | met (32B, one legend) |
| [M43](progress/M43_calibrated_silence_plan.md) | Confidence threshold | missed |
| [M44](progress/M44_checks_around_the_model_plan.md) | Checks against a bigger model | checks met, bigger model missed |
| [M45](progress/M45_small_verifier_plan.md) | A smaller checking model | missed "small enough" |
| [M46](progress/M46_look_again_closer_plan.md) | Look again, closer | not run |
| [M50](progress/M50_worked_cases_plan.md) | Worked cases before approval | two marks met, case count missed |
| [M51](progress/M51_moroccan_documents_plan.md) | Official Moroccan documents | splitting missed; drafting inconclusive (0 of 2 rules right, 18 of 20 refused); French plan met (36/36) |
| [M52](progress/M52_self_contained_requirements_plan.md) | Self contained requirements | missed; removed |
| [M53](progress/M53_missing_condition_warning_plan.md) | Warning for a condition the rule lacks | warnings right 92%, found 48% (mark missed); shown with the limit stated |
| [M54](progress/M54_layout_context_plan.md) | Context from the page layout | missed; removed |
| [M55](progress/M55_contrast_cases_plan.md) | Rival drafts choose the worked cases | not run to the end (13 of 400 sentences); no result |
| [M56](progress/M56_turned_pages.md) | Tables on turned pages (a repair, measured before and after) | 28 of 36 expected findings before, 36 of 36 after; one new false failure |
| [M57](progress/M57_recheck_the_comments_plan.md) | The next round answers a check's comment by running the check | met: no unrepaired comment called resolved; repaired ones recognised 83% against 15% |
| [M58](progress/M58_one_more_caption.md) | One more caption must not hide the drawing (a repair, measured before and after) | with a caption added, 30 of 36 expected findings before, 36 of 36 after |
