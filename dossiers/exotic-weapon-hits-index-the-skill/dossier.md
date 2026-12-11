# Exotic weapon hits index the skill tables with -1, and get_skill lets MAX_SKILL through

Xania ec8e7644d1 · 2026-12-11 10:04

<details><summary>The idea as given</summary>

Exotic weapon hits index the skill tables with -1, and get_skill lets MAX_SKILL through

</details>

## Focus

- `one_hit` (src/fight.cpp:475, 145 lines): named with --symbol
- `Char::get_skill` (src/Char.cpp:213, 85 lines): named with --symbol
- `check_improve` (src/skills.cpp:473, 8 lines): named with --symbol

## 1. Explorer insights

- Bug check `code.elemental-weapon-flags` (present, wrong-behaviour): Flaming and frost weapons do nothing in combat. mentions `one_hit`

**To decide**

- [ ] The fix should turn the code check above to `fixed` (it matches the faulty pattern). Does it, and are there other occurrences to fix at the same time?

## 2. Architecture

- `one_hit` is defined at src/fight.cpp:475-619 (145 lines): `void one_hit(Char *ch, Char *victim, const skill_type *opt_skill)`
- Called from `multi_hit` (src/fight.cpp:301), `mob_hit` (src/fight.cpp:354)
- `one_hit` calls `HitChance`, `SpellTarget` (3 definitions), `act` (7 definitions), `at`, `calculate`, `check_enum_bit`, `check_improve`, `damage`, `dice` (2 definitions), `find_affect`, `get_damroll`, `get_eq_char` and 17 more
- `Char::get_skill` is defined at src/Char.cpp:213-297 (85 lines): `int Char::get_skill(int skill_number) const`
- Called from `show_char_to_char_1` (src/act_info.cpp:242), `do_peek` (src/act_info.cpp:284), `do_lore` (src/act_info.cpp:701), `do_pick` (src/act_move.cpp:642), `do_sneak` (src/act_move.cpp:893), `do_recall` (src/act_move.cpp:936), `do_recite` (src/act_obj.cpp:1542), `do_brandish` (src/act_obj.cpp:1587), `do_zap` (src/act_obj.cpp:1659), `do_steal` (src/act_obj.cpp:1738), `do_buy` (src/act_obj.cpp:1831), `do_sell` (src/act_obj.cpp:2020), `do_throw` (src/act_obj.cpp:2113), `Char::can_see` (src/Char.cpp:131), `mob_tail` (src/fight.cpp:252), `mob_crush` (src/fight.cpp:271), `multi_hit` (src/fight.cpp:301), `mob_hit` (src/fight.cpp:354), `one_hit` (src/fight.cpp:475), `damage` (src/fight.cpp:651), `check_parry` (src/fight.cpp:1135), `check_shield_block` (src/fight.cpp:1158), `check_dodge` (src/fight.cpp:1182), `do_berserk` (src/fight.cpp:1670), `do_bash` (src/fight.cpp:1754), `do_dirt` (src/fight.cpp:1855), `do_trip` (src/fight.cpp:1974), `do_backstab` (src/fight.cpp:2161), `do_rescue` (src/fight.cpp:2266), `do_headbutt` (src/fight.cpp:2333), `do_sharpen` (src/fight.cpp:2401), `do_kick` (src/fight.cpp:2436), `do_disarm` (src/fight.cpp:2475), `HitChance::to_hit_armour_class` (src/HitChance.cpp:62), `Learning::chance_of_learning` (src/Learning.cpp:61), `try_create_bomb` (src/magic.cpp:271), `try_create_scroll` (src/magic.cpp:364), `try_create_potion` (src/magic.cpp:427), `do_cast` (src/magic.cpp:586), `do_ride` (src/ride.cpp:79), `do_dismount` (src/ride.cpp:110), `hit_gain` (src/update.cpp:314), `mana_gain` (src/update.cpp:369)
- `get_skill` calls `bug` (2 definitions), `check_enum_bit`, `get_skill_level`, `is_aff_berserk`, `is_affected_by`, `is_pc`, `is_thief`, `is_warrior`, `logger` (2 definitions)
- `check_improve` is defined at src/skills.cpp:473-480 (8 lines): `void check_improve(Char *ch, const int skill_num, const bool success, const int multiplier)`
- Called from `show_char_to_char_1` (src/act_info.cpp:242), `do_peek` (src/act_info.cpp:284), `do_lore` (src/act_info.cpp:701), `do_pick` (src/act_move.cpp:642), `do_sneak` (src/act_move.cpp:893), `do_hide` (src/act_move.cpp:909), `do_recall` (src/act_move.cpp:936), `do_recite` (src/act_obj.cpp:1542), `do_brandish` (src/act_obj.cpp:1587), `do_zap` (src/act_obj.cpp:1659), `do_steal` (src/act_obj.cpp:1738), `do_buy` (src/act_obj.cpp:1831), `do_sell` (src/act_obj.cpp:2020), `do_throw` (src/act_obj.cpp:2113), `multi_hit` (src/fight.cpp:301), `one_hit` (src/fight.cpp:475), `damage` (src/fight.cpp:651), `check_parry` (src/fight.cpp:1135), `check_shield_block` (src/fight.cpp:1158), `check_dodge` (src/fight.cpp:1182), `do_berserk` (src/fight.cpp:1670), `do_bash` (src/fight.cpp:1754), `do_dirt` (src/fight.cpp:1855), `do_trip` (src/fight.cpp:1974), `do_backstab` (src/fight.cpp:2161), `do_rescue` (src/fight.cpp:2266), `do_headbutt` (src/fight.cpp:2333), `do_sharpen` (src/fight.cpp:2401), `do_kick` (src/fight.cpp:2436), `do_disarm` (src/fight.cpp:2475), `try_create_bomb` (src/magic.cpp:271), `try_create_scroll` (src/magic.cpp:364), `try_create_potion` (src/magic.cpp:427), `do_cast` (src/magic.cpp:586), `fallen_off_mount` (src/ride.cpp:62), `hit_gain` (src/update.cpp:314), `mana_gain` (src/update.cpp:369)
- `check_improve` calls `Learning`, `apply_skill_points`, `experience_reward`, `gain_exp`, `gainable_points`, `global_rng`, `has_learned`, `learning_message`, `send_line` (2 definitions)
- `src/fight.cpp`: 2572 lines, 50 functions
- `src/Char.cpp`: 647 lines, 115 functions
- `src/skills.cpp`: 680 lines, 27 functions

