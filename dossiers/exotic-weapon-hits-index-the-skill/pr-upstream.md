Two off-the-end skill numbers, both one-line fixes. **Exotic weapons:** on every hit, `one_hit` (fight.cpp) calls `check_improve` so that the player can get better at their weapon. It guards the call with `if (weapon_skill != -1)`, but `weapon_skill` is the player's skill *percentage* (0 to 100), which is never -1. The skill *number*, `wielding_skill_num`, is -1 for an exotic weapon, because there is no exotic weapon skill (`get_weapon_sn`). So every hit by a player wielding an exotic weapon passes -1 to `check_improve`, and `Learning` reads `skill_table[-1]` and `pcdata->learned[-1]`. The fix tests the skill number again, as ROM did. **get_skill:** `Char::get_skill` rejects `skill_number > MAX_SKILL`, which lets `MAX_SKILL` itself, one past the end of `skill_table` and `learned`, through. The fix is `>=`. Nothing passes `MAX_SKILL` today, so that one is latent.

Reported as abraidotti/xania#15 (with the reproduction).

## How to reproduce

Debug build (ASan + UBSan, as CI), where UBSan reports out-of-bounds indexing in the log and carries on. Give a player of level 20 or more an exotic weapon (the broom, object 666, is one), have them wield it and fight anything that they hit. Once hits land, the log has (UBSan reports each place once per run):

```text
src/skills.cpp:574:24: runtime error: index -1 out of bounds for type 'skill_type [151]'
src/skills.cpp:576:32: runtime error: index -1 out of bounds for type 'skill_type [151]'
src/skills.cpp:578:24: runtime error: index -1 out of bounds for type 'skill_type [151]'
src/skills.cpp:581:24: runtime error: index -1 out of bounds for type 'skill_type [151]'
```

all four in `get_skill_level`, called from `Learning` for skill -1.

Reproduced 1 run out of 1 on ec8e764 in a Debug build, by Xania Sim in the gate (the four reports above, from twenty seconds of fighting), and seen the same way when abraidotti/xania#15 was checked at b8d4cf0. Deterministic: the first hit that lands with an exotic weapon does it, with no timing involved.

