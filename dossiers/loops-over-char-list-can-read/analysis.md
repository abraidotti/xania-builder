# Analysis: loops over char_list read a freed buffer when their body creates a mob (#15, X1)

Written by whoever made the change (here, Claude Code working from the dossier), answering the dossier's questions.
The facts it cites are in [dossier.md](dossier.md); the proof is in [gate.md](gate.md).

## In one paragraph

`char_list` is a `std::vector<std::unique_ptr<Char>>`, and `create_mobile` adds every new mob to it with
`push_back`. When a `push_back` takes the vector past its capacity, the vector moves its elements to a new buffer
and frees the old one, and a range-for that is walking it at the time carries on in the freed buffer. Ten loops over
`char_list` run code that can create a mob. One does it with the world as shipped, every few seconds while a THIEF or
KILLER stands near Greedo, MosEisley's executioner: `mobile_update` runs `spec_executioner`, which calls for two
cityguards. Another needs an immortal: `force all buy <pet>` with players in a pet shop. The other eight get there
through a mob program that uses `mpmload` (a death program run by a kill, a fight program, an act program), which
no shipped area has yet, but which any builder can add without touching code. The fix loops by index up to the size
`char_list` had when the loop started, so a mob created during the loop is left for the next pass, as it was before
`char_list` became a vector.

## How to reproduce

Debug build (ASan, as CI). The crash needs a `push_back` from inside the loop to be the one that grows the vector, so
`char_list` has to be just under a power of two (its capacity) when the executioner acts. Make a player a THIEF
(set bit 25, `Z`, in their player file's `Act` line), load Greedo (`load mob 5819`) away from them, load mobs
somewhere out of the way until `memory` shows `Chars` a few short of the next power of two (4096 in #15's
run), then bring the THIEF to Greedo. He yells "PROTECT THE INNOCENT! MORE BLOOOOD!!!", attacks and calls two
cityguards; when their `push_back` crosses the boundary, ASan reports `heap-use-after-free` in `mobile_update`, on a
buffer freed by `_M_realloc_append` called from `spec_executioner`.

Reproduced 1 run out of 1 on ec8e764 in a Debug build, by Xania Sim in the gate (`heap-use-after-free` in
`mobile_update` at update.cpp:240, on a buffer freed by `_M_realloc_append` called from `create_mobile` at
db.cpp:1122), and seen the same way when #15 was checked at b8d4cf0. Deterministic once `char_list` is padded to just
under its capacity: the first time the guards' `push_back` crosses it, the loop reads freed memory. The check takes
about six minutes, mostly loading the padding. A Release build has no ASan to report it, and wasn't tried.

In normal play it happens whenever an executioner's guards are what take `char_list` past a power of two; it is not
something a player can aim at. Midgaard's Concordius is assigned `spec_executioner` too, but then `spec_concordius`,
which wins, so only Greedo executes. Not tried: the `force all buy` route, and the routes through mob programs (no
shipped program loads a mob); they were read from the code.

## Root cause

| When | Commit | What happened |
|---|---|---|
| 2020-07-05 | `33a9553` | *"Initial import of just code, areas, and html"*: ROM's `char_list` is a linked list, and `create_mobile` adds the new mob at its head, so a loop walking it never meets the new mob and nothing it holds moves. |
| 2023-09-04 | `794d45b` | *"char_list takes ownership of all Chars. Replace all remaining naked new/delete!"* changes `char_list` from `GenericList<Char *>` (`add_front`) to `std::vector<std::unique_ptr<Char>>` (`push_back`). Every range-for over it is now invalidated by a `push_back` from its own body. |

## The fix

In each of the ten loops:

```cpp
// By index up to the starting size: the body can create a mob, and adding it may reallocate char_list.
for (size_t i = 0, n = char_list.size(); i < n; ++i) {
    auto *ch = char_list[i].get();
```

in place of `for (auto &&uch : char_list) { auto *ch = uch.get();`. Indexing re-reads the vector's buffer on each
step, so a reallocation can't leave the loop behind; stopping at the starting size leaves mobs created during the
loop for the next pass. The indices stay valid because nothing removes from `char_list` during a loop: an extracted
character stays in it until `collect_all_garbage()` at the end of `update_handler`.

The ten loops: `mobile_update`, `aggr_update`, `char_update` (the first loop, whose poison, plague and other damage
can kill) in update.cpp; `violence_update` in fight.cpp; `spell_call_lightning` and `spell_earthquake` in magic.cpp,
which damage everyone in the room; `do_force`'s `all`, `players` and `gods` loops in act_wiz.cpp; and `do_mpforce`'s
`all` loop in mob_commands.cpp.

No unit test: the loops are the update cycle, fights and commands, which no unit test drives, and the crash needs
`char_list` at an exact size. The proof is the Sim check under Verification, which fails on the base and passes with
the fix.

### Alternatives considered

- **Make `char_list` a `std::list`**, whose `push_back` invalidates nothing. One type change would cover every loop,
  including future ones, but a mob created during a loop would then be visited by that same loop (the new end is
  reached), `collect_garbage` would need a version for lists, and it changes a core container. Not chosen.
- **Hold new mobs in a pending list and add them at the end of the pulse.** Mirrors how freeing is deferred, but
  `get_char_world` and the other lookups that walk `char_list` couldn't find a mob just loaded (`mload` then
  `force <mob> ...`). Not chosen.
