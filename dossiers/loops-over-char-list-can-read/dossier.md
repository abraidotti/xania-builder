# Loops over char_list can read a freed buffer when their body creates a mob

Xania ec8e7644d1 · 2026-12-11 10:18

<details><summary>The idea as given</summary>

Loops over char_list can read a freed buffer when their body creates a mob

</details>

## Focus

- `mobile_update` (src/update.cpp:237, 59 lines): named with --symbol
- `aggr_update` (src/update.cpp:196, 21 lines): named with --symbol
- `violence_update` (src/fight.cpp:105, 20 lines): named with --symbol
- `char_update` (src/update.cpp:650, 167 lines): named with --symbol
- `do_force` (src/act_wiz.cpp:2463, 79 lines): named with --symbol
- `do_mpforce` (src/mob_commands.cpp:386, 32 lines): named with --symbol
- `spell_call_lightning` (src/magic.cpp:805, 30 lines): named with --symbol
- `spell_earthquake` (src/magic.cpp:1584, 22 lines): named with --symbol
- `create_mobile` (src/db.cpp:1036, 90 lines): named with --symbol
- `spec_executioner` (src/special.cpp:643, 15 lines): named with --symbol
- Commands: `force`, `mpforce`

## 1. Explorer insights

- Bug check `code.lose-level-asymmetry` (present, wrong-behaviour): Losing a level doesn't undo what gaining it gave. update.cpp:475, update.cpp:534
- Bug check `code.reverse-exit-null` (latent, crash): Booting crashes if a two-way exit's return exit leads nowhere. db.cpp:813
- Bug check `code.shop-keeper-null` (latent, crash): Booting crashes if a shop names a missing shopkeeper. db.cpp:516
- The **Skills & spells** assessment reads magic.cpp; a change here can move its numbers (ok).
- Skills & spells finding `skills.nothing-new` (impact 2): Nothing new to learn after level 70
- Skills & spells finding `skills.practice-budget` (impact 2): Practices only catch up with the default package by level 79
- Recommendation `skills.practice-budget.more-practices`: Give 3 more practices per level
- Skills & spells finding `skills.spells-vs-hp` (impact 3): Attack spells fall behind mob HP: 41 casts per kill by level 91
- Recommendation `skills.spells-vs-hp.scale-damage`: Let attack-spell damage keep growing after the 30s

**To decide**

- [ ] The fix should turn the code check above to `fixed` (it matches the faulty pattern). Does it, and are there other occurrences to fix at the same time?

## 2. Architecture

