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
        return 0, "=== junit ===\n" + JUNIT if "-r junit" in script else ""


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
        0, "=== junit ===\n" + junit if "-r junit" in script else ""))
    g = gate.run(cfg, folder, "fix", only={"build", "unit", "before-after"}, say=lambda *a: None, fast=True)
    assert g.changes["new_tests"] == ["old test/new section"]
    ba = next(s for s in g.steps if s.key == "before-after")
    assert [r["case"] for r in ba.data["table"]] == ["old test/new section"]
    assert ba.data["table"][0]["branch.debug"] == "pass"


def test_new_tests_in_doorman_are_patched_onto_the_base_and_judged(repo_and_dossier, monkeypatch):
    cfg, folder = repo_and_dossier
    doorman = cfg.source / "src" / "doorman" / "test"
    doorman.mkdir(parents=True)
    (doorman / "TelnetProtocolTest.cpp").write_text('TEST_CASE("Telnet") {\n    SECTION("doubled IAC") {}\n}\n',
                                                     encoding="utf-8")
    git(cfg.source, "add", ".")
    git(cfg.source, "commit", "-qm", "a doorman test")
    doorman_junit = ('<testsuites><testsuite name="d" tests="1">'
                     '<testcase classname="d" name="Telnet/doubled IAC"/></testsuite></testsuites>')
    monkeypatch.setattr(FakeShell, "run", lambda self, script, timeout=3600: (
        0, f"=== junit x.xania_test ===\n{JUNIT}\n=== junit x.doorman_test ===\n{doorman_junit}"
        if "-r junit" in script else ""))
    g = gate.run(cfg, folder, "fix", only={"build", "unit", "before-after"}, say=lambda *a: None, fast=True)
    assert g.changes["new_tests"] == ["Telnet", "new test"]  # in the order git lists the files
    patch = (cfg.gate_dir / folder.name / "tests.patch").read_text(encoding="utf-8")
    assert "src/doorman/test/TelnetProtocolTest.cpp" in patch
    ba = next(s for s in g.steps if s.key == "before-after")
    assert {r["case"]: r["branch.debug"] for r in ba.data["table"]} == {"new test": "pass", "Telnet": "pass"}


def test_a_new_section_is_judged_by_running_it_alone_not_by_scrambled_report_names(repo_and_dossier, monkeypatch):
    """After a failure, Catch2's JUnit report can name nested sections out of order (seen on #28's base), so the
    report says nothing about the new section; running it alone does: exit 42 on the base, 0 on the branch."""
    cfg, folder = repo_and_dossier
    doorman = cfg.source / "src" / "doorman" / "test"
    doorman.mkdir(parents=True)
    test_file = doorman / "TelnetProtocolTest.cpp"
    test_file.write_text('TEST_CASE("Telnet") {\n    SECTION("sizes") {}\n}\n', encoding="utf-8")
    git(cfg.source, "add", ".")
    git(cfg.source, "commit", "-qm", "an old doorman test")
    base = git(cfg.source, "rev-parse", "HEAD").strip()
    test_file.write_text('TEST_CASE("Telnet") {\n    SECTION("sizes") {\n        SECTION("a 255 byte, doubled") {}\n'
                         '    }\n}\n', encoding="utf-8")
    git(cfg.source, "commit", "-qam", "a new nested section")
    scrambled = ('<testsuites><testsuite><testcase name="Telnet/a 255 byte, doubled/sizes"><failure/></testcase>'
                 '</testsuite></testsuites>')
    tidy = '<testsuites><testsuite><testcase name="Telnet/sizes/a 255 byte, doubled"/></testsuite></testsuites>'
    scripts = []

    def run(self, script, timeout=3600):
        scripts.append(script)
        if "-r junit" not in script:
            return 0, ""
        on_base = "ctest" not in script
        alone = "=== single 0 42 0 ===" if on_base else "=== single 0 0 0 ==="
        return 0, f"{alone}\n=== junit x.doorman_test ===\n{scrambled if on_base else tidy}"

    monkeypatch.setattr(FakeShell, "run", run)
    g = gate.run(cfg, folder, "fix", base=base, only={"build", "unit", "before-after"}, say=lambda *a: None,
                 fast=True)
    assert g.changes["new_tests"] == ["Telnet/sizes/a 255 byte, doubled"]
    single = next(s for s in scripts if "-r compact" in s)
    assert "cd src/doorman/test && ./doorman_test Telnet -c sizes -c 'a 255 byte, doubled' -r compact" in single
    ba = next(s for s in g.steps if s.key == "before-after")
    row = ba.data["table"][0]
    assert (row["base.debug"], row["branch.debug"], row["verdict"]) == ("fail", "pass", "pins the fix")
    assert ba.ok


def test_a_full_gate_builds_debug_and_release(repo_and_dossier):
    cfg, folder = repo_and_dossier
    g = gate.run(cfg, folder, "fix", only={"build", "unit"}, say=lambda *a: None)
    assert builds(FakeShell.scripts) == ["Debug", "Release"]
    assert not g.fast
