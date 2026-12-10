# AFF_DARK_VISION is unimplemented (mattgodbolt/xania#246): AffectFlag::DarkVision (Z) is set on mobs 

Xania 82171fa443 · 2026-11-14 10:28

<details><summary>The idea as given</summary>

AFF_DARK_VISION is unimplemented (mattgodbolt/xania#246): AffectFlag::DarkVision (Z) is set on mobs in area files and in the race table (bat, cat, centipede, fox) but nothing reads it; infravision (AffectFlag::Infrared) is what lets a character see in the dark via `is_aff_infrared` in `Char::can_see`, `show_char_to_char` and `aggr_update`.

</details>

## Focus

- `Char::is_aff_infrared` (src/Char.cpp:72, 1 lines): named with --symbol
- `room_is_dark` (src/handler.cpp:798, 15 lines): named with --symbol
- `show_char_to_char` (src/act_info.cpp:311, 15 lines): named with --symbol
- `aggr_update` (src/update.cpp:196, 26 lines): named with --symbol
- `Char::can_see` (src/Char.cpp:131, 50 lines): named in the idea
- `Char::can_see` (src/Char.cpp:339, 24 lines): named in the idea
- `Char::can_see` (src/Char.cpp:364, 15 lines): named in the idea
- `src/AffectFlag.hpp`
- `src/Races.cpp`

## 1. Explorer insights

- Bug check `code.lose-level-asymmetry` (present, wrong-behaviour): Losing a level doesn't undo what gaining it gave. update.cpp:480, update.cpp:539
- The **Characters** assessment reads Races.cpp; a change here can move its numbers (ok).
- Characters finding `characters.xp-cost` (impact 2): A dragon needs 4× the XP per level of a human
- Recommendation `characters.xp-cost.race-points`: Cut the creation points of the dearest races
- Characters finding `characters.race-value` (impact 2): Expensive races buy very little extra HP

**To decide**

- [ ] The fix should turn the code check above to `fixed` (it matches the faulty pattern). Does it, and are there other occurrences to fix at the same time?

## 2. Architecture

- `Char::is_aff_infrared` is defined at src/Char.cpp:72-72 (1 lines): `bool Char::is_aff_infrared() const`
- Called from `show_char_to_char` (src/act_info.cpp:311), `Char::can_see` (src/Char.cpp:131), `Char::can_see` (src/Char.cpp:339)
- `is_aff_infrared` calls `check_enum_bit`
- `room_is_dark` is defined at src/handler.cpp:798-812 (15 lines): `bool room_is_dark(Room *room)`
- Called from `do_peek` (src/act_info.cpp:283), `show_char_to_char` (src/act_info.cpp:311), `check_look` (src/act_info.cpp:849), `do_exits` (src/act_info.cpp:959), `Char::can_see` (src/Char.cpp:131), `Char::can_see` (src/Char.cpp:339)
- `room_is_dark` calls `check_enum_bit`, `is_dark` (2 definitions)
- `show_char_to_char` is defined at src/act_info.cpp:311-325 (15 lines): `void show_char_to_char(const GenericList<Char *> &list, const Char *ch)`
- Called from `do_peek` (src/act_info.cpp:283), `room_look` (src/act_info.cpp:717), `check_look` (src/act_info.cpp:849)
- `show_char_to_char` calls `can_see` (4 definitions), `check_enum_bit`, `get_trust`, `is_aff_infrared`, `is_pc`, `room_is_dark`, `send_line` (2 definitions), `show_char_to_char_0`
- `aggr_update` is defined at src/update.cpp:196-221 (26 lines): `void aggr_update()`
- Called from `update_handler` (src/update.cpp:856)
- `aggr_update` calls `act_message_trigger`, `character` (3 definitions), `clear` (3 definitions), `do_aggressive_sentient`, `empty` (3 definitions), `empty_since_last_reset`, `get` (2 definitions), `is_npc`, `object`, `occupied`, `target`, `wordlist_check`
- `Char::can_see` is defined at src/Char.cpp:131-180 (50 lines): `bool Char::can_see(const Char &victim) const`
- Called from `format_act` (src/Act.cpp:27), `add_follower` (src/act_comm.cpp:439), `stop_follower` (src/act_comm.cpp:454), `show_list_to_char` (src/act_info.cpp:118), `show_char_to_char_1` (src/act_info.cpp:241), `show_char_to_char` (src/act_info.cpp:311), `handled_as_look_at_object` (src/act_info.cpp:782), `do_exits` (src/act_info.cpp:959), `do_whois` (src/act_info.cpp:1188), `do_who` (src/act_info.cpp:1217), `do_equipment` (src/act_info.cpp:1325), `find_comparable` (src/act_info.cpp:1341), `do_where` (src/act_info.cpp:1417), `do_scan` (src/act_info.cpp:1676), `move_char` (src/act_move.cpp:86), `do_enter` (src/act_move.cpp:241), `find_keeper` (src/act_obj.cpp:439), `do_get` (src/act_obj.cpp:613), `do_put` (src/act_obj.cpp:729), `do_donate` (src/act_obj.cpp:841), `do_drop` (src/act_obj.cpp:974), `do_wear` (src/act_obj.cpp:1402), `do_buy` (src/act_obj.cpp:1829), `do_list` (src/act_obj.cpp:1970), `do_sell` (src/act_obj.cpp:2018), `do_value` (src/act_obj.cpp:2080), `do_rstat` (src/act_wiz.cpp:562), `do_ostat` (src/act_wiz.cpp:614), `do_mwhere` (src/act_wiz.cpp:1085), `do_sockets` (src/act_wiz.cpp:2440), `do_smite` (src/act_wiz.cpp:2624), `Char::find_filtered_obj` (src/Char.cpp:318), `Char::try_give_item_to` (src/Char.cpp:536), `Char::describe` (src/Char.cpp:578), `do_clantalk` (src/clan.cpp:63), `visible_to` (src/DescriptorFilter.hpp:19), `can_see` (src/DescriptorFilter.hpp:23), `all_who_can_see` (src/DescriptorList.hpp:38), `check_assist` (src/fight.cpp:124), `disarm` (src/fight.cpp:1569), `do_backstab` (src/fight.cpp:2087), `get_char_room` (src/handler.cpp:639), `get_char_world` (src/handler.cpp:655), `get_obj_list` (src/handler.cpp:696), `get_obj_world` (src/handler.cpp:728), `HitChance::to_hit_armour_class` (src/HitChance.cpp:62), `spell_gate` (src/magic.cpp:2372), `spell_locate_object` (src/magic.cpp:2814), `spell_portal` (src/magic.cpp:2982), `spell_teleport` (src/magic.cpp:3358), `spell_teleport_object` (src/magic.cpp:3709), `tornado_teleport` (src/magic2.cpp:33), `do_mpforce` (src/mob_commands.cpp:400), `greet_trigger` (src/MProg.cpp:133), `expand_var` (src/MProgImpl.cpp:295), `random_mortal_in_room` (src/MProgImpl.cpp:461), `do_gain` (src/skills.cpp:195), `concordius_patrols` (src/spec_concordius.cpp:119), `spec_cast_adept` (src/special.cpp:282), `spec_thief` (src/special.cpp:929), `do_aggressive_sentient` (src/update.cpp:65)
- `can_see` calls `curr_stat`, `get_skill`, `has_holylight`, `is_aff_blind`, `is_aff_detect_hidden`, `is_aff_detect_invis`, `is_aff_hide`, `is_aff_infrared`, `is_aff_invisible`, `is_aff_sneak`, `is_immortal`, `is_npc` and 4 more
- `Char::can_see` is defined at src/Char.cpp:339-362 (24 lines): `bool Char::can_see(const Object &object) const`
- Called from `format_act` (src/Act.cpp:27), `add_follower` (src/act_comm.cpp:439), `stop_follower` (src/act_comm.cpp:454), `show_list_to_char` (src/act_info.cpp:118), `show_char_to_char_1` (src/act_info.cpp:241), `show_char_to_char` (src/act_info.cpp:311), `handled_as_look_at_object` (src/act_info.cpp:782), `do_exits` (src/act_info.cpp:959), `do_whois` (src/act_info.cpp:1188), `do_who` (src/act_info.cpp:1217), `do_equipment` (src/act_info.cpp:1325), `find_comparable` (src/act_info.cpp:1341), `do_where` (src/act_info.cpp:1417), `do_scan` (src/act_info.cpp:1676), `move_char` (src/act_move.cpp:86), `do_enter` (src/act_move.cpp:241), `find_keeper` (src/act_obj.cpp:439), `do_get` (src/act_obj.cpp:613), `do_put` (src/act_obj.cpp:729), `do_donate` (src/act_obj.cpp:841), `do_drop` (src/act_obj.cpp:974), `do_wear` (src/act_obj.cpp:1402), `do_buy` (src/act_obj.cpp:1829), `do_list` (src/act_obj.cpp:1970), `do_sell` (src/act_obj.cpp:2018), `do_value` (src/act_obj.cpp:2080), `do_rstat` (src/act_wiz.cpp:562), `do_ostat` (src/act_wiz.cpp:614), `do_mwhere` (src/act_wiz.cpp:1085), `do_sockets` (src/act_wiz.cpp:2440), `do_smite` (src/act_wiz.cpp:2624), `Char::find_filtered_obj` (src/Char.cpp:318), `Char::try_give_item_to` (src/Char.cpp:536), `Char::describe` (src/Char.cpp:578), `do_clantalk` (src/clan.cpp:63), `visible_to` (src/DescriptorFilter.hpp:19), `can_see` (src/DescriptorFilter.hpp:23), `all_who_can_see` (src/DescriptorList.hpp:38), `check_assist` (src/fight.cpp:124), `disarm` (src/fight.cpp:1569), `do_backstab` (src/fight.cpp:2087), `get_char_room` (src/handler.cpp:639), `get_char_world` (src/handler.cpp:655), `get_obj_list` (src/handler.cpp:696), `get_obj_world` (src/handler.cpp:728), `HitChance::to_hit_armour_class` (src/HitChance.cpp:62), `spell_gate` (src/magic.cpp:2372), `spell_locate_object` (src/magic.cpp:2814), `spell_portal` (src/magic.cpp:2982), `spell_teleport` (src/magic.cpp:3358), `spell_teleport_object` (src/magic.cpp:3709), `tornado_teleport` (src/magic2.cpp:33), `do_mpforce` (src/mob_commands.cpp:400), `greet_trigger` (src/MProg.cpp:133), `expand_var` (src/MProgImpl.cpp:295), `random_mortal_in_room` (src/MProgImpl.cpp:461), `do_gain` (src/skills.cpp:195), `concordius_patrols` (src/spec_concordius.cpp:119), `spec_cast_adept` (src/special.cpp:282), `spec_thief` (src/special.cpp:929), `do_aggressive_sentient` (src/update.cpp:65)
- `can_see` calls `check_enum_bit`, `has_holylight`, `is_aff_blind`, `is_aff_detect_invis`, `is_aff_infrared`, `room_is_dark`
- `Char::can_see` is defined at src/Char.cpp:364-378 (15 lines): `bool Char::can_see(const Room &room) const`
- Called from `format_act` (src/Act.cpp:27), `add_follower` (src/act_comm.cpp:439), `stop_follower` (src/act_comm.cpp:454), `show_list_to_char` (src/act_info.cpp:118), `show_char_to_char_1` (src/act_info.cpp:241), `show_char_to_char` (src/act_info.cpp:311), `handled_as_look_at_object` (src/act_info.cpp:782), `do_exits` (src/act_info.cpp:959), `do_whois` (src/act_info.cpp:1188), `do_who` (src/act_info.cpp:1217), `do_equipment` (src/act_info.cpp:1325), `find_comparable` (src/act_info.cpp:1341), `do_where` (src/act_info.cpp:1417), `do_scan` (src/act_info.cpp:1676), `move_char` (src/act_move.cpp:86), `do_enter` (src/act_move.cpp:241), `find_keeper` (src/act_obj.cpp:439), `do_get` (src/act_obj.cpp:613), `do_put` (src/act_obj.cpp:729), `do_donate` (src/act_obj.cpp:841), `do_drop` (src/act_obj.cpp:974), `do_wear` (src/act_obj.cpp:1402), `do_buy` (src/act_obj.cpp:1829), `do_list` (src/act_obj.cpp:1970), `do_sell` (src/act_obj.cpp:2018), `do_value` (src/act_obj.cpp:2080), `do_rstat` (src/act_wiz.cpp:562), `do_ostat` (src/act_wiz.cpp:614), `do_mwhere` (src/act_wiz.cpp:1085), `do_sockets` (src/act_wiz.cpp:2440), `do_smite` (src/act_wiz.cpp:2624), `Char::find_filtered_obj` (src/Char.cpp:318), `Char::try_give_item_to` (src/Char.cpp:536), `Char::describe` (src/Char.cpp:578), `do_clantalk` (src/clan.cpp:63), `visible_to` (src/DescriptorFilter.hpp:19), `can_see` (src/DescriptorFilter.hpp:23), `all_who_can_see` (src/DescriptorList.hpp:38), `check_assist` (src/fight.cpp:124), `disarm` (src/fight.cpp:1569), `do_backstab` (src/fight.cpp:2087), `get_char_room` (src/handler.cpp:639), `get_char_world` (src/handler.cpp:655), `get_obj_list` (src/handler.cpp:696), `get_obj_world` (src/handler.cpp:728), `HitChance::to_hit_armour_class` (src/HitChance.cpp:62), `spell_gate` (src/magic.cpp:2372), `spell_locate_object` (src/magic.cpp:2814), `spell_portal` (src/magic.cpp:2982), `spell_teleport` (src/magic.cpp:3358), `spell_teleport_object` (src/magic.cpp:3709), `tornado_teleport` (src/magic2.cpp:33), `do_mpforce` (src/mob_commands.cpp:400), `greet_trigger` (src/MProg.cpp:133), `expand_var` (src/MProgImpl.cpp:295), `random_mortal_in_room` (src/MProgImpl.cpp:461), `do_gain` (src/skills.cpp:195), `concordius_patrols` (src/spec_concordius.cpp:119), `spec_cast_adept` (src/special.cpp:282), `spec_thief` (src/special.cpp:929), `do_aggressive_sentient` (src/update.cpp:65)
- `can_see` calls `check_enum_bit`, `get_trust`, `is_hero`, `is_immortal`
- `src/Char.cpp`: 638 lines, 115 functions
- `src/handler.cpp`: 847 lines, 44 functions
- `src/act_info.cpp`: 1754 lines, 83 functions
- `src/update.cpp`: 892 lines, 19 functions
- `src/AffectFlag.hpp`: 104 lines, 2 functions
- `src/Races.cpp`: 256 lines, 0 functions

**To decide**

- [ ] Is the change local to these functions, or does the fix belong in a shared helper their callers use too?
- [ ] Does every caller (including automatic ones) still get the behaviour it expects?

## 3. Design patterns

- In `show_char_to_char`: range-for over contents x1 (modern)
- In `aggr_update`: range-for over contents x2 (modern)
- Across src/: act() 779, std::string_view 625, ArgParser 402, matches()/matches_start() 291, range-for over contents 267, fmt::format 211, sprintf/strcpy/strcat 19, '\0' terminator checks 14, char buffers 10

**To decide**

- [ ] Which existing idiom does the change follow, and does it leave the function more consistent?
- [ ] Is there a helper already (in the same file or a header) that does what the change needs?

## 4. Technical debt

- TODO at src/act_info.cpp:1198: can or should this be part of all_visible_to?
- TODO at src/act_info.cpp:1257: this could be much better phrased

**To decide**

- [ ] Are the other places with the same pattern the same bug, and do they belong in this change?
- [ ] What debt does the change pay down while it's here, and what does it deliberately leave?
- [ ] Does the change add any (a special case, a duplicated check, a new legacy idiom)?

## 5. Gameplay

- Messages `show_char_to_char` can show: "You see |Rglowing red|w eyes watching |RYOU!|w"
- Balance numbers Explorer models from these files: Characters

**To decide**

- [ ] What does a player notice before and after (messages, what they get, what's refused)?
- [ ] Can a careless or abusive player use the change (or the old behaviour) to their advantage?
- [ ] Does it change balance for any class, race or level range? If so, which Explorer numbers?

## 6. Documentation

- No help entries or docs mention the focus.

**To decide**

- [ ] Does any help entry describe the behaviour being changed, and does it need rewording?
- [ ] Does the change need a note anywhere else (README, release notes, an issue comment)?

## 7. Test coverage

- No unit test file for `src/act_info.cpp`.
- `src/apps/test/pfutest.cpp`: includes update.hpp
- `src/test/AFFECT_DATATest.cpp`: includes AffectFlag.hpp
- `src/test/BansTest.cpp`: includes Char.hpp
- `src/test/CharTest.cpp`: named after Char.cpp, includes Char.hpp, includes AffectFlag.hpp
- `src/test/DamageMessagesTest.cpp`: includes Char.hpp
- `src/test/DamageToleranceTest.cpp`: includes Char.hpp
- `src/test/DescriptorTest.cpp`: includes Char.hpp
- `src/test/DuelTest.cpp`: includes AffectFlag.hpp
- `src/test/FlagTest.cpp`: includes AffectFlag.hpp
- `src/test/HitChanceTest.cpp`: includes handler.hpp, includes AffectFlag.hpp
- `src/test/InjuredPartTest.cpp`: includes Char.hpp, includes handler.hpp
- `src/test/InterpreterImplTest.cpp`: includes Char.hpp
- `src/test/LearningTest.cpp`: includes Char.hpp
- `src/test/MProgImplTest.cpp`: includes AffectFlag.hpp
- `src/test/MobIndexDataTest.cpp`: includes Races.hpp
- `src/test/NoteTest.cpp`: includes Char.hpp
- `src/test/ObjectTest.cpp`: includes handler.hpp, includes update.hpp
- `src/test/PcNutritionTest.cpp`: includes Char.hpp
- `src/test/PositionTest.cpp`: includes Char.hpp
- `src/test/PracticeTabulatorTest.cpp`: includes Char.hpp
- `src/test/PromptFormatTest.cpp`: includes Char.hpp
- `src/test/PronounsTest.cpp`: includes Char.hpp
- `src/test/SkillsTabulatorTest.cpp`: includes Char.hpp
- `src/test/SocialsTest.cpp`: includes Char.hpp
- `src/test/TitlesTest.cpp`: includes Char.hpp
- `src/test/act_obj_test.cpp`: includes Char.hpp
- `src/test/save_test.cpp`: includes Char.hpp, includes handler.hpp, includes update.hpp
- No unit test calls `is_aff_infrared`.
- No unit test calls `room_is_dark`.
- No unit test calls `show_char_to_char`.
- No unit test calls `aggr_update`.
- No unit test calls `can_see`.
- No unit test calls `can_see`.
- No unit test calls `can_see`.

**To decide**

- [ ] Which unit test pins the fixed behaviour (a test that fails before the change)?
- [ ] Which Sim trial or scenario shows it from a player's side, and should a new one be added?

## 8. History

- `is_aff_infrared` (1 lines) comes from 1 commits; the most: `1e8c1f4` (2021-10-24, snellers): Macro death: convert affect AFF_ bits to AffectFlag enum. Adopt to_int() enum helper convention. (1 lines)
- `room_is_dark` (15 lines) comes from 6 commits; the most: `67c49c7` (2020-08-04, Phil Norman): s/FALSE/false/g;s/TRUE/true/g (5 lines); `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (5 lines); `0a12838` (2021-07-03, snellers): Replace all 'pRoom' instances with 'Room'. (2 lines); `2519cf6` (2023-09-22, snellers): Hardening: check Char.in_room deferencing in many places. (1 lines)
- `show_char_to_char` (15 lines) comes from 6 commits; the most: `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (9 lines); `3db18e5` (2020-10-04, Matt Godbolt): Move to char data lists throughout. (2 lines); `39ee043` (2021-10-25, snellers): Macro death: convert PLR_ act flags to PlayerActFlag. (1 lines); `e62936b` (2022-07-04, snellers): Remove can_see(Char, Char) (1 lines)
- `aggr_update` (26 lines) comes from 11 commits; the most: `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (8 lines); `68731a4` (2023-09-21, snellers): Bug fix: towards the end of the main update loop, ignore mobs that are (4 lines); `1128719` (2021-11-24, snellers): Enhancing mobprogs: MPROG_ACT_LIST -> MobProgAct... (4 lines); `794d45b` (2023-09-04, snellers): - char_list takes ownership of all Chars. Replace all remaining naked new/delete! (2 lines)
- `can_see` (50 lines) comes from 4 commits; the most: `a484ae5` (2020-08-19, Matt Godbolt): Work in progress on moving functionality into CHAR_DATA (38 lines); `434a500` (2020-08-19, Matt Godbolt): Fix sneak and hide (6 lines); `2f2283a` (2021-07-07, snellers): merc.h cleanup: remove IS_AFF() macro and is_affected() function, replace with (5 lines); `b1c5588` (2020-08-29, Matt Godbolt): CHAR_DATA -> Char (1 lines)
- `can_see` (24 lines) comes from 6 commits; the most: `8b7eaf4` (2020-08-23, Matt Godbolt): Refactor of do_look and directions (#158) (14 lines); `a484ae5` (2020-08-19, Matt Godbolt): Work in progress on moving functionality into CHAR_DATA (3 lines); `7c3bc19` (2021-10-31, snellers): Macro death: convert object ITEM_ bits to ObjectExtraFlag. (3 lines); `2f2283a` (2021-07-07, snellers): merc.h cleanup: remove IS_AFF() macro and is_affected() function, replace with (2 lines)
- `can_see` (15 lines) comes from 3 commits; the most: `8b7eaf4` (2020-08-23, Matt Godbolt): Refactor of do_look and directions (#158) (10 lines); `31f2e08` (2021-10-25, snellers): Macro death: convert ROOM_ flags to RoomFlag. (4 lines); `20c3d9e` (2021-07-03, snellers): merc.h cleanup: move ROOM_INDEX_DATA to Room.hpp. Rename struct to 'Room' (1 lines)
- Debug builds add `-fno-omit-frame-pointer -fsanitize=leak -fsanitize=address -fsanitize=undefined`
- Release builds add `-O2 -DNDEBUG -Wno-error=array-bounds`
- No upstream issue or PR on mattgodbolt/xania mentions `is_aff_infrared`, `room_is_dark`.

**To decide**

- [ ] When did the behaviour start, and why did nobody notice until now?
- [ ] Did a toolchain change (compiler, flags, sanitizers) make it show, or change how it shows?
- [ ] Has upstream seen or tried this before, and does the change fit what was decided then?

## Gate plan

What `prototype` runs on the fork before this can ship:

- Builds: Debug (ASan, UBSan, LSan, libstdc++ assertions), Release (-O2)
- Unit tests: `src/apps/test/pfutest.cpp`, `src/test/AFFECT_DATATest.cpp`, `src/test/BansTest.cpp`, `src/test/CharTest.cpp`, `src/test/DamageMessagesTest.cpp`, `src/test/DamageToleranceTest.cpp`, `src/test/DescriptorTest.cpp`, `src/test/DuelTest.cpp`, `src/test/FlagTest.cpp`, `src/test/HitChanceTest.cpp`, `src/test/InjuredPartTest.cpp`, `src/test/InterpreterImplTest.cpp`, `src/test/LearningTest.cpp`, `src/test/MProgImplTest.cpp`, `src/test/MobIndexDataTest.cpp`, `src/test/NoteTest.cpp`, `src/test/ObjectTest.cpp`, `src/test/PcNutritionTest.cpp`, `src/test/PositionTest.cpp`, `src/test/PracticeTabulatorTest.cpp`, `src/test/PromptFormatTest.cpp`, `src/test/PronounsTest.cpp`, `src/test/SkillsTabulatorTest.cpp`, `src/test/SocialsTest.cpp`, `src/test/TitlesTest.cpp`, `src/test/act_obj_test.cpp`, `src/test/save_test.cpp`
- Sim: `smoke`: the game still boots and a player can log in
- Sim: `hunt --minutes 5`: fights and what runs after a kill (autoloot) reach it
