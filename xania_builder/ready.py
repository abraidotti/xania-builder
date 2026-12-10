"""``ready <branch>``: is a branch ready for a PR on the fork, or for an upstream draft? The mechanical checks only;
whether the body's claims match the evidence is the reviewer's job (the ``xania-pr-ready`` skill).

Checks, each pass / fail with a reason:

1. **gate**: a gate passed on this exact commit (and, for upstream, a full gate, not ``--fast``).
2. **before-proof**: the gate saw the bug on the base: a new unit test failed there, or a Sim trial showed it.
3. **unit tests**: the new unit tests fail on the base, or the body says why there are none.
4. **body**: the PR body has the sections ``ship`` writes (What was wrong, The fix, and Verification or Testing);
   for upstream also a How to reproduce that says how reliably it reproduces.
5. **British English**: no American spellings in the lines the diff adds or in the body, except identifiers and
   names the code already has (``ObjectType::Armor``).

Exit 0 when every check passes, 1 when one fails, 2 when it couldn't run.
"""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

AMERICAN = re.compile(r"\b(colou?r(?<!colour)s?|armor(?:s|ed|y)?|behavior(?:s|al)?|defense(?:s|less)?|grays?|"
                      r"cent(?:er|ers|ered)|favorites?|honors?|jewelry|humors?|neighbors?|"
                      r"analyz(?:e|ed|es|ing)|organiz(?:e|ed|es|ing|ation)|recogniz(?:e|ed|es|ing)|"
                      r"realiz(?:e|ed|es|ing)|initializ(?:e|ed|es|ing|ation))\b", re.I)
# The PR layout of the workspace's docs/writing-issues-and-prs.md, in order; alternatives for a feature.
SECTIONS = [("How to reproduce",), ("What was wrong", "What it does"), ("The fix", "The change"),
            ("What players will notice",), ("Verification",), ("Not in this PR",)]
REQUIRED = [("What was wrong", "What it does"), ("The fix", "The change"), ("Verification",)]
RELIABILITY = re.compile(r"\b\d+\s*(?:\w+\s+)?(?:of|/|out of)\s*\d+\b|\bevery (?:run|time)\b|\bdeterministic", re.I)


@dataclass
class Check:
    name: str
    ok: bool
    detail: str


def american_words(text: str, existing: set[str] = frozenset()) -> list[str]:
    """American spellings in text, leaving out words the code already uses (lower-cased in ``existing``)."""
    found = []
    for m in AMERICAN.finditer(text):
        w = m.group(0)
        if w.lower() not in existing:
            found.append(w)
    return found


def headings(md: str) -> list[str]:
    """The ``##`` headings, in order (``###`` inside them is free)."""
    return [m.group(1).strip() for m in re.finditer(r"^##\s+(.+?)\s*$", md, re.M)]


def is_feature(md: str) -> bool:
    return any(h.lower() == "what it does" for h in headings(md))


def missing_sections(md: str, upstream: bool) -> list[str]:
    have = {h.lower() for h in headings(md)}
    want = REQUIRED + ([("How to reproduce",)] if upstream and not is_feature(md) else [])
    return [" or ".join(alts) for alts in want if not any(a.lower() in have for a in alts)]


def section_problems(md: str) -> list[str]:
    """Headings that aren't in the PR layout, or are out of its order."""
    order = {a.lower(): i for i, alts in enumerate(SECTIONS) for a in alts}
    problems, last = [], -1
    for h in headings(md):
        i = order.get(h.lower())
        if i is None:
            problems.append(f"\"{h}\" isn't a section of the layout")
        elif i < last:
            problems.append(f"\"{h}\" is out of order")
        else:
            last = i
    return problems


def reproduce_says_how_reliably(md: str) -> bool:
    m = re.search(r"^#{2,3}\s+How to reproduce\s*$(.*?)(?=^#{2,3}\s|\Z)", md, re.M | re.S | re.I)
    return bool(m and RELIABILITY.search(m.group(1)))


def explains_no_unit_test(md: str) -> bool:
    return bool(re.search(r"\bno (?:new )?unit tests?\b|\bwithout a unit test\b|\bunit tests? (?:can't|cannot|isn't|"
                          r"aren't|wouldn't)", md, re.I))


def latest_gate(dossiers: Path, branch: str, sha: str) -> tuple[dict | None, dict | None]:
    """(the newest gate on this exact commit, the newest gate on this branch at any commit)."""
    exact = any_commit = None
    for p in dossiers.glob("*/gate.json"):
        g = json.loads(p.read_text(encoding="utf-8"))
        g["_folder"] = str(p.parent)
        if g.get("branch") != branch and g.get("branch_sha") != sha:
            continue
        if g.get("branch_sha") == sha and (exact is None or g["started"] > exact["started"]):
            exact = g
        if any_commit is None or g["started"] > any_commit["started"]:
            any_commit = g
    return exact, any_commit


