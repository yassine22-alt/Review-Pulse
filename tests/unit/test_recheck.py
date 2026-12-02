"""A check's comment is answered by the check; "looks resolved" needs a pass on at least as many things as before."""

import pytest

from reviewpulse.backcheck.model import (
    CHANGED_NOT_SETTLED,
    NOT_ADDRESSED,
    RESOLVED,
    Comment,
    Evidence,
    Verdict,
)
from reviewpulse.backcheck.recheck import answer, basis, tally

ASKED = {"rules": ["C-D1"], "rewritten": False}
BEFORE = {"C-D1": {"FAIL": 1, "PASS": 2}}


def read(status=CHANGED_NOT_SETTLED) -> Verdict:
    return Verdict(Comment(id="c1", text="Revise the door"), status, "read as text", Evidence())


def judged(now: dict, status=CHANGED_NOT_SETTLED) -> str:
    return answer(read(status), ASKED, BEFORE, {"C-D1": now} if now else {}, []).status


def test_resolved_only_when_the_check_passes_on_as_many_things():
    assert judged({"PASS": 3}) == RESOLVED
    assert judged({"PASS": 4, "NOT_APPLICABLE": 1}) == RESOLVED


@pytest.mark.parametrize("now", [{"PASS": 2},                               # a door the reader no longer finds
                                 {"PASS": 3, "NOT_EVALUATED": 1},           # something left unjudged
                                 {"NOT_EVALUATED": 1}, {}])                 # the check did not run
def test_otherwise_it_cannot_tell(now):
    assert judged(now) == "CANNOT TELL"


def test_a_check_that_still_raises_is_never_resolved():
    assert judged({"PASS": 5, "FAIL": 1}) == CHANGED_NOT_SETTLED
    assert judged({"PASS": 3, "WARNING": 1}, status=NOT_ADDRESSED) == NOT_ADDRESSED
    assert judged({"FAIL": 1}, status="MOVED") == NOT_ADDRESSED


def test_what_is_kept_says_which_checks_wrote_each_comment_and_whether_it_was_rewritten():
    findings = [{"rule_id": "C-D1", "verdict": "FAIL", "evidence": {"finding_id": "C-D1:1"}},
                {"rule_id": "C-D1", "verdict": "PASS", "evidence": {}}]
    items = [{"key": "Art. 6.1", "finding_ids": ["C-D1:1"], "review": {"action": "edit"}},
             {"key": "written by the reviewer", "finding_ids": [], "review": {"action": "accept"}}]
    kept = basis(findings, items, lambda key: f"id of {key}")
    assert kept["comments"] == {"id of Art. 6.1": {"rules": ["C-D1"], "rewritten": True}}
    assert kept["checks"] == tally(findings) == {"C-D1": {"FAIL": 1, "PASS": 1}}
