# M48: the method, and what each part of it showed

Written 30 November 2026. One page over the tests whose pass marks were saved before their runs. Details and limits are on each
test's page.

**The method.** A requirement becomes a rule only through checks, and a person approves it after judging worked cases made
from the rule. Where a thing is drawn and not
written, a visual search proposes places and a second model checks each one. The drawing set's own legend shows the model what
its symbols look like. Nothing found by a model ever decides pass or fail.

| Part | Question | Result | Marks |
| --- | --- | --- | --- |
| Worked cases judged before approval ([M50](M50_worked_cases_plan.md)) | Do they expose a wrong rule, to a reviewer who answers rightly? | Wrong comparison, limit, and/or, not, every: 99.8% or more of planted errors. A removed condition: none | A, B met; **C missed** (95th percentile 12 cases, limit 10): required only up to 10 |
| Checks around the drafting model ([M44](M44_checks_around_the_model_plan.md)) | Do they keep wrong rules out? | Bad rules 12 to 2 (7B) and 92 to 11 (32B), costing 0 and 1 right rule of 10 | met |
| A larger drafting model ([M44](M44_checks_around_the_model_plan.md)) | Better? | 1 more right rule, 11 bad against 2 | **missed**: the product keeps the small one |
| Visual search on whole sets ([M39](M39_visual_search_whole_sheets_plan.md)) | Right place in the first 3? | 71% (text search 35%, chance 8%) | met |
| Find, then verify ([M41](M41_find_then_verify_plan.md)) | Right, and silent when absent? | 82% found, 82% of shown right, 91% silent when absent | met |
| The drawing's legend as example ([M42](M42_legend_as_example_plan.md)) | Better than the name? | F1 0.63 against 0.32 | met (one legend only) |
| Confidence threshold ([M43](M43_calibrated_silence_plan.md)) | Better than the plain yes? | No: less precise | **missed**: left out |
| A smaller checking model ([M45](M45_small_verifier_plan.md)) | Enough? | Passes find then verify, 18 points fewer found | **missed** "small enough" |
| Look again, closer ([M46](M46_look_again_closer_plan.md)) | Fewer false yes? | not run yet | |

**What holds the results back.** All hand made keys and readings are by an AI assistant and checked by no person
([who graded](../WHO_GRADED.md)). The samples are small (17 to 31 cases on two residential sets; 10 decidable requirement lines
on four checklists used while the checks were built). No plan reviewer has used any of it. The legend test is not in the app.
Find then verify is in the app as labelled suggestions only, computed outside it; M41 scored areas, not boxes
([M49](M49_look_here_in_the_app.md)).
