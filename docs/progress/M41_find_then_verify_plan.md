# M41: find, then verify (plan, written before any run)

Written 29 November 2026. **When this page is written, no page of the two new sets ([M39](M39_visual_search_whole_sheets_plan.md))
has been rendered or looked at, no key exists and no model has run on them.** The rules below are not edited after the first
run; any departure is written as one.

## Why

* A visual search orders places. It always returns some, also for a thing the set does not hold ([M35](M35_visual_search_plan.md)).
* A larger vision model asked "is it here?" on tiles found 39 of 46 things drawn without words, with 7 wrong yes answers of 167
  ([M33](M33_vision_held_out.md)). I noticed that after the run, so it is a lead, not a result.
* Asking such a model about every tile of every set is slow. The two together may be usable: search proposes, the model checks.
* Published work points the same way: visual search finds the right sheet well, and the weak part is reading what is on it
  (PlanSightRAG, arXiv 2608.26091, civil standard plans); general vision models count doors and windows badly (AECV-Bench,
  arXiv 2601.04819). So nothing here counts anything or feeds a verdict.

## The method, frozen

1. `vidore/colqwen2-v1.0-hf` orders all tiles of a set for the query, as in M39. The first **10** are kept.
2. `Qwen/Qwen3-VL-32B-Instruct` (Apache 2.0) is asked about each of the 10, one picture and one object at a time: is the object
   visible in this picture; answer yes or no, and if yes give one box. Temperature 0.
3. Shown to the reviewer: the first **3** tiles with a yes, in the search's order. With no yes, nothing is shown.

The sets, tiles, queries and key are those of M39. The key also settles which queries have **no** right tile in a set: M39
leaves them out, and here they are the test of saying nothing. The wording of the question is the one in
`scripts/find_verify_cluster.py` at the commit that adds this page's key.

## Pass marks, decided now

| | Mark | On |
| --- | --- | --- |
| A. A right tile is among those shown | at least **50%** | drawn only queries with a right tile |
| B. Shown tiles that are right | at least **70%** | all tiles shown for drawn only queries and absent queries |
| C. Nothing is shown | at least **70%** | queries whose object is nowhere in the set |
| D. Not much worse at finding than search alone | A is at most **10 points** under the search's own first 3 | the same queries as A |

With fewer than 10 queries for A, or fewer than 5 for C, the result is **inconclusive**.

* **If A to D are all met:** the app may show these places as "picture search: look here", with the box, always labelled as a
  suggestion that can be wrong, never as evidence a requirement is met, and never in a verdict or the correction list unless a
  reviewer adds it. It runs as a separate GPU job whose results the app imports.
* **If any is missed:** nothing from it is shown as checked, and this page records where it failed.

## What this cannot show

Two residential sets in English. The key is written by an AI assistant and checked by nobody; a place the key misses makes a
right suggestion count as wrong. A pass is not evidence that reviewers find the suggestions useful.

## Changes made before the first run (29 November)

No page has been keyed and no model has run on the new sets when this section is written.

* **Order.** The job is sent to the cluster **before** the key is written, so that the two can happen at the same time. The key
  is still blind: it is committed and pushed before any score or answer is copied from the cluster, and the job's log prints
  only counts. Until then nobody reads the results.
* **Queries.** Only the phrases that ask for a drawn thing are used (28, listed in `scripts/find_verify_pack.py`). Phrases
  asking for something written (a value, a note, a name) are left out: finding writing is the text search's work, and the pass
  marks count only drawn things. Near duplicate phrases are merged. I had seen small overviews of the San Jose pages when I
  made this change; the rule does not depend on what is on them.
* **The script** is `scripts/find_verify_cluster.py` as committed with this section. It also records the model's probability
  of "yes" ([M43](M43_calibrated_silence_plan.md)). The demonstration set is run in the same job and counts for nothing.

## Results (added 30 November, after the run)

The same job. `Qwen/Qwen3-VL-32B-Instruct` was asked about the first 10 tiles of each query. All 9716 questions of the job were
answered, none failed.

| Mark | Needed | Got | |
| --- | --- | --- | --- |
| A. A right tile among those shown (17 drawn only queries) | at least 50% | **82%** (14) | met |
| B. Shown tiles that are right (34 shown) | at least 70% | **82%** | met |
| C. Nothing shown for an object the set does not hold (23 queries) | at least 70% | **91%** (21) | met |
| D. Not more than 10 points under search alone (71%) | at least 61% | 82% | met |

**All four marks are met.** Checking did two things at once. It found more than the search's own first 3 (82% against 71%),
because it can reach a right tile further down the first 10. And it mostly said nothing for things that are not there, where
search alone always returns 3 places.

**A stricter count I added after seeing the results:** objects' uncertain places are left out of the pools by the plan. Counting
every uncertain tile that was shown as wrong instead changes B to 80% (one such tile); A and C do not change. Seven objects
for which the key knows only uncertain places are in neither test.

**What the plan says follows:** the app may show these places as "picture search: look here", with the box, labelled as a
suggestion that can be wrong, never as evidence that a requirement is met, and never in a verdict or the correction list unless
a reviewer adds it. It runs as a separate GPU job whose results the app imports. Built the same day: [M49](M49_look_here_in_the_app.md).

**Limits.** Two residential sets in English. About one shown place in five is wrong. 2 of 23 absent objects still got a place.
The counts are small. The key was made by an AI assistant and checked by nobody. No reviewer has tried the suggestions.
