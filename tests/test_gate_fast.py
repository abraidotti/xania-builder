"""The gate's fast mode, run against a real git history with a fake WSL shell that records what it was asked to do."""
import json
import subprocess
from types import SimpleNamespace

import pytest

from xania_builder import gate

JUNIT = ('<testsuites><testsuite name="x" tests="2">'
         '<testcase classname="x" name="old test"/><testcase classname="x" name="new test"/>'
         '</testsuite></testsuites>')


class FakeShell:
    scripts: list[str] = []

    def __init__(self, distro):
        pass

    def run(self, script, timeout=3600):
        FakeShell.scripts.append(script)
        return 0, "=== junit ===\n" + JUNIT if "xania_test -r junit" in script else ""


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          check=True, capture_output=True, text=True).stdout


@pytest.fixture
def repo_and_dossier(tmp_path, monkeypatch):
    src = tmp_path / "xania"
    (src / "src" / "test").mkdir(parents=True)
    git(src, "init", "-q", "-b", "main")
    (src / "src" / "test" / "ATest.cpp").write_text('TEST_CASE("old test") {}\n', encoding="utf-8")
    git(src, "add", ".")
    git(src, "commit", "-q", "-m", "base")
    git(src, "switch", "-q", "-c", "fix")
    (src / "src" / "test" / "ATest.cpp").write_text('TEST_CASE("old test") {}\nTEST_CASE("new test") {}\n',
                                                    encoding="utf-8")
    git(src, "commit", "-qam", "fix")
    folder = tmp_path / "dossiers" / "a-fix"
    folder.mkdir(parents=True)
    (folder / "dossier.json").write_text(json.dumps({"gate": {}, "focus": {"functions": []}}), encoding="utf-8")
    cfg = SimpleNamespace(source=src, gate_dir=tmp_path / "gates", wsl_repo="$HOME/xania", main_ref="main",
                          wsl_distro="x")
    FakeShell.scripts = []
    monkeypatch.setattr(gate, "Shell", FakeShell)
    return cfg, folder


def builds(scripts):
    return sorted({m for s in scripts for m in ("Debug", "Release") if f"make build BUILD_TYPE={m}" in s})


def test_a_fast_gate_builds_debug_only_and_still_judges_the_new_tests(repo_and_dossier):
    cfg, folder = repo_and_dossier
    g = gate.run(cfg, folder, "fix", only={"format", "build", "unit", "before-after"}, say=lambda *a: None,
                 fast=True)
    assert builds(FakeShell.scripts) == ["Debug"]
    assert g.fast and "**fast** gate" in (folder / "gate.md").read_text(encoding="utf-8")
    ba = next(s for s in g.steps if s.key == "before-after")
    # the fake base passes the new test too, so it doesn't pin the bug; but it is judged on Debug alone, not
    # failed for a Release run that never happened
    assert ba.data["table"][0]["branch.release"] == "not run"
    assert ba.data["table"][0]["verdict"].startswith("passes before too")


def test_a_new_section_in_an_old_test_case_is_judged_as_a_new_test(repo_and_dossier, monkeypatch):
    cfg, folder = repo_and_dossier
    src = cfg.source / "src" / "test" / "ATest.cpp"
    src.write_text('TEST_CASE("old test") {\n    SECTION("new section") { CHECK(fixed()); }\n}\n', encoding="utf-8")
    git(cfg.source, "commit", "-qam", "a section, not a case")
    junit = ('<testsuites><testsuite name="x" tests="1">'
             '<testcase classname="x" name="old test/new section"/></testsuite></testsuites>')
    monkeypatch.setattr(FakeShell, "run", lambda self, script, timeout=3600: (
        0, "=== junit ===\n" + junit if "xania_test -r junit" in script else ""))
    g = gate.run(cfg, folder, "fix", only={"build", "unit", "before-after"}, say=lambda *a: None, fast=True)
    assert g.changes["new_tests"] == ["old test/new section"]
    ba = next(s for s in g.steps if s.key == "before-after")
    assert [r["case"] for r in ba.data["table"]] == ["old test/new section"]
    assert ba.data["table"][0]["branch.debug"] == "pass"


def test_a_full_gate_builds_debug_and_release(repo_and_dossier):
    cfg, folder = repo_and_dossier
    g = gate.run(cfg, folder, "fix", only={"build", "unit"}, say=lambda *a: None)
    assert builds(FakeShell.scripts) == ["Debug", "Release"]
    assert not g.fast
