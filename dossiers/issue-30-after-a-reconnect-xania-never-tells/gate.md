# Gate: issue-30-after-a-reconnect-xania-never-tells

Branch `upstream/178-reconnect-auth` at `4d6d230bd5` against base `ec8e7644d1`: **passed** in 6 min, 2026-12-10 22:15.

Environment: gcc g++-15 (Ubuntu 15.2.0-16ubuntu1) 15.2.0; cmake cmake version 4.2.3; os Ubuntu 26.04.1 LTS; distro Ubuntu-26.04

Changes: 4 files changed, 45 insertions(+), 10 deletions(-)

- `4d6d230 Format DescriptorTest as clang-format 14 does`
- `950ca86 Tell doorman who is playing on every way out of the lobby`

| | Step | Expected | Result | Time |
|---|---|---|---|---|
| ✅ | clang-format (make check-format, as CI) | no formatting differences | clean | 2 s |
| ✅ | Debug build of the branch | it compiles (-Werror) | built in 10 s | 10 s |
| ✅ | Unit tests, Debug, the branch | every test passes | 1262 test cases and sections, all passed | 5 s |
| ✅ | Release build of the branch | it compiles (-Werror) | built in 7 s | 7 s |
| ✅ | Unit tests, Release, the branch | every test passes | 1262 test cases and sections, all passed | 0 s |
| ✅ | Debug build of the base with the branch's tests | it compiles (-Werror) | built in 10 s | 10 s |
| ➖ | Unit tests, Debug, the base with the branch's tests | the new tests fail here (they pin the bug) | 2 of 1262 failed: Leaving the lobby tells doorman who is playing/on proceeding into the world, Leaving the lobby tells doorman who is playing/on reconnecting to a character already in the world | 3 s |
| ✅ | Release build of the base with the branch's tests | it compiles (-Werror) | built in 7 s | 7 s |
| ➖ | Unit tests, Release, the base with the branch's tests | the new tests fail here (they pin the bug) | 2 of 1262 failed: Leaving the lobby tells doorman who is playing/on proceeding into the world, Leaving the lobby tells doorman who is playing/on reconnecting to a character already in the world | 0 s |
| ✅ | The new tests, before and after the change | each new test fails or aborts on the base in at least one build, and passes on the branch | 1 of 1 new tests pin the fix | 0 s |
| ✅ | Sim `smoke` on the branch | it runs and finds no crash | no crash in 21 s | 22 s |
| ✅ | Sim `churn --minutes 3` on the branch | it runs and finds no crash | no crash in 193 s (quits 240, bot errors 0, crashed False) | 194 s |
| ✅ | Sim `pytest scenarios/test_live_bugs.py -k reboot_sends_a_reconnected` on the base | after the reboot only the control is logged back in; the reconnected player gets the login screen (the known-bug check sees the bug) | pytest exit 0: 1 passed, 4 deselected in 46.66s | 47 s |
| ✅ | Sim `pytest scenarios/test_live_bugs.py -k reboot_sends_a_reconnected` on the branch | the reconnected player is logged back in too (the known-bug check reports the bug gone and asks to be moved) | pytest exit 1: 1 failed, 4 deselected in 46.81s | 47 s |
| ➖ | Builder's detectors on the focus, base against branch | no string_view indexed like a C string, and no char put back in a room after a call that may have killed it, is left in the focus | doesn't apply: no detector flags the focus, before or after | 0 s |

## The new tests, before and after

| Test | Base, Debug | Base, Release | Branch, Debug | Branch, Release | |
|---|---|---|---|---|---|
| Leaving the lobby tells doorman who is playing | fail | fail | pass | pass | pins the fix |

## Detectors, base against branch

| Function | Base | Branch |
|---|---|---|
| `MudImpl::check_reconnect` | none | none |
| `Descriptor::reconnect_from_lobby` | none | none |
| `MudImpl::nanny` | none | none |
| `Channel::send_connect_packet` | none | none |
| `Descriptor::proceed_from_lobby` | none | none |
| `MudImpl::send_to_doorman` | none | none |

## Logs

<details><summary>✅ Sim `smoke` on the branch</summary>

```
smoke: Smoke: create a bot, look, quit (21 s, Xania 4d6d230bd5)
  transcript: runs\20261210-221644\Smokea.log
  result: clean
```

</details>

<details><summary>✅ Sim `churn --minutes 3` on the branch</summary>

```
churn: Churn: 6 bots creating and quitting (193 s, Xania 4d6d230bd5)
  quits 240, bot errors 0, crashed False
  result: clean
```

</details>

<details><summary>✅ Sim `pytest scenarios/test_live_bugs.py -k reboot_sends_a_reconnected` on the base</summary>

```
.                                                                        [100%]
1 passed, 4 deselected in 46.66s
```

</details>

<details><summary>✅ Sim `pytest scenarios/test_live_bugs.py -k reboot_sends_a_reconnected` on the branch</summary>

```
                    await conn.close()
        connects = "\n".join(ln for ln in log.splitlines() if "Incoming" in ln)
        assert "Incoming reconnection on channel" in log and f"for {control.name}." in log, (
            f"the control {control.name} wasn't logged back in after the reboot, so the stage is wrong and the check "
            f"proved nothing:\n{connects}")
>       assert f"for {back.name}." not in log, (
            f"{back.name}, who had reconnected, was logged back in after the reboot: mattgodbolt/xania#178 looks fixed, "
            f"so move this check to test_live_fixed.py and flip it\n{connects}")
E       AssertionError: Simbotb, who had reconnected, was logged back in after the reboot: mattgodbolt/xania#178 looks fixed, so move this check to test_live_fixed.py and flip it
E         2026-12-11 03:21:36Z :: Incoming reconnection on channel 3 for Simbotb.
E         2026-12-11 03:21:36Z :: Incoming reconnection on channel 1 for Simbota.
E         2026-12-11 03:21:36Z :: Incoming reconnection on channel 0 for Directrix.
E       assert 'for Simbotb.' not in '[Thread deb...connected.\n'
E         
E         'for Simbotb.' is contained here:
E           channel 3 for Simbotb.
E           2026-12-11 03:21:36Z :: Simbotb@unknown has connected.
E           2026-12-11 03:21:36Z :: Incoming reconnection on channel 1 for Simbota.
E           2026-12-11 03:21:36Z :: Simbota@unknown has connected.
E           2026-12-11 03:21:36Z :: Incoming reconnection on channel 0 for Directrix.
E           2026-12-11 03:21:36Z :: Directrix@unknown has connected.
scenarios\test_live_bugs.py:199: AssertionError
=========================== short test summary info ===========================
FAILED scenarios/test_live_bugs.py::test_reboot_sends_a_reconnected_player_to_the_login_screen
1 failed, 4 deselected in 46.81s
```

</details>
