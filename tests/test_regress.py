"""regress: the verdict, reading pytest's summary, and finding the commit before a fix in a real git repo."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from xania_builder.regress import (Run, failure_reason, failure_text, fetch_upstream, hopeless, merge_parents,
                                   pytest_outcome, verdict)


def runs(before: list[str], main: list[str]) -> list[Run]:
    return [Run("before", o, 1.0) for o in before] + [Run("main", o, 1.0) for o in main]


def test_proven_only_when_it_fails_every_time_before_and_passes_every_time_on_main():
    assert verdict(runs(["failed"] * 3, ["passed"] * 3))[0]


@pytest.mark.parametrize("before, main, why", [
    (["failed", "passed", "failed"], ["passed"] * 3, "passed before the fix"),  # flaky: doesn't always catch it
    (["passed"] * 3, ["passed"] * 3, "passed before the fix"),  # never catches it
    (["failed"] * 3, ["passed", "failed", "passed"], "fails on main"),
    (["failed", "skipped"], ["passed", "passed"], "inconclusive"),  # a skip proves nothing
    (["failed"], ["error"], "inconclusive"),
    ([], ["passed"], "wasn't run on both"),
])
def test_not_proven(before, main, why):
    ok, text = verdict(runs(before, main))
    assert not ok
    assert why in text


@pytest.mark.parametrize("output, code, want", [
    ("....\n1 passed, 5 deselected in 70.40s (0:01:10)\n", 0, "passed"),
    ("E  Failed: crashes again\n=== 1 failed, 5 deselected in 42.21s ===\n", 1, "failed"),
    ("1 skipped, 5 deselected in 3.1s\n", 0, "skipped"),
    ("6 deselected in 0.5s\n", 5, "error"),  # -k matched nothing
    ("1 passed, 1 failed in 9s\n", 1, "error"),  # -k matched two tests: ambiguous
    ("1 error in 2s\n", 1, "error"),  # a fixture failed
    ("", 2, "error"),  # interrupted
])
def test_pytest_outcome(output, code, want):
    assert pytest_outcome(output, code)[0] == want


def test_failure_reason_is_the_assertion_that_failed_not_the_source_shown_around_it():
    output = (
        '------- Captured log call -------\n'
        'WARNING  bot: Failed: login retry for Bob\n'  # a log line that isn't the assertion
        '    if not control_paged:\n'
        '        pytest.fail("the 9-line control note didn\'t page")\n'
        '    if blanks_paged:\n'
        '>       pytest.fail("a note ending in blank lines stops at the pager again")\n'
        'E       Failed: a note ending in blank lines stops at the pager again\n'
        '\n1 failed, 7 deselected in 29.43s\n')
    assert failure_reason(output) == "a note ending in blank lines stops at the pager again"
    assert failure_reason("1 passed in 2s\n") == ""


def test_failure_reason_of_a_plain_assert_is_the_assertion_not_its_message():
    output = (
        '>       assert "A very sharp pin looks better than a long elven dagger." in weapons, weapons\n'
        'E       AssertionError: You are in a small room.\n'
        'E         Exits: north south\n'
        '\n1 failed in 32.06s\n')
    assert failure_reason(output) == (
        'assert "A very sharp pin looks better than a long elven dagger." in weapons, weapons')


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def history(tmp_path: Path) -> dict:
    """main: A -- B ----- M (merge of fix) -- S (a squash-style single-parent commit)
                    \\- F (the fix) -/"""
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@example.com")
    git(r, "config", "user.name", "t")
    shas = {}
    for name in ("A", "B"):
        (r / f"{name}.txt").write_text(name)
        git(r, "add", "-A")
        git(r, "commit", "-qm", name)
        shas[name] = git(r, "rev-parse", "HEAD")
    git(r, "switch", "-qc", "fix")
    (r / "fix.txt").write_text("fix")
    git(r, "add", "-A")
    git(r, "commit", "-qm", "F")
    shas["F"] = git(r, "rev-parse", "HEAD")
    git(r, "switch", "-q", "main")
    (r / "C.txt").write_text("C")  # main moves on, so the merge isn't a fast-forward
    git(r, "add", "-A")
    git(r, "commit", "-qm", "C")
    shas["C"] = git(r, "rev-parse", "HEAD")
    git(r, "merge", "-q", "--no-ff", "fix", "-m", "M")
    shas["M"] = git(r, "rev-parse", "HEAD")
    (r / "S.txt").write_text("S")
    git(r, "add", "-A")
    git(r, "commit", "-qm", "S")
    shas["S"] = git(r, "rev-parse", "HEAD")
    git(r, "update-ref", "refs/remotes/upstream/main", shas["S"])
    return {"root": r, **shas}


def test_the_commit_before_the_fix_is_the_merges_first_parent(history):
    before, main, fix = merge_parents(history["root"], history["M"], history["F"])
    assert before == history["C"]  # main just before the merge, without the fix
    assert main == history["S"]
    assert fix == history["F"]


def test_a_failed_fetch_is_fine_when_the_commits_are_already_here(history, tmp_path):
    nowhere = str(tmp_path / "no-such-remote")
    fetch_upstream(history["root"], "x/y", history["M"], url=nowhere)  # no error: M and upstream/main exist


def test_a_failed_fetch_stands_when_the_merge_isnt_here(history, tmp_path):
    with pytest.raises(RuntimeError, match="fetch"):
        fetch_upstream(history["root"], "x/y", "0" * 40, url=str(tmp_path / "no-such-remote"))


def test_a_single_parent_merge_commit_is_refused(history):
    with pytest.raises(RuntimeError, match="two-parent merge"):
        merge_parents(history["root"], history["S"], history["F"])


def test_a_first_parent_that_already_has_the_fix_is_refused(history):
    git(history["root"], "switch", "-qc", "late", history["M"])
    (history["root"] / "D.txt").write_text("D")
    git(history["root"], "add", "-A")
    git(history["root"], "commit", "-qm", "D")
    d = git(history["root"], "rev-parse", "HEAD")
    git(history["root"], "switch", "-qc", "side", history["B"])
    (history["root"] / "E.txt").write_text("E")
    git(history["root"], "add", "-A")
    git(history["root"], "commit", "-qm", "E")
    git(history["root"], "switch", "-q", "late")
    git(history["root"], "merge", "-q", "--no-ff", "side", "-m", "M2")  # first parent D contains the fix F
    m2 = git(history["root"], "rev-parse", "HEAD")
    assert git(history["root"], "rev-list", "--parents", "-n", "1", m2).split()[1] == d
    with pytest.raises(RuntimeError, match="already in"):
        merge_parents(history["root"], m2, history["F"])


def test_before_given_works_for_a_single_parent_merge(history, monkeypatch):
    """#310 was a rebase merge: `--before` must be enough, without the merge being looked up (and refused)."""
    from types import SimpleNamespace

    from xania_builder import regress

    def no_lookup(cfg, pr):
        raise RuntimeError("isn't a two-parent merge; give --before explicitly")

    monkeypatch.setattr(regress, "resolve", no_lookup)
    monkeypatch.setattr(regress, "fetch_upstream", lambda *a, **k: None)  # offline: upstream/main is already here
    cfg = SimpleNamespace(source=history["root"], upstream="x/y")
    assert regress.commits(cfg, 310, before=history["B"]) == (history["B"], history["S"], "")
    assert regress.commits(cfg, 310, before=history["B"], main=history["C"]) == (history["B"], history["C"], "")
    with pytest.raises(RuntimeError, match="two-parent"):
        regress.commits(cfg, 310)