**To decide**

- [ ] Is the change local to these functions, or does the fix belong in a shared helper their callers use too?
- [ ] Does every caller (including automatic ones) still get the behaviour it expects?

## 3. Design patterns

- In `one_hit`: act() x8 (either)
- Across src/: act() 788, std::string_view 628, ArgParser 403, matches()/matches_start() 290, range-for over contents 271, fmt::format 211, sprintf/strcpy/strcat 19, '\0' terminator checks 13, char buffers 10

**To decide**

- [ ] Which existing idiom does the change follow, and does it leave the function more consistent?
- [ ] Is there a helper already (in the same file or a header) that does what the change needs?

## 4. Technical debt

- `one_hit` is 145 lines long (src/ median 7).
- `get_skill` is 85 lines long (src/ median 7).

**To decide**

- [ ] Are the other places with the same pattern the same bug, and do they belong in this change?
- [ ] What debt does the change pay down while it's here, and what does it deliberately leave?
- [ ] Does the change add any (a special case, a duplicated check, a new legacy idiom)?

## 5. Gameplay

- Messages `one_hit` can show: "In your confused state, you attack yourself!"; "$n stumbles and in a confused state, hits $r."; "Sunlight glints off your sharpened blade!"; "Sunlight glints off $n's sharpened blade!"; "Sunlight glints off $n's sharpened blade!"; "With a blood curdling scream you leap forward swinging\n\ryour weapon in a great arc."; "$n screams and leaps forwards swinging $s weapon in a great arc."; "$n screams and leaps towards you swinging $s weapon in a great arc."
- Messages `get_skill` can show: "Bad sn {} in get_skill."
- Balance numbers Explorer models from these files: none (the change is behaviour, not balance; Explorer's predictions shouldn't move)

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

- `src/test/BansTest.cpp`: includes Char.hpp
- `src/test/CharTest.cpp`: mentions get_skill, named after Char.cpp, includes Char.hpp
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
- No unit test calls `one_hit`.
- No unit test calls `check_improve`.

**To decide**

- [ ] Which unit test pins the fixed behaviour (a test that fails before the change)?
- [ ] Which Sim trial or scenario shows it from a player's side, and should a new one be added?

