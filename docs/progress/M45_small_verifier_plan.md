# M45: can a smaller checking model do the same? (plan, written before any run)

Written 29 November 2026, before any answer of any model on the new sets has been seen. The job of
[M41](M41_find_then_verify_plan.md) is waiting in the queue.

## Why

`Qwen3-VL-32B-Instruct` needs a large data centre card. An office is more likely to have a card that holds an 8 billion
parameter model. Whether the method still works with it decides who could use it.

## What is frozen

Everything of [M41](M41_find_then_verify_plan.md), [M42](M42_legend_as_example_plan.md) and
[M43](M43_calibrated_silence_plan.md): the same tiles, search, questions, wording, key, scorer and threshold rule. **Only the
checking model changes**, to `Qwen/Qwen3-VL-8B-Instruct` (Apache 2.0). Its threshold is set from its own answers on the
calibration questions.

## Pass marks, decided now

* The marks of M41 (A to D), M42 (A to C) and M43 (A to C), each judged for this model on its own.
* **Small enough:** the small model's M41 figures A and B are each at most **10 points** under the large model's.

## What this cannot show

The same limits as M41 to M43. A model that fits a smaller card is not thereby fast enough for an office; time per question is
reported.

## Results (added 30 November, after the run)

`Qwen/Qwen3-VL-8B-Instruct`, job 6078327, same tiles, questions, key and scorer. All 9716 questions answered.

| | 32B | 8B |
| --- | --- | --- |
| M41 A, right tile shown (drawn only) | 82% | 65% |
| M41 B, shown tiles right | 82% | 82% |
| M41 C, silent for absent | 91% | 83% |
| M41, all four marks | met | **met** (D narrowly: 65% against at least 61%) |
| M42 legend picture: F1 gain over name; precision | +32 points; 53% | **+9 points (needed 10); 40% (needed 50%)** |
| M43 threshold | 0.037 | none qualified: shows nothing |

| Mark of this page | Needed | Got | |
| --- | --- | --- | --- |
| Small enough: M41 A and B each at most 10 points under the 32B | A at least 72% | 65% (B: 82%) | **missed** |

**The small model passes find then verify, but is not "small enough" by the mark set for it:** it shows a right place for 18
points fewer of the things looked for. What it shows is as often right. It failed the legend and threshold marks. The whole job
took 18 minutes against 44 for the 32B (questions asked 16 at a time; this is not the wait of one reviewer).
