"""``regress``: prove a Sim regression check for a fix that's already merged upstream.

A regression check (Sim's ``scenarios/test_live_fixed.py``) has to be able to fail: it should fail on the commit
just before the fix was merged and pass on upstream main. ``regress`` finds that commit from the upstream PR,
builds both as Debug installs in WSL, runs the check on each ``--runs`` times (stopping at the first run that rules a proof out), and passes only
when it fails every
time before the fix and passes every time on main. ``--expect <regex>`` makes a failure before the fix count only
when its message matches, so a check whose own control failed (too little fighting, a stage that broke) isn't
taken for proof.

Builds are worktrees of the gate's clone (``cfg.wsl_repo``) under ``~/xania-regress/<commit>``, kept and reused
across runs: a build whose stamp names its commit isn't rebuilt. ``clean`` doesn't touch them; delete the folder.

Exit codes: 0 the check is proven, 1 it isn't (it passed before the fix, failed on main, or was inconclusive),
2 couldn't run.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import time
from dataclasses import asdict, dataclass, field

from .gate import Shell, _git, _tail

ROOT = "$HOME/xania-regress"


@dataclass
class Run:
    where: str  # "before" | "main"
    outcome: str  # "passed" | "failed" | "skipped" | "error"
    seconds: float
    summary: str = ""
    log: str = ""
    failure: str = ""  # failure_text() of a failed run


@dataclass
class Regress:
    pr: int
    test: str
    before_sha: str = ""
    main_sha: str = ""
    fix_sha: str = ""
    builds: dict = field(default_factory=dict)  # where -> {"sha", "seconds", "built"}
    runs: list[Run] = field(default_factory=list)
    error: str = ""
    expect: str = ""

    @property
    def proven(self) -> bool:
        return not self.error and verdict(self.runs, self.expect)[0]

    def exit_code(self) -> int:
        return 2 if self.error else 0 if self.proven else 1

    def to_dict(self) -> dict:
        ok, why = verdict(self.runs, self.expect) if not self.error else (False, self.error)
        return {**asdict(self), "proven": ok and not self.error, "why": why, "exit_code": self.exit_code()}


def pytest_outcome(output: str, code: int) -> tuple[str, str]:
    """(outcome, summary line) of a pytest run of one selected test, from its output and exit code.

    Only a clean "1 passed" or "1 failed" counts: a skip, an error, or no test collected is inconclusive."""
    lines = [ln for ln in output.splitlines() if re.search(r"\b(passed|failed|skipped|error|errors|deselected|"
                                                             r"no tests ran)\b", ln)]
    summary = lines[-1].strip().strip("= ").strip() if lines else ""
    counts = {k: int(n) for n, k in re.findall(r"(\d+) (passed|failed|skipped|errors?)\b", summary)}
    if counts.get("error") or counts.get("errors") or code not in (0, 1):
        return "error", summary or f"pytest exit {code}"
    if counts.get("skipped") and not (counts.get("passed") or counts.get("failed")):
        return "skipped", summary
    if counts.get("passed", 0) + counts.get("failed", 0) != 1:
        return "error", summary or f"pytest exit {code}, expected exactly one test to run"
    return ("failed" if counts.get("failed") else "passed"), summary


def failure_reason(output: str) -> str:
    """The first line of the message a failing test failed with (pytest's ``E   Failed: ...``), so a proof shows
    *which* assertion failed before the fix: a check's own control failing proves nothing."""
    m = re.search(r"^E\s+Failed: (.+)$", output, re.M)
    if m:  # pytest.fail("..."): the message says what went wrong
        return m.group(1).strip()[:160]
    # a plain assert: its message may be anything (a screenful of game output), so show the assertion itself
    m = re.search(r"^>\s+(assert .+)$", output, re.M)
    return m.group(1).strip()[:160] if m else ""


def failure_text(output: str) -> str:
    """Everything a failure says: the assertion pytest points at and its ``E`` lines (the message), for ``--expect``
    to match."""
    lines = [m.group(1).strip() for m in re.finditer(r"^(?:>|E)\s+(.+)$", output, re.M)]
    return "\n".join(lines)[:4000]


def hopeless(r: Run, expect: str = "") -> str:
    """Why this one run already rules out a proof (so the rest needn't be run), or "" if it doesn't."""
    if r.outcome not in ("passed", "failed"):
        return f"run {r.where} was inconclusive ({r.outcome})"
    if r.where == "before" and r.outcome == "passed":
        return "it passed before the fix"
    if r.where == "main" and r.outcome == "failed":
        return "it failed on main"
    if r.where == "before" and expect and not re.search(expect, r.failure, re.I):
        return "it failed before the fix for another reason than --expect"
    return ""


def verdict(runs: list[Run], expect: str = "") -> tuple[bool, str]:
    """Proven when every run before the fix failed and every run on main passed (and there was at least one of
    each). With ``expect`` (a regex), a failure before the fix counts only if its failure text matches."""
    before = [r for r in runs if r.where == "before"]
    main = [r for r in runs if r.where == "main"]
    if not before or not main:
        return False, "the check wasn't run on both builds"
    bf = sum(r.outcome == "failed" for r in before)
    mp = sum(r.outcome == "passed" for r in main)
    odd = [r for r in runs if r.outcome not in ("passed", "failed")]
    text = f"before the fix: failed {bf}/{len(before)}; main: passed {mp}/{len(main)}"
    if odd:
        return False, f"{text}; {len(odd)} inconclusive ({', '.join(sorted({r.outcome for r in odd}))})"
    if bf < len(before):
        return False, f"{text}: it passed before the fix, so it doesn't catch the bug"
    if expect:
        other = sum(not re.search(expect, r.failure, re.I) for r in before)
        if other:
            return False, (f"{text}, but {other} of those failed for another reason than --expect: they don't "
                           f"show the bug (a control or the stage failed)")
    if mp < len(main):
        return False, f"{text}: it fails on main"
    return True, text


def build_script(repo: str, url: str, sha: str) -> str:
    """Bash for WSL: a worktree of ``repo`` at ``sha`` under ~/xania-regress, built and installed as Debug unless
    its stamp already names this commit. The stamp is written only after a successful install, and the script
    checks the installed binary is newer than the stamp it replaces, so a stale binary can't pass for a fresh one."""
    q = shlex.quote
    return f"""
set -eo pipefail
R={repo}; D={ROOT}/{sha[:12]}
git -C "$R" cat-file -e {sha}^{{commit}} 2>/dev/null || git -C "$R" fetch -q {q(url)} main
git -C "$R" cat-file -e {sha}^{{commit}}
mkdir -p {ROOT}
[ -d "$D" ] || git -C "$R" worktree add -q --detach "$D" {sha}
if [ -f "$D/.regress-stamp" ] && [ "$(cat "$D/.regress-stamp")" = {sha} ] && [ -x "$D/install/bin/xania" ]; then
  touch "$D/.regress-stamp"  # last used: what `clean --keep` goes by
  echo "BUILD cached"
  exit 0
fi
cd "$D"
git checkout -q -f --detach {sha}
rm -f .regress-stamp
touch .regress-before
make build BUILD_TYPE=Debug > regress-build.log 2>&1 || {{ tail -30 regress-build.log; exit 4; }}
make install BUILD_TYPE=Debug >> regress-build.log 2>&1 || {{ tail -30 regress-build.log; exit 4; }}
[ install/bin/xania -nt .regress-before ] || {{ echo "install/bin/xania wasn't replaced by this build"; exit 5; }}
echo {sha} > .regress-stamp
echo "BUILD done"
"""


def resolve(cfg, pr: int) -> tuple[str, str, str]:
    """(commit before the fix, upstream main, the fix's head commit) for a merged upstream PR, from gh and the
    checkout (which must have the upstream remote fetched)."""
    r = subprocess.run(["gh", "pr", "view", str(pr), "-R", cfg.upstream, "--json", "state,mergeCommit,headRefOid"],
                       capture_output=True, text=True, timeout=60, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(f"gh pr view {pr}: {r.stderr.strip()}")
    info = json.loads(r.stdout)
    if info.get("state") != "MERGED" or not info.get("mergeCommit"):
        raise RuntimeError(f"{cfg.upstream}#{pr} isn't merged ({info.get('state')})")
    merge = info["mergeCommit"]["oid"]
    fetch_upstream(cfg.source, cfg.upstream, merge)
    return merge_parents(cfg.source, merge, info["headRefOid"])


def fetch_upstream(source, upstream: str, merge: str, url: str = "") -> None:
    """Bring upstream main into the checkout. If the fetch fails (offline, a DNS blip) but the merge and an
    upstream/main ref are already there, carry on with them; otherwise the fetch's error stands."""
    try:
        _git(source, "fetch", "-q", url or f"https://github.com/{upstream}.git",
             "+refs/heads/main:refs/remotes/upstream/main")
    except RuntimeError:
        have = subprocess.run(["git", "-C", str(source), "cat-file", "-e", f"{merge}^{{commit}}"],
                              capture_output=True, timeout=60).returncode == 0
        ref = subprocess.run(["git", "-C", str(source), "rev-parse", "--verify", "-q", "refs/remotes/upstream/main"],
                             capture_output=True, timeout=60).returncode == 0
        if not (have and ref):
            raise


def merge_parents(source, merge: str, fix_head: str) -> tuple[str, str, str]:
    """(the merge's first parent, upstream main, the fix head), checking that the fix isn't already in the first
    parent (a squash or rebase merge has no such parent: refuse rather than test the wrong commit)."""
    parents = _git(source, "rev-list", "--parents", "-n", "1", merge).split()[1:]
    if len(parents) != 2:
        raise RuntimeError(f"{merge[:10]} isn't a two-parent merge; give --before explicitly")
    before = parents[0]
    main = _git(source, "rev-parse", "refs/remotes/upstream/main").strip()
    ancestor = subprocess.run(["git", "-C", str(source), "merge-base", "--is-ancestor", fix_head, before],
                              capture_output=True, timeout=60)
    if ancestor.returncode == 0:
        raise RuntimeError(f"the fix {fix_head[:10]} is already in {before[:10]}; that isn't the commit before it")
    return before, main, fix_head


def commits(cfg, pr: int, before: str = "", main: str = "") -> tuple[str, str, str]:
    """(before, main, the fix's head) to test. With ``before`` given, the PR's merge isn't consulted (a squash or
    rebase merge has a single parent, which is why ``before`` is needed), and main defaults to upstream main."""
    if before:
        if not main:
            fetch_upstream(cfg.source, cfg.upstream, before)
            main = "refs/remotes/upstream/main"
        return (_git(cfg.source, "rev-parse", f"{before}^{{commit}}").strip(),
                _git(cfg.source, "rev-parse", f"{main}^{{commit}}").strip(), "")
    b, m, fix = resolve(cfg, pr)
    if main:
        m = _git(cfg.source, "rev-parse", f"{main}^{{commit}}").strip()
    return b, m, fix


def run(cfg, pr: int, test: str, runs: int = 3, sim_repo=None, before: str = "", main: str = "",
        file: str = "scenarios/test_live_fixed.py", expect: str = "",
        say=print) -> Regress:
    rg = Regress(pr, test, expect=expect)
    if expect:
        try:
            re.compile(expect)
        except re.error as e:
            rg.error = f"--expect isn't a valid regex: {e}"
            return rg
    try:
        rg.before_sha, rg.main_sha, rg.fix_sha = commits(cfg, pr, before, main)
    except (RuntimeError, OSError, subprocess.SubprocessError, json.JSONDecodeError) as e:
        rg.error = str(e)
        return rg
    say(f"regress {cfg.upstream}#{pr} -k {test}: before {rg.before_sha[:10]}, main {rg.main_sha[:10]}")

    sh = Shell(cfg.wsl_distro)
    url = f"https://github.com/{cfg.upstream}.git"
    for where, sha in (("before", rg.before_sha), ("main", rg.main_sha)):
        say(f"  build {where} {sha[:10]} ...")
        t = time.time()
        code, out = sh.run(build_script(cfg.wsl_repo, url, sha), timeout=3600)
        rg.builds[where] = {"sha": sha, "seconds": round(time.time() - t, 1), "built": "BUILD done" in out}
        if code:
            rg.error = f"build of {where} ({sha[:10]}) failed (exit {code}): {_tail(out, 12)}"
            return rg

    home = subprocess.run(sh.cmd, input=b"echo $HOME", capture_output=True).stdout.decode().strip()
    py = cfg.python_for_sim()
    sim = sim_repo or cfg.sim_repo
    for i in range(runs):
        for where, sha in (("before", rg.before_sha), ("main", rg.main_sha)):
            path = f"{home}/xania-regress/{sha[:12]}"
            env = {**os.environ, "XANIA_SIM_XANIA": path, "XANIA_SIM_RECORD": "0", "PYTHONIOENCODING": "utf-8",
                   "PYTHONPATH": str(sim)}
            cmd = [py, "-m", "pytest", file, "-k", test, "-q", "-p", "no:cacheprovider"]
            t = time.time()
            try:
                r = subprocess.run(cmd, cwd=sim, capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", timeout=1800, env=env)
                outcome, summary = pytest_outcome(r.stdout + r.stderr, r.returncode)
                if outcome == "failed" and (why := failure_reason(r.stdout + r.stderr)):
                    summary = f"{summary}; {why}"
                log = _tail(r.stdout + r.stderr, 20)
                failure = failure_text(r.stdout + r.stderr) if outcome == "failed" else ""
            except subprocess.TimeoutExpired:
                outcome, summary, log, failure = "error", "timed out", "", ""
            rg.runs.append(Run(where, outcome, round(time.time() - t, 1), summary, log, failure))
            if expect and where == "before" and outcome == "failed" and not re.search(expect, failure, re.I):
                summary += " [NOT the expected failure]"
            say(f"  run {i + 1} {where}: {outcome} ({summary})")
            if why := hopeless(rg.runs[-1], expect):
                say(f"  stopping: {why}, so it can't be proven")
                return rg
    return rg

