# M52: requirements that can be read on their own (plan, written before the code)

Written 30 November 2026. **When this page is committed, no code of this change exists and neither held out document has been
downloaded or opened.** I have seen their addresses and short search result snippets. The marks are not edited after the first
run; any departure is written as one.

## Why

Everything after the splitter depends on it. On four official Moroccan documents ([M51](M51_moroccan_documents_plan.md)) only
7% to 53% of sampled clauses could be used: list items without the sentence that introduces them, lead ins without their items,
contents pages taken for requirements, and table rows without column names. None of these is particular to Morocco.

Work that turns regulations into rules makes each item of a list a requirement of its own and attaches the introducing phrase
to it (Fuchs and others, building regulations, ScienceDirect S1474034624003835). Document work gives each passage the path of
its parents (Hi-SCCG, Scientific Reports 2026). A table is read best when related cells sit close together (arXiv 2610.24798).

## The change, general, no model

1. **Lead ins:** a list item carries the sentence that introduces its list. A lead in whose items follow is not offered as a
   requirement of its own.
2. **Contents pages:** lines of a table of contents are not requirements.
3. **Table rows:** a row carries its column names ("column: value"), when the table has a header row.

## Documents for the test

| Short name | Address | Role |
| --- | --- | --- |
| CASA | `auc.ma/wp-content/uploads/2022/05/RG-1.pdf` | held out |
| AUTO | `mhpv.gov.ma/wp-content/uploads/2021/11/Guide-Autoconstruction.pdf` | held out |
| ACC, RGC, RTCM, RPS | as in M51 | development: I have read their samples, so their figures prove nothing |

A held out document that cannot be downloaded is reported and left out.

## Measures and marks

For each held out document, the splitter before this change and after it each give their clauses. From each, 30 are drawn with
seed 20261201 and judged **usable or not** by the definition of M51 (one requirement or one list item with enough of its lead
in to be understood; not cut; not two articles together; not page furniture). All samples of a document are judged together in a
mixed order, without being told which splitter made which.

| Mark | Needed | On |
| --- | --- | --- |
| A. Usable after the change | at least **70%** | each held out document |
| B. Better than before | at least **20 points** more usable, or A already met before and not worse | each held out document |
| C. Nothing lost | at least **97%** of the distinct words of the old clauses that are not contents lines are still in some new clause | each document, all six, by a program |
| D. Nothing else broken | all tests pass | |

70% and not the 80% of M51: I do not know that the change is enough for 80%, and I would rather learn how far it goes than set a
mark to be argued with.

* **If A to D are met on both:** the change stays.
* **If A or B is missed:** the change stays only if B's direction holds (not worse) on both, and the page says what still fails.
* **If C or D is missed:** the change is not kept as it is.

## Limits

Two held out French documents from Moroccan public bodies; no English one (the English documents I have were all split during
earlier work). The judge is an AI assistant, checked by no person, and wrote the change: judging mixed and unlabelled reduces
but does not remove that. Usable is not the same as correct.

## A correction to a citation (30 November)

Above I wrote "Fuchs and others" for the paper on turning building regulations into rules (ScienceDirect
S1474034624003835). I had only read an excerpt, which did not show its authors. The paper is cited by its address; the
author names are not confirmed.


## A limit seen before the run

A trial of the script on a tiny made up PDF showed that the blinding is only partial: an entry of the new splitter often shows
its introducing sentence or column names on a line of their own, so the judge can often tell which splitter made it. The
definition of usable is applied to what is shown either way. The comparison should be read with that in mind.

## A change to how the script runs (before any result)

The first start spent more than half an hour on CASA, a scan, without finishing: its OCR ran once for each splitter although
both read scanned pages the same way. The script now reads each scanned page once for both, keeps it for a rerun, and takes
CASA last. No sample had been made. The measures and marks are unchanged.

## Results (30 November, after the run): missed, and the change is removed

The samples were judged with both splitters' entries mixed, and the judgements were committed before the key files were opened
(`benchmarks/self_contained_m52_judgements.json`). The run's counts are in `benchmarks/self_contained_m52_summary.json`.

| Held out document | Old splitter usable | New splitter usable | A (70%) | B (20 points better) |
| --- | --- | --- | --- | --- |
| AUTO | 18 of 30 (60%) | 17 of 30 (57%) | missed | missed |
| CASA | 20 of 30 (67%) | 19 of 30 (63%) | missed | missed |

| Mark | Result |
| --- | --- |
| C. Nothing lost, all six documents | **met**: every counted word kept on all six |
| D. All tests pass | met when the change was committed (1625 passed) |

**As the plan says:** with A or B missed, the change stays only if it is not worse on both documents. It is lower by one
entry on each, which the samples cannot tell apart from no difference. The rule was set before the run, so **the change is
removed** from the product (it remains in the history, commit `fac40b8`; the script runs at commit `da2b0a4`). The table cell fix
of [M51](M51_moroccan_documents_plan.md) was a separate change and stays.

**Why it did not help here.** The introducing sentences I handled are the ones ending in a colon. In these two documents most
failures were something else:

* list items and procedure steps whose list is introduced **without** a colon, or by a heading;
* sentences that point back ("Celui-ci", "Elle", "Cette déclaration") with their antecedent not shown;
* running page headers inside the text of a clause;
* long advisory prose with several topics in one entry;
* fragments of cost tables without the line saying what is charged.

**What changes:** the next attempt should take the structure from the page layout (indentation, bullet position, headings),
not from punctuation, and remove running headers inside text blocks. It needs new held out documents, since these two are
now read.


**In the history:** the code of the removal is in commit `2e64a4a`, whose message names only the plan of M54: the removal was
already staged when that plan was committed. The tests ran on that code right after (1621 passed).