def check(source: Path, dossiers: Path, branch: str, target: str = "fork", body: Path | None = None) -> list[Check]:
    upstream = target == "upstream"
    sha = _git(source, "rev-parse", f"{branch}^{{commit}}").strip()
    out = []
    g, latest = latest_gate(dossiers, branch, sha)
    if g is None:
        why = (f"the last gate ran on {latest['branch_sha'][:10]}, but the branch is now at {sha[:10]}: rerun it"
               if latest else "no gate has run on this branch: `prototype <dossier> --branch " + branch + "`")
        out.append(Check("gate", False, why))
        return out + [Check("the rest", False, "needs a gate on this commit first")]
    steps = {s["key"]: s for s in g["steps"]}
    kind = "fast" if g.get("fast") else "full"
    if not g.get("passed"):
        bad = [s["title"] for s in g["steps"] if s.get("ok") is False]
        out.append(Check("gate", False, f"the {kind} gate on {sha[:10]} failed: {'; '.join(bad[:3]) or g.get('error')}"))
    elif upstream and g.get("fast"):
        out.append(Check("gate", False, "only a fast gate (Debug only) passed: run the full gate before upstream"))
    else:
        out.append(Check("gate", True, f"the {kind} gate passed on {sha[:10]} ({Path(g['_folder']).name})"))

    ba = steps.get("before-after")
    sim_base = [s for k, s in steps.items() if k.startswith("sim.") and k.endswith(".base") and s.get("ok")]
    if (ba and ba.get("ok")) or sim_base:
        how = ("new unit tests fail on the base" if ba and ba.get("ok") else "") + \
              ("; " if ba and ba.get("ok") and sim_base else "") + \
              (f"Sim showed it on the base ({sim_base[0]['title']})" if sim_base else "")
        out.append(Check("before-proof", True, how))
    else:
        out.append(Check("before-proof", False, "nothing showed the bug on the base: a unit test that fails there, "
                                                "or a Sim known-bug check that passes there"))

    folder = Path(g["_folder"])
    body = body or folder / ("pr-upstream.md" if upstream else "pr.md")
    md = body.read_text(encoding="utf-8") if body.exists() else ""
    new_tests = g.get("changes", {}).get("new_tests", [])
    if ba and ba.get("ok"):
        out.append(Check("unit tests", True, ba.get("detail", "")))
    elif not new_tests and explains_no_unit_test(md):
        out.append(Check("unit tests", True, "no new unit test, and the body says why"))
    elif not new_tests:
        out.append(Check("unit tests", False, "no new unit test, and the body doesn't say why (e.g. \"No unit test: "
                                              "...\")"))
    else:
        out.append(Check("unit tests", False, f"the new tests don't pin the fix: {ba.get('detail', '') if ba else ''}"))

    if not md:
        out.append(Check("body", False, f"no PR body at {body}: `ship <dossier> --dry-run` writes one"))
    else:
        missing = missing_sections(md, upstream)
        if missing:
            out.append(Check("body", False, "missing sections: " + ", ".join(missing)))
        elif problems := section_problems(md):
            out.append(Check("body", False, "; ".join(problems[:3]) + " (see docs/writing-issues-and-prs.md)"))
        elif upstream and not reproduce_says_how_reliably(md):
            out.append(Check("body", False, "How to reproduce doesn't say how reliably (e.g. \"3 runs out of 3\")"))
        else:
            out.append(Check("body", True, f"{body.name} has the sections" + (" and a reliability" if upstream else "")))

    base = g["base_sha"]
    added = "\n".join(ln[1:] for ln in _git(source, "diff", "-U0", f"{base}..{sha}").splitlines()
                      if ln.startswith("+") and not ln.startswith("+++"))
    existing = _words_in_tree(source, base)
    hits = american_words(added, existing) + american_words(_outside_backticks(md))
    out.append(Check("British English", not hits, "clean" if not hits else
                     "American spellings: " + ", ".join(sorted(set(hits))[:8])))
    return out


def _outside_backticks(md: str) -> str:
    md = re.sub(r"```.*?```", " ", md, flags=re.S)
    return re.sub(r"`[^`]*`", " ", md)


def _words_in_tree(source: Path, commit: str) -> set[str]:
    """American-spelled words the code at ``commit`` already uses: identifiers and names to keep."""
    r = subprocess.run(["git", "-C", str(source), "grep", "-h", "-o", "-i", "-w", "-E",
                        r"colou?rs?|armou?r\w*|behaviou?r\w*|defen[cs]e\w*|gr[ae]ys?|cent(er|re)\w*|favou?rite\w*|"
                        r"honou?rs?|jewel(le)?ry|humou?rs?|neighbou?rs?|\w*i[sz](e|ed|es|ing|ation)",
                        commit, "--", "src", "area"], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120)
    return {w.lower() for w in r.stdout.split()}


def _git(root: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120)
    if r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


