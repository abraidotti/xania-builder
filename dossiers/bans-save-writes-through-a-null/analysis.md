# Analysis: Bans::save writes through a null FILE* (#15, C3)

Written by whoever made the change (here, Claude Code working from the dossier), answering the dossier's questions.
The facts it cites are in [dossier.md](dossier.md); the proof is in [gate.md](gate.md).

## In one paragraph

`Bans::save` (Ban.cpp) rewrites the ban file after every `ban`, `permban` and `allow`. When the file can't be opened
for writing (a read-only or missing directory, a permissions change), it reports the error with
`perror` and carries on with the null `FILE*`: `fmt::print` writes each permanent ban through it, which crashes the
MUD, and then `fclose` is given it, which is undefined behaviour. So while the ban file can't be written, an
immortal's ban takes the whole MUD down. The fix returns after reporting the error. The ban still applies until the
next reboot, as a ban that was saved does until it is lifted.

## How to reproduce

Any build. Make the ban file unwritable: with the MUD running, replace `system/ban.lst` by a directory
(`rm -f system/ban.lst && mkdir system/ban.lst`). As an immortal, type `permban example.com all`. The log says
"Error opening ban file for write: Is a directory" and the MUD dies with SIGSEGV in `fmt::vprint (f=0x0)`, called
from `Bans::save` at Ban.cpp:164.

Reproduced 2 runs out of 2 on ec8e764 in a Debug build, by Xania Sim in two runs of the gate (the backtrace shows `fp = 0x0` in
`Bans::save` at Ban.cpp:164), and seen the same way when #15 was checked at b8d4cf0. Deterministic: it is a plain
null pointer, with no timing involved. In a Release build the new unit test for a permanent ban aborts on the base;
a Release MUD wasn't tried live.

The crash in `fmt::print` needs a permanent ban in the list. A temporary `ban` (or an `allow`) with no permanent ban
left reaches `fclose(nullptr)` instead, which is undefined behaviour; that route was read from the code and pinned by
a unit test, not run live.

## Root cause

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

Nothing is written and nothing is closed; the bans in memory are unchanged, so the new ban (or the lifted one) holds
until the next reboot, when the file as it was last saved is read again.

### Alternatives considered

- **Also tell the immortal that the ban wasn't saved.** Kinder, but `save()` returns nothing and both callers say
  "Bans updated." unconditionally, so it means changing `save()`'s signature and both messages. A behaviour change of
  its own; listed under Follow-ups.

## Answers to the dossier's questions

**1. Explorer.** Nothing to add: Explorer doesn't model the ban list.

**2. Architecture.** `Bans::save` has two callers, `Bans::ban_site` (`ban`, `permban`) and `Bans::allow_site`
(`allow`). The other callers the dossier lists (`Notes::save`, `CharSaver::save`, `upgrade_players` and so on) are
the source index matching the name `save`; they are unrelated.

**3. Design patterns.** An early return on failure, as `Bans::load` does when `open_read` fails. File access already
goes through `Bans::Dependencies`, which the unit tests replace.

**4. Technical debt.** Nothing added. `perror` (to stderr, not the MUD's logger) stays as it was.

**5. Gameplay.** Players won't notice anything: only immortals ban and allow sites, and only while the ban file can't
be written. Before, the MUD crashed; now the ban applies until the next reboot and the error is on stderr. Nothing a
player can gain. No balance change.

**6. Documentation.** The `ALLOW BAN PERMBAN PERMIT` help is unaffected.

**7. Tests.** In `src/test/BansTest.cpp`, a `Bans::Dependencies` whose `open_write` returns null and whose `close`
fails the test if it is given a null `FILE*` (as `fclose` must not be). Two sections: a permanent ban (on the base
`fmt::print` crashes on the null `FILE*`), and a temporary ban (on the base `close` is given the null `FILE*`). Both
check that the ban applies. Sim: #15's `test_permban_survives_an_unwritable_ban_file`, which makes the ban file a
directory and types `permban`.

**8. History.** Answered under Root cause: ROM's code, kept through the C++ rewrite. Nobody noticed because the ban
file is normally writable.

## Follow-ups (not in this PR)

- Tell the immortal when the ban list couldn't be saved, instead of "Bans updated.".
- Log the failure through the MUD's logger rather than `perror`, so it appears in the MUD's log with a time.