- `mobile_update` is defined at src/update.cpp:237-295 (59 lines): `void mobile_update()`
- Called from `update_handler` (src/update.cpp:851)
- `mobile_update` calls `ArgParser` (3 definitions), `act` (7 definitions), `can_loot`, `check_enum_bit`, `do_wear`, `empty` (3 definitions), `empty_since_last_reset`, `get` (2 definitions), `is_aff_charm`, `is_pc`, `is_pos_preoccupied`, `is_takeable` and 7 more
- `mobile_update` reaches persisted or shared state: inventory, room contents
- `aggr_update` is defined at src/update.cpp:196-216 (21 lines): `void aggr_update()`
- Called from `update_handler` (src/update.cpp:851)
- `aggr_update` calls `do_aggressive_sentient`, `empty` (3 definitions), `empty_since_last_reset`, `get` (2 definitions), `is_npc`, `occupied`, `run_queued_acts`
- `violence_update` is defined at src/fight.cpp:105-124 (20 lines): `void violence_update()`
- Called from `update_handler` (src/update.cpp:851)
- `violence_update` calls `check_assist`, `fight_trigger`, `get` (2 definitions), `hitprcnt_trigger`, `is_pos_awake`, `multi_hit` (2 definitions), `stop_fighting`
- `char_update` is defined at src/update.cpp:650-816 (167 lines): `void char_update()`
- Called from `update_handler` (src/update.cpp:851)
- `char_update` calls `act` (7 definitions), `affect_join`, `affect_remove`, `at`, `channel`, `check_damage_tolerance`, `check_duel_timeout`, `clear_enum_bit`, `damage`, `delta_hunger`, `delta_inebriation`, `delta_thirst` and 27 more
- `char_update` reaches persisted or shared state: character lifetimes, object lifetimes, player files
- `do_force` is defined at src/act_wiz.cpp:2463-2541 (79 lines): `void do_force(Char *ch, ArgParser args)`
- `do_force` handles the command(s) `force` (minimum position Dead, src/InterpreterImpl.cpp:325)
- Called from `do_reboot` (src/act_wiz.cpp:1100), `do_shutdown` (src/act_wiz.cpp:1111); so it also runs without a player typing it
- `do_force` calls `act` (7 definitions), `empty` (3 definitions), `format` (8 definitions), `get` (2 definitions), `get_char_world`, `get_trust`, `interpret` (3 definitions), `interpreter`, `is_pc`, `matches` (2 definitions), `remaining`, `send_line` (2 definitions) and 1 more
- `do_mpforce` is defined at src/mob_commands.cpp:386-417 (32 lines): `void do_mpforce(Char *ch, ArgParser args)`
- `do_mpforce` handles the command(s) `mpforce` (minimum position Dead, src/InterpreterImpl.cpp:386)
- `do_mpforce` calls `bug` (2 definitions), `can_see` (4 definitions), `empty` (3 definitions), `get` (2 definitions), `get_char_room`, `get_trust`, `interpret` (3 definitions), `interpreter`, `is_pc`, `logger` (2 definitions), `matches` (2 definitions), `remaining` and 2 more
- `spell_call_lightning` is defined at src/magic.cpp:805-834 (30 lines): `void spell_call_lightning(int sn, int level, Char *ch, [[maybe_unused]] const SpellTarget &spell_target)`
- No caller found for `spell_call_lightning` in src/ (it may be called through a table or pointer).
- `spell_call_lightning` calls `act` (7 definitions), `damage`, `dice` (2 definitions), `format` (8 definitions), `get` (2 definitions), `is_inside` (2 definitions), `is_npc`, `is_outside` (2 definitions), `is_pc`, `is_pos_awake`, `is_raining`, `saves_spell` and 1 more
- `spell_earthquake` is defined at src/magic.cpp:1584-1605 (22 lines): `void spell_earthquake(int sn, int level, Char *ch, [[maybe_unused]] const SpellTarget &spell_target)`
- No caller found for `spell_earthquake` in src/ (it may be called through a table or pointer).
- `spell_earthquake` calls `act` (7 definitions), `damage`, `dice` (2 definitions), `get` (2 definitions), `is_aff_fly`, `is_safe_spell`, `send_line` (2 definitions)
- `create_mobile` is defined at src/db.cpp:1036-1125 (90 lines): `Char *create_mobile(MobIndexData *mobIndex, Mud &mud)`
- Called from `do_buy` (src/act_obj.cpp:1831), `do_clone` (src/act_wiz.cpp:1204), `do_mload` (src/act_wiz.cpp:1287), `reset_room` (src/db.cpp:831), `do_mpmload` (src/mob_commands.cpp:203), `fread_pet` (src/save.cpp:728), `spec_executioner` (src/special.cpp:643)
- `create_mobile` calls `bonus` (2 definitions), `bug` (2 definitions), `check_enum_bit`, `current_time`, `get` (2 definitions), `get_mob_con_bonus`, `get_mob_str_bonus`, `logger` (2 definitions), `number_range` (2 definitions), `roll` (2 definitions), `to_int` (19 definitions)
- `spec_executioner` is defined at src/special.cpp:643-657 (15 lines): `bool spec_executioner(Char *ch)`
- No caller found for `spec_executioner` in src/ (it may be called through a table or pointer).
- `spec_executioner` calls `char_to_room`, `create_mobile`, `format` (8 definitions), `get_mob_index`, `is_player_killer`, `is_player_thief`, `is_pos_awake`, `logger` (2 definitions), `multi_hit` (2 definitions), `pick_passive_victim`, `yell`
- `src/update.cpp`: 887 lines, 19 functions
- `src/fight.cpp`: 2572 lines, 50 functions
- `src/act_wiz.cpp`: 2664 lines, 79 functions
- `src/mob_commands.cpp`: 418 lines, 13 functions
- `src/magic.cpp`: 3824 lines, 125 functions
- `src/db.cpp`: 1692 lines, 50 functions
- `src/special.cpp`: 956 lines, 26 functions

**To decide**

- [ ] Is the change local to these functions, or does the fix belong in a shared helper their callers use too?
- [ ] Does every caller (including automatic ones) still get the behaviour it expects?

