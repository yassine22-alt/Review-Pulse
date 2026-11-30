# M51: official Moroccan building documents (plan, written before any of them is downloaded)

Written 30 November 2026. **When this page is committed, none of the four documents has been downloaded, opened or run.** I
have seen only their web addresses and short search result snippets. The marks are not edited after the first run; any
departure is written as one.

## Why

The product gets a Moroccan name and identity. That must not be paint only: it has to be tried on the documents a Moroccan
office would load, in French, with their layout. Nothing in this test makes the product know or certify Moroccan law.

## Documents (French, published by Moroccan public bodies; not committed to the repository)

| Short name | What | Address |
| --- | --- | --- |
| ACC | Guide to applying the accessibility rules | `aut.gov.ma/s/website/guides/03.pdf` |
| RGC | Decree 2-18-577, general construction regulation (permits) | `muat.gov.ma/sites/default/files/reglement.pdf` |
| RTCM | Decree 2-13-874, energy performance of constructions | `mhpv.gov.ma/wp-content/uploads/2018/03/reglement-general-de-construction.pdf` |
| RPS | Seismic regulation RPS 2000, 2011 version | `mhpv.gov.ma/wp-content/uploads/2018/03/reglement-parasismique-2000.pdf` |

A document that cannot be downloaded is reported and left out; no other is put in its place. The splitter is run **as it is**
on the first run. If a fault is fixed afterwards, the first figures stay on this page.

## What is measured

**Part 1, no model: reading the documents.** For each document the app's splitter makes its clauses. A sample of 30 clauses a
document (all of them when fewer), drawn with seed 20261130, is read against the page it comes from.

A clause is **usable** when it is one requirement or one item of a list with enough of its lead in to be understood, not cut in
the middle of a sentence, not two articles run together, and not page furniture (a header, a page number, a table of contents
line). A clause that is plainly not a requirement (a preamble, a signature) but whole counts as usable.

| Mark | Needed | On |
| --- | --- | --- |
| A. Usable clauses | at least **80%** | the sample of each document, each judged on its own |
| B. No clause text invented | every sampled clause's words are on its page, apart from joined lines and removed hyphens | all samples |

**Part 2, with the local model: drafting rules in French.** The 20 clauses of ACC that hold a number with a unit, drawn with
the same seed, are read by the app (the local 7B model and all its checks), on a synthetic French metric plan. Each rule that
reaches the approval screen is compared with its sentence.

| Mark | Needed | On |
| --- | --- | --- |
| C. Rules at the approval screen that say what the sentence says | at least **7 in 10** | rules that reached the screen; inconclusive under 5 |

Also reported, without a mark: how many clauses got a rule, how many got none and why, the time taken, and for each rule
whether its worked cases ([M50](M50_worked_cases_plan.md)) would show its fault to a reader who knows the sentence.

Part 2 takes longer than a few minutes on my laptop, so it runs only when I start its script.

**Part 3, no model: a French plan.** The synthetic French metric plans with planted errors are checked with the built in
checks. **Mark D: every planted error found** (the same standard as for the other synthetic plans). Synthetic plans say nothing
about real Moroccan drawings, which I do not have.

## Who reads, and the limits

All readings are by an AI assistant, checked by no person ([who graded](../WHO_GRADED.md)). Four documents, one drafting
sample from one document. French only: the Arabic official texts are not tried and nothing is claimed about Arabic. No
Moroccan reviewer or architect has seen the product.

## Changes made before the first run (30 November)

Two addresses did not work (one "not found", one domain that does not resolve). The splitter had not run on any document.

* **ACC** is taken from the link the Ministry's own accessibility page gives
  (`matnuhpv.gov.ma/wp-content/uploads/2020/04/Guide-.pdf`, linked from `mhpv.gov.ma/fr/batiments-%C2%A7-accessibilite/`). It
  is meant to be the same guide; I check its title page when reading the sample.
* **RGC** is taken from the Ministry of Justice's legal portal (`adala.justice.gov.ma`), which publishes the same decree,
  2-18-577.
* RTCM and RPS came from the addresses above.

## Results of part 1, first run (30 November, the splitter as it was)

The sample numbers judged usable are in `benchmarks/morocco_split_m51.json`. Read by an AI assistant.

| Document | Pages | Clauses made | Usable in the sample of 30 | Mark A (80%) | Time to split |
| --- | --- | --- | --- | --- | --- |
| ACC, accessibility guide | 65 | 158 | **3** (10%) | missed | 67 s |
| RGC, construction decree | 62 | 138 | **16** (53%) | missed | 697 s |
| RTCM, thermal decree | 23 | 134 | **7** (23%) | missed | 33 s |
| RPS, seismic code | 134 | 1987 | **2** (7%) | missed | 242 s |

**Mark A is missed on all four. Mark B is missed too.** What went wrong:

* **Numbers in tables are damaged.** In the thermal decree, `≤ 0,75` comes out as `≤075 ,`: the decimal comma is moved away
  from its number. A rule drafted from such a row could take 75 for 0.75. This is the most serious fault: a number check
  against the clause's own text cannot see it.
* **Words in table cells are glued together** (`Feuxdecirculation`, `SidiAbderrazak`).
* **Contents pages become clauses** (16 of the 30 samples of the accessibility guide).
* **List items are cut from their lead in**, and lead ins stand alone with no items ("Les portes intérieures accessibles doivent
  avoir :").
* **Table rows come without their column names** (most of the seismic code's sample is a list of communes and zone numbers).
* Two documents have pages with no text to select (5, 2 and 6 pages in three of them): nothing of those pages is read.
* One clause of the decree carries the Justice Ministry's page stamp.

The running text of the decrees (whole articles) splits well. **As it is, the product is not ready to review against these
documents**, and nothing about Moroccan requirements is claimed.


## One fix after the first run: table cells

The damaged numbers and glued words came from the table library's own cell text: a decimal comma that sits a little lower in
the PDF was put on a line of its own, and spaces between words were dropped. Cells are now made from the page's own words
whose middle lies in the cell, in the PDF's reading order. On the damaged rows of the thermal decree every figure now reads as
printed (`0.75`, where it was `075 .`). On a few pages of a large English document (UK fire safety volume) cells that were glued
together now read with their spaces, so the fault was there too and had not been measured. The 1614 tests pass. **The mark A
figures above are not measured again**, and the other causes (contents pages, list items without their lead in, table rows
without column names) are not fixed.

## Note on the name (30 November)

This page was written when I meant to rename the product. **The product keeps its name, ReviewPulse.** What is Moroccan is the
sample content (made up people, office and places), the French interface and this test.

