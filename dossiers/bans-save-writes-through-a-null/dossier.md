# Bans::save writes through a null FILE* when the ban file can't be opened

Xania ec8e7644d1 · 2026-12-11 09:49

<details><summary>The idea as given</summary>

Bans::save writes through a null FILE* when the ban file can't be opened

</details>

## Focus

- `Bans::save` (src/Ban.cpp:155, 16 lines): named with --symbol
- `do_permban` (src/Ban.cpp:37, 1 lines): handles the 'permban' command
- Commands: `permban`

## 1. Explorer insights

- Bug check `content.vanish-on-save` (present, wrong-behaviour): Drops that vanish when the finder saves. mentions `save`

**To decide**

- [ ] No Explorer code check covers this. Should one be added for the faulty pattern, so other places with it show up and the fix shows as `fixed`?

## 2. Architecture

- `Bans::save` is defined at src/Ban.cpp:155-170 (16 lines): `void Bans::save()`
- Called from `upgrade_players` (src/apps/pfu.cpp:53), `Bans::ban_site` (src/Ban.cpp:66), `Bans::allow_site` (src/Ban.cpp:116), `Notes::save` (src/Note.cpp:92), `NoteHandler::write_to` (src/Note.cpp:171), `CharSaver::save` (src/save.cpp:840), `save_char_obj` (src/save.cpp:883)
- `save` calls `check_enum_bit`, `close` (6 definitions), `open_write` (2 definitions), `serialize_flags`, `unlink`
- `do_permban` is defined at src/Ban.cpp:37-37 (1 lines): `void do_permban(Char *ch, ArgParser args)`
- `do_permban` handles the command(s) `permban` (minimum position Dead, src/InterpreterImpl.cpp:313)
- `do_permban` calls `ban_site`, `bans`
- `src/Ban.cpp`: 220 lines, 18 functions

**To decide**

- [ ] Is the change local to these functions, or does the fix belong in a shared helper their callers use too?
- [ ] Does every caller (including automatic ones) still get the behaviour it expects?

## 3. Design patterns

- In `do_permban`: ArgParser x1 (modern)
- 140 other functions share the signature `(Char *ch, ArgParser args)`; in the same file: `allow_site`, `do_allow`, `do_ban`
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

- Players reach this with `permban` (from position Dead up).
- Messages `save` can show: "Error opening ban file for write"
- Balance numbers Explorer models from these files: none (the change is behaviour, not balance; Explorer's predictions shouldn't move)

**To decide**

- [ ] What does a player notice before and after (messages, what they get, what's refused)?
- [ ] Can a careless or abusive player use the change (or the old behaviour) to their advantage?
- [ ] Does it change balance for any class, race or level range? If so, which Explorer numbers?

## 6. Documentation

- Help `ALLOW BAN PERMBAN PERMIT` (area/Help.are:1206, level 98): Syntax: 
- Help `SUMMARY` mentions `save` (area/Help.are:59)
- Help `QUIT SAVE` mentions `save` (area/Help.are:1024)
- Help `FORCE` mentions `save` (area/Help.are:1299)

**To decide**

- [ ] Does any help entry describe the behaviour being changed, and does it need rewording?
- [ ] Does the change need a note anywhere else (README, release notes, an issue comment)?

## 7. Test coverage

- `src/apps/test/pfutest.cpp`: mentions save
- `src/test/BansTest.cpp`: includes Ban.hpp
- `src/test/NoteTest.cpp`: mentions save
- No unit test calls `do_permban`.
- Sim `scenarios/test_live_rom24b6.py` sends `permban`

**To decide**

- [ ] Which unit test pins the fixed behaviour (a test that fails before the change)?
- [ ] Which Sim trial or scenario shows it from a player's side, and should a new one be added?

## 8. History

- `save` (16 lines) comes from 6 commits; the most: `7b644a6` (2021-07-16, snellers): C++ify the Ban code: (8 lines); `82c7974` (2025-05-13, snellers): Step 3: remove the Bans singleton and make it a member of Mud. (3 lines); `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (2 lines); `67c49c7` (2020-08-04, Phil Norman): s/FALSE/false/g;s/TRUE/true/g (1 lines)
- `do_permban` (1 lines) comes from 1 commits; the most: `82c7974` (2025-05-13, snellers): Step 3: remove the Bans singleton and make it a member of Mud. (1 lines)
- Debug builds add `-fno-omit-frame-pointer -fsanitize=leak -fsanitize=address -fsanitize=undefined`
- Release builds add `-O2 -DNDEBUG -Wno-error=array-bounds`
- Upstream PR [#328](https://github.com/mattgodbolt/xania/pull/328) (open): Tell doorman who is playing when a player reconnects, so a reboot logs them back in (mentions `save`)
- Upstream PR [#326](https://github.com/mattgodbolt/xania/pull/326) (open): Titles: only punctuation that follows a word abuts the name (mentions `save`)
- Upstream PR [#317](https://github.com/mattgodbolt/xania/pull/317) (merged): Give the dragon race a tail (mentions `save`)
- Upstream issue [#192](https://github.com/mattgodbolt/xania/issues/192) (open): APPLY_SAVING_ROD etc all map to saving throw (mentions `save`)
- Upstream issue [#44](https://github.com/mattgodbolt/xania/issues/44) (open): fread_obj no match no helpful bug... (mentions `save`)

**To decide**

- [ ] When did the behaviour start, and why did nobody notice until now?
- [ ] Did a toolchain change (compiler, flags, sanitizers) make it show, or change how it shows?
- [ ] Has upstream seen or tried this before, and does the change fit what was decided then?

## Gate plan

What `prototype` runs on the fork before this can ship:

- Builds: Debug (ASan, UBSan, LSan, libstdc++ assertions), Release (-O2)
- Unit tests: `src/apps/test/pfutest.cpp`, `src/test/BansTest.cpp`, `src/test/NoteTest.cpp`
- Sim: `smoke`: the game still boots and a player can log in
- Sim: `pytest scenarios/test_live_rom24b6.py`: it sends the commands involved
