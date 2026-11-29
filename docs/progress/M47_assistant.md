# M47: ask about a finding (FR-26, FR-27)

Written 29 November 2026.

## What it does

On a correction item, "Ask about this finding" takes one question and answers from **that item's own records**: the requirement
as written, what the tool found, where on the drawings, the question still open, the comment to the applicant, the clauses the
requirement points to, and notes on the drawings already linked to it. Only the model on this machine is asked.

The model writes short sentences and names the record each one comes from. The app shows the record's own words beside every
sentence. A program holds a sentence back when:

* it states a number the record does not;
* it claims that something complies and the record does not;
* fewer than half of its words of four letters or more are the record's.

The number of sentences held back is shown. **These checks do not prove that a sentence means what its record means.** That is
why the record is always beside it.

**It cannot change a finding.** The assistant writes nothing. When the person ticks "I think this finding is wrong", their words
are kept as a note on the item for the reviewer, and in the audit trail (FR-27).

## What trying the real model changed

The tests used a stand in, which answered as I expected. `qwen2.5:7b` did not:

| What it did | What I changed |
| --- | --- |
| Said that every question disagreed, also "why is this a correction?" | The model no longer decides this; the person ticks a box |
| Started quotes with ": " and later wrote "true" where a quote was asked | It is no longer asked to copy a quote; the app shows the record's words |
| Started sentences with the record's code ("S2: ...") | The code is removed before the checks, which read its digit as a number |

After the changes, four questions about the failing door of a generated plan all got answers that restate its records, also the
two that argued the door was wide enough. **That is four questions on one item of one made plan: a check that it works, not an
evaluation.** It has not been tried on a real drawing set or by a reviewer.

## What it is not

One question at a time, with no memory of earlier ones. It does not search the whole project or the whole requirement document.
