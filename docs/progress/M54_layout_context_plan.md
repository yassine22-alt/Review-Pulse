# M54: context from the page layout (plan, written before the code)

Written 1 December 2026. **When this page is committed, no code of this change exists and neither held out document has been
downloaded or opened.** I have seen their addresses and short search result snippets.

## Why

[M52](M52_self_contained_requirements_plan.md) missed: it took structure from punctuation, and in real documents most lists are
introduced without a colon, sentences point back ("Celui-ci", "This declaration"), and running headers sit inside clauses.
**The structure is in the page layout.** Layout analysis models trained on tens of thousands of annotated pages label list items,
section headings, page headers and footers (DocLayNet's classes; Docling's layout models, arXiv 2509.11720). PyMuPDF, already a
dependency, ships a small one (a graph network of about 1.3 million parameters, per its makers) that runs on an ordinary
processor; its makers report list item F1 0.87 on DocLayNet, above Docling's model in their comparison, which I have not
checked.

**What I tried before writing this:** the layout model on two pages of AUTO (read already), where it labelled a heading, its
seven numbered steps as list items and the page numbers as footers.

## The change, frozen

1. On every page that has text, the layout model labels the page's blocks.
2. Text in blocks labelled **page header or page footer** is not part of any requirement.
3. A requirement lying in a **list item** block carries, as context: the **section heading** above its list and the **text block
   that introduces the list** (the nearest text block before the first item of the run, with no heading between), whatever its
   punctuation. Another requirement under a section heading carries that heading.
4. A requirement beginning with a **pointing word** (Celui-ci, Celle-ci, Ceux-ci, Celles-ci, Il, Elle, Ils, Elles, Cette, Ces,
   Cet, Ce dernier, Cette dernière; This, These, Those, It, They, Such) carries the sentence before it.
5. Context is shown beside the requirement. **The requirement's own words and positions do not change.** Nothing is removed
   from the list of requirements except text of page headers and footers.

If the layout model is unavailable or fails on a page, the page is read as today.

## Documents

| Short name | Address | Role |
| --- | --- | --- |
| IE | `assets.gov.ie/static/documents/technical-guidance-document-m-access-and-use-2022.pdf` | held out, English |
| AUST | `aust.ma/sites/default/files/2022-03/Nouveau règlement d'aménagement.pdf` | held out, French |
| AUTO, CASA | as in M52 | development: read already, their figures prove nothing |

A held out document that cannot be downloaded is reported and left out. If a held out document is longer than 80 pages, the
test uses its first 80 pages, cut before any splitting, so a run stays practical.

## Measures and marks, the same as M52

30 requirements drawn from each splitter (before and after) for each held out document, seed 20261203, judged **usable or
not** by M51's definition in one mixed list without saying which splitter made each; judgements committed before the key is
opened. The blinding is partial, as in M52: context shows which splitter made an entry.

| Mark | Needed | On |
| --- | --- | --- |
| A. Usable after the change | at least **70%** | each held out document |
| B. Better than before | at least **20 points** more usable, or A met before and not worse | each held out document |
| C. Nothing lost | at least **97%** of the distinct words of the old requirements, **leaving out words found only in page headers and footers**, still in some new requirement or its context | each document, by a program |
| D. Nothing else broken | all tests pass | |

* **If A to D are all met:** the change stays.
* **If A or B is missed:** it stays only if not worse on both, and the page says what still fails.
* **If C or D is missed:** it is not kept.

## Limits

One English and one French document. The judge is the AI assistant that wrote the change, checked by no person. Usable is not
correct. The layout model's maker's benchmark is not reproduced here.

## A change made before any run

AUST's site refused the download (HTTP 403), and I did not try another way in. Left out as the plan says, the test would have no
French document. **Before any splitter ran**, I added one in its place, taken from the same search results and not opened:
**PLU**, the planning regulation of Anglet, from France's national planning portal
(`data.geopf.fr/annexes/gpu/documents/DU_64024/...`). It is French but not Moroccan. It is cut to its first 80 pages like any
long document (as is IE, which has 180). The measures and marks are unchanged.

## Results (1 December 2026): not kept

The judgements ([layout_context_m54_judgements.json](../../benchmarks/layout_context_m54_judgements.json)) were committed
before the keys were opened.

| Held out document | Usable, before | Usable, with layout context |
| --- | --- | --- |
| IE (English) | 9/30 (30%) | 12/30 (40%) |
| PLU (French) | 14/30 (47%) | 22/30 (73%) |

| Mark | Needed | Result |
| --- | --- | --- |
| A. Usable after | 70% on each | **missed**: IE 40% (PLU 73%, met) |
| B. Better | 20 points on each | **missed**: IE +10 (PLU +27, met) |
| C. Nothing lost, by the word count | 97% | met: IE 100%, PLU 100%, AUTO 99.9%, CASA 100% |
| D. All tests pass | all | **missed** |

**Why D failed, and why it matters.** On a synthetic multi page document the layout model labelled the requirement line itself,
near the top of each page, as a **page header**. Rule 2 deletes page header text, so all five requirements disappeared. The word
count of mark C did not see this kind of loss, because it leaves out words the model itself called header or footer: **we let
the model under test define what counted as lost.** The existing test caught it.

**Decision.** By the rule set before the code, D missed means **not kept**. Missing A and B alone would not have removed it
(it was no worse on either document). The code is removed; it can be run at commit `8842856`.

**What still failed in the new splitter's entries** (26 unusable of 60): lines of contents pages (7 of IE's 18); labels read
out of a diagram; lines that only introduce a list, and notes explaining an item, offered as requirements of their own; list
items cut at the end of a line or page; and in PLU, items such as a bare use ("carrières") shown under their zone without the
sentence that forbids it.

**What we keep from this.** The gain on the French document is large enough to be worth another test. A change that goes further
must (1) **never delete** text on a model's word alone, and (2) count lost text without asking the model being tested.
