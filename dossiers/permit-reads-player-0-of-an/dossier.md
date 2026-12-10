# permit '' reads player[0] of an empty name: debug builds abort

Xania ec8e7644d1 · 2026-12-10 10:21

<details><summary>The idea as given</summary>

permit '' reads player[0] of an empty name: debug builds abort

</details>

## Focus

- `do_permit` (src/act_wiz.cpp:86, 26 lines): named with --symbol
- Commands: `permit`

## 1. Explorer insights

- No Explorer bug check, assessment or recommendation touches the focus.

**To decide**

- [ ] No Explorer code check covers this. Should one be added for the faulty pattern, so other places with it show up and the fix shows as `fixed`?

## 2. Architecture

- `do_permit` is defined at src/act_wiz.cpp:86-111 (26 lines): `void do_permit(Char *ch, ArgParser args)`
- `do_permit` handles the command(s) `permit` (minimum position Dead, src/InterpreterImpl.cpp:314)
- `do_permit` calls `empty` (3 definitions), `get_char_room`, `is_npc`, `remove_extra`, `send_line` (2 definitions), `set_extra`, `shift`
- `src/act_wiz.cpp`: 2664 lines, 79 functions

**To decide**

- [ ] Is the change local to these functions, or does the fix belong in a shared helper their callers use too?
- [ ] Does every caller (including automatic ones) still get the behaviour it expects?

## 3. Design patterns

- In `do_permit`: ArgParser x1 (modern)
- 140 other functions share the signature `(Char *ch, ArgParser args)`; in the same file: `do_advance`, `do_at`, `do_awaken`, `do_clone`, `do_coma`, `do_deny`, `do_disconnect`, `do_force` and 41 more
- Across src/: act() 788, std::string_view 628, ArgParser 403, matches()/matches_start() 290, range-for over contents 271, fmt::format 211, sprintf/strcpy/strcat 19, '\0' terminator checks 13, char buffers 10

**To decide**

- [ ] Which existing idiom does the change follow, and does it leave the function more consistent?
- [ ] Is there a helper already (in the same file or a header) that does what the change needs?

## 4. Technical debt

- `do_permit` indexes string_views like C strings (reading past the end when the view is that long, and never seeing a terminator): `player[0]` at src/act_wiz.cpp:95, `player[0]` at src/act_wiz.cpp:98
- TODO at src/act_wiz.cpp:729: #260 support Light objects.
- TODO at src/act_wiz.cpp:1940: this could be rewritten to be less procedural.
- Nowhere else in src/ indexes a string_view this way: fixing the focus clears the pattern.

**To decide**

- [ ] Are the other places with the same pattern the same bug, and do they belong in this change?
- [ ] What debt does the change pay down while it's here, and what does it deliberately leave?
- [ ] Does the change add any (a special case, a duplicated check, a new legacy idiom)?

## 5. Gameplay

- Players reach this with `permit` (from position Dead up).
- Messages `do_permit` can show: "Permit whom?"; "To grant or remove the permit flag, the intended player must be in the same room as you."; "PERMIT flag {} for {}."
- Balance numbers Explorer models from these files: none (the change is behaviour, not balance; Explorer's predictions shouldn't move)

**To decide**

- [ ] What does a player notice before and after (messages, what they get, what's refused)?
- [ ] Can a careless or abusive player use the change (or the old behaviour) to their advantage?
- [ ] Does it change balance for any class, race or level range? If so, which Explorer numbers?

## 6. Documentation

- Help `ALLOW BAN PERMBAN PERMIT` (area/Help.are:1206, level 98): Syntax: 

**To decide**

- [ ] Does any help entry describe the behaviour being changed, and does it need rewording?
- [ ] Does the change need a note anywhere else (README, release notes, an issue comment)?

## 7. Test coverage

> Sim's lore database isn't there, so Sim's findings weren't checked.

- No unit test file for `src/act_wiz.cpp`.
- No unit test calls `do_permit`.
- Sim `scenarios/test_live_bugs.py` sends `permit`

**To decide**

- [ ] Which unit test pins the fixed behaviour (a test that fails before the change)?
- [ ] Which Sim trial or scenario shows it from a player's side, and should a new one be added?

## 8. History

- `player` is declared at src/act_wiz.cpp:94, a line last changed in `ec16adb` (2021-11-28, snellers): Upgrade do_permit() to use ArgParser.
- `player[0]` at src/act_wiz.cpp:95 was last changed in `ec16adb` (2021-11-28, snellers): Upgrade do_permit() to use ArgParser.
- `player[0]` at src/act_wiz.cpp:98 was last changed in `ec16adb` (2021-11-28, snellers): Upgrade do_permit() to use ArgParser.
- The conversion to string_view (or ArgParser): `ec16adb` (2021-11-28, snellers): Upgrade do_permit() to use ArgParser.. The indexing above has been on a view, with no terminator, since then
- `do_permit` (26 lines) comes from 4 commits; the most: `ec16adb` (2021-11-28, snellers): Upgrade do_permit() to use ArgParser. (15 lines); `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (7 lines); `4762b0a` (2020-08-23, Matt Godbolt): Inline IS_NPC (2 lines); `209210a` (2021-11-06, snellers): Macro death: convert EXTRA_ flag defines to a CharExtraFlag enum. Rephrase (2 lines)
- Since ec16adb (2021-11-28), 26 commits changed the compiler or its flags; the latest: `7bd8c82` (2026-10-31, snellers): github action upgrade to Ubuntu 26.04 and g++-15; `82823ff` (2026-10-31, snellers): General tooling upgrades, largely for Ubuntu 26.04.1 compatibility conda 26.9.4-0 conan 2.33.0 cmake >= 3.31 g++-15 default, g++-13 fallback Compiles on ubunt 26.04.1; `425fd97` (2025-04-07, snellers): Docker: ubuntu 24 is the default these days. Install clang 19. Stop trying to install awscli as it's not in the ubuntu apt sources now. The session doesn't start tmux by default. [skip ci]; `e5483b6` (2025-03-28, snellers): Update g++ versions in README. Retire the g++ 10/11 toolchains.; `55c9b1b` (2025-03-28, snellers): github: upgrade to ubuntu 24 and use g++-13
- Debug builds add `-fno-omit-frame-pointer -fsanitize=leak -fsanitize=address -fsanitize=undefined`
- Release builds add `-O2 -DNDEBUG -Wno-error=array-bounds`
- No upstream issue or PR on mattgodbolt/xania mentions `do_permit`.

**To decide**

- [ ] When did the behaviour start, and why did nobody notice until now?
- [ ] Did a toolchain change (compiler, flags, sanitizers) make it show, or change how it shows?
- [ ] Has upstream seen or tried this before, and does the change fit what was decided then?

## Gate plan

What `prototype` runs on the fork before this can ship:

- Builds: Debug (ASan, UBSan, LSan, libstdc++ assertions), Release (-O2)
- Unit tests: the whole suite
- Sim: `smoke`: the game still boots and a player can log in
- Sim: `pytest scenarios/test_live_bugs.py`: it sends the commands involved
