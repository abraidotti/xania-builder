import json
import subprocess

import pytest

from xania_builder import ready

BODY = """## What was wrong

It read past the end.

## The fix

Test the argument itself.

## Verification

Unit tests pass.
"""

REPRO = """
## How to reproduce

Debug build: `permit ''` as an immortal. Reproduced 3 runs out of 3.
"""


def test_american_spellings_are_found_but_british_ones_and_existing_names_are_not():
    text = "the color of the armor, its behavior at the center; initialize it"
    assert ready.american_words(text) == ["color", "armor", "behavior", "center", "initialize"]
    assert ready.american_words("the colour of the armour, its behaviour at the centre; size and prize") == []
    assert ready.american_words("ObjectType::Armor and enchant armor", existing={"armor"}) == []


def test_body_sections_and_the_upstream_extras():
    assert ready.missing_sections(BODY, upstream=False) == []
    assert ready.missing_sections(BODY.replace("## Verification", "## Testing"), upstream=False) == ["Verification"]
    assert ready.missing_sections(BODY.replace("## The fix", "## Changes"), upstream=False) == ["The fix or The change"]
    assert ready.missing_sections(BODY, upstream=True) == ["How to reproduce"]
    assert ready.missing_sections(REPRO + BODY, upstream=True) == []
    # a feature has no bug to reproduce
    feature = BODY.replace("## What was wrong", "## What it does").replace("## The fix", "## The change")
    assert ready.missing_sections(feature, upstream=True) == []


def test_sections_must_be_the_layouts_and_in_its_order():
    assert ready.section_problems(REPRO + BODY) == []
    assert ready.section_problems(BODY + REPRO) == ["\"How to reproduce\" is out of order"]
    assert ready.section_problems(BODY.replace("## The fix", "## Blinding")) == [
        "\"Blinding\" isn't a section of the layout"]
    assert ready.section_problems(BODY + "\n### A detail\n\ntext\n") == []  # ### inside a section is free


def test_how_to_reproduce_must_say_how_reliably_in_that_section():
    assert ready.reproduce_says_how_reliably(REPRO + BODY)
    assert not ready.reproduce_says_how_reliably(BODY + "\n## How to reproduce\n\nType `permit ''`.\n")
    # a reliability elsewhere in the body doesn't count for the repro
    assert not ready.reproduce_says_how_reliably("## Verification\n\n3 of 3 runs.\n\n## How to reproduce\n\nType it.\n")


def test_a_missing_unit_test_must_be_explained():
    assert ready.explains_no_unit_test("No unit test: the bug needs a live descriptor.")
    assert not ready.explains_no_unit_test("Unit tests pass.")


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def branch_with_gate(tmp_path):
    src = tmp_path / "xania"
    (src / "src").mkdir(parents=True)
    git(src, "init", "-q", "-b", "main")
    (src / "src" / "a.cpp").write_text("enum class ObjectType { Armor };\n", encoding="utf-8")
    git(src, "add", ".")
    git(src, "commit", "-q", "-m", "base")
    base = git(src, "rev-parse", "HEAD")
    git(src, "switch", "-q", "-c", "fix")
    (src / "src" / "a.cpp").write_text("enum class ObjectType { Armor };\n// the colour of the armor\n",
                                       encoding="utf-8")
    git(src, "commit", "-qam", "fix")
    sha = git(src, "rev-parse", "HEAD")
    folder = tmp_path / "dossiers" / "a-fix"
    folder.mkdir(parents=True)

    def write_gate(**kw):
        g = {"branch": "fix", "branch_sha": sha, "base_sha": base, "started": 1.0, "passed": True, "fast": False,
             "changes": {"new_tests": ["permit"]},
             "steps": [{"key": "before-after", "title": "The new tests", "ok": True, "detail": "1 of 1 pin the fix"}]}
        g.update(kw)
        (folder / "gate.json").write_text(json.dumps(g), encoding="utf-8")

    write_gate()
    (folder / "pr.md").write_text(BODY, encoding="utf-8")
    return src, tmp_path / "dossiers", folder, write_gate, sha


def _by_name(checks):
    return {c.name: c for c in checks}


def test_a_gated_branch_with_a_good_body_is_ready_for_the_fork(branch_with_gate):
    src, dossiers, folder, write_gate, sha = branch_with_gate
    c = _by_name(ready.check(src, dossiers, "fix"))
    assert all(x.ok for x in c.values()), c
    # "armor" was added, but the code already has ObjectType::Armor: an existing name, not a spelling to fix


def test_a_fast_gate_isnt_enough_for_upstream(branch_with_gate):
    src, dossiers, folder, write_gate, sha = branch_with_gate
    write_gate(fast=True)
    (folder / "pr-upstream.md").write_text(REPRO + BODY, encoding="utf-8")
    assert _by_name(ready.check(src, dossiers, "fix"))["gate"].ok
    c = _by_name(ready.check(src, dossiers, "fix", target="upstream"))
    assert not c["gate"].ok and "full gate" in c["gate"].detail
    assert c["body"].ok


def test_a_gate_on_an_older_commit_doesnt_count(branch_with_gate):
    src, dossiers, folder, write_gate, sha = branch_with_gate
    write_gate(branch_sha="0" * 40)
    c = _by_name(ready.check(src, dossiers, "fix"))
    assert not c["gate"].ok and "rerun" in c["gate"].detail


def test_no_new_unit_test_needs_a_reason_in_the_body(branch_with_gate):
    src, dossiers, folder, write_gate, sha = branch_with_gate
    write_gate(changes={"new_tests": []},
               steps=[{"key": "sim.1.base", "title": "Sim check on the base", "ok": True}])
    c = _by_name(ready.check(src, dossiers, "fix"))
    assert c["before-proof"].ok
    assert not c["unit tests"].ok
    (folder / "pr.md").write_text(BODY + "\nNo unit test: it needs a live descriptor.\n", encoding="utf-8")
    assert _by_name(ready.check(src, dossiers, "fix"))["unit tests"].ok


def test_an_american_spelling_in_the_body_is_caught(branch_with_gate):
    src, dossiers, folder, write_gate, sha = branch_with_gate
    (folder / "pr.md").write_text(BODY.replace("It read past the end.", "Its behavior was wrong."), encoding="utf-8")
    c = _by_name(ready.check(src, dossiers, "fix"))
    assert not c["British English"].ok and "behavior" in c["British English"].detail
