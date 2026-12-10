# Gate: permit-reads-player-0-of-an

Branch `fix/permit-empty-arg` at `4111d64446` against base `ec8e7644d1`: **passed** in 9 min, 2026-12-10 10:21.

Environment: gcc g++-15 (Ubuntu 15.2.0-16ubuntu1) 15.2.0; cmake cmake version 4.2.3; os Ubuntu 26.04.1 LTS; distro Ubuntu-26.04

Changes: 2 files changed, 78 insertions(+), 3 deletions(-)

- `4111d64 permit: an empty name asks whom instead of reading past the end`

| | Step | Expected | Result | Time |
|---|---|---|---|---|
| ✅ | clang-format (make check-format, as CI) | no formatting differences | clean | 2 s |
| ✅ | Debug build of the branch | it compiles (-Werror) | built in 101 s | 101 s |
| ✅ | Unit tests, Debug, the branch | every test passes | 1164 test cases and sections, all passed | 3 s |
| ✅ | Release build of the branch | it compiles (-Werror) | built in 109 s | 109 s |
| ✅ | Unit tests, Release, the branch | every test passes | 1164 test cases and sections, all passed | 0 s |
| ✅ | Debug build of the base with the branch's tests | it compiles (-Werror) | built in 105 s | 105 s |
| ➖ | Unit tests, Debug, the base with the branch's tests | the new tests fail here (they pin the bug) | aborted: Assertion '__pos < this->_M_len' failed | 1 s |
| ✅ | Release build of the base with the branch's tests | it compiles (-Werror) | built in 102 s | 102 s |
| ➖ | Unit tests, Release, the base with the branch's tests | the new tests fail here (they pin the bug) | 1 of 1164 failed: permit/with an empty name asks whom | 0 s |
| ✅ | The new tests, before and after the change | each new test fails or aborts on the base in at least one build, and passes on the branch | 1 of 1 new tests pin the fix | 0 s |
| ✅ | Sim `smoke` on the branch | it runs and finds no crash | no crash in 21 s | 22 s |
| ✅ | Sim `pytest scenarios/test_live_bugs.py -k permit_empty` on the base | xania aborts in do_permit on `permit ''` (the known-bug check sees the crash) | pytest exit 0: 1 passed, 2 deselected in 39.99s | 41 s |
| ✅ | Sim `pytest scenarios/test_live_bugs.py -k permit_empty` on the branch | xania replies "Permit whom?" and survives (the known-bug check reports the bug gone and asks to be moved) | pytest exit 1: 1 failed, 2 deselected in 37.60s | 38 s |
| ✅ | Builder's detectors on the focus, base against branch | no string_view indexed like a C string is left in the focus | 2 before, 0 after | 0 s |

## The new tests, before and after

| Test | Base, Debug | Base, Release | Branch, Debug | Branch, Release | |
|---|---|---|---|---|---|
| permit | aborted | fail | pass | pass | pins the fix |

## Detectors, base against branch

| Function | Base | Branch |
|---|---|---|
| `do_permit` | `player[0]` at src/act_wiz.cpp:95, `player[0]` at src/act_wiz.cpp:98 | none |

## Logs

<details><summary>➖ Unit tests, Debug, the base with the branch's tests</summary>

```
/usr/include/c++/15/string_view:260: constexpr const std::basic_string_view<_CharT, _Traits>::value_type& std::basic_string_view<_CharT, _Traits>::operator[](size_type) const [with _CharT = char; _Traits = std::char_traits<char>; const_reference = const char&; size_type = long unsigned int]: Assertion '__pos < this->_M_len' failed.
```

</details>

<details><summary>✅ Sim `smoke` on the branch</summary>

```
smoke: Smoke: create a bot, look, quit (21 s, Xania 4111d64446)
  transcript: runs\20261210-102858\Smokea.log
  result: clean
```

</details>

<details><summary>✅ Sim `pytest scenarios/test_live_bugs.py -k permit_empty` on the base</summary>

```
.                                                                        [100%]
1 passed, 2 deselected in 39.99s
```

</details>

<details><summary>✅ Sim `pytest scenarios/test_live_bugs.py -k permit_empty` on the branch</summary>

```
        d = await Director.create(mud)
        r = await d.do("permit", expect=r"Permit whom\?")  # control: no argument at all is handled
        assert "Permit whom?" in r
        try:
            await d.do("permit ''", expect=None, timeout=4)
        except Exception:  # noqa: BLE001 - the connection hangs or closes as xania dies
            pass
        for _ in range(40):
            if not mud.alive():
                break
            await asyncio.sleep(0.25)
        crashed = not mud.alive()
        if crashed:
            report = mud.crash_report()
            await mud.restart()
            assert "do_permit" in report, f"xania died, but not in do_permit:\n{report}"
        else:
            await d.close()
>       assert crashed, "permit '' no longer crashes xania: the bug looks fixed, so move this check to test_live_fixed.py"
E       AssertionError: permit '' no longer crashes xania: the bug looks fixed, so move this check to test_live_fixed.py
E       assert False
scenarios\test_live_bugs.py:109: AssertionError
=========================== short test summary info ===========================
FAILED scenarios/test_live_bugs.py::test_permit_empty_name_crashes_debug_builds
1 failed, 2 deselected in 37.60s
```

</details>