## 3. Design patterns

- In `mobile_update`: ArgParser x1 (modern), range-for over contents x1 (modern), act() x1 (either)
- In `aggr_update`: range-for over contents x1 (modern)
- In `char_update`: range-for over contents x3 (modern), act() x7 (either)
- In `do_force`: ArgParser x1 (modern), fmt::format x1 (modern), matches()/matches_start() x5 (modern), act() x4 (either)
- 140 other functions share the signature `(Char *ch, ArgParser args)`; in the same file: `do_advance`, `do_at`, `do_awaken`, `do_clone`, `do_coma`, `do_deny`, `do_disconnect`, `do_freeze` and 41 more
- In `do_mpforce`: ArgParser x1 (modern), matches()/matches_start() x1 (modern)
- 140 other functions share the signature `(Char *ch, ArgParser args)`; in the same file: `do_mpat`, `do_mpechoaround`, `do_mpechoat`, `do_mpgoto`, `do_mpjunk`, `do_mpkill`, `do_mpmload`, `do_mpoload` and 2 more
- In `spell_call_lightning`: fmt::format x1 (modern), act() x1 (either)
- In `spell_earthquake`: act() x1 (either)
- In `spec_executioner`: fmt::format x1 (modern)
- Across src/: act() 788, std::string_view 628, ArgParser 403, matches()/matches_start() 290, range-for over contents 271, fmt::format 211, sprintf/strcpy/strcat 19, '\0' terminator checks 13, char buffers 10

**To decide**

- [ ] Which existing idiom does the change follow, and does it leave the function more consistent?
- [ ] Is there a helper already (in the same file or a header) that does what the change needs?

## 4. Technical debt

