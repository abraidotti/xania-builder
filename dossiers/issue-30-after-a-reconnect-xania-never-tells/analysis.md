# Analysis: after a reconnect, xania never tells doorman the player is logged in (#30)

Written by whoever made the change (here, Claude Code working from the dossier), answering the dossier's questions.
The facts it cites are in [dossier.md](dossier.md); the proof is in [gate.md](gate.md).

## In one paragraph

Doorman keeps every player's connection open while xania reboots, and when xania is back it logs each player in
again, but only those xania has named to it with `PACKET_AUTHORIZED`. Xania sent that packet from one place, the
MOTD step at the end of the lobby. A player who logs in to take over their link-dead character ("Reconnecting.")
leaves the lobby through `check_reconnect` instead and never sees the MOTD, so doorman never learns who they are,
and the next reboot sends them to the login screen while everyone else is logged straight back in
(mattgodbolt/xania#178). The fix sends the packet from `Descriptor`, on both ways out of the lobby:
`proceed_from_lobby()` and `reconnect_from_lobby()`.

## How to reproduce

On ec8e764, in a Debug build in WSL (any build should do: it is lobby logic, not memory). Log in as A (a saved
character) and B (the control). Drop A's connection without quitting, connect again and log in as A: "Reconnecting.".
As an immortal, `reboot`, then start xania again with doorman still running (`. mud-settings-dev.sh;
install/bin/xania`). When doorman reconnects (it retries every 10 s), B is logged back in (xania's log: `Incoming
reconnection on channel N for B.`) and A sees "State thy name and enter the realm of Xania:" (`Incoming connection on
channel M.`). Reproduced 4 runs out of 4 on the base (a scratch script, the Sim check on its own, and the
Sim check in each of the gate's two runs); deterministic, with no timing involved beyond doorman's retry. Not tried: the "Do you wish to connect
anyway" route, which reaches the same `check_reconnect` (read from the code only), and a Release build outside the
gate.

## Root cause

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

and the block in `nanny`'s `ReadMotd` step goes. The packet is the same as before (type, channel, the name without a
terminating NUL); only where it is sent from changes. `send_to_doorman` catches its own write errors and returns
false, as `Descriptor::write_direct` and `Descriptor::close` already rely on, so the two functions stay `noexcept`.

### Alternatives considered

- **Send it from `check_reconnect` too, through a helper in `MudImpl`.** The smallest diff, but it leaves two call
  sites to keep in step, and `nanny`/`check_reconnect` have no unit tests to pin either. Not chosen.
- **Have doorman remember the name some other way** (from the login text it relays). Doorman doesn't parse the lobby
  and shouldn't start. Not chosen.

## Answers to the dossier's questions

**1. Explorer.** The code check `code.lobby-empty-reply` matched on `nanny` by name; it is a different, already fixed
bug (an empty reply at a lobby prompt) and this change doesn't touch it.

**2. Architecture.** `proceed_from_lobby` is called only from `nanny`'s `ReadMotd` step, and `reconnect_from_lobby`
only from `check_reconnect` (both reached after the password, or after doorman's own `CircumventPassword`), so the
packet is sent at exactly the old point plus the reconnect. Sending it again for a player doorman already knows is
harmless: `Channel::on_auth` just stores the name. No other code sends `PACKET_AUTHORIZED`.

**3. Design patterns.** `Descriptor` already builds and sends its own packets (`write_direct`, `close`) through
`mud_.send_to_doorman`; the helper follows them.

**4. Technical debt.** Pays down a little: the lobby-exit logic was split between `nanny` and `Descriptor`, and the
doorman side of it now lives with the rest. `nanny`'s length and the `send_to_doorman` TODO stay.

**5. Gameplay.** A player who has reconnected to their link-dead character is now logged back in after a reboot like
everyone else, instead of facing the login screen. Nothing else changes: no message, no balance number. Nothing to
abuse: doorman only ever logs a connection back in as the character it last played there, after that character's
password was accepted.

**6. Documentation.** The `REBOOT SHUTDOWN` help entry doesn't describe what players see after a reboot; no change.

**7. Tests.** A new `TEST_CASE("Leaving the lobby tells doorman who is playing")` in `src/test/DescriptorTest.cpp`
records what `Descriptor` sends through `MockMud::send_to_doorman`: proceeding into the world and reconnecting to a
character in the world must each send one `PACKET_AUTHORIZED` with the descriptor's channel and the character's name.
On the base the reconnect section fails (nothing is sent) and so does the proceed section (the packet was sent by
`nanny`, not `Descriptor`). The existing "Descriptor tests" case now allows the call. Sim:
`test_reboot_sends_a_reconnected_player_to_the_login_screen`, a known-bug check with a control player in the same
reboot, which passes on the base and fails on the fix.

**8. History.** Answered under Root cause: the reconnect path never sent the packet, from the initial import on. It
shows only when someone reconnects and the MUD then reboots without closing connections, which is why it has stayed
open since 2020. Upstream #129 ("Splat in reconnect") is a different, closed crash.

## Follow-ups (not in this PR)

- A player logged back in after a reboot still stops at the MOTD's "[Hit return to continue]":
  `handle_doorman_packet`'s `PACKET_RECONNECT` route answers the password and ANSI prompts for them, not the MOTD.
  Whether it should is a separate question.
