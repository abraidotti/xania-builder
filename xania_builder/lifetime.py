"""Detector for the char-lifetime family: a char that a call may have killed or extracted, put back into a room.

Xania doesn't free an extracted char at once (it's freed at the end of the pulse), so merely reading one after a kill
is mostly harmless. The bugs come from putting it back: mattgodbolt/xania#323 (`at <room> quit` moved the quitter
back into its room) and #325 (psychic tornado blew a dead victim into another room). Either way a room lists a char
that is about to be freed.

How it works, statically and per function:

- ``propagate`` works out, for each function, which of its parameters it can pass on to a seed function at the seed's
  index, transitively up the call graph. Seeded with what kills or extracts a char it gives the *killers*; seeded with
  ``char_to_room`` it gives what can *put* a char into a room.
- A hit: a statement calls a killer with variable V in a killing position, and a later statement (before a guard on
  V, a ``return``/``break``/``continue``, or V being reassigned) calls something that can put V into a room.
- A callee that returns early when V is already dead (``damage()``'s ``if (victim->is_pos_dead()) return``) doesn't
  count as putting V anywhere.

Known blind spots: it doesn't understand ``if``/``else`` (two calls in exclusive branches can be flagged), and calls
through pointers are invisible except ``interpret``, seeded by hand. Upstream main at 2026-12-10 has two such false
hits (move_char's paranoia branch, damage()'s two do_flee calls); both are in ``KNOWN_FALSE``.
"""
from __future__ import annotations

import re
from functools import lru_cache

from .source import Function, Index

KILL_SEED = {
    "raw_kill": {1},      # raw_kill(killer, victim, part)
    "extract_char": {0},
    "interpret": {0},     # runs any command, quit and delete included: a call the call graph can't see
}
PUT_SEED = {"char_to_room": {0}}
WINDOW = 40  # statements after the kill that are searched for a re-insertion
GUARD = r"(?:\bVAR->in_room\b|\bVAR->is_dead\b|\bis_dead\(\s*VAR\b|\bVAR->position\b|\bVAR->is_pos_dead\b|\bVAR\s*=[^=])"
CALL = re.compile(r"\b(\w+)\s*\(")
KNOWN_FALSE = {("move_char", "fallen_off_mount"), ("damage", "do_flee")}


def split_args(text: str) -> list[str]:
    """Split at top-level commas: ``a, f(b, c), d`` is three arguments."""
    out, depth, cur = [], 0, ""
    for c in text:
        if c in "(<[":
            depth += 1
        elif c in ")>]":
            depth -= 1
        if c == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += c
    if cur.strip():
        out.append(cur.strip())
    return out


def call_args(code: str, open_paren: int) -> list[str]:
    """The arguments of the call whose ``(`` is at ``open_paren``."""
    depth = 0
    for i in range(open_paren, len(code)):
        if code[i] == "(":
            depth += 1
        elif code[i] == ")":
            depth -= 1
            if depth == 0:
                return split_args(code[open_paren + 1:i])
    return []


def params(ix: Index, fn: Function) -> list[str]:
    """Parameter names, from the signature (the text before the body's first brace)."""
    head = ix.body(fn).split("{", 1)[0]
    if "(" not in head:
        return []
    names = []
    for p in split_args(head[head.find("(") + 1:head.rfind(")")]):
        m = re.search(r"(\w+)\s*(?:=[^,]*)?$", p)
        names.append(m.group(1) if m else "")
    return names


def propagate(ix: Index, seed: dict[str, set[int]]) -> dict[str, set[int]]:
    """{function: parameter indexes it passes to a seed function at the seed's index}, to a fixed point."""
    k = {name: set(idx) for name, idx in seed.items()}
    ps = {fn.short: params(ix, fn) for fn in ix.functions}
    calls = [(fn.short, ix.code(fn)) for fn in ix.functions]
    changed = True
    while changed:
        changed = False
        for name, code in calls:
            mine = ps.get(name, [])
            for m in CALL.finditer(code):
                if m.group(1) not in k:
                    continue
                args = call_args(code, m.end() - 1)
                for i in list(k[m.group(1)]):
                    if i < len(args) and args[i] in mine:
                        j = mine.index(args[i])
                        if j not in k.setdefault(name, set()):
                            k[name].add(j)
                            changed = True
    return {name: idx for name, idx in k.items() if idx}


def dead_guarded(ix: Index) -> dict[str, set[int]]:
    """{function: parameter indexes it returns early for, near its top, when that char is already dead}."""
    out: dict[str, set[int]] = {}
    for fn in ix.functions:
        head = ix.code(fn)[:600]
        for i, p in enumerate(params(ix, fn)):
            if p and re.search(rf"if\s*\(\s*{re.escape(p)}->is_pos_dead\(\)\s*\)\s*return\b", head):
                out.setdefault(fn.short, set()).add(i)
    return out


def statements(code: str) -> list[tuple[int, str]]:
    """(offset, text) of each chunk between ``;``, ``{`` and ``}``; the offset is its first non-blank character, so
    it gives the statement's own line."""
    out, start = [], 0
    for m in re.finditer(r"[;{}]", code):
        chunk = code[start:m.start()]
        if chunk.strip():
            lead = len(chunk) - len(chunk.lstrip())
            out.append((start + lead, chunk[lead:]))
        start = m.end()
    return out


class Model:
    """The whole-source facts the per-function check needs, worked out once per Index."""

    def __init__(self, ix: Index):
        self.kill = propagate(ix, KILL_SEED)
        self.put = propagate(ix, PUT_SEED)
        self.safe = dead_guarded(ix)


@lru_cache(maxsize=4)
def model(ix: Index) -> Model:
    return Model(ix)


def reinsert_hits(ix: Index, fn: Function, known_false: bool = False) -> list[tuple[str, str, int]]:
    """(what, file, line) for each char that ``fn`` may put back into a room after a call that can kill it.
    Hits listed in KNOWN_FALSE are left out unless ``known_false``."""
    md = model(ix)
    code = ix.code(fn)
    stmts = statements(code)
    out = []
    for i, (off, st) in enumerate(stmts):
        for m in CALL.finditer(st):
            killer = m.group(1)
            if killer not in md.kill or killer == fn.short:
                continue
            args = call_args(st, m.end() - 1)
            for var in sorted({args[j] for j in md.kill[killer] if j < len(args) and re.fullmatch(r"\w+", args[j])}):
                guard = re.compile(GUARD.replace("VAR", re.escape(var)))
                for off2, later in stmts[i + 1:i + 1 + WINDOW]:
                    if guard.search(later) or re.search(r"\b(?:return|break|continue)\b", later):
                        break
                    put = next((m2.group(1) for m2 in CALL.finditer(later) if m2.group(1) in md.put
                                and any(j < len(a := call_args(later, m2.end() - 1)) and a[j] == var
                                        and j not in md.safe.get(m2.group(1), set()) for j in md.put[m2.group(1)])),
                               None)
                    if put:
                        if known_false or (fn.short, killer) not in KNOWN_FALSE:
                            line = fn.line + code.count("\n", 0, off2)
                            out.append((f"`{var}` may be dead after `{killer}()` "
                                        f"(line {fn.line + code.count(chr(10), 0, off)}), then `{put}()` puts it in a room",
                                        fn.file, line))
                        break
    return sorted(set(out), key=lambda h: h[2])
