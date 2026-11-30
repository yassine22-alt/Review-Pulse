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

