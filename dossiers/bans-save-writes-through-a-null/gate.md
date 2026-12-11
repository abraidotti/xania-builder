# Gate: bans-save-writes-through-a-null

Branch `upstream/15-ban-save-null-file` at `2ee514a935` against base `ec8e7644d1`: **passed** in 3 min, 2026-12-11 09:58.

Environment: gcc g++-15 (Ubuntu 15.2.0-16ubuntu1) 15.2.0; cmake cmake version 4.2.3; os Ubuntu 26.04.1 LTS; distro Ubuntu-26.04

Changes: 2 files changed, 32 insertions(+)

- `2ee514a Bans::save: stop when the ban file can't be opened for writing`

| | Step | Expected | Result | Time |
|---|---|---|---|---|
| ✅ | clang-format (make check-format, as CI) | no formatting differences | clean | 2 s |
| ✅ | Debug build of the branch | it compiles (-Werror) | built in 9 s | 9 s |
| ✅ | Unit tests, Debug, the branch | every test passes | 1261 test cases and sections, all passed | 6 s |
| ✅ | Release build of the branch | it compiles (-Werror) | built in 7 s | 7 s |
| ✅ | Unit tests, Release, the branch | every test passes | 1261 test cases and sections, all passed | 0 s |
| ✅ | Debug build of the base with the branch's tests | it compiles (-Werror) | built in 9 s | 9 s |
| ➖ | Unit tests, Debug, the base with the branch's tests | the new tests fail here (they pin the bug) | 1 of 751 failed: bans/permanent, ban file can't be written/ban site | 4 s |
| ✅ | Release build of the base with the branch's tests | it compiles (-Werror) | built in 7 s | 7 s |
| ➖ | Unit tests, Release, the base with the branch's tests | the new tests fail here (they pin the bug) | 0 of 99 failed | 0 s |
| ✅ | The new tests, before and after the change | each new test fails or aborts on the base in at least one build, and passes on the branch | 2 of 2 new tests pin the fix | 0 s |
| ✅ | Sim `smoke` on the branch | it runs and finds no crash | no crash in 21 s | 21 s |
| ✅ | Sim `pytest scenarios/test_live_rom24b6.py -k permban_survives` on the base | xania crashes in Bans::save (SIGSEGV in fmt::print on the null FILE*) | pytest exit 1: 1 failed, 22 deselected, 1 error in 52.22s | 53 s |
| ✅ | Sim `pytest scenarios/test_live_rom24b6.py -k permban_survives` on the branch | xania replies "Bans updated." and stays up | pytest exit 0: 1 passed, 22 deselected in 26.49s | 27 s |
| ➖ | Builder's detectors on the focus, base against branch | no string_view indexed like a C string, and no char put back in a room after a call that may have killed it, is left in the focus | doesn't apply: no detector flags the focus, before or after | 0 s |

## The new tests, before and after

| Test | Base, Debug | Base, Release | Branch, Debug | Branch, Release | |
|---|---|---|---|---|---|
| bans/ban site/permanent, ban file can't be written | fail | aborted | pass | pass | pins the fix |
| bans/ban site/temporary, ban file can't be written | fail | fail | pass | pass | pins the fix |

## Detectors, base against branch

| Function | Base | Branch |
|---|---|---|
| `Bans::save` | none | none |
| `do_permban` | none | none |

## Logs

<details><summary>➖ Unit tests, Debug, the base with the branch's tests</summary>

```
==812==ERROR: AddressSanitizer: SEGV on unknown address 0x03e80000032c (pc 0x5f82028e2aa1 bp 0x7fff787577d0 sp 0x7fff787577d0 T0)
```

</details>

<details><summary>✅ Sim `smoke` on the branch</summary>

```
smoke: Smoke: create a bot, look, quit (21 s, Xania 2ee514a935)
  transcript: runs\20261211-095951\Smokea.log
  result: clean
```

</details>

<details><summary>✅ Sim `pytest scenarios/test_live_rom24b6.py -k permban_survives` on the base</summary>