## 8. History

- `one_hit` (145 lines) comes from 26 commits; the most: `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (75 lines); `3152dd6` (2021-06-10, snellers): Refactoring damage(), one_hit(), multi_hit() and dam_message() to use a variant (11 lines); `5216c9f` (2020-08-12, Matt Godbolt): act() refactor: introduce a strong type for "To" (5 lines); `fff7494` (2022-07-04, snellers): * Extract the to hit calculations into HitChance class and add tests. (5 lines)
- `get_skill` (85 lines) comes from 11 commits; the most: `a484ae5` (2020-08-19, Matt Godbolt): Work in progress on moving functionality into CHAR_DATA (45 lines); `23b6b71` (2021-06-20, snellers): Eliminate get_skill_learned() func... (9 lines); `8908bd6` (2020-09-28, snellers): - NPC combat tuning (#216): (6 lines); `c178613` (2021-07-04, snellers): merc.h cleanup: replace UMIN & UMAX with std min/max. Add a sh_int custom literal. (6 lines)
- `check_improve` (8 lines) comes from 2 commits; the most: `acc726c` (2021-12-17, snellers): Refactor check_improve() into a Learning class and test it. (6 lines); `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (2 lines)
- Debug builds add `-fno-omit-frame-pointer -fsanitize=leak -fsanitize=address -fsanitize=undefined`
- Release builds add `-O2 -DNDEBUG -Wno-error=array-bounds`
- Upstream PR [#322](https://github.com/mattgodbolt/xania/pull/322) (merged): Mob tail and crush attacks (mentions `get_skill`)
- Upstream PR [#315](https://github.com/mattgodbolt/xania/pull/315) (merged): Headbutt: blind only by the level-adjusted roll, and let mobs use it (mentions `get_skill`)
- Upstream issue [#314](https://github.com/mattgodbolt/xania/issues/314) (closed): Headbutt: mobs never use it, and its blinding roll does nothing for a victim who can see (mentions `get_skill`)
- Upstream PR [#311](https://github.com/mattgodbolt/xania/pull/311) (merged): Vampiric weapons drain 5% of each weapon hit, with a message (mentions `one_hit`)
- Upstream PR [#309](https://github.com/mattgodbolt/xania/pull/309) (merged): extract_char: clear ch->desc as well as the descriptor's character (mentions `get_skill`)
- Upstream issue [#258](https://github.com/mattgodbolt/xania/issues/258) (closed): implement do_crush() and do_tail() (mentions `get_skill`)
- Upstream issue [#257](https://github.com/mattgodbolt/xania/issues/257) (open): Some melee skills should be dodgeable/parryable/shield blockable? (mentions `one_hit`)

**To decide**

- [ ] When did the behaviour start, and why did nobody notice until now?
- [ ] Did a toolchain change (compiler, flags, sanitizers) make it show, or change how it shows?
- [ ] Has upstream seen or tried this before, and does the change fit what was decided then?

## Gate plan

What `prototype` runs on the fork before this can ship:

- Builds: Debug (ASan, UBSan, LSan, libstdc++ assertions), Release (-O2)
- Unit tests: `src/test/BansTest.cpp`, `src/test/CharTest.cpp`, `src/test/DamageMessagesTest.cpp`, `src/test/DamageToleranceTest.cpp`, `src/test/DescriptorTest.cpp`, `src/test/ExtractCharTest.cpp`, `src/test/GetTest.cpp`, `src/test/InjuredPartTest.cpp`, `src/test/InterpreterImplTest.cpp`, `src/test/LearningTest.cpp`, `src/test/MobAttacksTest.cpp`, `src/test/NoteTest.cpp`, `src/test/PcNutritionTest.cpp`, `src/test/PositionTest.cpp`, `src/test/PracticeTabulatorTest.cpp`, `src/test/PromptFormatTest.cpp`, `src/test/PronounsTest.cpp`, `src/test/SkillsTabulatorTest.cpp`, `src/test/SocialsTest.cpp`, `src/test/TitlesTest.cpp`, `src/test/VampiricDrainTest.cpp`, `src/test/act_obj_test.cpp`, `src/test/save_test.cpp`
- Sim: `smoke`: the game still boots and a player can log in
- Sim: `hunt --minutes 5`: fights and what runs after a kill (autoloot) reach it
