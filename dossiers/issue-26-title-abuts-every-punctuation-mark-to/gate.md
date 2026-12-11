# Gate: issue-26-title-abuts-every-punctuation-mark-to

Branch `upstream/174-title-punctuation` at `1e377e1136` against base `ec8e7644d1`: **passed** in 2 min, 2026-12-10 20:42.

Environment: gcc g++-15 (Ubuntu 15.2.0-16ubuntu1) 15.2.0; cmake cmake version 4.2.3; os Ubuntu 26.04.1 LTS; distro Ubuntu-26.04

Changes: 2 files changed, 33 insertions(+), 2 deletions(-)

- `1e377e1 Titles: only punctuation that follows a word abuts the name`

| | Step | Expected | Result | Time |
|---|---|---|---|---|
| ✅ | clang-format (make check-format, as CI) | no formatting differences | clean | 2 s |
| ✅ | Debug build of the branch | it compiles (-Werror) | built in 10 s | 10 s |
| ✅ | Unit tests, Debug, the branch | every test passes | 1165 test cases and sections, all passed | 4 s |
| ✅ | Release build of the branch | it compiles (-Werror) | built in 7 s | 7 s |
| ✅ | Unit tests, Release, the branch | every test passes | 1165 test cases and sections, all passed | 0 s |
| ✅ | Debug build of the base with the branch's tests | it compiles (-Werror) | built in 9 s | 9 s |
| ➖ | Unit tests, Debug, the base with the branch's tests | the new tests fail here (they pin the bug) | 1 of 1165 failed: Setting a title/other punctuation gets a space after the name | 2 s |
| ✅ | Release build of the base with the branch's tests | it compiles (-Werror) | built in 7 s | 7 s |
| ➖ | Unit tests, Release, the base with the branch's tests | the new tests fail here (they pin the bug) | 1 of 1165 failed: Setting a title/other punctuation gets a space after the name | 0 s |
| ✅ | The new tests, before and after the change | each new test fails or aborts on the base in at least one build, and passes on the branch | 1 of 1 new tests pin the fix | 0 s |
| ✅ | Sim `smoke` on the branch | it runs and finds no crash | no crash in 21 s | 22 s |
| ✅ | Sim `pytest scenarios/test_live_bugs.py -k title_abuts` on the base | `title (sim alt)` shows as `Name(sim alt)`, with the two controls as expected (the known-bug check sees the bug) | pytest exit 0: 1 passed, 3 deselected in 20.54s | 21 s |
| ✅ | Sim `pytest scenarios/test_live_bugs.py -k title_abuts` on the branch | `title (sim alt)` shows as `Name (sim alt)` (the known-bug check reports the bug gone and asks to be moved) | pytest exit 1: 1 failed, 3 deselected in 22.62s | 23 s |
| ➖ | Builder's detectors on the focus, base against branch | no string_view indexed like a C string, and no char put back in a room after a call that may have killed it, is left in the focus | doesn't apply: no detector flags the focus, before or after | 0 s |

## The new tests, before and after

| Test | Base, Debug | Base, Release | Branch, Debug | Branch, Release | |
|---|---|---|---|---|---|
| Setting a title | fail | fail | pass | pass | pins the fix |

## Detectors, base against branch

| Function | Base | Branch |
|---|---|---|
| `Char::set_title` | none | none |

## Logs

<details><summary>✅ Sim `smoke` on the branch</summary>

```
smoke: Smoke: create a bot, look, quit (21 s, Xania 1e377e1136)
  transcript: runs\20261210-204312\Smokea.log
  result: clean
```

</details>

<details><summary>✅ Sim `pytest scenarios/test_live_bugs.py -k title_abuts` on the base</summary>

```
.                                                                        [100%]
1 passed, 3 deselected in 20.54s
```

</details>

<details><summary>✅ Sim `pytest scenarios/test_live_bugs.py -k title_abuts` on the branch</summary>

```
names = <function names.<locals>.<lambda> at 0x00000254F78FDE80>
    async def test_title_abuts_every_punctuation_mark(mud, names):
        """Char::set_title (Char.cpp) puts a space between name and title unless the title starts with ``ispunct``, which
        is true for every printable non-alphanumeric character, so ``title (alt)`` shows as ``Name(alt)``
        (mattgodbolt/xania#174, since b70d655 in 2020; ROM only abutted ``. , ! ?``). Controls that hold either way: a
        title starting with a letter gets its space, and one starting with a comma abuts.
        Once fixed, the bracket line fails here: move this to test_live_fixed.py and flip it."""
        bot = Bot(names(), "simpass1", host=mud.host, port=mud.port)
        await bot.enter(Profile())
        try:
            name = bot.name.capitalize()
            assert await _who_line(bot, "the tester") == f"{name} the tester", "a plain title lost its space"
            assert await _who_line(bot, ", the tester") == f"{name}, the tester", "a comma title no longer abuts"
            bracket = await _who_line(bot, "(sim alt)")
        finally:
            await bot.quit()
        if bracket == f"{name} (sim alt)":
>           pytest.fail("looks fixed: a title starting with '(' gets its space (mattgodbolt/xania#174); "
            ^^^^^^
                        "move me to test_live_fixed.py and flip me")
E           NameError: name 'pytest' is not defined
scenarios\test_live_bugs.py:47: NameError
=========================== short test summary info ===========================
FAILED scenarios/test_live_bugs.py::test_title_abuts_every_punctuation_mark
1 failed, 3 deselected in 22.62s
```

</details>
