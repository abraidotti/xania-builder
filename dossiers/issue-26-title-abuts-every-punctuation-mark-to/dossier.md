# `title` abuts every punctuation mark to the name: `Khirsah(moog's alt)` (#26)

[#26](https://github.com/abraidotti/xania/issues/26) · Xania ec8e7644d1 · 2026-12-10 20:35

<details><summary>The idea as given</summary>

## Summary

`Char::set_title` (Char.cpp) leaves out the space between a player's name and their title whenever the title starts
with a character for which `ispunct` is true. That is every printable character that isn't a letter or a digit, so
brackets, quotes, dashes and colour codes all run into the name: `title (moog's alt)` shows as
`Khirsah(moog's alt)` in `who`, in `score` and when someone looks at the room. ROM skipped the space only for
`. , ! ?`; b70d655 (2020-08-19, "Player titles -> std::string") widened that to all punctuation.

Impact: cosmetic, for any player who types `title`. No crash, and saved titles load the same either way. Present at
ec8e764 (upstream main, 2026-12-09).

## How to reproduce

Any build (it is plain logic, not memory). As any player: `title (alt)`, then `who`. The player's line reads
`Name(alt)`; `title the tester` gives `Name the tester` and `title , the tester` gives `Name, the tester`, as
expected.

Reproduced 3 runs out of 3 on ec8e764 (Debug build) with Xania Sim (a bot on an isolated test MUD sets each title
and reads its own `who` line), with the two controls above behaving in every run. A title starting with a colour
code (`|Rthe red`) should show as `Namethe red` by the same rule; that was read from the code, not run live.

## Faulty lines

| File:line | Code | Problem |
|---|---|---|
| src/Char.cpp:305 | `if (!title.empty() && !ispunct(title[0]))` | `ispunct` covers `( [ " - | *` and more, not only punctuation that follows a word |

## Suggested fix

Abut only punctuation that attaches to the word before it, and give everything else its space:

```cpp
static constexpr std::string_view abuts_name = ".,!?':;";
if (!title.empty() && abuts_name.find(title[0]) == std::string_view::npos)
    pcdata->title = fmt::format(" {}", title);
```

ROM's `. , ! ?`, plus `'` (so `title 's alt` gives `Khirsah's alt`) and `: ;`. Brackets, quotes, dashes and colour
codes get a space. A title that starts with a colour code and then a comma (`|R, the red`) would get a space too;
looking past colour codes is left out as a rare case. Tests worth adding: a unit test in `CharTest.cpp` over a table
of titles, and a Sim known-bug check (`title (sim alt)` then `who`).

## How this was found

Reported upstream by Matt Godbolt as mattgodbolt/xania#174. The cause and its history were traced with `git log -S`
on upstream main, and the bug confirmed live with Xania Sim as above.

</details>

## Focus

- `Char::set_title` (src/Char.cpp:299, 11 lines): src/Char.cpp:305 is in it
- Commands: `title`, `who`, `score`

## 1. Explorer insights

- No Explorer bug check, assessment or recommendation touches the focus.

**To decide**

- [ ] No Explorer code check covers this. Should one be added for the faulty pattern, so other places with it show up and the fix shows as `fixed`?

## 2. Architecture

- `Char::set_title` is defined at src/Char.cpp:299-309 (11 lines): `void Char::set_title(std::string title)`
- Called from `do_title` (src/act_info.cpp:1476), `do_string` (src/act_wiz.cpp:2176), `MudImpl::nanny` (src/MudImpl.cpp:603), `fread_char` (src/save.cpp:360), `advance_level` (src/update.cpp:475), `lose_level` (src/update.cpp:534)
- `set_title` calls `bug` (2 definitions), `empty` (3 definitions), `format` (8 definitions), `is_npc`, `logger` (2 definitions)
- `src/Char.cpp`: 647 lines, 115 functions

**To decide**

- [ ] Is the change local to these functions, or does the fix belong in a shared helper their callers use too?
- [ ] Does every caller (including automatic ones) still get the behaviour it expects?

## 3. Design patterns

- In `set_title`: fmt::format x1 (modern)
- Across src/: act() 788, std::string_view 628, ArgParser 403, matches()/matches_start() 290, range-for over contents 271, fmt::format 211, sprintf/strcpy/strcat 19, '\0' terminator checks 13, char buffers 10

**To decide**

- [ ] Which existing idiom does the change follow, and does it leave the function more consistent?
- [ ] Is there a helper already (in the same file or a header) that does what the change needs?

## 4. Technical debt

- No debt markers found in the focus.

**To decide**

- [ ] Are the other places with the same pattern the same bug, and do they belong in this change?
- [ ] What debt does the change pay down while it's here, and what does it deliberately leave?
- [ ] Does the change add any (a special case, a duplicated check, a new legacy idiom)?

## 5. Gameplay

- Players reach this with `title` (from position any up).
- Players reach this with `who` (from position any up).
- Players reach this with `score` (from position any up).
- Messages `set_title` can show: "set_title: NPC."
- Balance numbers Explorer models from these files: none (the change is behaviour, not balance; Explorer's predictions shouldn't move)

**To decide**

- [ ] What does a player notice before and after (messages, what they get, what's refused)?
- [ ] Can a careless or abusive player use the change (or the old behaviour) to their advantage?
- [ ] Does it change balance for any class, race or level range? If so, which Explorer numbers?

## 6. Documentation

- Help `TITLE` (area/Help.are:852, level 0): Syntax: title <string>
- Help `WHO` (area/Help.are:781, level 0): Syntax: who
- Help `COMMANDS REPORT SCORE TIME` (area/Help.are:760, level 0): Syntax: commands

**To decide**

- [ ] Does any help entry describe the behaviour being changed, and does it need rewording?
- [ ] Does the change need a note anywhere else (README, release notes, an issue comment)?

## 7. Test coverage

- `src/test/BansTest.cpp`: includes Char.hpp
- `src/test/CharTest.cpp`: named after Char.cpp, includes Char.hpp
- `src/test/DamageMessagesTest.cpp`: includes Char.hpp
- `src/test/DamageToleranceTest.cpp`: includes Char.hpp
- `src/test/DescriptorTest.cpp`: includes Char.hpp
- `src/test/ExtractCharTest.cpp`: includes Char.hpp
- `src/test/GetTest.cpp`: includes Char.hpp
- `src/test/InjuredPartTest.cpp`: includes Char.hpp
- `src/test/InterpreterImplTest.cpp`: includes Char.hpp
- `src/test/LearningTest.cpp`: includes Char.hpp
- `src/test/MobAttacksTest.cpp`: includes Char.hpp
- `src/test/NoteTest.cpp`: includes Char.hpp
- `src/test/PcNutritionTest.cpp`: includes Char.hpp
- `src/test/PositionTest.cpp`: includes Char.hpp
- `src/test/PracticeTabulatorTest.cpp`: includes Char.hpp
- `src/test/PromptFormatTest.cpp`: includes Char.hpp
- `src/test/PronounsTest.cpp`: includes Char.hpp
- `src/test/SkillsTabulatorTest.cpp`: includes Char.hpp
- `src/test/SocialsTest.cpp`: includes Char.hpp
- `src/test/TitlesTest.cpp`: includes Char.hpp
- `src/test/VampiricDrainTest.cpp`: includes Char.hpp
- `src/test/act_obj_test.cpp`: includes Char.hpp
- `src/test/save_test.cpp`: includes Char.hpp
- No unit test calls `set_title`.
- Sim `scenarios/test_live_activities.py` sends `score`
- Sim `scenarios/test_live_director.py` sends `score`
- Sim `scenarios/test_live_rom24b6.py` sends `who`
- Sim `scenarios/test_live_smoke.py` sends `who`, `score`
- Sim `xania_sim/activities/group.py` sends `who`
- Sim `xania_sim/activities/tactics.py` sends `who`
- Sim `xania_sim/players/careful.py` sends `score`
- Sim `xania_sim/trials/area.py` sends `title`, `who`, `score`

**To decide**

- [ ] Which unit test pins the fixed behaviour (a test that fails before the change)?
- [ ] Which Sim trial or scenario shows it from a player's side, and should a new one be added?

## 8. History

- `set_title` (11 lines) comes from 4 commits; the most: `b70d655` (2020-08-19, Matt Godbolt): Player titles -> std::string (8 lines); `b1c5588` (2020-08-29, Matt Godbolt): CHAR_DATA -> Char (1 lines); `687f6ce` (2025-05-11, snellers): Step 2 of the next big refactoring project. (1 lines); `bd8f1a7` (2020-09-02, Matt Godbolt): Remove fmt::literals and _format (1 lines)
- Debug builds add `-fno-omit-frame-pointer -fsanitize=leak -fsanitize=address -fsanitize=undefined`
- Release builds add `-O2 -DNDEBUG -Wno-error=array-bounds`
- No upstream issue or PR on mattgodbolt/xania mentions `set_title`.

**To decide**

- [ ] When did the behaviour start, and why did nobody notice until now?
- [ ] Did a toolchain change (compiler, flags, sanitizers) make it show, or change how it shows?
- [ ] Has upstream seen or tried this before, and does the change fit what was decided then?

## Gate plan

What `prototype` runs on the fork before this can ship:

- Builds: Debug (ASan, UBSan, LSan, libstdc++ assertions), Release (-O2)
- Unit tests: `src/test/BansTest.cpp`, `src/test/CharTest.cpp`, `src/test/DamageMessagesTest.cpp`, `src/test/DamageToleranceTest.cpp`, `src/test/DescriptorTest.cpp`, `src/test/ExtractCharTest.cpp`, `src/test/GetTest.cpp`, `src/test/InjuredPartTest.cpp`, `src/test/InterpreterImplTest.cpp`, `src/test/LearningTest.cpp`, `src/test/MobAttacksTest.cpp`, `src/test/NoteTest.cpp`, `src/test/PcNutritionTest.cpp`, `src/test/PositionTest.cpp`, `src/test/PracticeTabulatorTest.cpp`, `src/test/PromptFormatTest.cpp`, `src/test/PronounsTest.cpp`, `src/test/SkillsTabulatorTest.cpp`, `src/test/SocialsTest.cpp`, `src/test/TitlesTest.cpp`, `src/test/VampiricDrainTest.cpp`, `src/test/act_obj_test.cpp`, `src/test/save_test.cpp`
- Sim: `smoke`: the game still boots and a player can log in
- Sim: `pytest scenarios/test_live_activities.py`: it sends the commands involved
- Sim: `pytest scenarios/test_live_director.py`: it sends the commands involved
- Sim: `pytest scenarios/test_live_rom24b6.py`: it sends the commands involved
- Sim: `pytest scenarios/test_live_smoke.py`: it sends the commands involved