- `char_update` is 167 lines long (src/ median 7).
- `do_force` is 79 lines long (src/ median 7).
- `create_mobile` is 90 lines long (src/ median 7).
- TODO at src/act_wiz.cpp:729: #260 support Light objects.
- TODO at src/act_wiz.cpp:1940: this could be rewritten to be less procedural.
- TODO at src/magic.cpp:211: perhaps the code for this and do_cast can be unified as they're similar.
- TODO at src/magic.cpp:2730: #259 support more types
- TODO at src/magic.cpp:2833: wth was this supposed to be?*/) {
- XXX at src/db.cpp:76: " are ordered.
- TODO at src/db.cpp:194: once boot_db moves into Mud these can go away
- TODO at src/db.cpp:1193: kill
- TODO at src/db.cpp:1551: globals should be part of a Universe class
- TODO at src/db.cpp:1662: move this
- TODO at src/special.cpp:720: (#239) : no idea what this check is supposed to do, but was in the original code

**To decide**

- [ ] Are the other places with the same pattern the same bug, and do they belong in this change?
- [ ] What debt does the change pay down while it's here, and what does it deliberately leave?
- [ ] Does the change add any (a special case, a duplicated check, a new legacy idiom)?

## 5. Gameplay

- Players reach this with `force` (from position Dead up).
- Players reach this with `mpforce` (from position Dead up).
- Messages `mobile_update` can show: "$n gets $p."
- Messages `char_update` can show: "$p goes out."; "$p flickers and goes out."; "$p flickers."; "$n fits violently before decaying in to a pile of dust."; "$n writhes in agony as plague sores erupt from $s skin."; "You writhe in agony from the plague."; "You feel hot and feverish."; "$n shivers and looks very ill."; "$n shivers and suffers."; "You shiver and suffer."
- Messages `do_force` can show: "Force whom to do what?"; "That will NOT be done."; "$n forces you to '{}'."; "Not at your level!"; "Not at your level!"; "Not at your level!"; "They aren't here."; "Aye aye, right away!"; "Do it yourself!"; "Not at your level!"
- Messages `do_mpforce` can show: "mpforce: Bad syntax from vnum {}."; "mpforce: No such victim from vnum {}."; "mpforce: Forcing oneself from vnum {}."
- Messages `spell_call_lightning` can show: "You must be outside to invoke the power of lightning."; "You need bad weather."; "{}'s lightning strikes your foes!"; "$n calls {}'s lightning to strike $s foes!"; "Lightning flashes in the sky."
- Messages `spell_earthquake` can show: "The earth trembles beneath your feet!"; "$n makes the earth tremble and shiver."; "The earth trembles and shivers."
- Messages `create_mobile` can show: "Create_mobile: nullptr mobIndex."
- Messages `spec_executioner` can show: "{} is a {}!  PROTECT THE INNOCENT!  MORE BLOOOOD!!!"
- Balance numbers Explorer models from these files: Skills & spells

**To decide**

- [ ] What does a player notice before and after (messages, what they get, what's refused)?
- [ ] Can a careless or abusive player use the change (or the old behaviour) to their advantage?
- [ ] Does it change balance for any class, race or level range? If so, which Explorer numbers?

## 6. Documentation

- Help `FORCE` (area/Help.are:1299, level 93): Syntax: force <character> <command>

**To decide**

- [ ] Does any help entry describe the behaviour being changed, and does it need rewording?
- [ ] Does the change need a note anywhere else (README, release notes, an issue comment)?

## 7. Test coverage

- No unit test file for `src/fight.cpp`.
- No unit test file for `src/act_wiz.cpp`.
- No unit test file for `src/mob_commands.cpp`.
- No unit test file for `src/special.cpp`.
- `src/apps/test/pfutest.cpp`: includes update.hpp
- `src/test/ObjectTest.cpp`: includes update.hpp
- `src/test/db_test.cpp`: named after db.cpp
- `src/test/magic_test.cpp`: named after magic.cpp
- `src/test/save_test.cpp`: includes update.hpp
- No unit test calls `mobile_update`.
- No unit test calls `aggr_update`.
- No unit test calls `violence_update`.
- No unit test calls `char_update`.
- No unit test calls `do_force`.
- No unit test calls `do_mpforce`.
- No unit test calls `spell_call_lightning`.
- No unit test calls `spell_earthquake`.
- No unit test calls `create_mobile`.
- No unit test calls `spec_executioner`.

**To decide**

- [ ] Which unit test pins the fixed behaviour (a test that fails before the change)?
- [ ] Which Sim trial or scenario shows it from a player's side, and should a new one be added?

## 8. History

- `mobile_update` (59 lines) comes from 17 commits; the most: `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (33 lines); `15ae89c` (2021-11-21, snellers): Exit related renaming for clarity: (4 lines); `9c66bc4` (2021-11-20, snellers): * Room Exits: replace it with an optional. (4 lines); `794d45b` (2023-09-04, snellers): - char_list takes ownership of all Chars. Replace all remaining naked new/delete! (2 lines)
- `aggr_update` (21 lines) comes from 9 commits; the most: `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (7 lines); `68731a4` (2023-09-21, snellers): Bug fix: towards the end of the main update loop, ignore mobs that are (4 lines); `794d45b` (2023-09-04, snellers): - char_list takes ownership of all Chars. Replace all remaining naked new/delete! (2 lines); `d0a79a5` (2026-11-25, abraidotti): MProg: run a mob's queued acts from a copy of the queue (2 lines)
- `violence_update` (20 lines) comes from 9 commits; the most: `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (9 lines); `794d45b` (2023-09-04, snellers): - char_list takes ownership of all Chars. Replace all remaining naked new/delete! (2 lines); `9ad9001` (2020-10-04, Matt Godbolt): Remove next field in Char; using GenericList<Char*> instead (2 lines); `ef88848` (2021-12-28, snellers): Move the various mob prog trigger procedures into the MProg namespace. #285 (2 lines)
- `char_update` (167 lines) comes from 39 commits; the most: `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (79 lines); `805127b` (2020-08-30, Matt Godbolt): More changes to use AffectList functions directly (18 lines); `e3432e7` (2021-05-18, snellers): C++ifying player char 'conditions' (#256): (6 lines); `794d45b` (2023-09-04, snellers): - char_list takes ownership of all Chars. Replace all remaining naked new/delete! (4 lines)
- `do_force` (79 lines) comes from 10 commits; the most: `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (33 lines); `d715fef` (2021-12-03, snellers): emote, exits, pour, fill, eat, force, duel commands upgraded to ArgParser or string_view. (10 lines); `a2c31f5` (2020-09-02, Matt Godbolt): Formatting changes. (10 lines); `794d45b` (2023-09-04, snellers): - char_list takes ownership of all Chars. Replace all remaining naked new/delete! (6 lines)
- `do_mpforce` (32 lines) comes from 8 commits; the most: `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (11 lines); `cb0b7ef` (2021-12-03, snellers): mpat, mpasound, mpecho, mpechoat, mpechoaround, mpforce, mpforce, mpjunk... (7 lines); `687f6ce` (2025-05-11, snellers): Step 2 of the next big refactoring project. (7 lines); `794d45b` (2023-09-04, snellers): - char_list takes ownership of all Chars. Replace all remaining naked new/delete! (2 lines)
- `spell_call_lightning` (30 lines) comes from 12 commits; the most: `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (14 lines); `9444674` (2021-07-07, snellers): merc.h cleanup: replace IS_OUTSIDE macro with is_inside/is_outside methods on Char and Room. (3 lines); `a2c31f5` (2020-09-02, Matt Godbolt): Formatting changes. (2 lines); `560d205` (2020-09-19, Matt Godbolt): Some work to de-snprintf act_wiz; make deity_name a string (2 lines)
- `spell_earthquake` (22 lines) comes from 10 commits; the most: `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (10 lines); `a2c31f5` (2020-09-02, Matt Godbolt): Formatting changes. (2 lines); `794d45b` (2023-09-04, snellers): - char_list takes ownership of all Chars. Replace all remaining naked new/delete! (2 lines); `659cf22` (2021-11-06, snellers): Macro death: Damage Types (2 lines)
- `create_mobile` (90 lines) comes from 15 commits; the most: `1f188b7` (2021-07-11, snellers): Rename pMobIndex args & local vars to mobIndex. (30 lines); `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (26 lines); `1346992` (2020-08-19, Matt Godbolt): Extract an enum class for stats (13 lines); `794d45b` (2023-09-04, snellers): - char_list takes ownership of all Chars. Replace all remaining naked new/delete! (4 lines)
- `spec_executioner` (15 lines) comes from 8 commits; the most: `67c49c7` (2020-08-04, Phil Norman): s/FALSE/false/g;s/TRUE/true/g (3 lines); `3db18e5` (2020-10-04, Matt Godbolt): Move to char data lists throughout. (3 lines); `687f6ce` (2025-05-11, snellers): Step 2 of the next big refactoring project. (3 lines); `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (2 lines)
- Debug builds add `-fno-omit-frame-pointer -fsanitize=leak -fsanitize=address -fsanitize=undefined`
- Release builds add `-O2 -DNDEBUG -Wno-error=array-bounds`
- Upstream PR [#324](https://github.com/mattgodbolt/xania/pull/324) (merged): MProg: run a mob's queued acts from a copy of the queue (mentions `aggr_update`)
- Upstream PR [#323](https://github.com/mattgodbolt/xania/pull/323) (merged): at/mpat: don't put a char the command extracted back in its room (mentions `aggr_update`)
- Upstream issue [#321](https://github.com/mattgodbolt/xania/issues/321) (closed): Act progs can crash the MUD: aggr_update loops over mob->mpact while the programs it runs append to it (use-after-free) (mentions `aggr_update`)
- Upstream issue [#320](https://github.com/mattgodbolt/xania/issues/320) (closed): at <room> quit crashes the MUD: do_at puts the extracted immortal back in their room (use-after-free) (mentions `aggr_update`)
- Upstream PR [#318](https://github.com/mattgodbolt/xania/pull/318) (merged): Remove the unimplemented dark_vision affect flag (mentions `aggr_update`)

**To decide**

- [ ] When did the behaviour start, and why did nobody notice until now?
- [ ] Did a toolchain change (compiler, flags, sanitizers) make it show, or change how it shows?
- [ ] Has upstream seen or tried this before, and does the change fit what was decided then?

## Gate plan

What `prototype` runs on the fork before this can ship:

- Builds: Debug (ASan, UBSan, LSan, libstdc++ assertions), Release (-O2)
- Unit tests: `src/apps/test/pfutest.cpp`, `src/test/ObjectTest.cpp`, `src/test/db_test.cpp`, `src/test/magic_test.cpp`, `src/test/save_test.cpp`
- Sim: `smoke`: the game still boots and a player can log in
- Sim: `hunt --minutes 5`: fights and what runs after a kill (autoloot) reach it
- Sim: `churn --minutes 5`: logins and quits reach it (lifetime bugs show here)
- Sim: `skill "call lightning"`: `spell_call_lightning` is a spell
- Sim: `skill "earthquake"`: `spell_earthquake` is a spell
