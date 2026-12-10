"""Disk space: what the gate's workspaces and other builds take, a check before a gate runs, and ``clean``.

Each dossier's gate keeps a worktree of its branch in WSL (``~/xania-gate/<dossier>/branch``), and every dossier on
the same base commit shares one of the base (``~/xania-gate/_base-<commit>``), each with a Debug and a Release
build: about 6.5 GB a dossier, plus 6.5 GB per base commit. They're kept so a rerun only rebuilds what changed (seconds, not
minutes), but nothing needs them once a change has shipped. On Windows, WSL's disk is one virtual file on the host
drive that grows as builds fill it and doesn't shrink by itself, so the space that matters is the **host's**.

``clean`` also covers the other builds: ``regress``'s one per commit in ``~/xania-regress/<sha12>`` (about 4 GB each),
ad-hoc branch builds in ``~/xania-wt/<name>`` (the workspace CLAUDE.md's way to build a branch), and on Windows the
source-only checkouts ``research --at`` and the gate keep in ``.cache/xania-<sha12>``. With ``--keep N`` each area
keeps its N most recently used, plus the build of upstream main, which every regress proof runs against.
"""

from __future__ import annotations

import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from .gate import Shell

GB = 1024 ** 3
REFUSE_BELOW_GB = 20  # a gate needs ~13 GB for a new dossier; refuse to start with less than this free
WARN_BELOW_GB = 40


@dataclass
class Workspace:
    slug: str
    gb: float
    modified: int  # epoch seconds


def host_free_gb(path: str | Path | None = None) -> float:
    """Free space where WSL's disk lives (the user's profile drive on Windows), else where this runs."""
    where = path or (os.environ.get("LOCALAPPDATA") if os.name == "nt" else "/")
    return shutil.disk_usage(where or ".").free / GB


WSL_AREAS = {"gate": "xania-gate", "regress": "xania-regress", "wt": "xania-wt"}
AREAS = [*WSL_AREAS, "cache"]


def workspaces(cfg) -> list[Workspace]:
    return wsl_dirs(cfg, "gate")


def wsl_dirs(cfg, area: str) -> list[Workspace]:
    """The folders in one WSL area, most recently used first (a regress build's stamp, else the folder's mtime)."""
    code, out = Shell(cfg.wsl_distro).run(
        f'cd "$HOME/{WSL_AREAS[area]}" 2>/dev/null || exit 0; for d in */; do d=${{d%/}}; '
        't=$(stat -c %Y "$d/.regress-stamp" 2>/dev/null || stat -c %Y "$d"); '
        'echo "$d $(du -sk "$d" | cut -f1) $t"; done', timeout=600)
    rows = []
    for ln in out.splitlines():
        m = re.fullmatch(r"(\S+) (\d+) (\d+)", ln.strip())
        if m:
            rows.append(Workspace(m.group(1), int(m.group(2)) / 1024 ** 2, int(m.group(3))))
    return sorted(rows, key=lambda w: -w.modified)


def check(cfg, new_slug: str = "") -> tuple[bool, str]:
    """(ok to run, a sentence about it). A new dossier's workspace needs ~13 GB on the host."""
    free = host_free_gb()
    needs = 0 if any(w.slug == new_slug for w in workspaces(cfg)) else 7  # its branch worktree; the base is shared
    msg = f"{free:.0f} GB free on the host" + (f"; a new gate workspace takes about {needs} GB" if needs else "")
    if free - needs < REFUSE_BELOW_GB:
        return False, msg + f". That would leave under {REFUSE_BELOW_GB} GB: run `clean` first."
    if free - needs < WARN_BELOW_GB:
        return True, msg + f". Getting low: `clean` removes workspaces of changes that have shipped."
    return True, msg


def remove(cfg, slugs: list[str]) -> str:
    """Remove these dossiers' gate workspaces (worktrees and builds); the dossiers themselves are untouched."""
    script = "set -e\ncd " + cfg.wsl_repo + "\n"
    for s in slugs:
        if not re.fullmatch(r"[\w.-]+", s):
            raise ValueError(f"not a dossier name: {s!r}")
        if s.startswith("_base-"):  # a shared base worktree
            script += f'git worktree remove --force "$HOME/xania-gate/{s}" || rm -rf "$HOME/xania-gate/{s}"\n'
            continue
        script += (f'for t in branch base; do [ -d "$HOME/xania-gate/{s}/$t" ] && '
                   f'git worktree remove --force "$HOME/xania-gate/{s}/$t" || true; done\n'
                   f'rm -rf "$HOME/xania-gate/{s}"\ngit update-ref -d refs/gate/{s} 2>/dev/null || true\n')
    script += "git worktree prune\n"
    code, out = Shell(cfg.wsl_distro).run(script, timeout=1200)
    if code:
        raise RuntimeError(out.strip()[-400:])
    return out


def cache_dirs(cache: Path) -> list[Workspace]:
    """Builder's source-only checkouts on Windows (``.cache/xania-<sha12>``), most recently used first."""
    rows = []
    for d in (cache.iterdir() if cache.is_dir() else []):
        if d.is_dir() and d.name.startswith("xania-"):
            size = sum(f.stat().st_size for f in d.rglob("*") if f.is_file())
            rows.append(Workspace(d.name, size / GB, int(d.stat().st_mtime)))
    return sorted(rows, key=lambda w: -w.modified)


def pick(items: list[Workspace], keep: int, protect: set[str] = frozenset()) -> list[str]:
    """Names to remove: all but the ``keep`` most recently used (items come newest first), never a protected one."""
    return [w.slug for w in items if w.slug not in protect][max(keep, 0):]


def protected(cfg) -> dict[str, set[str]]:
    """Per area, the folders --keep never removes: upstream main's build (and its source checkout)."""
    import subprocess

    r = subprocess.run(["git", "-C", str(cfg.source), "rev-parse", "--verify", "upstream/main^{commit}"],
                       capture_output=True, text=True, timeout=30)
    if r.returncode:
        return {}
    sha12 = r.stdout.strip()[:12]
    return {"regress": {sha12}, "cache": {f"xania-{sha12}"}, "gate": {f"_base-{sha12}"}}


def remove_wsl_builds(cfg, area: str, names: list[str]) -> str:
    """Remove builds in ~/xania-regress or ~/xania-wt: each is a git worktree of ``cfg.wsl_repo``."""
    script = "cd " + cfg.wsl_repo + "\n"
    for n in names:
        if not re.fullmatch(r"[\w.-]+", n):
            raise ValueError(f"not a build folder name: {n!r}")
        p = f'"$HOME/{WSL_AREAS[area]}/{n}"'
        script += f"git worktree remove --force {p} 2>/dev/null || rm -rf {p}\n"
    script += "git worktree prune\n"
    code, out = Shell(cfg.wsl_distro).run(script, timeout=1200)
    if code:
        raise RuntimeError(out.strip()[-400:])
    return out


def remove_cache(source: Path, cache: Path, names: list[str]) -> None:
    """Remove source checkouts from ``cache``: worktrees of the Xania checkout ``source``."""
    import subprocess

    for n in names:
        if not re.fullmatch(r"xania-[0-9a-f]+", n):
            raise ValueError(f"not a cache checkout: {n!r}")
        path = cache / n
        r = subprocess.run(["git", "-C", str(source), "worktree", "remove", "--force", str(path)],
                           capture_output=True, text=True, timeout=300)
        if r.returncode and path.exists():
            shutil.rmtree(path)
    subprocess.run(["git", "-C", str(source), "worktree", "prune"], capture_output=True, timeout=120)