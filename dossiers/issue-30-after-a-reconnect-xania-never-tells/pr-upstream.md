Doorman keeps every player's connection open while xania reboots, and when xania is back it logs each player in again, but only those xania has named to it with `PACKET_AUTHORIZED`. Xania sent that packet from one place, the MOTD step at the end of the lobby. A player who logs in to take over their link-dead character ("Reconnecting.") leaves the lobby through `check_reconnect` instead and never sees the MOTD, so doorman never learns who they are, and the next reboot sends them to the login screen while everyone else is logged straight back in (mattgodbolt/xania#178). The fix sends the packet from `Descriptor`, on both ways out of the lobby: `proceed_from_lobby()` and `reconnect_from_lobby()`.

Closes #178.

## How to reproduce

On ec8e764, in a Debug build in WSL (any build should do: it is lobby logic, not memory). Log in as A (a saved character) and B (the control). Drop A's connection without quitting, connect again and log in as A: "Reconnecting.". As an immortal, `reboot`, then start xania again with doorman still running (`. mud-settings-dev.sh; install/bin/xania`). When doorman reconnects (it retries every 10 s), B is logged back in (xania's log: `Incoming reconnection on channel N for B.`) and A sees "State thy name and enter the realm of Xania:" (`Incoming connection on channel M.`). Reproduced 4 runs out of 4 on the base (a scratch script, the Sim check on its own, and the Sim check in each of the gate's two runs); deterministic, with no timing involved beyond doorman's retry. Not tried: the "Do you wish to connect anyway" route, which reaches the same `check_reconnect` (read from the code only), and a Release build outside the gate.

## What was wrong

| When | Commit | What happened |
|---|---|---|
| 2020-07-05 | `33a9553` | *"Initial import of just code, areas, and html"*: `nanny` sends `PACKET_AUTHORIZED` after the MOTD ("Moog: tell doorman we logged in OK"); `check_reconnect` sets the descriptor playing and returns without it. |
| 2020-08-02 | `0df3453` | *"Doorman rewrite (#54)"*: `Channel::send_connect_packet` sends `PACKET_RECONNECT` only for a channel with a stored name, as before. |
| 2020-08-25 | | Matt Godbolt opens mattgodbolt/xania#178 with the repro. |
| 2023-09-04 | `794d45b` | The lobby exits become `Descriptor::proceed_from_lobby()` and `reconnect_from_lobby()`; the packet stays in `nanny`. |

## The fix

```cpp
void Descriptor::reconnect_from_lobby(Char *existing_char) noexcept {
    ...
    existing_char->idle_timer_ticks = 0;
    tell_doorman_logged_in(existing_char->name);
}

std::unique_ptr<Char> Descriptor::proceed_from_lobby() noexcept {
    state(DescriptorState::Playing);
    if (guest_)
        tell_doorman_logged_in(guest_->name);
    return std::move(guest_);
}

void Descriptor::tell_doorman_logged_in(const std::string &name) const noexcept {
    Packet p;
    p.type = PACKET_AUTHORIZED;
    p.channel = channel_;
    p.nExtra = name.size();
    mud_.send_to_doorman(&p, name.c_str());
}
```

and the block in `nanny`'s `ReadMotd` step goes. The packet is the same as before (type, channel, the name without a terminating NUL); only where it is sent from changes. `send_to_doorman` catches its own write errors and returns false, as `Descriptor::write_direct` and `Descriptor::close` already rely on, so the two functions stay `noexcept`.

<details><summary>Alternatives considered</summary>

- **Send it from `check_reconnect` too, through a helper in `MudImpl`.** The smallest diff, but it leaves two call sites to keep in step, and `nanny`/`check_reconnect` have no unit tests to pin either. Not chosen.
- **Have doorman remember the name some other way** (from the login text it relays). Doorman doesn't parse the lobby and shouldn't start. Not chosen.

</details>

## What players will notice

A player who has reconnected to their link-dead character is now logged back in after a reboot like everyone else, instead of facing the login screen. Nothing else changes: no message, no balance number. Nothing to abuse: doorman only ever logs a connection back in as the character it last played there, after that character's password was accepted.

## Verification

Run by Xania Builder's gate, in the same configurations CI uses (Debug, which here means ASan + UBSan + libstdc++ assertions, and Release -O2):

| | Check | Expected | Result |
|---|---|---|---|
| ✅ | clang-format (make check-format, as CI) | no formatting differences | clean |
| ✅ | Debug build of the branch | it compiles (-Werror) | built in 10 s |
| ✅ | Unit tests, Debug, the branch | every test passes | 1262 test cases and sections, all passed |
| ✅ | Release build of the branch | it compiles (-Werror) | built in 7 s |
| ✅ | Unit tests, Release, the branch | every test passes | 1262 test cases and sections, all passed |
| ✅ | Debug build of the base with the branch's tests | it compiles (-Werror) | built in 10 s |
| ✅ | Release build of the base with the branch's tests | it compiles (-Werror) | built in 7 s |
| ✅ | The new tests, before and after the change | each new test fails or aborts on the base in at least one build, and passes on the branch | 1 of 1 new tests pin the fix |
| ✅ | Sim `smoke` on the branch | it runs and finds no crash | no crash in 21 s |
| ✅ | Sim `churn --minutes 3` on the branch | it runs and finds no crash | no crash in 193 s (quits 240, bot errors 0, crashed False) |
| ✅ | Sim `pytest scenarios/test_live_bugs.py -k reboot_sends_a_reconnected` on the base | after the reboot only the control is logged back in; the reconnected player gets the login screen (the known-bug check sees the bug) | pytest exit 0: 1 passed, 4 deselected in 46.66s |
| ✅ | Sim `pytest scenarios/test_live_bugs.py -k reboot_sends_a_reconnected` on the branch | the reconnected player is logged back in too (the known-bug check reports the bug gone and asks to be moved) | pytest exit 1: 1 failed, 4 deselected in 46.81s |
| ➖ | Builder's detectors on the focus, base against branch | no string_view indexed like a C string, and no char put back in a room after a call that may have killed it, is left in the focus | doesn't apply: no detector flags the focus, before or after |

The new tests on the code **before** the change (the branch's tests applied to the base) and after it:

| Test | Before, Debug | Before, Release | After, Debug | After, Release |
|---|---|---|---|---|
| Leaving the lobby tells doorman who is playing | fail | fail | pass | pass |

<sub>g++-15 (Ubuntu 15.2.0-16ubuntu1) 15.2.0; cmake version 4.2.3; Ubuntu 26.04.1 LTS. Base `ec8e7644d1`, branch `4d6d230bd5`.</sub>

The same change went through the fork first, where this repo's own CI (format, Debug and Release build and test) passed: https://github.com/abraidotti/xania/pull/31.

## Not in this PR

- A player logged back in after a reboot still stops at the MOTD's "[Hit return to continue]": `handle_doorman_packet`'s `PACKET_RECONNECT` route answers the password and ANSI prompts for them, not the MOTD. Whether it should is a separate question.

---

**More detail:** the [full write-up](https://abraidotti.github.io/xania-builder/dossiers/issue-30-after-a-reconnect-xania-never-tells/) has the root-cause analysis, every question the research asked and its answer, and the gate's logs. Researched and gated with [Xania Builder](https://github.com/abraidotti/xania-builder); players simulated with [Xania Sim](https://github.com/abraidotti/xania-sim).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
