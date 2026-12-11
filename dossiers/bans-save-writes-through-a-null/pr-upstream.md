`Bans::save` (Ban.cpp) rewrites the ban file after every `ban`, `permban` and `allow`. When the file can't be opened for writing (a read-only or missing directory, a permissions change), it reports the error with `perror` and carries on with the null `FILE*`: `fmt::print` writes each permanent ban through it, which crashes the MUD, and then `fclose` is given it, which is undefined behaviour. So while the ban file can't be written, an immortal's ban takes the whole MUD down. The fix returns after reporting the error. The ban still applies until the next reboot, as a ban that was saved does until it is lifted.

Reported as abraidotti/xania#15 (with the reproduction).

## How to reproduce

Any build. Make the ban file unwritable: with the MUD running, replace `system/ban.lst` by a directory (`rm -f system/ban.lst && mkdir system/ban.lst`). As an immortal, type `permban example.com all`. The log says "Error opening ban file for write: Is a directory" and the MUD dies with SIGSEGV in `fmt::vprint (f=0x0)`, called from `Bans::save` at Ban.cpp:164.

Reproduced 2 runs out of 2 on ec8e764 in a Debug build, by Xania Sim in two runs of the gate (the backtrace shows `fp = 0x0` in `Bans::save` at Ban.cpp:164), and seen the same way when abraidotti/xania#15 was checked at b8d4cf0. Deterministic: it is a plain null pointer, with no timing involved. In a Release build the new unit test for a permanent ban aborts on the base; a Release MUD wasn't tried live.

The crash in `fmt::print` needs a permanent ban in the list. A temporary `ban` (or an `allow`) with no permanent ban left reaches `fclose(nullptr)` instead, which is undefined behaviour; that route was read from the code and pinned by a unit test, not run live.

## What was wrong

| When | Commit | What happened |
|---|---|---|
| 2020-07-05 | `33a9553` | *"Initial import of just code, areas, and html"*: ROM's `save_bans` calls `perror( BAN_FILE )` when `fopen` fails and carries on to `fprintf` and `fclose`. |
| 2021-07-16 | `7b644a6` | *"C++ify the Ban code"* keeps the shape: `perror("Error opening ban file for write")`, then `fmt::print(fp, ...)` and `dependencies_.close(fp)`. |

## The fix

```cpp
if ((fp = dependencies_->open_write()) == nullptr) {
    perror("Error opening ban file for write");
    return;
}
```

Nothing is written and nothing is closed; the bans in memory are unchanged, so the new ban (or the lifted one) holds until the next reboot, when the file as it was last saved is read again.

<details><summary>Alternatives considered</summary>

- **Also tell the immortal that the ban wasn't saved.** Kinder, but `save()` returns nothing and both callers say "Bans updated." unconditionally, so it means changing `save()`'s signature and both messages. A behaviour change of its own; listed under Follow-ups.

</details>

## What players will notice

Players won't notice anything: only immortals ban and allow sites, and only while the ban file can't be written. Before, the MUD crashed; now the ban applies until the next reboot and the error is on stderr. Nothing a player can gain. No balance change.

## Verification

Run by Xania Builder's gate, in the same configurations CI uses (Debug, which here means ASan + UBSan + libstdc++ assertions, and Release -O2):

| | Check | Expected | Result |
|---|---|---|---|
| ✅ | clang-format (make check-format, as CI) | no formatting differences | clean |
| ✅ | Debug build of the branch | it compiles (-Werror) | built in 9 s |
| ✅ | Unit tests, Debug, the branch | every test passes | 1261 test cases and sections, all passed |
| ✅ | Release build of the branch | it compiles (-Werror) | built in 7 s |
| ✅ | Unit tests, Release, the branch | every test passes | 1261 test cases and sections, all passed |
| ✅ | Debug build of the base with the branch's tests | it compiles (-Werror) | built in 9 s |
| ✅ | Release build of the base with the branch's tests | it compiles (-Werror) | built in 7 s |
| ✅ | The new tests, before and after the change | each new test fails or aborts on the base in at least one build, and passes on the branch | 2 of 2 new tests pin the fix |
| ✅ | Sim `smoke` on the branch | it runs and finds no crash | no crash in 21 s |
| ✅ | Sim `pytest scenarios/test_live_rom24b6.py -k permban_survives` on the base | xania crashes in Bans::save (SIGSEGV in fmt::print on the null FILE*) | pytest exit 1: 1 failed, 22 deselected, 1 error in 52.22s |
| ✅ | Sim `pytest scenarios/test_live_rom24b6.py -k permban_survives` on the branch | xania replies "Bans updated." and stays up | pytest exit 0: 1 passed, 22 deselected in 26.49s |
| ➖ | Builder's detectors on the focus, base against branch | no string_view indexed like a C string, and no char put back in a room after a call that may have killed it, is left in the focus | doesn't apply: no detector flags the focus, before or after |

The new tests on the code **before** the change (the branch's tests applied to the base) and after it:

| Test | Before, Debug | Before, Release | After, Debug | After, Release |
|---|---|---|---|---|
| bans/ban site/permanent, ban file can't be written | fail | aborted | pass | pass |
| bans/ban site/temporary, ban file can't be written | fail | fail | pass | pass |

<sub>g++-15 (Ubuntu 15.2.0-16ubuntu1) 15.2.0; cmake version 4.2.3; Ubuntu 26.04.1 LTS. Base `ec8e7644d1`, branch `2ee514a935`.</sub>

## Not in this PR

- Tell the immortal when the ban list couldn't be saved, instead of "Bans updated.".
- Log the failure through the MUD's logger rather than `perror`, so it appears in the MUD's log with a time.

---

**More detail:** the [full write-up](https://abraidotti.github.io/xania-builder/dossiers/bans-save-writes-through-a-null/) has the root-cause analysis, every question the research asked and its answer, and the gate's logs. Researched and gated with [Xania Builder](https://github.com/abraidotti/xania-builder); players simulated with [Xania Sim](https://github.com/abraidotti/xania-sim).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