```
        buffer = <optimized out>
#2  0x00005555576d80df in fmt::v12::print<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> > const&, int const&, std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> > > (f=0x0, fmt=...) at ~/.conan2/p/b/fmtb0dcc6566c971/p/include/fmt/base.h:2980
        va = {args = {{{no_value = {<No data fields>}, int_value = -171160160, uint_value = 4123807136, long_long_value = 136614148591008, ulong_long_value = 136614148591008, int128_value = 202914321424953658784, uint128_value = 202914321424953658784, bool_value = 160, char_value = -96 '\240', float_value = -5.17970206e+32, double_value = 6.7496357554668389e-310, long_double_value = <invalid float value>, pointer = 0x7c3ff5cc4da0, string = {data = 0x7c3ff5cc4da0 "example.com", size = 11}, custom = {value = 0x7c3ff5cc4da0, format = 0xb}, named_args = {data = 0x7c3ff5cc4da0, size = 11}}}, {{no_value = {<No data fields>}, int_value = 100, uint_value = 100, long_long_value = 100, ulong_long_value = 100, int128_value = 2537833332573577120876324632658020, uint128_value = 2537833332573577120876324632658020, bool_value = 100, char_value = 100 'd', float_value = 1.40129846e-43, double_value = 4.9406564584124654e-322, long_double_value = <invalid float value>, pointer = 0x64, string = {data = 0x64 <error: Cannot access memory at address 0x64>, size = 137576220629120}, custom = {value = 0x64, format = 0x7d1ff5c29880}, named_args = {data = 0x64, size = 137576220629120}}}, {{no_value = {<No data fields>}, int_value = -190505248, uint_value = 4104462048, long_long_value = 136339251338976, ulong_long_value = 136339251338976, int128_value = 36893624486670442208, uint128_value = 36893624486670442208, bool_value = 224, char_value = -32 '\340', float_value = -1.04657617e+32, double_value = 6.7360540266303215e-310, long_double_value = <invalid float value>, pointer = 0x7bfff4a51ee0, string = {data = 0x7bfff4a51ee0 "AF", size = 2}, custom = {value = 0x7bfff4a51ee0, format = 0x2}, named_args = {data = 0x7bfff4a51ee0, size = 2}}}}}
#3  Bans::save (this=0x7d7ff5be0278) at ~/xania-gate/_base-ec8e7644d1e8/src/Ban.cpp:164
        ban = std::unique_ptr<const Ban> = {get() = 0x7c3ff5cc4d90}
        __for_range = std::vector of length 1, capacity 1 = {std::unique_ptr<const Ban> = {get() = 0x7c3ff5cc4d90}}
        __for_begin = std::unique_ptr<const Ban> = {get() = 0x7c3ff5cc4d90}
        __for_end = std::unique_ptr<const Ban> = {get() = 0x0}
        fp = 0x0
        found = true
#4  0x00005555576d5a18 in Bans::ban_site (this=0x7d7ff5be0278, ch=0x7d5ff5e23680, args=..., is_permanent=true) at ~/xania-gate/_base-ec8e7644d1e8/src/Ban.cpp:111
        ban_type_flag = 33
        site_arg = "example.com"
        site = "example.com"
        ban_type_arg = "all"
#5  0x00005555576d26dd in do_permban (ch=0x7d5ff5e23680, args=...) at ~/xania-gate/_base-ec8e7644d1e8/src/Ban.cpp:37
No locals.
#6  0x000055555784b412 in std::__invoke_impl<void, void (*&)(Char*, ArgParser), Char*, ArgParser> (__f=@0x7c2ff5da7680: 0x5555576d2324 <do_permban(Char*, ArgParser)>) at /usr/include/c++/15/bits/invoke.h:63
No locals.
#7  0x0000555557847e51 in std::__invoke_r<void, void (*&)(Char*, ArgParser), Char*, ArgParser> (__fn=@0x7c2ff5da7680: 0x5555576d2324 <do_permban(Char*, ArgParser)>) at /usr/include/c++/15/bits/invoke.h:113
No locals.
=========================== short test summary info ===========================
FAILED scenarios/test_live_rom24b6.py::test_permban_survives_an_unwritable_ban_file
ERROR scenarios/test_live_rom24b6.py::test_permban_survives_an_unwritable_ban_file
1 failed, 22 deselected, 1 error in 52.22s
```

</details>

<details><summary>✅ Sim `pytest scenarios/test_live_rom24b6.py -k permban_survives` on the branch</summary>

```
.                                                                        [100%]
1 passed, 22 deselected in 26.49s
```

</details>
