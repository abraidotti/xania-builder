`do_permit` (act_wiz.cpp) checks that the argument line isn't empty, then takes the first argument and reads its first character to look for a `-` or `+` prefix. `permit ''` gets past the check, because the line `''` isn't empty, but the first argument it yields is the empty string, so `player[0]` indexes an empty `std::string_view`. Debug builds abort on libstdc++'s bounds assertion, taking the MUD down; release builds read past the end of the view, which is undefined behaviour. It is the same mistake as `cast ''` / `practice ''` in `skill_lookup`, fixed in mattgodbolt/xania#310. The fix takes the first argument before the check and tests that instead.

Reported as abraidotti/xania#25 (with the reproduction).

## How to reproduce

Debug build (ASan + UBSan + libstdc++ assertions, as CI). As an immortal of level L2 or above, type `permit ''`. The MUD aborts:

```text
/usr/include/c++/15/string_view:260: ... operator[](size_type) const ...: Assertion '__pos < this->_M_len' failed.
#6  std::basic_string_view<char>::operator[] (__pos=0) at /usr/include/c++/15/string_view:260
#7  do_permit (ch=..., args=...) at src/act_wiz.cpp:95
#12 operator() (ch=..., args="''") at src/InterpreterImpl.cpp:405
#17 Interpreter::Impl::interpret (ch=..., argument="permit ''") at src/InterpreterImpl.cpp:549
```

Reproduced 3 runs out of 3 on ec8e764 with Xania Sim (an immortal on an isolated test MUD), and deterministic: no timing or other players are involved. Controls in the same runs: `permit` ("Permit whom?") and `permit nobody` (the not-in-the-room message) don't crash. In a Release build the new unit test fails on the base (the reply isn't "Permit whom?") but nothing crashes; a Release MUD wasn't tried live. Only immortals can type `permit`, so a player can't trigger it.

## What was wrong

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

An empty first argument (no argument at all, or `''`) now gets "Permit whom?", as no argument always did. Everything after it is unchanged.

<details><summary>Alternatives considered</summary>

- **Keep the check, use `player.starts_with('-')` / `starts_with('+')`.** Also safe, but `permit ''` would then look up a player with an empty name and reply that the player must be in the room, which is less helpful than asking whom. Not chosen.

</details>

## What players will notice

Nothing changes for players: only immortals can type `permit`. An immortal who types `permit ''` gets "Permit whom?" instead of crashing a debug build. No balance change.

## Verification

Run by Xania Builder's gate, in the same configurations CI uses (Debug, which here means ASan + UBSan + libstdc++ assertions, and Release -O2):

| | Check | Expected | Result |
|---|---|---|---|
| ✅ | clang-format (make check-format, as CI) | no formatting differences | clean |
| ✅ | Debug build of the branch | it compiles (-Werror) | built in 101 s |
| ✅ | Unit tests, Debug, the branch | every test passes | 1164 test cases and sections, all passed |
| ✅ | Release build of the branch | it compiles (-Werror) | built in 109 s |
| ✅ | Unit tests, Release, the branch | every test passes | 1164 test cases and sections, all passed |
| ✅ | Debug build of the base with the branch's tests | it compiles (-Werror) | built in 105 s |
| ✅ | Release build of the base with the branch's tests | it compiles (-Werror) | built in 102 s |
| ✅ | The new tests, before and after the change | each new test fails or aborts on the base in at least one build, and passes on the branch | 1 of 1 new tests pin the fix |
| ✅ | Sim `smoke` on the branch | it runs and finds no crash | no crash in 21 s |
| ✅ | Sim `pytest scenarios/test_live_bugs.py -k permit_empty` on the base | xania aborts in do_permit on `permit ''` (the known-bug check sees the crash) | pytest exit 0: 1 passed, 2 deselected in 39.99s |
| ✅ | Sim `pytest scenarios/test_live_bugs.py -k permit_empty` on the branch | xania replies "Permit whom?" and survives (the known-bug check reports the bug gone and asks to be moved) | pytest exit 1: 1 failed, 2 deselected in 37.60s |
| ✅ | Builder's detectors on the focus, base against branch | no string_view indexed like a C string is left in the focus | 2 before, 0 after |

The new tests on the code **before** the change (the branch's tests applied to the base) and after it:

| Test | Before, Debug | Before, Release | After, Debug | After, Release |
|---|---|---|---|---|
| permit | aborted | fail | pass | pass |

<sub>g++-15 (Ubuntu 15.2.0-16ubuntu1) 15.2.0; cmake version 4.2.3; Ubuntu 26.04.1 LTS. Base `ec8e7644d1`, branch `4111d64446`.</sub>

## Not in this PR

- None in `do_permit`. Other commands that test `args.empty()` before shifting were not audited by hand; the detector only flags indexing, and finds none left.

---

**More detail:** the [full write-up](https://abraidotti.github.io/xania-builder/dossiers/permit-reads-player-0-of-an/) has the root-cause analysis, every question the research asked and its answer, and the gate's logs. Researched and gated with [Xania Builder](https://github.com/abraidotti/xania-builder); players simulated with [Xania Sim](https://github.com/abraidotti/xania-sim).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