Nothing crashes in these runs. `get_skill_level` reads `skill_table[-1]`, and with what lies there it evidently returns a level the player hasn't reached, so `Learning` stops before it reads `learned[-1]`: the bounds assertion that read would trip in a Debug build never fired. Called directly with -1, `check_improve` aborts a Debug build on `std::array`'s bounds assertion (seen when abraidotti/xania#15 was checked). If the reads ever passed the checks, `apply_skill_points` would also *write* `learned[-1]`, the bytes just before the array in `PcData`; that was not observed. Release builds read the same memory silently. Not tried: a Release MUD.

For `get_skill(MAX_SKILL)`: no caller passes it, so there is nothing to reproduce in play. Called directly in a unit test when abraidotti/xania#15 was checked, UBSan reported `index 151 out of bounds for type 'skill_type [151]'` and it returned 0, by luck.

## What was wrong

| When | Commit | What happened |
|---|---|---|
| 2020-07-05 | `33a9553` | *"Initial import of just code, areas, and html"*: ROM's `get_skill` has `else if (sn < -1 \|\| sn > MAX_SKILL)`, the off-by-one, and `one_hit` has `if (sn != -1) check_improve(ch, sn, TRUE, 5);`, which is right. |
| 2021-06-10 | `3152dd6` | *"Refactoring damage(), one_hit(), multi_hit() and dam_message() to use a variant or skill_type\*..."* renames `sn` to `wielding_skill_num` and `skill` to `weapon_skill`, and the guard becomes `if (weapon_skill != -1)`: the wrong one of the two. |

## The fix

```cpp
// one_hit, fight.cpp
if (wielding_skill_num != -1)
    check_improve(ch, wielding_skill_num, true, 5);

// Char::get_skill, Char.cpp
if (skill_number < -1 || skill_number >= MAX_SKILL) {
```

A player with an exotic weapon no longer gets a chance to "improve" at skill -1, which has no name and no table entry; every other weapon is unchanged.

No unit test: `one_hit` needs a whole fight (two characters in a room, the global random number generator, `damage`), which no unit test builds today, and `get_skill(MAX_SKILL)` already returns 0 on the base, its only symptom being UBSan's report, which doesn't fail a test. The proof is the Sim check under Verification, which fails on the base and passes with the fix.

<details><summary>Alternatives considered</summary>

- **Guard `check_improve` (or `Learning`) against an out-of-range skill number**, as the ROM fix in 2.4b6-fixed does. It would also cover a future caller with the same mistake, but it would hide that mistake rather than show it, and `one_hit` is the only caller that passes a number that can be -1. Not chosen; easy to add if preferred.

</details>

## What players will notice

Players won't notice anything. An exotic weapon could never really be improved (there is no skill to improve), and the reads past the tables printed nothing a player could see. No balance change.

## Verification

Run by Xania Builder's gate, in the same configurations CI uses (Debug, which here means ASan + UBSan + libstdc++ assertions, and Release -O2):

| | Check | Expected | Result |
|---|---|---|---|
| ✅ | clang-format (make check-format, as CI) | no formatting differences | clean |
| ✅ | Debug build of the branch | it compiles (-Werror) | built in 146 s |
| ✅ | Unit tests, Debug, the branch | every test passes | 1259 test cases and sections, all passed |
| ✅ | Release build of the branch | it compiles (-Werror) | built in 145 s |
| ✅ | Unit tests, Release, the branch | every test passes | 1259 test cases and sections, all passed |
| ✅ | Debug build of the base with the branch's tests | it compiles (-Werror) | built in 10 s |
| ✅ | Release build of the base with the branch's tests | it compiles (-Werror) | built in 7 s |
| ✅ | Sim `smoke` on the branch | it runs and finds no crash | no crash in 21 s |
| ✅ | Sim `pytest scenarios/test_live_rom24b6.py -k exotic_weapon` on the base | hits land, and UBSan reports skill_table indexed with -1 (`index -1 out of bounds for type 'skill_type [151]'`) | pytest exit 1: 1 failed, 22 deselected in 62.58s (0:01:02) |
| ✅ | Sim `pytest scenarios/test_live_rom24b6.py -k exotic_weapon` on the branch | hits land, and the log has no UBSan report or assertion | pytest exit 0: 1 passed, 22 deselected in 62.59s (0:01:02) |
| ✅ | Proof the bug was there before the change | a new test fails on the base, or a Sim trial shows the bug on the base | Sim showed it on the base: Sim `pytest scenarios/test_live_rom24b6.py -k exotic_weapon` on the base |
| ➖ | Builder's detectors on the focus, base against branch | no string_view indexed like a C string, and no char put back in a room after a call that may have killed it, is left in the focus | doesn't apply: no detector flags the focus, before or after |

<sub>g++-15 (Ubuntu 15.2.0-16ubuntu1) 15.2.0; cmake version 4.2.3; Ubuntu 26.04.1 LTS. Base `ec8e7644d1`, branch `bb5ea567f8`.</sub>

The same change went through the fork first, where this repo's own CI (format, Debug and Release build and test) passed: https://github.com/abraidotti/xania/pull/34.

## Not in this PR

- Whether exotic weapons should have a skill of their own (today a player's chance with one is `2 * level`, capped at 90, in `get_weapon_skill`) is a design question, not a bug.

---

**More detail:** the [full write-up](https://abraidotti.github.io/xania-builder/dossiers/exotic-weapon-hits-index-the-skill/) has the root-cause analysis, every question the research asked and its answer, and the gate's logs. Researched and gated with [Xania Builder](https://github.com/abraidotti/xania-builder); players simulated with [Xania Sim](https://github.com/abraidotti/xania-sim).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
