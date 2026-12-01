# Method: definitions, properties, algorithms and evaluation

The technical companion to [RESEARCH_AND_DESIGN.md](RESEARCH_AND_DESIGN.md). Every statement here is about code in this
repository; the file is named beside it.

## 1. Rules

A rule is data, not code: a tree in a finite expression language (`interpreter/schema.py`). No generated code is evaluated.

```
program   ::= (applicability, exemption, requirement, sources, unresolved, not_checked, advisory)
expr      ::= literal(value, unit)
            | fact(entity, name)
            | all(expr+) | any(expr+) | not(expr)
            | eq | ne | lt | le | gt | ge | add | sub | mul | div (expr, expr)
            | forall | exists (collection, variable, where?, body)
            | count (collection, variable, where?)
            | sum | min | max (collection, variable, where?, body)
            | path_exists(origin, destination, via, filters) | linked(a, b, via)
```

Before a rule can run (`interpreter/validate.py`, `interpreter/review.py`):

* **Typing and units.** Each expression has a type and a unit. Comparing or adding quantities needs the same dimensions and the
  same scale, found by dimensional analysis over unit expressions (`interpreter/units.py`); a length cannot be compared with a
  pressure, nor centimetres with metres unnoticed.
* **Scope.** A variable is bound by its quantifier or path filter; shadowing is refused.
* **Provenance.** Each rule cites spans of the source document by offset and quoted words, checked against the document, and
  must cite the clause it was drafted from.
* **Authority.** Approval needs a named reviewer and a second reading made for this exact program and context (a fingerprint
  rejects a stale one); an approved program records who approved it.

## 2. Meaning of a rule when information is missing

Drawings are read imperfectly, so the engine (`interpreter/runtime.py`) evaluates in a **three valued logic** (strong Kleene):
every value is true, false or unknown.

* A fact that is absent, has no value, is not trusted, or conflicts with another reading is **unknown**.
* `all` is false if any part is false, else unknown if any part is unknown, else true; `any` is its dual; `not` keeps unknown.
* A collection carries two flags: whether its members are trusted and whether it is **complete**. Over an incomplete collection,
  `forall` and `exists` include the possibility of members not seen: a violation found among the seen members stands, but "all
  satisfy" cannot be concluded. `count`, `sum`, `min` and `max` over an incomplete collection are unknown. `forall` over an
  empty collection is unknown, so an obligation is never certified over a scope that may be wrongly bound.
* Paths: a connection counts only when trusted; "no route exists" is concluded only when the room graph is complete.

The outcome follows in this order: unresolved interpretation → `UNRESOLVED`; applicability false → `NOT_APPLICABLE`;
exemption true → `EXEMPT`; applicability unknown → `UNRESOLVED`; requirement true → `SATISFIED`; requirement or exemption
unknown → `UNRESOLVED`; otherwise `VIOLATED`. A rule that leaves part of its sentence unchecked can report a violation but
never `SATISFIED`.

### Property: missing information never reverses a decision

Let *d(o)* be the decision of outcome *o*: *correct* for `VIOLATED`; *nothing* for `SATISFIED`, `EXEMPT`, `NOT_APPLICABLE`;
*open* for `UNRESOLVED`. Let *I′* be inputs obtained from *I* by removing facts, removing their values or their trust, or
declaring collections incomplete with some members removed. Then

> if *d(run(r, I))* ≠ *open*, then *d(run(r, I′))* ∈ { *d(run(r, I))*, *open* }.

So a violation never becomes a pass, and a pass never becomes a violation, because something was not read.

**How it is checked:** a randomized test (`tests/unit/test_information_monotonicity.py`) over 300 random rules, several
situations each and six degradations of each (more than 5,000 comparisons required by the test), with a fixed seed. It is a
test, not a proof, and it does not cover path or connection rules.

**What the test taught us.** First stated over the five outcomes, the property was false: when the fact deciding an exception
is lost while the requirement is known to hold, `EXEMPT` becomes `SATISFIED`. Both mean nothing to correct, so decisions are
preserved and the finer label is not.

## 3. Worked cases before approval (`interpreter/cases.py`)

**Goal:** a small set of situations on which a person who knows the requirement would disagree with a wrong rule.

**Inspiration:** modified condition and decision coverage. Ours is a variant over *values*, not only over boolean conditions.

```
variables  := every fact the rule reads (per thing it is read on), every "how many" of a counted collection,
              and, per collection, whether there is a second thing
domain(v)  := yes/no: {yes, no}; text: the strings compared with, and one other;
              number: for each limit L compared with v: {L - δ, L, L + δ}, δ one step of L's precision
              (and shares of 100 for parts of sums and ratios)
pool       := all situations if at most 3000, else 3000 drawn with a seed derived from the rule
for each v (facts, then counts, then "second thing"):
    pick a context c from the chosen cases or the pool where changing only v changes the answer,
    preferring more changes, more distinct answers, and reuse of cases already chosen
    add the cases (c with v = x) for every x in domain(v)
add one case for each decision not yet shown
present in an order given by a hash of each case's words (it says nothing about the answers)
```

