"""``python -m xania_builder``: doctor and research (prototype and ship come next).

Exit codes, as in Xania Sim: **0** done and nothing needs attention, **1** done but something needs attention
(research: nothing in the idea pointed at the code; doctor: something optional is missing), **2** couldn't run.
``--json`` prints the result on stdout; the human text goes to stderr.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from . import config as config_mod


def _say(msg: str) -> None:
    print(msg, file=sys.stderr)


def _load_world(cfg, root=None):
    cfg.use_explorer()
    from xania_explorer.api import load_world

    return load_world(root or cfg.source)


def doctor(cfg, as_json: bool) -> int:
    checks: list[tuple[str, bool, bool, str]] = []  # name, ok, required, detail

    def check(name: str, required: bool, fn) -> None:
        try:
            detail = fn()
            checks.append((name, True, required, detail or ""))
        except Exception as e:  # noqa: BLE001
            checks.append((name, False, required, f"{type(e).__name__}: {e}"))

    def source():
        if not (cfg.src / "InterpreterImpl.cpp").exists() and not cfg.src.exists():
            raise FileNotFoundError(f"no src/ in {cfg.source}")
        commit, dirty = cfg.commit()
        return f"{cfg.source} at {commit[:10] or 'no git'}" + (" (uncommitted changes)" if dirty else "")

    def explorer():
        cfg.use_explorer()
        import xania_explorer

        return str(Path(xania_explorer.__file__).parent)

    def sim():
        py = cfg.python_for_sim()
        r = subprocess.run([py, "-c", "import xania_sim, sys; print(xania_sim.__file__)"], capture_output=True,
                           text=True, timeout=60, cwd=cfg.sim_repo if cfg.sim_repo and cfg.sim_repo.exists() else None)
        if r.returncode:
            raise RuntimeError(r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "xania_sim won't import")
        return f"{py}: {r.stdout.strip()}"

    def lore():
        db = cfg.sim_repo / "state" / "lore.db"
        if not db.exists():
            raise FileNotFoundError(f"{db} (run a Sim trial to create it)")
        return str(db)

    def gh():
        if not shutil.which("gh"):
            raise FileNotFoundError("gh not on PATH (needed to read issues and open PRs)")
        r = subprocess.run(["gh", "repo", "view", cfg.fork, "--json", "nameWithOwner"], capture_output=True,
                           text=True, timeout=60)
        if r.returncode:
            raise RuntimeError(r.stderr.strip() or "gh can't see the fork")
        return f"can see {cfg.fork}"

    check("config", False, lambda: str(cfg.path) if cfg.path else (_ for _ in ()).throw(
        FileNotFoundError("no builder.toml; using defaults (copy builder.example.toml)")))
    check("xania source", True, source)
    check("explorer", True, explorer)
    check("sim", True, sim)
    check("sim lore database", False, lore)
    check("gh and the fork", False, gh)
    for name, ok, req, detail in checks:
        _say(f"  {'ok ' if ok else ('ERR' if req else 'warn')}  {name}: {detail}")
    failed = [(ok, req) for _, ok, req, _ in checks if not ok]
    code = 2 if any(req for _, req in failed) else 1 if failed else 0
    if as_json:
        print(json.dumps({"command": "doctor", "exit_code": code, "checks": [
            {"name": n, "ok": o, "required": r, "detail": d} for n, o, r, d in checks]}, indent=1))
    return code


def research(cfg, args) -> int:
    from . import idea as idea_mod
    from . import research as research_mod
    from .source import Index

    if not cfg.src.exists():
        _say(f"COULDN'T RUN: no Xania source at {cfg.source} (see `doctor`)")
        return 2
    root, at = cfg.source, ""
    if args.at:
        try:
            root, at = cfg.checkout_at(args.at)
        except RuntimeError as e:
            _say(f"COULDN'T RUN: {e}")
            return 2
    world = None
    world_error = ""
    if not args.no_explorer:
        try:
            # Explorer reads the same code as the rest of the research: with --at, the base, not the checkout
            # (which may already be on the fix, and would report the bug checks as fixed).
            world = _load_world(cfg, root)
        except Exception as e:  # noqa: BLE001
            world_error = f"{type(e).__name__}: {e}"
    try:
        idea = idea_mod.resolve(args.idea, cfg, (lambda: world) if world is not None else None)
    except idea_mod.IdeaError as e:
        _say(f"COULDN'T RUN: {e}")
        return 2
    ix = Index(root)
    fo = idea_mod.focus(idea, ix, args.symbol or [], args.file or [], args.command or [])
    d = research_mod.build(idea, fo, ix, cfg, world, at)
    if world_error:
        d.sections[0].note = f"Explorer couldn't load the world: {world_error}"
    folder = research_mod.write(d, Path(args.out))
    _say(f"research: {idea.title}" + (f" ({idea.ref})" if idea.ref else ""))
    _say(f"  focus: {', '.join(f.name for f in fo.functions) or '-'}; files {', '.join(fo.files) or '-'}; "
         f"commands {', '.join(fo.commands) or '-'}")
    for s in d.sections:
        _say(f"  {s.title}: {len(s.facts)} facts, {len(s.questions)} questions" + (f" ({s.note})" if s.note else ""))
    _say(f"  gate: {len(d.gate.get('sim', []))} Sim trials, {len(d.gate.get('unit_tests', []))} unit test files")
    _say(f"  wrote {folder / 'dossier.md'}")
    code = 1 if fo.empty else 0
    if args.json:
        print(json.dumps({"command": "research", "exit_code": code, "folder": str(folder), **d.to_dict()}, indent=1))
    return code


def prototype(cfg, args) -> int:
    from . import gate as gate_mod

    try:
        folder = gate_mod.find_dossier(Path(args.dossiers), args.dossier)
    except FileNotFoundError as e:
        _say(f"COULDN'T RUN: {e}")
        return 2
    from . import disk

    try:
        ok, why = disk.check(cfg, folder.name)
    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
        ok, why = True, f"couldn't check disk space ({e})"
    _say(f"disk: {why}")
    if not ok and not args.ignore_disk:
        _say("COULDN'T RUN: not enough disk space (see `clean --list`, or pass --ignore-disk)")
        return 2
    try:
        g = gate_mod.run(cfg, folder, args.branch, args.base or "", set(args.only) if args.only else None, say=_say,
                         fast=args.fast)
    except (RuntimeError, OSError, subprocess.SubprocessError) as e:
        _say(f"COULDN'T RUN: {e}")
        return 2
    for s in g.steps:
        mark = "ok  " if s.ok else "FAIL" if s.ok is False else "    "
        _say(f"  {mark} {s.title}: {s.detail} ({s.seconds:.0f} s)")
    if g.error:
        _say(f"COULDN'T RUN: {g.error}")
    _say(f"gate {'PASSED' if g.passed else 'FAILED'} in {g.seconds / 60:.0f} min; wrote {folder / 'gate.md'}")
    if args.json:
        print(json.dumps(g.to_dict(), indent=1))
    return g.exit_code()


def clean(cfg, args) -> int:
    from . import disk

    if args.dossier:  # named dossiers: their gate workspaces only
        return _clean_dossiers(cfg, args.dossier)
    cache = config_mod.REPO / ".cache"
    listing = {a: disk.cache_dirs(cache) if a == "cache" else disk.wsl_dirs(cfg, a) for a in (args.only or disk.AREAS)}
    if args.list or args.keep is None:
        for area, ws in listing.items():
            _say(f"{area}: {sum(w.gb for w in ws):.1f} GB in {len(ws)}")
            for w in ws:
                _say(f"  {w.gb:6.1f} GB  {w.slug}")
        _say(f"host: {disk.host_free_gb():.0f} GB free")
        return 0
    protect = disk.protected(cfg)
    freed, removed_in = 0.0, []
    for area, ws in listing.items():
        targets = disk.pick(ws, args.keep, protect.get(area, set()))
        if not targets:
            continue
        if area == "gate":
            disk.remove(cfg, targets)
        elif area == "cache":
            disk.remove_cache(cfg.source, cache, targets)
        else:
            disk.remove_wsl_builds(cfg, area, targets)
        freed += sum(w.gb for w in ws if w.slug in targets)
        removed_in.append(area)
        for t in targets:
            _say(f"  removed {area}/{t}")
    if not removed_in:
        _say("nothing to clean")
        return 0
    note = (" (inside WSL: the virtual disk only shrinks on Windows if it's sparse or compacted; see the README)"
            if set(removed_in) & set(disk.WSL_AREAS) else "")
    _say(f"freed about {freed:.1f} GB{note}")
    return 0


def _clean_dossiers(cfg, dossiers: list[str]) -> int:
    from . import disk

    ws = disk.workspaces(cfg)
    known = {w.slug for w in ws}
    targets = [w.slug for w in ws if any(w.slug == d or w.slug.startswith(f"issue-{d.lstrip('#')}-")
                                          for d in dossiers)]
    for d in dossiers:
        if not any(t == d or t.startswith(f"issue-{d.lstrip('#')}-") for t in known):
            _say(f"  no gate workspace for {d}")
    if not targets:
        _say("nothing to clean")
        return 0
    freed = sum(w.gb for w in ws if w.slug in targets)
    disk.remove(cfg, targets)
    for t in targets:
        _say(f"  removed {t}")
    _say(f"freed about {freed:.1f} GB inside WSL (on Windows the virtual disk only shrinks if it's sparse or "
         "compacted; see the README)")
    return 0

def regress(cfg, args) -> int:
    from . import regress as regress_mod

    rg = regress_mod.run(cfg, args.pr, args.test, runs=args.runs, sim_repo=Path(args.sim) if args.sim else None,
                         before=args.before or "", main=args.main or "", file=args.file,
                         expect=args.expect or "", say=_say)
    d = rg.to_dict()
    if rg.error:
        _say(f"COULDN'T RUN: {rg.error}")
    else:
        _say(f"regression check {'PROVEN' if rg.proven else 'NOT PROVEN'}: {d['why']}")
    if args.json:
        print(json.dumps(d, indent=1))
    return rg.exit_code()


def ready(cfg, args) -> int:
    from . import ready as ready_mod

    try:
        checks = ready_mod.check(cfg.source, Path(args.dossiers), args.branch, target=args.to,
                                 body=Path(args.body) if args.body else None)
    except RuntimeError as e:
        _say(f"COULDN'T RUN: {e}")
        return 2
    for c in checks:
        _say(f"  {'ok  ' if c.ok else 'FAIL'} {c.name}: {c.detail}")
    ok = all(c.ok for c in checks)
    _say(f"{args.branch} is {'READY' if ok else 'NOT READY'} for {'upstream' if args.to == 'upstream' else 'the fork'}")
    if args.json:
        print(json.dumps([c.__dict__ for c in checks], indent=1))
    return 0 if ok else 1


def issue_check(args) -> int:
    from . import issue as issue_mod

    p = Path(args.draft)
    if not p.exists():
        _say(f"COULDN'T RUN: no {p}")
        return 2
    checks = issue_mod.check(p.read_text(encoding="utf-8"))
    for c in checks:
        _say(f"  {'ok  ' if c.ok else 'FAIL'} {c.name}: {c.detail}")
    ok = all(c.ok for c in checks)
    _say(f"{p.name} {'follows' if ok else 'does NOT follow'} docs/writing-issues-and-prs.md")
    return 0 if ok else 1


def sweep(cfg, args) -> int:
    from .lifetime import reinsert_hits
    from .research import string_view_hits
    from .source import Index

    root, at = cfg.checkout_at(args.at) if args.at else (cfg.source, "the working tree")
    ix = Index(root)
    detectors = {"string_view": string_view_hits, "lifetime": reinsert_hits}
    hits = [{"detector": name, "function": fn.short, "file": rel, "line": line, "what": what[1:-1] if what.count("`") == 2 and what.startswith("`") else what}
            for name, det in detectors.items() if not args.only or name in args.only
            for fn in ix.functions for what, rel, line in det(ix, fn)]
    hits.sort(key=lambda h: (h["file"], h["line"]))
    if args.json:
        print(json.dumps({"at": at, "functions": len(ix.functions), "hits": hits}, indent=1))
    else:
        _say(f"sweep of {len(ix.functions)} functions at {at}: {len(hits)} hits")
        for h in hits:
            _say(f"  {h['file']}:{h['line']}  [{h['detector']}] {h['function']}: {h['what']}")
    return 1 if hits else 0


def site(cfg, args) -> int:
    from . import site as site_mod

    pages = site_mod.build(Path(args.dossiers), Path(args.out))
    _say(f"site: {len(pages)} pages in {args.out}")
    return 0


def ship(cfg, args) -> int:
    from . import gate as gate_mod
    from . import ship as ship_mod

    try:
        folder = gate_mod.find_dossier(Path(args.dossiers), args.dossier)
        r = ship_mod.ship(cfg, folder, target=args.to, draft=args.draft, dry_run=args.dry_run, say=_say,
                           branch=args.branch or "")
    except (FileNotFoundError, RuntimeError) as e:
        _say(f"COULDN'T RUN: {e}")
        return 2
    if args.json:
        print(json.dumps(r, indent=1))
    return 0 if r.get("url") or args.dry_run else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="xania_builder")
    ap.add_argument("--config", help="builder.toml to use (default ./builder.toml, then the repo's)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("doctor", help="check the Xania checkout, Explorer, Sim and gh are all where builder.toml says")
    d.add_argument("--json", action="store_true")
    r = sub.add_parser("research", help="write a dossier for an idea: #ISSUE on the fork, bug:CHECK_ID, or text")
    r.add_argument("idea", help="'#1' (a fork issue), 'bug:<Explorer check id>', or a description")
    r.add_argument("--symbol", action="append", help="a function the idea is about (repeatable)")
    r.add_argument("--file", action="append", help="a source file the idea is about (repeatable)")
    r.add_argument("--command", action="append", help="a player command the idea is about (repeatable)")
    r.add_argument("--out", default=str(config_mod.REPO / "dossiers"), help="where dossiers go (default dossiers/)")
    r.add_argument("--at", help="research the code as it is at this commit or branch (e.g. the fork's main), not "
                                "the checkout's working tree; a cached worktree is used")
    r.add_argument("--no-explorer", action="store_true", help="skip Explorer (faster; section 1 stays empty)")
    r.add_argument("--json", action="store_true")
    p = sub.add_parser("prototype", help="the gate: format, Debug and Release builds, unit tests before and after, "
                                         "Sim trials and detectors, base against branch")
    p.add_argument("dossier", help="the dossier: '#1', its folder name (or a prefix), or a path")
    p.add_argument("--branch", required=True, help="the branch with the change, in the Xania checkout")
    p.add_argument("--base", help="what to compare against (default: gate.toml's base, else the merge-base with "
                                  "the fork's main)")
    p.add_argument("--only", nargs="*", help="only steps whose key starts with these (format, build, unit, "
                                             "before-after, sim, static)")
    p.add_argument("--dossiers", default=str(config_mod.REPO / "dossiers"))
    p.add_argument("--ignore-disk", action="store_true", help="run even if the host is short of disk space")
    p.add_argument("--fast", action="store_true", help="Debug build and tests only, no Release builds (small fixes; `ready` "
                                                        "wants a full gate before upstream)")
    p.add_argument("--json", action="store_true")
    c = sub.add_parser("clean", help="list or remove builds: gate workspaces (~13 GB a dossier), regress and ad-hoc "
                                     "builds in WSL (~4 GB each), and source checkouts in .cache")
    c.add_argument("dossier", nargs="*", help="remove these dossiers' workspaces ('#1', or a folder name)")
    c.add_argument("--keep", type=int, help="in each area, remove all but the N most recently used (upstream main's "
                                            "build is always kept)")
    c.add_argument("--only", nargs="*", choices=["gate", "regress", "wt", "cache"], help="only these areas")
    c.add_argument("--list", action="store_true", help="only list them, with sizes (the default with no arguments)")
    rg = sub.add_parser("regress", help="prove a Sim regression check for a fix merged upstream: it must fail on "
                                        "the commit before the fix and pass on upstream main, every run")
    rg.add_argument("pr", type=int, help="the upstream PR that merged the fix")
    rg.add_argument("-k", "--test", required=True, help="pytest -k selecting one test in the file")
    rg.add_argument("--file", default="scenarios/test_live_fixed.py",
                    help="the Sim test file (default scenarios/test_live_fixed.py; e.g. a feature check's own file)")
    rg.add_argument("--runs", type=int, default=3, help="runs on each build (default 3)")
    rg.add_argument("--sim", help="the Sim checkout with the check (default: builder.toml's; e.g. a worktree)")
    rg.add_argument("--before", help="the commit before the fix (default: the merge's first parent)")
    rg.add_argument("--expect", help="a regex the failure before the fix must match (e.g. the bug's assertion "
                                     "message), so a failed control doesn't count as proof")
    rg.add_argument("--main", help="the fixed commit (default: upstream main)")
    rg.add_argument("--json", action="store_true")
    rd = sub.add_parser("ready", help="is a branch ready for a PR (fork) or an upstream draft: gate on this commit, "
                                      "proof on the base, unit tests, body sections, British English")
    rd.add_argument("branch")
    rd.add_argument("--to", choices=["fork", "upstream"], default="fork")
    rd.add_argument("--body", help="the PR body to check (default: the dossier's pr.md, or pr-upstream.md)")
    rd.add_argument("--dossiers", default=str(config_mod.REPO / "dossiers"))
    rd.add_argument("--json", action="store_true")
    ic = sub.add_parser("issue-check", help="does an issue draft follow the bug, decision or proposal layout?")
    ic.add_argument("draft")
    sw = sub.add_parser("sweep", help="run Builder's detectors over every function, not just a dossier's focus")
    sw.add_argument("--at", help="sweep the code at this commit or branch (default: the checkout's working tree)")
    sw.add_argument("--only", nargs="*", choices=["string_view", "lifetime"], help="only these detectors")
    sw.add_argument("--json", action="store_true")
    st = sub.add_parser("site", help="build the website of dossiers, analyses and gates (what PRs link to)")
    st.add_argument("--dossiers", default=str(config_mod.REPO / "dossiers"))
    st.add_argument("--out", default=str(config_mod.REPO / "build" / "site"))
    sh = sub.add_parser("ship", help="push the gated branch and open (or update) its PR on the fork; with "
                                     "--to upstream, on upstream (only ever by hand)")
    sh.add_argument("dossier")
    sh.add_argument("--to", choices=["fork", "upstream"], default="fork")
    sh.add_argument("--draft", action="store_true")
    sh.add_argument("--branch", help="ship this branch instead of the gated one (same code, e.g. reworded commits)")
    sh.add_argument("--dry-run", action="store_true", help="write pr.md and say what would happen; push nothing")
    sh.add_argument("--dossiers", default=str(config_mod.REPO / "dossiers"))
    sh.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    cfg = config_mod.load(args.config)
    if args.cmd == "doctor":
        return doctor(cfg, args.json)
    if args.cmd == "prototype":
        return prototype(cfg, args)
    if args.cmd == "site":
        return site(cfg, args)
    if args.cmd == "clean":
        return clean(cfg, args)
    if args.cmd == "ship":
        return ship(cfg, args)
    if args.cmd == "regress":
        return regress(cfg, args)
    if args.cmd == "sweep":
        return sweep(cfg, args)
    if args.cmd == "issue-check":
        return issue_check(args)
    if args.cmd == "ready":
        return ready(cfg, args)
    return research(cfg, args)


if __name__ == "__main__":
    sys.exit(main())
