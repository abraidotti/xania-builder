# doorman misreads a doubled IAC (255) inside a telnet subnegotiation: NAWS 255x80 becomes 255x65280 (#28)

[#28](https://github.com/abraidotti/xania/issues/28) · Xania ec8e7644d1 · 2026-12-10 21:10

<details><summary>The idea as given</summary>

## Summary

`TelnetProtocol::on_subcommand` (src/doorman/TelnetProtocol.cpp) finds the end of a subnegotiation by searching for
the first `IAC SE` (255 240) and then decodes the raw bytes before it. RFC 854 has a 255 data byte inside a
subnegotiation sent doubled, as `IAC IAC`, and the code never undoubles it. Three effects:

- NAWS (window size): a width of 255 and a height of 80, sent as `0 255 255 0 80`, is decoded as 255x65280.
- Terminal type: a 255 byte in the name keeps both bytes.
- A doubled 255 followed by a data byte of 240 looks like `IAC SE`, so the subnegotiation ends early. The bytes left
  over then start with a stray `IAC SE`, and `on_command` throws "Unexpected internal state";
  `Channel::on_data_available` catches it and closes the connection.

Impact: small today. Doorman only logs the window size (`Channel::on_terminal_size`, at debug level; the TODO points at
mattgodbolt/xania#71), so no player sees a wrong size; it matters once anything uses it. The early end needs a 255 byte followed by a
240 byte, which a window size only produces when its width or height is 61,440 or more, and it only closes the sender's own
connection. Present at ec8e764 (upstream main, 2026-12-09).

## How to reproduce

Unit tests in `src/doorman/test/TelnetProtocolTest.cpp` (any build; doorman_test alone, no MUD), each feeding
`TelnetProtocol::add_data` the bytes a client would send:

| Bytes after `IAC SB` | Expected | On ec8e764 |
|---|---|---|
| `NAWS 0 IAC IAC 0 80 IAC SE` | `on_terminal_size(255, 80)` | `on_terminal_size(255, 65280)` |
| `NAWS 0 IAC IAC SE 0 IAC SE`, then `hi\n` | `on_terminal_size(255, 0xf000)`, then the line `hi` | neither call; `add_data` throws "Unexpected internal state" |
| `TTYPE IS 'x' IAC IAC 'y' IAC SE` | terminal type `x\xffy` | `x\xff\xffy` |

Reproduced 1 run out of 1 on ec8e764 (Debug build, WSL, g++ 15): all three fail as shown; they are deterministic
(plain parsing, no timing or memory involved). A control in the same run, `NAWS IAC IAC IAC IAC IAC IAC IAC IAC IAC
SE` (every byte 255), passes before and after, as reading four raw 255s happens to give the right answer. Not tried
with a real telnet client.

## Faulty lines

| File:line | Code | Problem |
|---|---|---|
| src/doorman/TelnetProtocol.cpp:118 | `auto iac_se_it = std::search(body.begin(), body.end(), iac_se.begin(), iac_se.end());` | finds the second byte of a doubled IAC plus a 240 data byte as the end |
| src/doorman/TelnetProtocol.cpp:121 | `body = body.subspan(0, std::distance(body.begin(), iac_se_it));` | keeps doubled IACs as two bytes |
| src/doorman/TelnetProtocol.cpp:133-134 | `width_ = ... body[0] ... body[1]; height_ = ... body[2] ... body[3];` | decodes the first four raw bytes, not the first four data bytes |

## Suggested fix

Read the body byte by byte: `IAC IAC` is one 255, and only `IAC SE` ends it. The rest of `on_subcommand` stays as
it is, and it returns the number of raw bytes it consumed (up to and including the `IAC SE`), which is no longer the
body's length plus 5.

```cpp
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

Tests: the three cases above and the all-255 control, next to the existing NAWS and terminal-type tests. No Sim
check: doorman only logs the window size, so nothing a bot could observe changes.

## How this was found

Reported upstream by AbigailBrady as mattgodbolt/xania#306, with the RFC 1073 reference and the 255x80 example. The
early end, and that it throws and closes the connection, were found by writing the unit tests above against ec8e764.

</details>

## Focus

- `TelnetProtocol::on_subcommand` (src/doorman/TelnetProtocol.cpp:113, 29 lines): src/doorman/TelnetProtocol.cpp:118 is in it
- `TelnetProtocol::on_command` (src/doorman/TelnetProtocol.cpp:143, 56 lines): named in the idea
- `NoteHandler::on_command` (src/Note.cpp:198, 9 lines): named in the idea
- `Channel::on_data_available` (src/doorman/Channel.cpp:142, 20 lines): named in the idea
- `Channel::on_terminal_size` (src/doorman/Channel.cpp:167, 4 lines): named in the idea
- `TelnetProtocol::add_data` (src/doorman/TelnetProtocol.cpp:57, 13 lines): named in the idea

## 1. Explorer insights

- No Explorer bug check, assessment or recommendation touches the focus.

**To decide**

- [ ] No Explorer code check covers this. Should one be added for the faulty pattern, so other places with it show up and the fix shows as `fixed`?

## 2. Architecture

- `TelnetProtocol::on_subcommand` is defined at src/doorman/TelnetProtocol.cpp:113-141 (29 lines): `size_t TelnetProtocol::on_subcommand(gsl::span<const byte> command_sequence)`
- Called from `TelnetProtocol::on_command` (src/doorman/TelnetProtocol.cpp:143)
- `on_subcommand` calls `begin` (13 definitions), `end` (13 definitions), `on_terminal_size`, `on_terminal_type`, `size` (2 definitions), `supports_ansi` (2 definitions)
- `TelnetProtocol::on_command` is defined at src/doorman/TelnetProtocol.cpp:143-198 (56 lines): `size_t TelnetProtocol::on_command(gsl::span<const byte> command_sequence)`
- Called from `TelnetProtocol::interpret_iacs` (src/doorman/TelnetProtocol.cpp:35), `do_note` (src/Note.cpp:144)
- `on_command` calls `is_two_byte_command`, `on_subcommand`, `send_com` (2 definitions), `send_opt`, `size` (2 definitions)
- `NoteHandler::on_command` is defined at src/Note.cpp:198-206 (9 lines): `void NoteHandler::on_command(Char &ch, ArgParser args)`
- Called from `TelnetProtocol::interpret_iacs` (src/doorman/TelnetProtocol.cpp:35), `do_note` (src/Note.cpp:144)
- `on_command` calls `empty` (3 definitions), `get` (2 definitions), `get_trust`, `send_line` (2 definitions), `shift`
- `Channel::on_data_available` is defined at src/doorman/Channel.cpp:142-161 (20 lines): `void Channel::on_data_available()`
- Called from `Channel::check_fds` (src/doorman/Channel.cpp:182)
- `on_data_available` calls `close` (6 definitions), `on_data`, `try_read_some` (2 definitions)
- `Channel::on_terminal_size` is defined at src/doorman/Channel.cpp:167-170 (4 lines): `void Channel::on_terminal_size(unsigned int width, unsigned int height)`
- Called from `TelnetProtocol::on_subcommand` (src/doorman/TelnetProtocol.cpp:113)
- `TelnetProtocol::add_data` is defined at src/doorman/TelnetProtocol.cpp:57-69 (13 lines): `void TelnetProtocol::add_data(gsl::span<const byte> data)`
- Called from `Channel::on_data` (src/doorman/Channel.cpp:73)
- `add_data` calls `begin` (13 definitions), `empty` (3 definitions), `end` (13 definitions), `erase`, `handle_whole_lines`, `interpret_iacs`, `size` (2 definitions)
- `src/doorman/TelnetProtocol.cpp`: 199 lines, 13 functions
- `src/Note.cpp`: 374 lines, 36 functions
- `src/doorman/Channel.cpp`: 190 lines, 17 functions

**To decide**

- [ ] Is the change local to these functions, or does the fix belong in a shared helper their callers use too?
- [ ] Does every caller (including automatic ones) still get the behaviour it expects?

## 3. Design patterns

- In `on_command`: ArgParser x1 (modern)
- In `add_data`: std::string_view x1 (modern)
- Across src/: act() 788, std::string_view 628, ArgParser 403, matches()/matches_start() 290, range-for over contents 271, fmt::format 211, sprintf/strcpy/strcat 19, '\0' terminator checks 13, char buffers 10

**To decide**

- [ ] Which existing idiom does the change follow, and does it leave the function more consistent?
- [ ] Is there a helper already (in the same file or a header) that does what the change needs?

## 4. Technical debt

- TODO at src/doorman/Channel.cpp:168: (#71): we lie and say we wordwrap at this length... perhaps we should?

**To decide**

- [ ] Are the other places with the same pattern the same bug, and do they belong in this change?
- [ ] What debt does the change pay down while it's here, and what does it deliberately leave?
- [ ] Does the change add any (a special case, a duplicated check, a new legacy idiom)?

## 5. Gameplay

- Messages `on_command` can show: "Unexpected internal state"
- Messages `on_command` can show: "Huh?  Type 'help note' for usage."
- Messages `on_data_available` can show: "Remote end closed connection"; "Error reading from connection, closing: {}"
- Messages `on_terminal_size` can show: "NAWS = {}x{}"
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

- `src/doorman/test/TelnetProtocolTest.cpp`: named after TelnetProtocol.cpp, mentions on_terminal_size, mentions add_data
- `src/test/NoteTest.cpp`: mentions on_command, named after Note.cpp, includes Note.hpp
- No unit test calls `on_subcommand`.
- No unit test calls `on_data_available`.

**To decide**

- [ ] Which unit test pins the fixed behaviour (a test that fails before the change)?
- [ ] Which Sim trial or scenario shows it from a player's side, and should a new one be added?

## 8. History

- `on_subcommand` (29 lines) comes from 1 commits; the most: `f1efe85` (2020-08-02, Matt Godbolt): Part two of doorman PR (see #54) (#81) (29 lines)
- `on_command` (56 lines) comes from 4 commits; the most: `f1efe85` (2020-08-02, Matt Godbolt): Part two of doorman PR (see #54) (#81) (35 lines); `8be4919` (2022-04-18, snellers): Prevent infinite echo loop seen with Mudlet. Resolves #301 (10 lines); `33a9553` (2020-07-05, Matt Godbolt): Initial import of just code, areas, and html (9 lines); `a985aa4` (2022-04-18, snellers): Invert the client echo state check when handling DO & DONT, and the corresponding test. Doesn't change behavior but makes more sense. #301. (2 lines)
- `on_command` (9 lines) comes from 1 commits; the most: `41b9987` (2021-01-02, Matt Godbolt): Revamp and C++ify notes (#252) (9 lines)
- `on_data_available` (20 lines) comes from 1 commits; the most: `0df3453` (2020-08-02, Matt Godbolt): Doorman rewrite (#54) (20 lines)
- `on_terminal_size` (4 lines) comes from 1 commits; the most: `0df3453` (2020-08-02, Matt Godbolt): Doorman rewrite (#54) (4 lines)
- `add_data` (13 lines) comes from 1 commits; the most: `f1efe85` (2020-08-02, Matt Godbolt): Part two of doorman PR (see #54) (#81) (13 lines)
- Debug builds add `-fno-omit-frame-pointer -fsanitize=leak -fsanitize=address -fsanitize=undefined`
- Release builds add `-O2 -DNDEBUG -Wno-error=array-bounds`
- Upstream issue [#306](https://github.com/mattgodbolt/xania/issues/306) (open): NAWS information misparsed when data byte 255 present (mentions `on_subcommand`)
- Upstream PR [#81](https://github.com/mattgodbolt/xania/pull/81) (merged): Part two of doorman PR (see #54) (mentions `on_command`)

**To decide**

- [ ] When did the behaviour start, and why did nobody notice until now?
- [ ] Did a toolchain change (compiler, flags, sanitizers) make it show, or change how it shows?
- [ ] Has upstream seen or tried this before, and does the change fit what was decided then?

## Gate plan

What `prototype` runs on the fork before this can ship:

- Builds: Debug (ASan, UBSan, LSan, libstdc++ assertions), Release (-O2)
- Unit tests: `src/doorman/test/TelnetProtocolTest.cpp`, `src/test/NoteTest.cpp`
- Sim: `smoke`: the game still boots and a player can log in
