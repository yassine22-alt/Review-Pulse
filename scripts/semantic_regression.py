"""Offline semantic regression using existing source fixtures, compiler and world comparison."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

from real_interpreter_holdout import bundle, fire_inputs, read
from thermal_holdout import catalogue as thermal_catalogue
from thermal_holdout import contexts

from reviewpulse.interpreter.checked import catalogue_from
from reviewpulse.interpreter.schema import Collection, Fact, Inputs, MetadataValue
from reviewpulse.interpreter.structured import SlotDraft, compile_slots
from reviewpulse.xeval.behavior import compare, outcome, verdict_counts
from reviewpulse.xeval.world import literal_pool

REPO = Path(__file__).resolve().parents[1]
NEGATIVE = REPO / "tests/fixtures/semantic/M03-known-exact-count-failure.json"
SYNTHETIC = "Synthetic boundary derived from reviewed development reference; not a measured plan fact"


def reference_case(key):
    frozen = next(r for r in read(REPO / "reports/development-oracle-slots.json")["cases"] if r["id"] == key)
    frame = copy.deepcopy(frozen["slots"])
    if key.startswith("M"):
        source = read(REPO / "reports/morocco-interpreter-source.json")["fire"]
        context = bundle(source["document"], key, dict(source["clauses"])[key], {})
        labels = read(REPO / "reports/morocco-holdout-labels.json")
        inputs = fire_inputs(labels["plans"]["A"])
    else:
        context = contexts(read(REPO / "reports/thermal-holdout-source.json"))[key]
        inputs = thermal_catalogue(read(REPO / "reports/thermal-holdout-labels.json"))
        scope = next(r for r in read(REPO / "reports/development-metadata-labels.json")["cases"] if r["id"] == key)
        frame["metadata_applicability"] = scope["conditions"]
    catalogue = catalogue_from(inputs, None)
    return compile_slots(SlotDraft.model_validate(frame), context, catalogue), context, catalogue, inputs


def negative_program(context, catalogue):
    fixture = read(NEGATIVE)
    assert fixture["classification"] == "KNOWN_SEMANTIC_FAILURE" and fixture["approved"] is False
    digest = hashlib.sha256(json.dumps(fixture["slots"], sort_keys=True, ensure_ascii=False,
                                      separators=(",", ":")).encode()).hexdigest()
    assert digest == fixture["origin"]["slots_sha256"], "raw negative fixture changed"
    frame = SlotDraft.model_validate(fixture["slots"])
    program = compile_slots(frame, context, catalogue)
    assert program.status == "draft" and program.approved_by is None
    return program


def count_boundaries(reference, base):
    lower, upper = sorted(literal_pool(reference)[0]["m"])
    travel = base.facts["building"]["travel"].value
    specifications = [
        ("zero_complete", [], True, travel, "VIOLATED"),
        ("one_complete", [True], True, travel, "VIOLATED"),
        ("two_complete", [True, True], True, travel, "SATISFIED"),
        ("three_complete", [True, True, True], True, travel, "SATISFIED"),
        ("nonqualifying_members", [True, False, False], True, travel, "VIOLATED"),
        ("one_plus_unknown", [True, None], True, travel, "UNRESOLVED"),
        ("two_plus_unknown", [True, True, None], True, travel, "SATISFIED"),
        ("unknown_only", [None], True, lower, "UNRESOLVED"),
        ("zero_incomplete", [], False, travel, "UNRESOLVED"),
        ("one_incomplete", [True], False, travel, "UNRESOLVED"),
        ("two_incomplete", [True, True], False, travel, "SATISFIED"),
        ("three_incomplete", [True, True, True], False, travel, "SATISFIED"),
        ("unknown_incomplete", [None], False, travel, "UNRESOLVED"),
        ("one_at_lower_limit", [True], True, lower, "SATISFIED"),
        ("one_over_lower_limit", [True], True, lower + .01, "VIOLATED"),
        ("two_at_upper_limit", [True, True], True, upper, "SATISFIED"),
        ("two_over_upper_limit", [True, True], True, upper + .01, "VIOLATED"),
        ("incomplete_over_upper_limit", [True, True], False, upper + .01, "VIOLATED"),
    ]
    result = []
    for name, members, complete, distance, expected in specifications:
        ids = [f"member_{i}" for i in range(len(members))]
        inputs = Inputs(bindings=base.bindings,
            facts={"building": {"travel": Fact(value=distance, source=SYNTHETIC, trusted=True)},
                   **{entity: {"eligible": Fact(value=value, source=SYNTHETIC, trusted=value is not None)}
                      for entity, value in zip(ids, members, strict=True)}},
            collections={"exits": Collection(items=ids, complete=complete, trusted=True)})
        result.append((name, inputs, expected))
    return result


def reference_boundaries(key, program, base):
    fact = program.requirement.left.name
    limit = program.requirement.right.value
    rows = []
    if key == "M04":
        labels = read(REPO / "reports/morocco-holdout-labels.json")
        values = [("existing_reviewed_A", labels["plans"]["A"]["reviewed"][fact], "SATISFIED"),
                  ("inclusive_limit", limit, "SATISFIED"),
                  ("existing_reviewed_B", labels["plans"]["B"]["reviewed"][fact], "VIOLATED"),
                  ("missing_distance", None, "UNRESOLVED")]
        for name, value, expected in values:
            world = Inputs(bindings=base.bindings, facts={"building": {fact: Fact(
                value=value, source=SYNTHETIC, trusted=value is not None)}})
            rows.append((name, world, expected))
    else:
        scoped = base.model_copy(deep=True)
        for condition in program.metadata_applicability:
            scoped.project_metadata.setdefault(condition.field, MetadataValue(
                value=condition.value, unit=condition.unit, source=SYNTHETIC, trusted=True))
        for name, value, expected in [("under_limit", limit - .01, "SATISFIED"),
                                      ("inclusive_limit", limit, "SATISFIED"),
                                      ("over_limit", limit + .01, "VIOLATED"),
                                      ("missing_measurement", None, "UNRESOLVED")]:
            world = scoped.model_copy(deep=True)
            world.facts["building"][fact] = Fact(value=value, source=SYNTHETIC, trusted=value is not None)
            rows.append((name, world, expected))
        missing = scoped.model_copy(deep=True)
        missing.project_metadata.pop("climate_zone")
        rows.append(("missing_scope_metadata", missing, "UNRESOLVED"))
        other_zone = next(r for r in read(REPO / "reports/development-metadata-labels.json")["cases"] if r["id"] == "T06")
        outside = scoped.model_copy(deep=True)
        outside.project_metadata["climate_zone"].value = next(c["value"] for c in other_zone["conditions"] if c["field"] == "climate_zone")
        rows.append(("existing_other_zone", outside, "NOT_APPLICABLE"))
    return rows


def run():
    reference, context, catalogue, base = reference_case("M03")
    candidate = negative_program(context, catalogue)
    rows = [{"scenario": name, "expected": expected, "reference": outcome(reference, world),
             "candidate": outcome(candidate, world)} for name, world, expected in count_boundaries(reference, base)]
    assert all(row["expected"] == row["reference"] for row in rows), "reviewed-reference boundary regression"
    counter_world = next(world for name, world, _ in count_boundaries(reference, base) if name == "three_complete")
    result = {"negative_fixture": "KNOWN_SEMANTIC_FAILURE; never approved",
        "structural_validity": True, "compiler_acceptance": True, "approved": False,
        "boundary_scenarios": rows,
        "boundary_metrics": verdict_counts((r["reference"], r["candidate"]) for r in rows),
        "minimal_counterexample": {"inputs": counter_world.model_dump(mode="json", exclude_defaults=True),
                                   "reference": outcome(reference, counter_world), "candidate": outcome(candidate, counter_world),
                                   "minimality": "Three is the smallest exact confirmed count on which ==two and >=two differ; travel is unchanged from existing fixture A."},
        "generated_64_worlds": compare(reference, candidate, catalogue, n_worlds=64, seed=93),
        "reference_only_checks": {},
        "limits": "Development references are author-reviewed, without independent review. Synthetic boundaries are not new plan observations. Ground-floor and single-public-room fixture scopes remain assumed. M04/T01 have reference-only boundary checks; no generated model agreement is claimed. No LLM, validator, compiler, prompt or coverage improvement."}
    for key in ("M04", "T01"):
        program, _, _, inputs = reference_case(key)
        checks = [{"scenario": name, "expected": expected, "reference": outcome(program, world)}
                  for name, world, expected in reference_boundaries(key, program, inputs)]
        assert all(r["reference"] == r["expected"] for r in checks), key
        result["reference_only_checks"][key] = checks
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Optional small JSON report; default stdout")
    args = parser.parse_args()
    report = run()
    text = json.dumps(report, indent=2) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
        print(json.dumps({"boundaries": report["boundary_metrics"], "worlds": report["generated_64_worlds"]["verdict_counts"]}))
    else:
        print(text, end="")