TAIL = """>       assert tail > 0, f"no tail attack in {rounds} attack lines: the Tail move does nothing again"
E       AssertionError: no tail attack in 31 attack lines: the Tail move does nothing again (#322 regressed)
E       assert 0 > 0
"""
CONTROL = """>       assert rounds >= 20, f"too little fighting to judge ({rounds} attack lines from the draconian)"
E       AssertionError: too little fighting to judge (14 attack lines from the draconian)
"""


def test_failure_text_has_the_assertion_and_its_message():
    text = failure_text("some log\n" + TAIL + "=== 1 failed in 3s ===\n")
    assert "assert tail > 0" in text and "#322 regressed" in text and "some log" not in text


def test_expect_refuses_a_failure_before_the_fix_that_was_the_control():
    def with_failures(*texts):
        return [Run("before", "failed", 1.0, failure=f) for f in texts] + [Run("main", "passed", 1.0)] * len(texts)

    good = with_failures(failure_text(TAIL), failure_text(TAIL))
    mixed = with_failures(failure_text(TAIL), failure_text(CONTROL))
    assert verdict(good, expect=r"Tail move does nothing")[0]
    ok, why = verdict(mixed, expect=r"Tail move does nothing")
    assert not ok and "1 of those failed for another reason" in why
    assert verdict(mixed)[0]  # without --expect any failure counts, as before

@pytest.mark.parametrize("run, expect, why", [
    (Run("before", "passed", 1.0), "", "passed before the fix"),
    (Run("main", "failed", 1.0), "", "failed on main"),
    (Run("main", "error", 1.0), "", "inconclusive"),
    (Run("before", "failed", 1.0, failure="too little fighting"), "Tail move", "another reason"),
])
def test_a_run_that_rules_out_a_proof_stops_the_rest(run, expect, why):
    assert why in hopeless(run, expect)


@pytest.mark.parametrize("run, expect", [
    (Run("before", "failed", 1.0), ""),
    (Run("before", "failed", 1.0, failure="the Tail move does nothing"), "Tail move"),
    (Run("main", "passed", 1.0), "Tail move"),  # --expect is about failures before the fix only
])
def test_a_run_that_fits_a_proof_carries_on(run, expect):
    assert hopeless(run, expect) == ""