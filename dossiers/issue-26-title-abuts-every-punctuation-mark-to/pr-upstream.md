`Char::set_title` puts a space between a player's name and their title, except when the title starts with punctuation, so that `title , the brave` reads `Bob, the brave`. Since 2020 "punctuation" has meant `ispunct`: every printable character that isn't a letter or a digit. Brackets, quotes, dashes and colour codes therefore run into the name too, as in `Khirsah(moog's alt)` (mattgodbolt/xania#174). The fix lists the punctuation that attaches to the word before it, `. , ! ? ' : ;`, and gives every other title its space.

Reported as abraidotti/xania#26 (with the reproduction).

## How to reproduce

Any build: it is plain logic, not memory. As any player, `title (alt)` then `who`: the player's line reads `Name(alt)`. In the same session `title the tester` gives `Name the tester` and `title , the tester` gives `Name, the tester`, as they should. Reproduced 3 runs out of 3 on ec8e764 (Debug build) with Xania Sim's known-bug check `test_title_abuts_every_punctuation_mark`, with both controls behaving in every run. Titles starting with a colour code (`|Rthe red`, shown as `Namethe red`) follow from the same line of code; they are pinned by the unit test, not run live.

## What was wrong

| When | Commit | What happened |
|---|---|---|
| ROM 2.4 | | `set_title` (act_info.c) adds a space unless the title starts with `.` `,` `!` or `?`. |
| 2020-08-19 | `b70d655` | *"Player titles -> std::string"* moves it to a member function and, in its own words, *"handling all punctuation as 'don't put a space' uniformly"*: the four characters become `ispunct(title[0])`. |
| 2020-08-24 | | Matt Godbolt opens mattgodbolt/xania#174: *"That's probably too much"*, with `Khirsah(moog's alt)`. |

## The fix

```cpp
// Only punctuation that attaches to the word before it abuts the name ("Bob, the brave", "Bob's alt").
// Anything else, including brackets, quotes and colour codes, gets a space ("Bob (alt)").
static constexpr std::string_view abuts_name = ".,!?':;";
if (!title.empty() && abuts_name.find(title[0]) == std::string_view::npos)
```

ROM's four, plus `'` (a possessive: `title 's alt` gives `Khirsah's alt`) and `:` `;`, which also attach to the word before them. The rest of `set_title` is unchanged.

<details><summary>Alternatives considered</summary>

- **ROM's four exactly (`. , ! ?`).** The smallest change, but `title 's alt` would then read `Khirsah 's alt`. Not chosen.
- **Look past leading colour codes,** so that `|R, the red` still abuts. More code (colour codes are `|` plus one character, and `||` is a literal bar) for a rare title. Left for later if anyone asks.
- **Let the player decide,** for example a leading space in the title meaning "keep a space". `fread_string` strips leading white space on load, so it wouldn't survive a save without changing the file format. Not chosen.

</details>

## What players will notice

A title that starts with a bracket, quote, dash, asterisk, colour code or any other non-word punctuation now has a space before it, in `who`, `score` and when someone looks at the room: `Khirsah (moog's alt)` instead of `Khirsah(moog's alt)`. Titles starting with `. , ! ? ' : ;` or a letter look the same as before. Existing titles take the new layout at their next login. Nothing for a careless or abusive player to gain; no balance change.

## Verification

Run by Xania Builder's gate, in the same configurations CI uses (Debug, which here means ASan + UBSan + libstdc++ assertions, and Release -O2):

| | Check | Expected | Result |
|---|---|---|---|
| ✅ | clang-format (make check-format, as CI) | no formatting differences | clean |
| ✅ | Debug build of the branch | it compiles (-Werror) | built in 10 s |
| ✅ | Unit tests, Debug, the branch | every test passes | 1165 test cases and sections, all passed |
| ✅ | Release build of the branch | it compiles (-Werror) | built in 7 s |
| ✅ | Unit tests, Release, the branch | every test passes | 1165 test cases and sections, all passed |
| ✅ | Debug build of the base with the branch's tests | it compiles (-Werror) | built in 9 s |
| ✅ | Release build of the base with the branch's tests | it compiles (-Werror) | built in 7 s |
| ✅ | The new tests, before and after the change | each new test fails or aborts on the base in at least one build, and passes on the branch | 1 of 1 new tests pin the fix |
| ✅ | Sim `smoke` on the branch | it runs and finds no crash | no crash in 21 s |
| ✅ | Sim `pytest scenarios/test_live_bugs.py -k title_abuts` on the base | `title (sim alt)` shows as `Name(sim alt)`, with the two controls as expected (the known-bug check sees the bug) | pytest exit 0: 1 passed, 3 deselected in 20.54s |
| ✅ | Sim `pytest scenarios/test_live_bugs.py -k title_abuts` on the branch | `title (sim alt)` shows as `Name (sim alt)` (the known-bug check reports the bug gone and asks to be moved) | pytest exit 1: 1 failed, 3 deselected in 22.62s |
| ➖ | Builder's detectors on the focus, base against branch | no string_view indexed like a C string, and no char put back in a room after a call that may have killed it, is left in the focus | doesn't apply: no detector flags the focus, before or after |

The new tests on the code **before** the change (the branch's tests applied to the base) and after it:

| Test | Before, Debug | Before, Release | After, Debug | After, Release |
|---|---|---|---|---|
| Setting a title | fail | fail | pass | pass |

<sub>g++-15 (Ubuntu 15.2.0-16ubuntu1) 15.2.0; cmake version 4.2.3; Ubuntu 26.04.1 LTS. Base `ec8e7644d1`, branch `1e377e1136`.</sub>

The same change went through the fork first, where this repo's own CI (format, Debug and Release build and test) passed: https://github.com/abraidotti/xania/pull/27.

## Not in this PR

- Titles that start with a colour code and then a comma (`|R, the red`) get a space; looking past colour codes is left out.
- Xania Sim: move `test_title_abuts_every_punctuation_mark` to `test_live_fixed.py` and flip it once this is merged.

---

**More detail:** the [full write-up](https://abraidotti.github.io/xania-builder/dossiers/issue-26-title-abuts-every-punctuation-mark-to/) has the root-cause analysis, every question the research asked and its answer, and the gate's logs. Researched and gated with [Xania Builder](https://github.com/abraidotti/xania-builder); players simulated with [Xania Sim](https://github.com/abraidotti/xania-sim).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
