# Gate: issue-28-doorman-misreads-a-doubled-iac-255

Branch `upstream/306-naws-iac` at `c3af85615d` against base `ec8e7644d1`: **passed** in 1 min, 2026-12-10 21:26.

Environment: gcc g++-15 (Ubuntu 15.2.0-16ubuntu1) 15.2.0; cmake cmake version 4.2.3; os Ubuntu 26.04.1 LTS; distro Ubuntu-26.04

Changes: 2 files changed, 32 insertions(+), 7 deletions(-)

- `c3af856 doorman: read a doubled IAC in a subnegotiation as one 255 byte`

| | Step | Expected | Result | Time |
|---|---|---|---|---|
| ✅ | clang-format (make check-format, as CI) | no formatting differences | clean | 2 s |
| ✅ | Debug build of the branch | it compiles (-Werror) | up to date (nothing to rebuild) | 0 s |
| ✅ | Unit tests, Debug, the branch | every test passes | 1263 test cases and sections, all passed | 4 s |
| ✅ | Release build of the branch | it compiles (-Werror) | up to date (nothing to rebuild) | 0 s |
| ✅ | Unit tests, Release, the branch | every test passes | 1263 test cases and sections, all passed | 0 s |
| ✅ | Debug build of the base with the branch's tests | it compiles (-Werror) | built in 7 s | 7 s |
| ➖ | Unit tests, Debug, the base with the branch's tests | the new tests fail here (they pin the bug) | 3 of 1267 failed: Telnet protocol/a 255 byte, doubled/window sizes/Should handle sub options, Telnet protocol/a doubled 255 followed by a 240 byte, which isn't the end/window sizes/Should handle sub options, Telnet protocol/a terminal type with a 255 byte, doubled/Should handle sub options | 2 s |
| ✅ | Release build of the base with the branch's tests | it compiles (-Werror) | built in 6 s | 6 s |
| ➖ | Unit tests, Release, the base with the branch's tests | the new tests fail here (they pin the bug) | 3 of 1267 failed: Telnet protocol/a 255 byte, doubled/window sizes/Should handle sub options, Telnet protocol/a doubled 255 followed by a 240 byte, which isn't the end/window sizes/Should handle sub options, Telnet protocol/a terminal type with a 255 byte, doubled/Should handle sub options | 0 s |
| ✅ | The new tests, before and after the change | each new test fails or aborts on the base in at least one build, and passes on the branch | 3 of 4 new tests pin the fix | 0 s |
| ✅ | Sim `smoke` on the branch | it runs and finds no crash | no crash in 21 s | 22 s |
| ➖ | Builder's detectors on the focus, base against branch | no string_view indexed like a C string, and no char put back in a room after a call that may have killed it, is left in the focus | doesn't apply: no detector flags the focus, before or after | 0 s |

## The new tests, before and after

| Test | Base, Debug | Base, Release | Branch, Debug | Branch, Release | |
|---|---|---|---|---|---|
| Telnet protocol/Should handle sub options/window sizes/a 255 byte, doubled | fail | fail | pass | pass | pins the fix |
| Telnet protocol/Should handle sub options/window sizes/every byte 255 | pass | pass | pass | pass | passes before too (doesn't pin the bug; fine for a test of behaviour that must not change) |
| Telnet protocol/Should handle sub options/window sizes/a doubled 255 followed by a 240 byte, which isn't the end | fail | fail | pass | pass | pins the fix |
| Telnet protocol/Should handle sub options/a terminal type with a 255 byte, doubled | fail | fail | pass | pass | pins the fix |

## Detectors, base against branch

| Function | Base | Branch |
|---|---|---|
| `TelnetProtocol::on_subcommand` | none | none |
| `TelnetProtocol::on_command` | none | none |
| `NoteHandler::on_command` | none | none |
| `Channel::on_data_available` | none | none |
| `Channel::on_terminal_size` | none | none |
| `TelnetProtocol::add_data` | none | none |

## Logs

<details><summary>✅ Sim `smoke` on the branch</summary>

```
smoke: Smoke: create a bot, look, quit (21 s, Xania c3af85615d)
  transcript: runs\20261210-212649\Smokea.log
  result: clean
```

</details>
