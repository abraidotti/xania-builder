# Analysis: doorman misreads a doubled IAC (255) inside a telnet subnegotiation (#28)

Written by whoever made the change (here, Claude Code working from the dossier), answering the dossier's questions.
The facts it cites are in [dossier.md](dossier.md); the proof is in [gate.md](gate.md).

## In one paragraph

Telnet sends a 255 data byte as `IAC IAC`, so that it can't be mistaken for the start of a command (RFC 854), and
that holds inside a subnegotiation too (RFC 1073 says so for NAWS, the window size). Doorman's
`TelnetProtocol::on_subcommand` ends a subnegotiation at the first `IAC SE` it finds and decodes the raw bytes before
it, so a doubled 255 is read as two bytes: a window 255 columns wide and 80 rows high arrives as 255x65280
(mattgodbolt/xania#306). Worse, a doubled 255 followed by a 240 data byte looks like `IAC SE`: the subnegotiation ends
early, and the leftover bytes start with a stray `IAC SE` that makes `on_command` throw, which closes the connection.
The fix reads the body byte by byte, turning `IAC IAC` into one 255 and ending only at a real `IAC SE`.

## How to reproduce

Unit tests (any build: `doorman_test` alone, no MUD), each feeding `TelnetProtocol::add_data` the bytes a client
would send. On ec8e764, in a Debug build: `NAWS 0 IAC IAC 0 80 IAC SE` reports `on_terminal_size(255, 65280)`
instead of (255, 80); `NAWS 0 IAC IAC SE 0 IAC SE` reports no size at all, and once the line `hi\n` follows,
`add_data` throws "Unexpected internal state" instead of passing the line on; a terminal type `x IAC IAC y` comes out
as `x\xff\xffy`. Reproduced 1 run out of 1, and deterministic: it is plain parsing, with no timing or memory involved.
Not tried with a real telnet client.

## Root cause

| When | Commit | What happened |
|---|---|---|
| 2020-08-02 | `f1efe85` | *"Part two of doorman PR (see #54) (#81)"* writes `on_subcommand`: `std::search` for `IAC SE`, then the raw bytes before it as the body. Doubled IACs aren't undone. |
| 2026-04-28 | | AbigailBrady opens mattgodbolt/xania#306 with the RFC 1073 text, the 255x80 example and the `IAC SE` edge. |

Why the early end closes the connection: `on_subcommand` returns how many bytes it used, and `interpret_iacs`
erases them. After an early end, the next byte in the buffer is the real `IAC SE`. `on_command` waits for three
bytes, then finds `SE` (240) in the command position, which none of its cases or two-byte commands cover, and throws
`std::runtime_error("Unexpected internal state")`. `Channel::on_data_available` catches every `runtime_error` from
reading, logs "Error reading from connection, closing" and closes that channel. Only the sender's connection is
affected; doorman and the other players carry on.

## The fix

```cpp
// The body runs to the IAC SE that ends it. Inside it a 255 data byte is sent doubled, as IAC IAC (RFC 854),
// so IAC IAC is one 255 and never the start of IAC SE.
std::vector<byte> body;
auto pos = static_cast<size_t>(outer_command_length);
for (;;) {
    if (pos + 1 >= command_sequence.size())
        return 0; // the IAC SE hasn't arrived yet
    if (command_sequence[pos] == IAC && command_sequence[pos + 1] == SE)
        break;
    body.push_back(command_sequence[pos]);
    pos += command_sequence[pos] == IAC && command_sequence[pos + 1] == IAC ? 2 : 1;
}
```

and `return pos + 2;` (up to and including the `IAC SE`), since the body can now be shorter than the bytes it came
from. The terminal-type and NAWS decoding below it is unchanged and now sees the real data bytes. An `IAC` followed
by anything other than `IAC` or `SE` inside a body is kept as it was before: as a plain byte.

### Alternatives considered

- **Keep `std::search`, then undouble the body.** Fixes the decoding but not the early end: the search still stops at
  the second byte of `IAC IAC` when a 240 follows. Not chosen.
- **Undouble IACs in `interpret_iacs`, before commands are parsed.** Would also change how `IAC IAC` outside a
  subnegotiation is handled (today it is swallowed, as the comment in `on_command` admits), which is a separate
  question. Not chosen.

## Answers to the dossier's questions

**1. Explorer.** Nothing to add: doorman's telnet handling is outside what Explorer models.

**2. Architecture.** The change is local to `TelnetProtocol::on_subcommand`, whose one caller is `on_command`
(through `interpret_iacs`, from `add_data`, from `Channel::on_data`). The dossier also lists `NoteHandler::on_command`
(`src/Note.cpp`): that is the source index matching the name `on_command`, not a caller; it is unrelated.

**3. Design patterns.** A plain loop over the span, as `interpret_iacs` does; a `std::vector<byte>` for the body, the
type `buffer_` already uses. No helper existed for undoubling.

**4. Technical debt.** The `#71` TODO in `Channel::on_terminal_size` (doorman claims to word-wrap but doesn't) stays:
it is a feature, and this fix only makes the size it would use correct. `IAC IAC` outside a subnegotiation is still
swallowed rather than passed on as a 255 byte; see Follow-ups.

**5. Gameplay.** Players won't notice anything today: doorman only logs the window size at debug level. A client
that sent a 255 followed by a 240 inside a subnegotiation (a window at least 61,440 wide or high, or such a terminal
type) used to be disconnected and now isn't. Nothing a careless or abusive player can gain: the worst case before was
closing their own connection, and an unfinished subnegotiation is still capped by `Channel::on_data`'s
`MaxIncomingDataBufferSize`, which closes a connection that buffers too much. No balance change.

**6. Documentation.** No help entry or doc describes telnet negotiation; none needed.

**7. Tests.** In `src/doorman/test/TelnetProtocolTest.cpp`, next to the existing NAWS and terminal-type tests: "a 255
byte, doubled" (the issue's 255x80), "a doubled 255 followed by a 240 byte, which isn't the end" (and a line after it
still arrives), "a terminal type with a 255 byte, doubled", and "every byte 255" as a control that passes before and
after. The gate's before/after step runs them on the base. No Sim check: nothing a bot can observe changes, since the
size is only logged.

**8. History.** Answered under Root cause: the parser was written that way in 2020 and nothing has used the size since,
which is why nobody noticed until the code was read against the RFC. No toolchain change is involved.

## Follow-ups (not in this PR)

- `IAC IAC` outside a subnegotiation is swallowed (`on_command`: "Handle (incorrectly) an escape"), so a 255 byte in
  ordinary input is dropped. Harmless for text, and changing it is a separate decision.
- A stray `IAC SE` (or any `IAC` + byte that `on_command` doesn't know) from a client still throws and closes the
  connection. Replying or ignoring it would be kinder, but that is a behaviour change of its own.
- Using the window size, for word wrap or the pager: mattgodbolt/xania#71.