- **Fix only the loops with a route in the shipped world** (`mobile_update` and `do_force`'s three). Leaves seven
  traps for the first mob program that loads a mob. Not chosen.

## Answers to the dossier's questions

**1. Explorer.** Explorer doesn't model the update loops; nothing to add.

**2. Architecture.** All 28 loops over `char_list` in src/ were read. The ten changed are the ones whose body can
reach `create_mobile`: through a special function (`mobile_update`), `interpret` (the `force` and `mpforce` loops, and
mob programs), or `damage` → `raw_kill` → `MProg::death_trigger` (`violence_update`, `char_update`, the two spells,
and `aggr_update`'s aggression, which starts fights), or act programs (`aggr_update` runs the queued ones). The
other 18 only read characters, send messages, or call functions that create nothing. `spell_psy_tornado`'s loop was
checked and left alone: its body only adds affects. `create_mobile`'s callers are resets (`reset_area`, run from
`area_update`, outside any such loop), `clone`, `mload`, `mpmload`, the pet shop's `buy`, loading a player's pet
(at login) and `spec_executioner`.

**3. Design patterns.** An index loop over a size snapshot is a plain idiom; the comment on each says why it isn't a
range-for, so that it isn't "modernised" back. No helper: one would hide what the loop guarantees.

**4. Technical debt.** Pays down a hazard `794d45b` introduced. Leaves the other 18 range-for loops as they are, since
their bodies can't add to `char_list`; a future change that makes one of them run commands or programs needs the same
treatment (noted under Follow-ups).

**5. Gameplay.** Players won't notice anything: the MUD no longer crashes when an executioner's guards (or another
mob created mid-loop) take `char_list` past a power of two. A mob created during one of these loops acts from the next
pass, not the current one, as in ROM. No balance change.

**6. Documentation.** None needed.

**7. Tests.** No unit test (see The fix). Sim: #15's `test_char_list_survives_the_executioners_guards`, described
under How to reproduce.

**8. History.** Answered under Root cause: the hazard dates from the change to a vector in 2023; before it, new mobs
went on the front of a linked list.

## Follow-ups (not in this PR)

- `spell_psy_tornado`'s loop over `char_list` calls `tornado_mental(ch, victim, ...)` for each bystander `vch`,
  so the main victim gets the blinding and penalties once per bystander and the bystanders get nothing. It looks as
  if `vch` was meant; it is a separate behaviour change.
- `object_list` has the same shape (a vector that new objects are pushed onto, though it is given a large
  `reserve` at boot); whether any loop over it can create an object was not checked here.
- Any new loop over `char_list` whose body runs commands, programs or damage must loop the same way.
