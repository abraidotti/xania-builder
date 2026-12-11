# Gate: exotic-weapon-hits-index-the-skill

Branch `upstream/15-skill-index-bounds` at `bb5ea567f8` against base `ec8e7644d1`: **passed** in 8 min, 2026-12-11 10:05.

Environment: gcc g++-15 (Ubuntu 15.2.0-16ubuntu1) 15.2.0; cmake cmake version 4.2.3; os Ubuntu 26.04.1 LTS; distro Ubuntu-26.04

Changes: 2 files changed, 2 insertions(+), 2 deletions(-)

- `bb5ea56 Keep skill numbers in range: exotic weapon hits and get_skill`

| | Step | Expected | Result | Time |
|---|---|---|---|---|
| ✅ | clang-format (make check-format, as CI) | no formatting differences | clean | 3 s |
| ✅ | Debug build of the branch | it compiles (-Werror) | built in 146 s | 146 s |
| ✅ | Unit tests, Debug, the branch | every test passes | 1259 test cases and sections, all passed | 4 s |
| ✅ | Release build of the branch | it compiles (-Werror) | built in 145 s | 145 s |
| ✅ | Unit tests, Release, the branch | every test passes | 1259 test cases and sections, all passed | 0 s |
| ✅ | Debug build of the base with the branch's tests | it compiles (-Werror) | built in 10 s | 10 s |
| ➖ | Unit tests, Debug, the base with the branch's tests | the new tests fail here (they pin the bug) | 0 of 1259 failed | 2 s |
| ✅ | Release build of the base with the branch's tests | it compiles (-Werror) | built in 7 s | 7 s |
| ➖ | Unit tests, Release, the base with the branch's tests | the new tests fail here (they pin the bug) | 0 of 1259 failed | 0 s |
| ✅ | Sim `smoke` on the branch | it runs and finds no crash | no crash in 21 s | 22 s |
| ✅ | Sim `pytest scenarios/test_live_rom24b6.py -k exotic_weapon` on the base | hits land, and UBSan reports skill_table indexed with -1 (`index -1 out of bounds for type 'skill_type [151]'`) | pytest exit 1: 1 failed, 22 deselected in 62.58s (0:01:02) | 63 s |
| ✅ | Sim `pytest scenarios/test_live_rom24b6.py -k exotic_weapon` on the branch | hits land, and the log has no UBSan report or assertion | pytest exit 0: 1 passed, 22 deselected in 62.59s (0:01:02) | 63 s |
| ✅ | Proof the bug was there before the change | a new test fails on the base, or a Sim trial shows the bug on the base | Sim showed it on the base: Sim `pytest scenarios/test_live_rom24b6.py -k exotic_weapon` on the base | 0 s |
| ➖ | Builder's detectors on the focus, base against branch | no string_view indexed like a C string, and no char put back in a room after a call that may have killed it, is left in the focus | doesn't apply: no detector flags the focus, before or after | 0 s |

## Detectors, base against branch

| Function | Base | Branch |
|---|---|---|
| `one_hit` | none | none |
| `Char::get_skill` | none | none |
| `check_improve` | none | none |

## Logs

<details><summary>✅ Sim `smoke` on the branch</summary>

```
smoke: Smoke: create a bot, look, quit (21 s, Xania bb5ea567f8)
  transcript: runs\20261211-101105\Smokea.log
  result: clean
```

</details>

<details><summary>✅ Sim `pytest scenarios/test_live_rom24b6.py -k exotic_weapon` on the base</summary>

```
        b = await new_bot()
        await staged(d, b)  # advance, like trust, only finds someone in the imm's room
        await d.advance(b.name, 20)
        await d.give_obj(b.name, 666, "broom")  # a broom: an exotic weapon, level 5
        r = await b.do("wield broom", expect=r"You wield|wield it|can't|must be")
        assert r.has("You wield"), r.text
        await d.do(f"load mob {LUMBERJACK}", expect=r"Ok\.")
        await tough_lumberjack(d)
        before = len(mud.log("xania"))
        await b.do("kill lumberjack", expect=r"Lumberjack")
        rounds = await listen_for(b, r"(?!)", 20)  # twenty seconds of rounds
        log = mud.log("xania")[before:]
        assert mud.alive(), mud.crash_report()
        assert re.search(r"Your pound \w+ John", rounds), f"no hits landed: {rounds[-500:]}"
        errors = [ln for ln in log.splitlines() if "runtime error" in ln or "Assertion" in ln]
>       assert not errors, "\n".join(errors[:12])
E       AssertionError: ~/xania-gate/_base-ec8e7644d1e8/src/skills.cpp:574:24: runtime error: index -1 out of bounds for type 'skill_type [151]'
E         ~/xania-gate/_base-ec8e7644d1e8/src/skills.cpp:576:32: runtime error: index -1 out of bounds for type 'skill_type [151]'
E         ~/xania-gate/_base-ec8e7644d1e8/src/skills.cpp:578:24: runtime error: index -1 out of bounds for type 'skill_type [151]'
E         ~/xania-gate/_base-ec8e7644d1e8/src/skills.cpp:581:24: runtime error: index -1 out of bounds for type 'skill_type [151]'
E       assert not ["~/xania-gate/_base-ec8e7644d1e8/src/skills.cpp:574:24: runtime error: index -1 out of bounds for type...ania-gate/_base-ec8e7644d1e8/src/skills.cpp:581:24: runtime error: index -1 out of bounds for type 'skill_type [151]'"]
scenarios\test_live_rom24b6.py:112: AssertionError
=========================== short test summary info ===========================
FAILED scenarios/test_live_rom24b6.py::test_exotic_weapon_hits_leave_the_skill_tables_alone
1 failed, 22 deselected in 62.58s (0:01:02)
```

</details>

<details><summary>✅ Sim `pytest scenarios/test_live_rom24b6.py -k exotic_weapon` on the branch</summary>

```
.                                                                        [100%]
1 passed, 22 deselected in 62.59s (0:01:02)
```

</details>
