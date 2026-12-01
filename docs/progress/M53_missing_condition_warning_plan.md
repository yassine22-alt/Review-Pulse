# M53: warn when the sentence has a condition the rule does not hold (plan, written before the code)

Written 30 November 2026. **When this page is committed, no code of this warning exists, and no requirement of the test sample
has been drawn.**

## Why

Worked cases catch no removed condition: 0 of 482 planted ([M50](M50_worked_cases_plan.md)). Turning a rule back into words
and formalizing it again cannot see an omission made both times, as the authors of that approach note
(arXiv 2604.25031). What can see it is the source sentence: the condition is written there.

## The warning, no model

* **Words of exception** (English and French: except, unless, excluding, other than, need not, not required; sauf, à
  l'exception de, à l'exclusion de, excepté, hormis, à moins que, ne s'applique pas, dispensé). The warning is raised when the
  sentence has one and the drafted rule has no exception.
* **Words of application** (where, when, if, in the case of; lorsque, lorsqu', quand, si, s'il, dans le cas, en cas de). The
  warning is raised when the sentence has one and the rule has neither a condition of application nor a filter on the things it
  ranges over.
* Not raised when the rule already lists those words among the parts it does not check.
* It quotes the words, from the cue to the next punctuation, in the second reading of the check. Like every note there, the
  reviewer must say they read it before approving. It never blocks by itself and never changes the rule.

## The test

**Sample:** from the requirements the splitter of [M52](M52_self_contained_requirements_plan.md) offers on its two held out
documents (CASA, AUTO), all those holding a number, up to 60 a document drawn with seed 20261202.

**Judging first:** each sampled requirement is judged, **before the detector has run on any of them**, as having or not having
an exception or a condition of application: a part of the sentence that makes the obligation hold for some cases and not
others. The judgements are committed and pushed. Then the detector runs.

| Mark | Needed | On |
| --- | --- | --- |
| A. Requirements with such a part that get a warning | at least **80%** | those judged to have one |
| B. Warnings that are on such a requirement | at least **60%** | all warnings raised |

With fewer than 15 requirements judged to have such a part, the result is **inconclusive**.

* **If A and B are met:** the warning is shown in the app.
* **If B is missed:** it is not shown: a warning that is usually wrong teaches reviewers to ignore warnings.
* **If only A is missed:** it may be shown, with the page saying how many it misses.

The detector's words are written above and not changed after the first run.

## Limits

French only in this test (the held out documents are French). The judge is the AI assistant that wrote the detector's word
list, checked by no person; judging before running the detector reduces that bias and does not remove it. The test says whether
the warning finds sentences with conditions, not whether a reviewer then fixes the rule.

## A change before the sample is drawn

[M52](M52_self_contained_requirements_plan.md) missed its marks and its change was removed. The sample of this test is
therefore drawn from the requirements offered by the splitter **as it is now** (without that change), on the same two documents.
Their M52 samples have been read; the detector's words, written above before that reading, are not changed.

## Results (1 December 2026)

96 requirements were judged (46 with a condition), the judgements
([missing_condition_m53_judgements.json](../../benchmarks/missing_condition_m53_judgements.json)) pushed, and only then the
detector run ([score](../../benchmarks/missing_condition_m53_score.json), `python scripts/m53_score.py reports/m53`).

| Mark | Needed | Result | 95% interval (Wilson) |
| --- | --- | --- | --- |
| A. Requirements with a condition that get a warning | 80% | **missed**: 22/46 = 47.8% | 34.1 to 61.9 |
| B. Warnings that are on such a requirement | 60% | met: 22/24 = 91.7% | 74.2 to 97.7 |

**Decision, by the rule set before the run:** only A is missed, so the warning may be shown, with the page saying what it
misses. **It is in the app**, in the second reading of a drafted check; approving needs "I read these notes", and the screen says
the warning found about half of the sentences with a condition in our test.

**What it misses (24).** Mostly conditions with **no cue word**: the scope written as a phrase ("Dans les zones de villas",
"pour la zone urbaine A", "Pour les parkings de moins de 50 places" in a long article), a threshold on the subject ("les hôtels
de plus de 150 chambres", "inférieur ou égal à 300.000 DH", "si la superficie..." written against the unit without a space), and
fee brackets ("Entre 1.000.001 DH et 5 millions"). The two false warnings are on long descriptive passages with no obligation.
The word list was not changed after the run.

**A false warning seen after the decision.** On our own English test document, "…without passing through a bathroom, a WC or a
bedroom **other than** itself" is warned about, although the drafted rule does hold it (routes never count the room they start
from as one passed through). The reviewer has to read the note and tick that they did; the automated tests expect exactly this
one note.

**Limits.** French only. One judge, an AI assistant that also wrote the word list, checked by no person; it judged before running
the detector, but it knew the list. The test measures whether sentences with conditions are found, not whether a reviewer then
fixes the rule.