**Properties.** Deterministic for a given rule. Every shown answer is computed by the same engine that checks drawings.
**It cannot reveal a missing condition:** no variable exists for something the rule never reads. This follows from the
construction, and the planted error test confirms it (0 of 482 removed conditions caught).
**Cost:** at most *O(V · (C + P) · D)* engine runs for *V* variables, *C* chosen cases, pool size *P* ≤ 3000 and domain size
*D*, with memoised answers.
**Not supported:** rules about routes and connections, rules naming one element, counts above 1000.

## 4. Picture search suggestions (`app/lookhere.py`, `scripts/find_verify_*`)

Each page is cut into 4 × 4 overlapping tiles. A late interaction visual retrieval model (`vidore/colqwen2-v1.0-hf`) orders
all tiles of a set for a query; a vision language model (`Qwen/Qwen3-VL-32B-Instruct`, temperature 0) is asked about the first
10; the first 3 it says yes to are shown, with its box. **Frozen before the test.** The import redraws every tile from the
submission's own file and refuses on any difference, so suggestions cannot be shown on another drawing. A test asserts that no
module that decides anything imports them.

## 5. Evaluation

### Protocol

Pass marks, data and scorer are committed and pushed **before** the run; the page is not edited afterwards except to add
results, and every departure is written as one. Where a person's judgement is needed, it was an AI assistant's
([who graded](WHO_GRADED.md)).

### Main results with 95% intervals

Wilson score intervals, computed from the counts. They describe sampling uncertainty only, not the other threats below. Items
from one document or drawing set are not independent, so the true uncertainty is wider than shown.

| Result | Count | Share | 95% interval |
| --- | --- | --- | --- |
| Visual search, right area in first 3, chosen areas (M35) | 23/24 | 95.8% | 79.8 to 99.3 |
| Visual search, whole sets (M39) | 12/17 | 70.6% | 46.9 to 86.7 |
| Find then verify: a right place for drawn things (M41) | 14/17 | 82.4% | 59.0 to 93.8 |
| Find then verify: shown areas right (M41) | 28/34 | 82.4% | 66.5 to 91.7 |
| Find then verify: silent for absent things (M41) | 21/23 | 91.3% | 73.2 to 97.6 |
| Legend as example: recall (M42) | 24/31 | 77.4% | 60.2 to 88.6 |
| Right rules on decidable lines, 7B with checks (M44) | 7/10 | 70.0% | 39.7 to 89.2 |
| Suggested boxes on the thing, demonstration set, AI check (M49) | 56/71 | 78.9% | 68.0 to 86.8 |
| Worked cases: comparison turned round caught (M50) | 552/552 | 100% | 99.3 to 100 |
| Worked cases: limit changed caught (M50) | 550/551 | 99.8% | 99.0 to 100 |
| Worked cases: removed condition caught (M50) | 0/482 | 0% | 0 to 0.8 |
| Missing condition warning: sentences with a condition found (M53) | 22/46 | 47.8% | 34.1 to 61.9 |
| Missing condition warning: warnings right (M53) | 22/24 | 91.7% | 74.2 to 97.7 |

**What the intervals say:** on the retrieval and vision tests the samples are small enough that several differences between
methods would not be resolved. The comparisons we act on are the large ones (bad rules 92 against 11; text search against
visual search on whole sets), and each is still from a few documents.

### Threats to validity

* **Construct.** "Usable clause", "bad rule" and "right area" are judgements. M41 scored areas, and we later found its figure
  does not say how often the box is right (M49).
* **Internal.** The AI that graded also helped build what it graded. Committing keys before runs protects the order, not the
  correctness of the keys. The M44 checklists were used while the checks were built.
* **External.** Two residential drawing sets for retrieval, one legend, four checklists; mostly English. On official Moroccan
  documents in French the splitter failed its mark (M51).
* **Human factors.** M50 assumes a reviewer who always answers rightly. No plan reviewer has used the product.

### Reproducing

| Result | Command |
| --- | --- |
| Soundness property | `pytest tests/unit/test_information_monotonicity.py` |
| Worked cases, planted errors (M50) | `python scripts/worked_cases_eval.py` (seed 20261130, about 2 minutes on 14 processes) |
| Find then verify scoring (M39 to M43) | `python scripts/find_verify_score.py <pack> <results>` after `find_verify_pack.py` and the GPU job |
| Moroccan documents, splitting (M51) | `scripts\run_m51_split_laptop.cmd` (documents downloaded from the addresses on the page; not committed) |
| Self contained requirements (M52, removed) | at commit `da2b0a4`: `scripts\run_m52_laptop.cmd` |
| Missing condition warning (M53) | `python scripts/m53_sample.py reports/m53`, then `python scripts/m53_score.py reports/m53` |
| French plans with planted errors (M51 part 3) | `python scripts/m51_part3.py reports/m51` |
| Context from the page layout (M54, removed) | at commit `8842856`: `python scripts/m54_split.py reports/m54` |

Drawings and requirement documents are not redistributed; each page gives their source.
