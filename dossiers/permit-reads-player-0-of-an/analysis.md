# Analysis: permit '' reads player[0] of an empty name (#25)

Written by whoever made the change (here, Claude Code working from the dossier), answering the dossier's questions.
The facts it cites are in [dossier.md](dossier.md); the proof is in [gate.md](gate.md).

## In one paragraph

`do_permit` (act_wiz.cpp) checks that the argument line isn't empty, then takes the first argument and reads its first
character to look for a `-` or `+` prefix. `permit ''` gets past the check, because the line `''` isn't empty, but
the first argument it yields is the empty string, so `player[0]` indexes an empty `std::string_view`. Debug builds
abort on libstdc++'s bounds assertion, taking the MUD down; release builds read past the end of the view, which is
undefined behaviour. It is the same mistake as `cast ''` / `practice ''` in `skill_lookup`, fixed in
mattgodbolt/xania#310. The fix takes the first argument before the check and tests that instead.

## How to reproduce

Debug build (ASan + UBSan + libstdc++ assertions, as CI). As an immortal of level L2 or above, type `permit ''`.
The MUD aborts:

```text
/usr/include/c++/15/string_view:260: ... operator[](size_type) const ...: Assertion '__pos < this->_M_len' failed.
#6  std::basic_string_view<char>::operator[] (__pos=0) at /usr/include/c++/15/string_view:260
#7  do_permit (ch=..., args=...) at src/act_wiz.cpp:95
#12 operator() (ch=..., args="''") at src/InterpreterImpl.cpp:405
#17 Interpreter::Impl::interpret (ch=..., argument="permit ''") at src/InterpreterImpl.cpp:549
```

Reproduced 3 runs out of 3 on ec8e764 with Xania Sim (an immortal on an isolated test MUD), and deterministic: no
timing or other players are involved. Controls in the same runs: `permit` ("Permit whom?") and `permit nobody` (the
not-in-the-room message) don't crash. In a Release build the new unit test fails on the base (the reply isn't
"Permit whom?") but nothing crashes; a Release MUD wasn't tried live. Only immortals can type `permit`, so a player
can't trigger it.

## Root cause

| When | Commit | What happened |
|---|---|---|
| 2021-11-28 | `ec16adb` | *"Upgrade do_permit() to use ArgParser."* Before it, `do_permit` took a `const char *argument` and tested `argument[0]` for `-` and `+`; on an empty string that reads the terminating `'\0'`, which is safe. The upgrade adds an `args.empty()` check on the whole argument line, then tests `player[0]` on the first argument from `args.shift()`, a `std::string_view` with no terminator to read. `''` passes the line check and yields an empty first argument. |

## The fix

```cpp
auto set_permit = true;
auto player = args.shift();
if (player.empty()) {
    ch->send_line("Permit whom?");
    return;
}
```

An empty first argument (no argument at all, or `''`) now gets "Permit whom?", as no argument always did. Everything
after it is unchanged.

### Alternatives considered

- **Keep the check, use `player.starts_with('-')` / `starts_with('+')`.** Also safe, but `permit ''` would then look
  up a player with an empty name and reply that the player must be in the room, which is less helpful than asking
  whom. Not chosen.

## Answers to the dossier's questions

**1. Explorer.** No Explorer check covers this. Builder's string_view detector found it; that detector now reports
nothing anywhere in src/ once this is fixed, so no Explorer check is needed for this pattern.

**2. Architecture.** Local to `do_permit`; its one caller is the command table (`permit`, InterpreterImpl.cpp:314).

**3. Design patterns.** `auto x = args.shift(); if (x.empty())` is how other ArgParser commands check for a missing
argument. No helper needed.

**4. Technical debt.** This clears the last place in src/ that the detector flags (2 before, 0 after). Nothing added.

**5. Gameplay.** Nothing changes for players: only immortals can type `permit`. An immortal who types `permit ''` gets
"Permit whom?" instead of crashing a debug build. No balance change.

**6. Documentation.** The `permit` help is unaffected.

**7. Tests.** `src/test/PermitTest.cpp` (new): `permit` with no argument and with `''` both ask "Permit whom?", and
`permit Lyra` / `permit -Lyra` set and clear the flag. The `''` case aborts on the base in Debug and fails in Release;
the gate's before/after step shows it. Sim's known-bug check `test_live_bugs.py -k permit_empty` sees the abort on
the base and reports it gone on the branch.

**8. History.** Answered under Root cause.

## Follow-ups (not in this PR)

- None in `do_permit`. Other commands that test `args.empty()` before shifting were not audited by hand; the detector
  only flags indexing, and finds none left.
