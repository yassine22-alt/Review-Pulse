# Who graded the answer keys

**Every answer key and every "useful or not" mark in this repository that was graded by reading or by eye was made by an AI
assistant that I used while building ReviewPulse.** No person made them, and no person, plan reviewer or not, has checked them.
Several pages said "one person", "my labels" or "I judged". That was wrong. I corrected it on 28 November 2026.

| Key or marks | Used in |
| --- | --- |
| `benchmarks/checklist_labels.json` | the checklist benchmark, [M12](progress/M12_checklist_benchmark.md) to [M15](progress/M15_evidence_in_the_drawings.md) |
| `benchmarks/stpete_evidence_needs.json`, `benchmarks/austin_stpete_sheets.json` | [M31](progress/M31_what_each_item_needs.md) |
| `benchmarks/austin_stpete_parts_judgements.json` and `..._m36.json` | [M32](progress/M32_part_by_part_and_vision.md), [M36](progress/M36_model_reads_more_plan.md) |
| `benchmarks/vision_presence.json`, `benchmarks/vision_held_out.json` | [M32](progress/M32_part_by_part_and_vision.md), [M33](progress/M33_vision_held_out.md), [M35](progress/M35_visual_search_plan.md) |
| `benchmarks/layout_context_m54_judgements.json` | [M54](progress/M54_layout_context_plan.md) |
| `benchmarks/self_contained_m52_judgements.json` | [M52](progress/M52_self_contained_requirements_plan.md) |
| `benchmarks/morocco_split_m51.json` | [M51](progress/M51_moroccan_documents_plan.md) |
| `benchmarks/morocco_drafting_m51.json` | [M51](progress/M51_moroccan_documents_plan.md) |
| `benchmarks/missing_condition_m53_judgements.json` | [M53](progress/M53_missing_condition_warning_plan.md) |
| `benchmarks/look_here_austin_check.json` (not blind) | [M49](progress/M49_look_here_in_the_app.md) |
| `benchmarks/find_verify_key.json` | [M39](progress/M39_visual_search_whole_sheets_plan.md), [M41](progress/M41_find_then_verify_plan.md), [M42](progress/M42_legend_as_example_plan.md), [M43](progress/M43_calibrated_silence_plan.md), [M45](progress/M45_small_verifier_plan.md) |
| The reading of unexpected rules in the checks test | [M44](progress/M44_checks_around_the_model_plan.md) |
| Looks at pages, rules and table cells with no key file | [M10](progress/M10_real_world_findings.md), [M11](progress/M11_second_pass.md), [M18](progress/M18_sheet_tables.md), [M29](progress/M29_review_desk_on_a_real_set.md) |

## What this changes

* A score against one of these keys says how often the tool agrees with an AI grader. It is not accuracy that people confirmed.
* The grader also helped build what it graded, so it is not independent of it.
* Keys that were committed before a run still show that the order was respected. They do not show that the keys are right.
* When 40 already marked pieces were marked again with the old marks hidden, 39 marks were the same
  ([M36](progress/M36_model_reads_more_plan.md)). It is the same kind of grader both times, so this shows that the marks repeat,
  not that they are correct.

## What is not affected

The planted error test of the worked cases ([M50](progress/M50_worked_cases_plan.md)), whose answers are computed from the
intended rule. Scores on generated and planted plans (the truth is built into the file), scores on public datasets such as FloorPlanCAD (the
truth comes from the dataset's authors), the label free audits and the automated tests.

## What would fix it

A plan reviewer grading a sample of each key without seeing the marks. Until then, results from these keys are leads, not proof.
