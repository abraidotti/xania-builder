from pathlib import Path

from xania_builder import issue

BUG = """**Title:** something

## Summary

It reads past the end. Present at ec8e764.

## How to reproduce

`permit ''` as an immortal. Reproduced 3 runs out of 3.

## Faulty lines

| File:line | Code | Problem |
|---|---|---|
| src/act_wiz.cpp:95 | `player[0]` | empty |

## Suggested fix

Test the argument.

## How this was found

A sweep.
"""

DECISION = """## Summary

Vampiric drain does nothing below level 65. Present at 7a8382b.

## Evidence

0 drained in 98 hits.

## Options

A or B.

## Questions

1. Which percentage?
   *Recommended:* 5%, because 10% heals too fast.
2. Should backstab drain?
   No idea yet.

## How this was found

A weapon trial.
"""


def _by(checks):
    return {c.name: c for c in checks}


def test_the_layout_is_worked_out_from_the_headings():
    assert issue.layout_of(BUG) == "bug"
    assert issue.layout_of(DECISION) == "decision"
    assert issue.layout_of("## Summary\n\n## The problem\n\n## Proposal\n\n## Risks\n") == "proposal"


def test_a_good_bug_issue_passes():
    c = _by(issue.check(BUG))
    assert all(x.ok for x in c.values()), c


def test_the_permit_issue_as_posted_passes():
    draft = Path(__file__).resolve().parents[2] / "upstream-pr-drafts" / "fork-issue-permit-empty-arg.md"
    if draft.exists():  # in the workspace; the Builder repo alone doesn't have it
        assert all(x.ok for x in issue.check(draft.read_text(encoding="utf-8")))


def test_a_bug_issue_with_the_old_hand_written_headings_fails():
    old = "## Reproduce\n\nType it.\n\n## Why\n\nBecause.\n\n## Fix\n\nThis.\n"
    c = _by(issue.check(old))
    assert not c["layout"].ok and "Summary" in c["layout"].detail


def test_headings_out_of_order_fail():
    swapped = BUG.replace("## Faulty lines", "## TMP").replace("## Suggested fix", "## Faulty lines") \
        .replace("## TMP", "## Suggested fix")
    assert not _by(issue.check(swapped))["layout"].ok


def test_a_bug_needs_its_commit_reliability_and_table():
    c = _by(issue.check(BUG.replace("Present at ec8e764.", "").replace("Reproduced 3 runs out of 3.", "")
                        .replace("|", "")))
    assert not c["present at"].ok and not c["reliability"].ok and not c["faulty lines"].ok


def test_every_decision_question_needs_a_recommended_answer():
    c = _by(issue.check(DECISION))
    assert not c["recommendations"].ok and c["recommendations"].detail.endswith(": 2")
    fixed = DECISION.replace("   No idea yet.", "   *Recommended:* no: melee only, as agreed.")
    assert _by(issue.check(fixed))["recommendations"].ok


def test_american_spelling_outside_code_fails():
    assert not _by(issue.check(BUG.replace("Test the argument.", "Fix its behavior.")))["British English"].ok
    assert _by(issue.check(BUG.replace("Test the argument.", "Keep `ObjectType::Armor`.")))["British English"].ok


def test_reliability_must_be_in_how_to_reproduce():
    moved = BUG.replace(" Reproduced 3 runs out of 3.", "").replace("A sweep.", "A sweep; it crashed 3 runs out of 3.")
    assert not _by(issue.check(moved))["reliability"].ok