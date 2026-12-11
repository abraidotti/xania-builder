# Gate: loops-over-char-list-can-read

Branch `upstream/15-char-list-realloc` at `e1d643011e` against base `ec8e7644d1`: **passed** in 17 min, 2026-12-11 10:19.

Environment: gcc g++-15 (Ubuntu 15.2.0-16ubuntu1) 15.2.0; cmake cmake version 4.2.3; os Ubuntu 26.04.1 LTS; distro Ubuntu-26.04

Changes: 5 files changed, 30 insertions(+), 20 deletions(-)

- `e1d6430 Loop over char_list by index where the loop body can add to it`

| | Step | Expected | Result | Time |
|---|---|---|---|---|
| ✅ | clang-format (make check-format, as CI) | no formatting differences | clean | 3 s |
| ✅ | Debug build of the branch | it compiles (-Werror) | built in 152 s | 152 s |
| ✅ | Unit tests, Debug, the branch | every test passes | 1259 test cases and sections, all passed | 3 s |
| ✅ | Release build of the branch | it compiles (-Werror) | built in 145 s | 145 s |
| ✅ | Unit tests, Release, the branch | every test passes | 1259 test cases and sections, all passed | 0 s |
| ✅ | Debug build of the base with the branch's tests | it compiles (-Werror) | up to date (nothing to rebuild) | 0 s |
| ➖ | Unit tests, Debug, the base with the branch's tests | the new tests fail here (they pin the bug) | 0 of 1259 failed | 2 s |
| ✅ | Release build of the base with the branch's tests | it compiles (-Werror) | up to date (nothing to rebuild) | 0 s |
| ➖ | Unit tests, Release, the base with the branch's tests | the new tests fail here (they pin the bug) | 0 of 1259 failed | 0 s |
| ✅ | Sim `smoke` on the branch | it runs and finds no crash | no crash in 21 s | 22 s |
| ✅ | Sim `pytest scenarios/test_live_rom24b6.py -k char_list_survives` on the base | xania dies: ASan reports heap-use-after-free in mobile_update, in the buffer char_list's push_back freed | pytest exit 1: 1 failed, 22 deselected, 1 error in 354.73s (0:05:54) | 355 s |
| ✅ | Sim `pytest scenarios/test_live_rom24b6.py -k char_list_survives` on the branch | the guards take char_list past its capacity inside mobile_update, and xania lives | pytest exit 0: 1 passed, 22 deselected in 309.96s (0:05:09) | 310 s |
| ✅ | Proof the bug was there before the change | a new test fails on the base, or a Sim trial shows the bug on the base | Sim showed it on the base: Sim `pytest scenarios/test_live_rom24b6.py -k char_list_survives` on the base | 0 s |
| ➖ | Builder's detectors on the focus, base against branch | no string_view indexed like a C string, and no char put back in a room after a call that may have killed it, is left in the focus | doesn't apply: no detector flags the focus, before or after | 0 s |

## Detectors, base against branch

| Function | Base | Branch |
|---|---|---|
| `mobile_update` | none | none |
| `aggr_update` | none | none |
| `violence_update` | none | none |
| `char_update` | none | none |
| `do_force` | none | none |
| `do_mpforce` | none | none |
| `spell_call_lightning` | none | none |
| `spell_earthquake` | none | none |
| `create_mobile` | none | none |
| `spec_executioner` | none | none |

## Logs

<details><summary>✅ Sim `smoke` on the branch</summary>

```
smoke: Smoke: create a bot, look, quit (21 s, Xania e1d643011e)
  transcript: runs\20261211-102441\Smokea.log
  result: clean
```

</details>

<details><summary>✅ Sim `pytest scenarios/test_live_rom24b6.py -k char_list_survives` on the base</summary>

