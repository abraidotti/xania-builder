# Analysis: `title` abuts every punctuation mark to the name (#26)

Written by whoever made the change (here, Claude Code working from the dossier), answering the dossier's questions.
The facts it cites are in [dossier.md](dossier.md); the proof is in [gate.md](gate.md).

## In one paragraph

`Char::set_title` puts a space between a player's name and their title, except when the title starts with
punctuation, so that `title , the brave` reads `Bob, the brave`. Since 2020 "punctuation" has meant `ispunct`: every
printable character that isn't a letter or a digit. Brackets, quotes, dashes and colour codes therefore run into the
name too, as in `Khirsah(moog's alt)` (mattgodbolt/xania#174). The fix lists the punctuation that attaches to the
word before it, `. , ! ? ' : ;`, and gives every other title its space.

## How to reproduce

Any build: it is plain logic, not memory. As any player, `title (alt)` then `who`: the player's line reads
`Name(alt)`. In the same session `title the tester` gives `Name the tester` and `title , the tester` gives
`Name, the tester`, as they should. Reproduced 3 runs out of 3 on ec8e764 (Debug build) with Xania Sim's known-bug
check `test_title_abuts_every_punctuation_mark`, with both controls behaving in every run. Titles starting with a
colour code (`|Rthe red`, shown as `Namethe red`) follow from the same line of code; they are pinned by the unit
test, not run live.

## Root cause

| When | Commit | What happened |
|---|---|---|
| ROM 2.4 | | `set_title` (act_info.c) adds a space unless the title starts with `.` `,` `!` or `?`. |
| 2020-08-19 | `b70d655` | *"Player titles -> std::string"* moves it to a member function and, in its own words, *"handling all punctuation as 'don't put a space' uniformly"*: the four characters become `ispunct(title[0])`. |
| 2020-08-24 | | Matt Godbolt opens mattgodbolt/xania#174: *"That's probably too much"*, with `Khirsah(moog's alt)`. |

`ispunct` (from `<cctype>`) is true for 32 ASCII characters, among them `( ) [ ] { } " - * |`. `|` matters
twice over: it starts Xania's colour codes, so a coloured title also lost its space.

Saved titles are not affected by how they were set: `save.cpp` writes `pcdata->title` (with its leading space, if
any), `fread_string` skips leading white space on load, and `fread_char` passes the result through `set_title`
again. A title saved before the fix is laid out by the new rule the next time the player logs in, with no file
change needed.

## The fix

```cpp
// Only punctuation that attaches to the word before it abuts the name ("Bob, the brave", "Bob's alt").
// Anything else, including brackets, quotes and colour codes, gets a space ("Bob (alt)").
static constexpr std::string_view abuts_name = ".,!?':;";
if (!title.empty() && abuts_name.find(title[0]) == std::string_view::npos)
```

ROM's four, plus `'` (a possessive: `title 's alt` gives `Khirsah's alt`) and `:` `;`, which also attach to the
word before them. The rest of `set_title` is unchanged.

### Alternatives considered

- **ROM's four exactly (`. , ! ?`).** The smallest change, but `title 's alt` would then read `Khirsah 's alt`. Not
  chosen.
- **Look past leading colour codes,** so that `|R, the red` still abuts. More code (colour codes are `|` plus one
  character, and `||` is a literal bar) for a rare title. Left for later if anyone asks.
- **Let the player decide,** for example a leading space in the title meaning "keep a space". `fread_string` strips
  leading white space on load, so it wouldn't survive a save without changing the file format. Not chosen.

## Answers to the dossier's questions

**1. Explorer.** No Explorer check covers title layout, and none is worth adding: it is one function, now pinned by a
unit test.

**2. Architecture.** The change is local to `Char::set_title`, the one place titles are laid out. Its callers:
`do_title` (players), `do_string` (immortals' `string <char> title`), `MudImpl::nanny` (a new character's default
title), `fread_char` (loading), `advance_level` and `lose_level` (the default title for the new level). The
automatic callers all pass `the <title>`, which starts with a letter and keeps its space, as before.

**3. Design patterns.** A `static constexpr std::string_view` of characters and `find`, as elsewhere in `src/`; no
new helper was needed and none existed for this.

**4. Technical debt.** No other place uses `ispunct` for layout: `ArgParser::commandline_shift` uses it to split off a
one-character command such as `'` (say), which is right there. The change adds no special case beyond the list itself.

**5. Gameplay.** A title that starts with a bracket, quote, dash, asterisk, colour code or any other non-word
punctuation now has a space before it, in `who`, `score` and when someone looks at the room: `Khirsah (moog's alt)`
instead of `Khirsah(moog's alt)`. Titles starting with `. , ! ? ' : ;` or a letter look the same as before. Existing
titles take the new layout at their next login. Nothing for a careless or abusive player to gain; no balance change.

**6. Documentation.** `help title` doesn't describe the spacing, so it needs no change. The upstream issue
(mattgodbolt/xania#174) is the place to note the fix.

**7. Tests.** `CharTest.cpp`, test case "Setting a title": a word title gets its space; `. , ! ? ' : ;` titles abut; `(`,
`[`, `"`, `-` and `|` titles get a space; an empty title stays empty. The gate's before/after step shows the third
case fails on the base. From a player's side, Sim's known-bug check `test_title_abuts_every_punctuation_mark` sets
three titles and reads the bot's own `who` line: it passes on the base and fails on the branch, as a known-bug check
should once the bug is fixed.

**8. History.** Answered under Root cause: a deliberate generalisation in `b70d655`, reported by the author of that
commit four days later and open since. No toolchain change is involved.

## Follow-ups (not in this PR)

- Titles that start with a colour code and then a comma (`|R, the red`) get a space; looking past colour codes is
  left out.
- Xania Sim: move `test_title_abuts_every_punctuation_mark` to `test_live_fixed.py` and flip it once this is merged.
