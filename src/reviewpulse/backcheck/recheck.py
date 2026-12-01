"""A comment that a check wrote is answered by that same check, run on the revised drawings (docs/progress/M57).

Reading such a comment as text asks the wrong question: it quotes the requirement's title, which nobody has to write on a
plan. The check already knows what it asked. It says "looks resolved" only when it passes, leaves nothing unevaluated, and
passed at least as many things as it had judged before: a thing the reader no longer finds cannot fail, and that must not
read as a repair. A comment a reviewer wrote or rewrote may ask for more than the check tests, so it stays a reading of
text. Like every answer of the comparison, this closes nothing."""

from __future__ import annotations

from collections import Counter

from .model import CANNOT_TELL, CHANGED_NOT_SETTLED, MOVED, NOT_ADDRESSED, RESOLVED, Verdict

RAISED = ("FAIL", "WARNING")
FINE = ("PASS", "NOT_APPLICABLE")


def tally(findings: list[dict]) -> dict[str, dict[str, int]]:
    """How each check answered: {rule: {verdict: how many}}."""
    out: dict[str, Counter] = {}
    for f in findings:
        out.setdefault(f["rule_id"], Counter())[f["verdict"]] += 1
    return {rule: dict(c) for rule, c in out.items()}


def basis(findings: list[dict], items: list[dict], comment_id) -> dict:
    """What has to be kept beside a round's comments: which checks wrote each one, and how those checks answered then.
    ``comment_id`` gives the exchanged comment's id from a correction item's key."""
    rule_of = {f.get("evidence", {}).get("finding_id"): f["rule_id"] for f in findings}
    comments = {}
    for item in items:
        rules = sorted({rule_of[i] for i in item.get("finding_ids") or [] if i in rule_of})
        if rules:
            comments[comment_id(item["key"])] = {"rules": rules, "rewritten": item.get("review", {}).get("action") == "edit"}
    return {"comments": comments, "checks": tally(findings)}


def _raised_on(findings: list[dict], rules: list[str]) -> str:
    said = [f.get("message", "") for f in findings if f["rule_id"] in rules and f["verdict"] in RAISED]
    return said[0] if said else ""


def answer(read: Verdict, asked: dict, before: dict, after: dict, findings_after: list[dict]) -> Verdict:
    """``read`` is the comparison's reading of the comment as text; it says whether the place changed."""
    rules = asked["rules"]
    unchanged = read.status in (NOT_ADDRESSED, MOVED)
    evidence = read.evidence
    if any(after.get(r, {}).get(v) for r in rules for v in RAISED):
        evidence.new_value = _raised_on(findings_after, rules) or evidence.new_value
        evidence.person_must_check = "The check still finds this on the new drawings. Read what it says there."
        status = NOT_ADDRESSED if unchanged else CHANGED_NOT_SETTLED
        return Verdict(read.comment, status, "the same check, run on the new drawings, still raises it", evidence)
    short = []
    for r in rules:
        now = after.get(r, {})
        judged_before = sum(before.get(r, {}).get(v, 0) for v in (*RAISED, "PASS"))
        left_open = sum(n for verdict, n in now.items() if verdict not in FINE)
        if left_open or not now.get("PASS"):
            short.append("the check could not be evaluated on all of the new drawings")
        elif now["PASS"] < judged_before:
            short.append(f"the check found fewer things to judge than before ({now['PASS']} against {judged_before})")
    if short:
        evidence.person_must_check = "Look at the new drawings: the check cannot say whether this was repaired."
        return Verdict(read.comment, CANNOT_TELL, short[0], evidence)
    evidence.new_value = "the check passes"
    evidence.person_must_check = "Confirm on the drawing: the check passes on everything it looked at."
    return Verdict(read.comment, RESOLVED, "the same check, run on the new drawings, passes on at least as many things as "
                                           "it judged before", evidence)