```
    #17 0x555557003984 in _start (~/xania-gate/_base-ec8e7644d1e8/install/bin/xania+0x1aaf984) (BuildId: b38a2c9429a97c2af78e611d2fe06da5a208a6cc)
previously allocated by thread T0 here:
    #0 0x7ffff792c73f in operator new(unsigned long) ../../../../src/libsanitizer/asan/asan_new_delete.cpp:109
    #1 0x5555570a7ca4 in std::__new_allocator<std::unique_ptr<Char, std::default_delete<Char> > >::allocate(unsigned long, void const*) /usr/include/c++/15/bits/new_allocator.h:151
    #2 0x55555709a857 in std::allocator<std::unique_ptr<Char, std::default_delete<Char> > >::allocate(unsigned long) /usr/include/c++/15/bits/allocator.h:203
    #3 0x55555709a857 in std::allocator_traits<std::allocator<std::unique_ptr<Char, std::default_delete<Char> > > >::allocate(std::allocator<std::unique_ptr<Char, std::default_delete<Char> > >&, unsigned long) /usr/include/c++/15/bits/alloc_traits.h:614
    #4 0x55555709a857 in std::_Vector_base<std::unique_ptr<Char, std::default_delete<Char> >, std::allocator<std::unique_ptr<Char, std::default_delete<Char> > > >::_M_allocate(unsigned long) /usr/include/c++/15/bits/stl_vector.h:387
    #5 0x555557094acd in void std::vector<std::unique_ptr<Char, std::default_delete<Char> >, std::allocator<std::unique_ptr<Char, std::default_delete<Char> > > >::_M_realloc_append<std::unique_ptr<Char, std::default_delete<Char> > >(std::unique_ptr<Char, std::default_delete<Char> >&&) /usr/include/c++/15/bits/vector.tcc:572
    #6 0x55555708a719 in std::unique_ptr<Char, std::default_delete<Char> >& std::vector<std::unique_ptr<Char, std::default_delete<Char> >, std::allocator<std::unique_ptr<Char, std::default_delete<Char> > > >::emplace_back<std::unique_ptr<Char, std::default_delete<Char> > >(std::unique_ptr<Char, std::default_delete<Char> >&&) /usr/include/c++/15/bits/vector.tcc:123
    #7 0x5555573cd598 in std::vector<std::unique_ptr<Char, std::default_delete<Char> >, std::allocator<std::unique_ptr<Char, std::default_delete<Char> > > >::push_back(std::unique_ptr<Char, std::default_delete<Char> >&&) /usr/include/c++/15/bits/stl_vector.h:1434
    #8 0x55555739a0b6 in create_mobile(MobIndexData*, Mud&) ~/xania-gate/_base-ec8e7644d1e8/src/db.cpp:1122
    #9 0x555557390af0 in reset_room(Room*, Mud&) ~/xania-gate/_base-ec8e7644d1e8/src/db.cpp:876
    #10 0x5555576c1b63 in Area::reset() ~/xania-gate/_base-ec8e7644d1e8/src/Area.cpp:84
    #11 0x5555576c16b9 in Area::update() ~/xania-gate/_base-ec8e7644d1e8/src/Area.cpp:78
    #12 0x55555738ecff in area_update(AreaList const&) ~/xania-gate/_base-ec8e7644d1e8/src/db.cpp:825
    #13 0x555557380822 in boot_db(Mud&) ~/xania-gate/_base-ec8e7644d1e8/src/db.cpp:285
    #14 0x55555700440c in main ~/xania-gate/_base-ec8e7644d1e8/src/main.cpp:21
    #15 0x7ffff682a600 in __libc_start_call_main ../sysdeps/nptl/libc_start_call_main.h:59
    #16 0x7ffff682a717 in __libc_start_main_impl ../csu/libc-start.c:360
    #17 0x555557003984 in _start (~/xania-gate/_base-ec8e7644d1e8/install/bin/xania+0x1aaf984) (BuildId: b38a2c9429a97c2af78e611d2fe06da5a208a6cc)
SUMMARY: AddressSanitizer: heap-use-after-free ~/xania-gate/_base-ec8e7644d1e8/src/update.cpp:240 in mobile_update
=========================== short test summary info ===========================
FAILED scenarios/test_live_rom24b6.py::test_char_list_survives_the_executioners_guards
ERROR scenarios/test_live_rom24b6.py::test_char_list_survives_the_executioners_guards
1 failed, 22 deselected, 1 error in 354.73s (0:05:54)
```

</details>

<details><summary>✅ Sim `pytest scenarios/test_live_rom24b6.py -k char_list_survives` on the branch</summary>

```
.                                                                        [100%]
1 passed, 22 deselected in 309.96s (0:05:09)
```

</details>
