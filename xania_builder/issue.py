"""``issue-check <draft.md>``: does an issue draft follow the workspace's docs/writing-issues-and-prs.md?

It works out the layout from the headings (bug, decision or proposal), then checks the ``##`` headings are exactly
that layout's, in order, and what each layout needs: a bug's Summary names the commit it's present at, its How to
reproduce says how reliably and its Faulty lines has a table; every numbered question of a decision has a
*Recommended:* answer. British English everywhere outside code. Exit 0 when it all passes, 1 when something fails.
"""

from __future__ import annotations

import re

from .ready import RELIABILITY, Check, american_words, headings, _outside_backticks

LAYOUTS = {
    "bug": ["Summary", "How to reproduce", "Faulty lines", "Suggested fix", "How this was found"],
    "decision": ["Summary", "Evidence", "Options", "Questions", "How this was found"],
    "proposal": ["Summary", "The problem", "Proposal", "Risks", "Plan", "Open questions"],
}


def layout_of(md: str) -> str:
    """The layout whose headings the draft shares most of (ties go to bug, the commonest)."""
    have = {h.lower() for h in headings(md)}
    return max(LAYOUTS, key=lambda k: (len(have & {h.lower() for h in LAYOUTS[k]}), k == "bug"))


def section(md: str, name: str) -> str:
    m = re.search(rf"^##\s+{re.escape(name)}\s*$(.*?)(?=^##\s|\Z)", md, re.M | re.S | re.I)
    return m.group(1) if m else ""


def unanswered_questions(text: str) -> list[str]:
    """Numbered questions (``1. ...``) with no *Recommended:* before the next one."""
    parts = re.split(r"^\s*(\d+)\.\s", text, flags=re.M)
    # parts: [before, n1, body1, n2, body2, ...]
    return [parts[i] for i in range(1, len(parts) - 1, 2) if not re.search(r"\*Recommended:?\*", parts[i + 1])]


def check(md: str) -> list[Check]:
    kind = layout_of(md)
    want = LAYOUTS[kind]
    have = headings(md)
    out = []
    if [h.lower() for h in have] == [w.lower() for w in want]:
        out.append(Check("layout", True, f"a {kind} issue, with its {len(want)} sections in order"))
    else:
        missing = [w for w in want if w.lower() not in {h.lower() for h in have}]
        extra = [h for h in have if h.lower() not in {w.lower() for w in want}]
        why = (["missing: " + ", ".join(missing)] if missing else []) + \
              (["not in the layout: " + ", ".join(extra)] if extra else []) + \
              ([] if missing or extra else ["out of order: " + " / ".join(have)])
        out.append(Check("layout", False, f"a {kind} issue should have exactly {' / '.join(want)}; " + "; ".join(why)))

    if kind == "bug":
        out.append(Check("present at", bool(re.search(r"\bPresent at\b", section(md, "Summary"), re.I)),
                         "Summary names the commit (\"Present at <commit>\")"))
        out.append(Check("reliability", bool(RELIABILITY.search(section(md, "How to reproduce"))),
                         "How to reproduce says how reliably (e.g. \"3 runs out of 3\")"))
        out.append(Check("faulty lines", "|" in section(md, "Faulty lines"),
                         "Faulty lines is a file:line / code / problem table"))
    elif kind == "decision":
        unanswered = unanswered_questions(section(md, "Questions"))
        out.append(Check("recommendations", not unanswered and bool(section(md, "Questions").strip()),
                         "every question has a *Recommended:* answer" if not unanswered else
                         "questions without a *Recommended:* answer: " + ", ".join(unanswered)))
    hits = american_words(_outside_backticks(md))
    out.append(Check("British English", not hits, "clean" if not hits else
                     "American spellings: " + ", ".join(sorted(set(hits))[:8])))
    return out
