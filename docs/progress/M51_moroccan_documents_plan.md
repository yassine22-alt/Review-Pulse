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
