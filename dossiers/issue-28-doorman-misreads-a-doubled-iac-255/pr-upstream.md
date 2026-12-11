Telnet sends a 255 data byte as `IAC IAC`, so that it can't be mistaken for the start of a command (RFC 854), and that holds inside a subnegotiation too (RFC 1073 says so for NAWS, the window size). Doorman's `TelnetProtocol::on_subcommand` ends a subnegotiation at the first `IAC SE` it finds and decodes the raw bytes before it, so a doubled 255 is read as two bytes: a window 255 columns wide and 80 rows high arrives as 255x65280 (mattgodbolt/xania#306). Worse, a doubled 255 followed by a 240 data byte looks like `IAC SE`: the subnegotiation ends early, and the leftover bytes start with a stray `IAC SE` that makes `on_command` throw, which closes the connection. The fix reads the body byte by byte, turning `IAC IAC` into one 255 and ending only at a real `IAC SE`.

Closes #306.

## How to reproduce

Unit tests (any build: `doorman_test` alone, no MUD), each feeding `TelnetProtocol::add_data` the bytes a client would send. On ec8e764, in a Debug build: `NAWS 0 IAC IAC 0 80 IAC SE` reports `on_terminal_size(255, 65280)` instead of (255, 80); `NAWS 0 IAC IAC SE 0 IAC SE` reports no size at all, and once the line `hi\n` follows, `add_data` throws "Unexpected internal state" instead of passing the line on; a terminal type `x IAC IAC y` comes out as `x\xff\xffy`. Reproduced 1 run out of 1, and deterministic: it is plain parsing, with no timing or memory involved. Not tried with a real telnet client.

## What was wrong

| When | Commit | What happened |
|---|---|---|
| 2020-08-02 | `f1efe85` | *"Part two of doorman PR (see abraidotti/xania#54) (abraidotti/xania#81)"* writes `on_subcommand`: `std::search` for `IAC SE`, then the raw bytes before it as the body. Doubled IACs aren't undone. |
| 2026-04-28 | | AbigailBrady opens mattgodbolt/xania#306 with the RFC 1073 text, the 255x80 example and the `IAC SE` edge. |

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

and `return pos + 2;` (up to and including the `IAC SE`), since the body can now be shorter than the bytes it came from. The terminal-type and NAWS decoding below it is unchanged and now sees the real data bytes. An `IAC` followed by anything other than `IAC` or `SE` inside a body is kept as it was before: as a plain byte.

<details><summary>Alternatives considered</summary>

- **Keep `std::search`, then undouble the body.** Fixes the decoding but not the early end: the search still stops at the second byte of `IAC IAC` when a 240 follows. Not chosen.
- **Undouble IACs in `interpret_iacs`, before commands are parsed.** Would also change how `IAC IAC` outside a subnegotiation is handled (today it is swallowed, as the comment in `on_command` admits), which is a separate question. Not chosen.

</details>

## What players will notice

Players won't notice anything today: doorman only logs the window size at debug level. A client that sent a 255 followed by a 240 inside a subnegotiation (a window at least 61,440 wide or high, or such a terminal type) used to be disconnected and now isn't. Nothing a careless or abusive player can gain: the worst case before was closing their own connection, and an unfinished subnegotiation is still capped by `Channel::on_data`'s `MaxIncomingDataBufferSize`, which closes a connection that buffers too much. No balance change.

## Verification

Run by Xania Builder's gate, in the same configurations CI uses (Debug, which here means ASan + UBSan + libstdc++ assertions, and Release -O2):

| | Check | Expected | Result |
|---|---|---|---|
| ✅ | clang-format (make check-format, as CI) | no formatting differences | clean |
| ✅ | Debug build of the branch | it compiles (-Werror) | up to date (nothing to rebuild) |
| ✅ | Unit tests, Debug, the branch | every test passes | 1263 test cases and sections, all passed |
| ✅ | Release build of the branch | it compiles (-Werror) | up to date (nothing to rebuild) |
| ✅ | Unit tests, Release, the branch | every test passes | 1263 test cases and sections, all passed |
| ✅ | Debug build of the base with the branch's tests | it compiles (-Werror) | built in 7 s |
| ✅ | Release build of the base with the branch's tests | it compiles (-Werror) | built in 6 s |
| ✅ | The new tests, before and after the change | each new test fails or aborts on the base in at least one build, and passes on the branch | 3 of 4 new tests pin the fix |
| ✅ | Sim `smoke` on the branch | it runs and finds no crash | no crash in 21 s |
| ➖ | Builder's detectors on the focus, base against branch | no string_view indexed like a C string, and no char put back in a room after a call that may have killed it, is left in the focus | doesn't apply: no detector flags the focus, before or after |

The new tests on the code **before** the change (the branch's tests applied to the base) and after it:

| Test | Before, Debug | Before, Release | After, Debug | After, Release |
|---|---|---|---|---|
| Telnet protocol/Should handle sub options/window sizes/a 255 byte, doubled | fail | fail | pass | pass |
| Telnet protocol/Should handle sub options/window sizes/every byte 255 | pass | pass | pass | pass |
| Telnet protocol/Should handle sub options/window sizes/a doubled 255 followed by a 240 byte, which isn't the end | fail | fail | pass | pass |
| Telnet protocol/Should handle sub options/a terminal type with a 255 byte, doubled | fail | fail | pass | pass |

<sub>g++-15 (Ubuntu 15.2.0-16ubuntu1) 15.2.0; cmake version 4.2.3; Ubuntu 26.04.1 LTS. Base `ec8e7644d1`, branch `c3af85615d`.</sub>

The same change went through the fork first, where this repo's own CI (format, Debug and Release build and test) passed: https://github.com/abraidotti/xania/pull/29.

## Not in this PR

- `IAC IAC` outside a subnegotiation is swallowed (`on_command`: "Handle (incorrectly) an escape"), so a 255 byte in ordinary input is dropped. Harmless for text, and changing it is a separate decision.
- A stray `IAC SE` (or any `IAC` + byte that `on_command` doesn't know) from a client still throws and closes the connection. Replying or ignoring it would be kinder, but that is a behaviour change of its own.
- Using the window size, for word wrap or the pager: mattgodbolt/xania#71.

---

**More detail:** the [full write-up](https://abraidotti.github.io/xania-builder/dossiers/issue-28-doorman-misreads-a-doubled-iac-255/) has the root-cause analysis, every question the research asked and its answer, and the gate's logs. Researched and gated with [Xania Builder](https://github.com/abraidotti/xania-builder); players simulated with [Xania Sim](https://github.com/abraidotti/xania-sim).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
