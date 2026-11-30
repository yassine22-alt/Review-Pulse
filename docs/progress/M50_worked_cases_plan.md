# M50: decide the cases first, then approve (plan, written before the code)

Written 30 November 2026. **When this page is committed, no case generator and no scorer exists.** The marks below are not
edited after the first run; any departure is written as one.

## Why

* The weakest place of the method is approval. In [M44](M44_checks_around_the_model_plan.md), 11 bad rules of the larger model
  passed every automatic check. A person is then shown a rule in words and a button. People tend to accept what a tool proposes.
* Work on turning rules into programs relies on cases an expert labels: ARCHER (arXiv 2607.25566) has experts label pass and
  fail examples and tests each generated checker against them; it says how reliably experts do this is still to be studied.
  Test cases also expose many wrong formal specifications (arXiv 2510.23350, on another language than ours).
* Test selection has an old, general answer: show each condition changing the result on its own (modified condition and
  decision coverage, used for safety critical software), with values just below, at and just above each limit.

## The feature

Before a measured rule can be approved, the reviewer is shown a few **worked cases** made from the rule by a program (no
model): what the plan would show, for example "a door; its clear width: 0.89 m". For each one the reviewer says, **before
seeing what the rule says**: meets it, does not meet it, does not apply or is exempt, or cannot say. Then the rule's answers
are shown. While any given answer differs from the rule's, the rule cannot be approved. The answers are kept with the
approval, including whether any was changed after the rule's answer had been shown. The screen lists the only things the rule
looks at.

The cases are run by the same engine that checks drawings, so a case cannot say something the check would not do. Rules about
routes and connections get no cases; the screen says so and approval works as before.

## Changed before the first scored run

I tried the first version of the generator on one rule. For a door the rule does not cover, the engine says "met", and a
person would rightly say "does not apply": the three answers above would then block a correct rule. So a case has **two
answers: this needs a correction, or nothing to correct** (plus cannot say). This makes the test below harder, since an error
that only turns "met" into "does not apply" can no longer be caught, and such errors now count as changing nothing.

## The test, decided now

A planted error test, with a reviewer who always answers as the **intended** rule would. This is the most the cases can do; it
says nothing about how well people answer.

* **Rules:** 600 rules made at random with seed 20261130: one to four conditions (number against a limit, yes or no) joined by
  and, or and not, some with "applies when" or "unless", some over "every" or "at least one" thing of a kind, some counting
  things; and the three hand written demonstration rules where cases can be made.
* **Errors:** from each rule, one planted error of each kind that applies: (1) the comparison turned round; (2) "at least"
  swapped with "more than", or "at most" with "less than"; (3) the limit changed (doubled, halved, or moved by one step);
  (4) "and" swapped with "or"; (5) a "not" added or removed; (6) "every" swapped with "at least one"; (7) the exception
  removed; (8) "applies when" removed; (9) one condition of an "and" removed.
* The erroneous rule is the one under review: cases are made from **it**. The error is **caught** when for at least one shown
  case the intended rule's answer differs from the erroneous rule's.
* Errors that change no answer on any combination of the values tried (equivalent) are not counted. The values tried are those
  around the limits of both rules, with up to two things of a kind, as the scorer enumerates them.

| Mark | Needed | On |
| --- | --- | --- |
| A. Errors caught, kinds 1 to 5 | at least **95%** of each kind | non equivalent errors |
| B. Errors caught, kind 6 | at least **95%** | non equivalent errors |
| C. Cases a reviewer must answer | median at most **6**, 95 in 100 rules at most **10** | all rules with cases |

**Kinds 7 to 9 have no mark and I expect most to be missed.** A removed condition leaves nothing in the rule to make a case
from. Only the reviewer, reading the list of what the rule looks at, can notice. They are reported.

**Not measured at all:** a rule that measures the wrong quantity (the main kind of bad rule in M44). The case names the
quantity in words, so a reader can see it, but a program answering as the intended rule cannot show whether a person would.

* **If A to C are met:** the app requires the cases before approval.
* **If A or B is missed:** the cases may be shown as an aid, they do not gate approval, and this page records the miss.
* **If C is missed:** they gate approval only for rules within the C limits.
