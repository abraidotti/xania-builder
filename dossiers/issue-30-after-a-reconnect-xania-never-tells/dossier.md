# After a reconnect, xania never tells doorman the player is logged in, so a reboot sends them to the login screen (#30)

[#30](https://github.com/abraidotti/xania/issues/30) · Xania ec8e7644d1 · 2026-12-10 22:04

<details><summary>The idea as given</summary>

## Summary

Doorman logs a player back in after xania reboots only if xania has told it, with `PACKET_AUTHORIZED`, which
character the connection plays. Xania sends that packet from one place: the MOTD step of the lobby (`nanny`,
`DescriptorState::ReadMotd`). A player who logs in to take over their link-dead character goes through
`MudImpl::check_reconnect` instead ("Reconnecting."), which skips the MOTD, so doorman never learns their name. On
the next `reboot`, doorman sends that connection to the new xania as a brand-new one (`PACKET_CONNECT`, not
`PACKET_RECONNECT`), and the player gets the login screen while everyone else is logged straight back in.

The same path is taken when a player still connected elsewhere answers Y to "Do you wish to connect anyway". Impact:
an annoyance, not a crash; any player who has ever reconnected in a session is logged out by the next reboot. Present at
ec8e764 (upstream main, 2026-12-09); the packet has only ever been sent from the MOTD step (since the initial
import, 33a9553).

## How to reproduce

Any build (it's lobby logic, not memory). On a MUD started with `make start` or Sim's test MUD:

1. Log in as A (an existing, saved character) and as B (the control), on two connections.
2. Drop A's connection without quitting (close the client): "A has lost their link."
3. Connect again and log in as A: "Reconnecting."
4. As an immortal, `reboot`. Xania exits; doorman keeps every connection open. Start xania again on its own,
   with doorman still running (`. mud-settings-dev.sh; install/bin/xania`, as `start-mud.sh` does; Sim's test MUD
   has `TestMud.relaunch_xania`).
5. When doorman reconnects (it retries every 10 s), B sees the password and MOTD screens go by on its own and
   xania's log says `Incoming reconnection on channel N for B.`; A sees "State thy name and enter the realm of
   Xania:" and the log says `Incoming connection on channel M.`

Reproduced 2 runs out of 2 on ec8e764 (a Debug build in WSL): once with a scratch script and once with the Sim check
below, each with B logged back in and A sent to the login screen. Doorman's own log shows the cause: "Successfully
authorized A" for A's first login, and nothing after the reconnect. Deterministic: no timing is involved beyond
waiting for doorman's retry. Not tried: the "connect anyway" route (same `check_reconnect` call, read from the code
only) and a Release build.

Sim known-bug check: `test_reboot_sends_a_reconnected_player_to_the_login_screen` in
`xania-sim/scenarios/test_live_bugs.py` (on its way), with the control B in the same reboot.

## Faulty lines

| File:line | Code | Problem |
|---|---|---|
| src/MudImpl.cpp:971-982 | `char_list.emplace_back(d->proceed_from_lobby());` then `p.type = PACKET_AUTHORIZED; ... send_to_doorman(&p, ch->name.c_str());` | the only place doorman is told; reached only through the MOTD |
| src/MudImpl.cpp:1090-1100 | `d->reconnect_from_lobby(ch); ch->send_line("Reconnecting."); ... return true;` | puts the player back in the world without telling doorman |
| src/doorman/Channel.cpp:116-127 | `if (!auth_char_name_.empty()) { ... PACKET_RECONNECT ... } else { ... mud_.send_connect(*this); }` | with no name stored, the connection is sent as a new one after a reboot (working as designed) |

## Suggested fix

Send `PACKET_AUTHORIZED` whenever a connection leaves the lobby for play: from `Descriptor::proceed_from_lobby()`
(the MOTD route) and `Descriptor::reconnect_from_lobby()` (the reconnect route), through one private helper, and drop
the block from `nanny`. Every route into the game then tells doorman, including any added later.

Tests: `src/test/DescriptorTest.cpp` already builds a `Descriptor` on `MockMud`, whose `send_to_doorman` is mocked; a
test that both lobby exits send `PACKET_AUTHORIZED` with the descriptor's channel and the character's name fails on
the base for the reconnect route. Plus the Sim check above.

## How this was found

Reported upstream by Matt Godbolt as mattgodbolt/xania#178, with the repro steps. Reproduced live on ec8e764 with
a control player in the same reboot, and traced through doorman's log and the code.

</details>

## Focus

- `MudImpl::check_reconnect` (src/MudImpl.cpp:1090, 11 lines): named with --symbol
- `Descriptor::reconnect_from_lobby` (src/Descriptor.cpp:309, 9 lines): named with --symbol
- `MudImpl::nanny` (src/MudImpl.cpp:603, 444 lines): src/MudImpl.cpp:971 is in it
- `Channel::send_connect_packet` (src/doorman/Channel.cpp:106, 25 lines): src/doorman/Channel.cpp:116 is in it
- `Descriptor::proceed_from_lobby` (src/Descriptor.cpp:319, 4 lines): named in the idea
- `MudImpl::send_to_doorman` (src/MudImpl.cpp:95, 20 lines): named in the idea
- Commands: `reboot`

## 1. Explorer insights

- Bug check `code.lobby-empty-reply` (fixed, crash): An empty reply at a login prompt crashes debug builds. mentions `nanny`

**To decide**

- [ ] The fix should turn the code check above to `fixed` (it matches the faulty pattern). Does it, and are there other occurrences to fix at the same time?

## 2. Architecture

- `MudImpl::check_reconnect` is defined at src/MudImpl.cpp:1090-1100 (11 lines): `bool MudImpl::check_reconnect(Descriptor *d)`
- Called from `MudImpl::nanny` (src/MudImpl.cpp:603)
- `check_reconnect` calls `act` (7 definitions), `character` (3 definitions), `find_link_dead_player_by_name`, `format` (8 definitions), `get_trust`, `host` (2 definitions), `is_prowlinvis`, `is_wizinvis`, `log_new`, `reconnect_from_lobby`, `send_line` (2 definitions)
- `Descriptor::reconnect_from_lobby` is defined at src/Descriptor.cpp:309-317 (9 lines): `void Descriptor::reconnect_from_lobby(Char *existing_char) noexcept`
- Called from `MudImpl::check_reconnect` (src/MudImpl.cpp:1090)
- `reconnect_from_lobby` calls `character` (3 definitions), `reset`, `state` (2 definitions)
- `MudImpl::nanny` is defined at src/MudImpl.cpp:603-1046 (444 lines): `void MudImpl::nanny(Descriptor *d, std::string_view argument)`
- Called from `MudImpl::game_loop` (src/MudImpl.cpp:180), `MudImpl::handle_doorman_packet` (src/MudImpl.cpp:483)
- `nanny` calls `ArgParser` (3 definitions), `act` (7 definitions), `all` (2 definitions), `announce`, `bug` (2 definitions), `by_name`, `channel`, `char_to_room`, `character` (3 definitions), `check_ban` (2 definitions), `check_enum_bit`, `check_playing` and 61 more
- `nanny` reaches persisted or shared state: inventory
- `Channel::send_connect_packet` is defined at src/doorman/Channel.cpp:106-130 (25 lines): `void Channel::send_connect_packet()`
- Called from `Channel::Channel` (src/doorman/Channel.cpp:56), `Xania::handle_init` (src/doorman/Xania.cpp:164)
- `send_connect_packet` calls `connected`, `empty` (3 definitions), `id`, `is_open`, `send_connect`, `send_info_packet`, `send_to_mud`, `size` (2 definitions)
- `Descriptor::proceed_from_lobby` is defined at src/Descriptor.cpp:319-322 (4 lines): `std::unique_ptr<Char> Descriptor::proceed_from_lobby() noexcept`
- Called from `MudImpl::nanny` (src/MudImpl.cpp:603)
- `proceed_from_lobby` calls `state` (2 definitions)
- `MudImpl::send_to_doorman` is defined at src/MudImpl.cpp:95-114 (20 lines): `bool MudImpl::send_to_doorman(const Packet *p, const void *extra) const`
- Called from `Descriptor::write_direct` (src/Descriptor.cpp:97), `Descriptor::close` (src/Descriptor.cpp:216), `MudImpl::set_echo_state` (src/MudImpl.cpp:361), `MudImpl::send_go_ahead` (src/MudImpl.cpp:369), `MudImpl::doorman_init` (src/MudImpl.cpp:470), `MudImpl::nanny` (src/MudImpl.cpp:603)
- `send_to_doorman` calls `bug` (2 definitions), `is_open`, `write` (5 definitions), `write_many`
- `src/MudImpl.cpp`: 1114 lines, 44 functions
- `src/Descriptor.cpp`: 323 lines, 26 functions
- `src/doorman/Channel.cpp`: 190 lines, 17 functions

**To decide**

- [ ] Is the change local to these functions, or does the fix belong in a shared helper their callers use too?
- [ ] Does every caller (including automatic ones) still get the behaviour it expects?

## 3. Design patterns

- In `check_reconnect`: fmt::format x1 (modern), act() x1 (either)
- In `nanny`: ArgParser x3 (modern), std::string_view x1 (modern), fmt::format x5 (modern), matches()/matches_start() x4 (modern), range-for over contents x1 (modern), act() x2 (either), '\0' terminator checks x1 (legacy)
- `nanny` mixes modern (ArgParser, std::string_view, fmt::format, matches()/matches_start(), range-for over contents) and legacy ('\0' terminator checks) idioms: the modern ones already in the function are the pattern to follow.
- Across src/: act() 788, std::string_view 628, ArgParser 403, matches()/matches_start() 290, range-for over contents 271, fmt::format 211, sprintf/strcpy/strcat 19, '\0' terminator checks 13, char buffers 10

**To decide**

- [ ] Which existing idiom does the change follow, and does it leave the function more consistent?
- [ ] Is there a helper already (in the same file or a header) that does what the change needs?

## 4. Technical debt

- `nanny` is 444 lines long (src/ median 7).
- Legacy idioms in `nanny`: '\0' terminator checks
- TODO at src/MudImpl.cpp:28: remove this
- TODO at src/MudImpl.cpp:44: move these?
- TODO at src/MudImpl.cpp:57: Move into a Universe class
- TODO at src/MudImpl.cpp:96: do something rather than return here if there's a failure
- TODO at src/MudImpl.cpp:456: remove global
- TODO at src/MudImpl.cpp:668: crypt can return null if if fails (e.g. password is truncated).
- TODO at src/doorman/Channel.cpp:168: (#71): we lie and say we wordwrap at this length... perhaps we should?

**To decide**

- [ ] Are the other places with the same pattern the same bug, and do they belong in this change?
- [ ] What debt does the change pay down while it's here, and what does it deliberately leave?
- [ ] Does the change add any (a special case, a duplicated check, a new legacy idiom)?

## 5. Gameplay

- Players reach this with `reboot` (from position Dead up).
- Messages `check_reconnect` can show: "$n has reconnected."; "{}@{} reconnected."
- Messages `nanny` can show: "Nanny: bad d->state() {}."; "Illegal name, try another.\n\rName: "; "Denying access to {}@{}."; "You are denied access.\n\r"; "The game is wizlocked.  Try again later - a reboot may be imminent.\n\r"; "Password: "; "The game is newlocked.  Try again later - a reboot may be imminent.\n\r"; "Your site has been banned.\n\r"; "Did I hear that right - '{}' (Y/N)? "; "Our survey said <Crude buzzer noise>.\n\rWrong password.\n\r" (+49)
- Messages `send_connect_packet` can show: "Attempt to send connect packet for already-connected channel"; "Sent reconnect packet to MUD for {}"; "Sent connect packet to MUD"
- Messages `send_to_doorman` can show: "MUD tried to send a doorman packet with payload size {} > {}! Dropping!"; "Unable to write to doorman: {}"
- Balance numbers Explorer models from these files: none (the change is behaviour, not balance; Explorer's predictions shouldn't move)

**To decide**

- [ ] What does a player notice before and after (messages, what they get, what's refused)?
- [ ] Can a careless or abusive player use the change (or the old behaviour) to their advantage?
- [ ] Does it change balance for any class, race or level range? If so, which Explorer numbers?

## 6. Documentation

- Help `REBOOT SHUTDOWN` (area/Help.are:1243, level 99): Syntax: reboot
- `README.md` mentions `reboot`

**To decide**

- [ ] Does any help entry describe the behaviour being changed, and does it need rewording?
- [ ] Does the change need a note anywhere else (README, release notes, an issue comment)?

## 7. Test coverage

- `src/apps/test/pfutest.cpp`: includes MudImpl.hpp
- `src/test/DescriptorTest.cpp`: mentions reconnect_from_lobby, mentions proceed_from_lobby, named after Descriptor.cpp, includes Descriptor.hpp
- `src/test/ExtractCharTest.cpp`: includes Descriptor.hpp
- `src/test/GetTest.cpp`: includes Descriptor.hpp
- `src/test/MProgTest.cpp`: includes Descriptor.hpp
- `src/test/MockMud.hpp`: mentions send_to_doorman
- `src/test/save_test.cpp`: includes MudImpl.hpp
- No unit test calls `check_reconnect`.
- No unit test calls `nanny`.
- No unit test calls `send_connect_packet`.
- Sim finding `crash:SIGABRT:MudImpl.cpp:MudImpl::nanny` [known, seen 5x]: xania crashed (SIGABRT, failed assertion) in MudImpl::nanny (MudImpl.cpp) (https://github.com/abraidotti/xania/issues/3)

**To decide**

- [ ] Which unit test pins the fixed behaviour (a test that fails before the change)?
- [ ] Which Sim trial or scenario shows it from a player's side, and should a new one be added?

## 8. History

- `check_reconnect` (11 lines) comes from 9 commits; the most: `67c49c7` (2020-08-04, Phil Norman): s/FALSE/false/g;s/TRUE/true/g (2 lines); `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (2 lines); `687f6ce` (2025-05-11, snellers): Step 2 of the next big refactoring project. (1 lines); `bd4bc16` (2023-08-28, snellers): Refactor check_reconnect() to use ranges and Char.is_link_dead_pc(). (1 lines)
- `reconnect_from_lobby` (9 lines) comes from 2 commits; the most: `794d45b` (2023-09-04, snellers): - char_list takes ownership of all Chars. Replace all remaining naked new/delete! (8 lines); `f9fc9b0` (2025-04-12, snellers): - Rename Char.timer to Char.idle_timer_ticks to reflect it's meaning. (1 lines)
- `nanny` (444 lines) comes from 56 commits; the most: `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (178 lines); `03e4dc4` (2021-12-05, snellers): nanny() lobby func upgraded to use string_view....(#263) (42 lines); `e4a77fe` (2020-08-08, Matt Godbolt): Replace free function with call to d->write() throughout (28 lines); `f2c8558` (2022-04-03, snellers): Char creation lobby is colourized to improve usability (detect ansi early). (20 lines)
- `send_connect_packet` (25 lines) comes from 2 commits; the most: `0df3453` (2020-08-02, Matt Godbolt): Doorman rewrite (#54) (23 lines); `b9e5c39` (2022-03-19, snellers): Doorman PACKET_RECONNECT message should no longer be null terminated (2 lines)
- `proceed_from_lobby` (4 lines) comes from 1 commits; the most: `794d45b` (2023-09-04, snellers): - char_list takes ownership of all Chars. Replace all remaining naked new/delete! (4 lines)
- `send_to_doorman` (20 lines) comes from 8 commits; the most: `687f6ce` (2025-05-11, snellers): Step 2 of the next big refactoring project. (5 lines); `67c49c7` (2020-08-04, Phil Norman): s/FALSE/false/g;s/TRUE/true/g (4 lines); `e164685` (2020-08-13, Matt Godbolt): Clean up and use the shared FD code for some of the xania->doorman side of things (4 lines); `37cc9c6` (2025-05-15, snellers): Step 7: stop using unique_ptr to the new Mud members. (2 lines)
- Debug builds add `-fno-omit-frame-pointer -fsanitize=leak -fsanitize=address -fsanitize=undefined`
- Release builds add `-O2 -DNDEBUG -Wno-error=array-bounds`
- Upstream issue [#129](https://github.com/mattgodbolt/xania/issues/129) (closed): Splat in reconnect (mentions `check_reconnect`)

**To decide**

- [ ] When did the behaviour start, and why did nobody notice until now?
- [ ] Did a toolchain change (compiler, flags, sanitizers) make it show, or change how it shows?
- [ ] Has upstream seen or tried this before, and does the change fit what was decided then?

## Gate plan

What `prototype` runs on the fork before this can ship:

- Builds: Debug (ASan, UBSan, LSan, libstdc++ assertions), Release (-O2)
- Unit tests: `src/apps/test/pfutest.cpp`, `src/test/DescriptorTest.cpp`, `src/test/ExtractCharTest.cpp`, `src/test/GetTest.cpp`, `src/test/MProgTest.cpp`, `src/test/MockMud.hpp`, `src/test/save_test.cpp`
- Sim: `smoke`: the game still boots and a player can log in
- Sim: `churn --minutes 5`: logins and quits reach it (lifetime bugs show here)
- Regression: Sim finding `crash:SIGABRT:MudImpl.cpp:MudImpl::nanny` should stop reproducing (https://github.com/abraidotti/xania/issues/3)
