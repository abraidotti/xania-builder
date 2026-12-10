# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Xania Builder researches, gates and ships changes to Xania: `python -m xania_builder <cmd>`, run from this folder. The README
documents every command. Cross-tool rules (upstream needs Sandro's OK, fail fast, WSL only through git) live in the
workspace `CLAUDE.md` one folder up.

## Commands

- `python -m pytest` runs the unit tests (85, ~20 s). They use a fake checkout in `tests/conftest.py` and need no
  build, WSL, Explorer or Sim. Run one file or test with `python -m pytest tests/test_ready.py -k <name>`.
- `python -m xania_builder doctor` checks `builder.toml` (copied from `builder.example.toml`, ignored by git).
- Exit codes on every command: **0** fine, **1** done but needs attention, **2** couldn't run. `--json` puts the
  result on stdout and the summary on stderr. Keep this contract: the workspace skills read it.

## Architecture

- **Stdlib only** (Python 3.12+, `tomllib`). Don't add dependencies; pytest is the only dev one.
- **Explorer is imported, Sim is run.** `config.py` appends the Explorer checkout to `sys.path`, and
  `research.py`/`idea.py` import `xania_explorer`. Sim runs as a subprocess (`python -m xania_sim … --json`) with
  its own interpreter. Its findings are read straight from `xania-sim/state/lore.db`.
- **The source index is lexical** (`source.py`): no compiler, calls matched by name. `research.py` (the dossier
  sections), `lifetime.py` and the string_view detector all build on it, so detectors have known false hits
  (`lifetime.KNOWN_FALSE`).
- **Everything that builds runs in WSL** through `gate.Shell`. It sends a bash script on stdin as bytes, because
  wsl.exe expands `$VARS` in arguments and text mode adds `\r`. On Linux it runs bash locally. Code reaches WSL
  by `git fetch` from the Windows checkout (`wsl_path` gives the `/mnt/c/...` form), never by copying files.
  WSL areas are `~/xania-gate`, `~/xania-regress` and `~/xania-wt`, and `disk.py`/`clean` manages them.
- **State lives in `dossiers/<slug>/`**: `dossier.md/json` (research), `analysis.md` (written by whoever makes the
  fix), `gate.toml`, then `gate.json/md` (prototype). `ready`, `ship` and `site` read these. `ship` builds the PR
  body from `analysis.md` and the gate.
- **Dossiers are published.** GitHub Pages rebuilds the site from `dossiers/` on `main`
  (`.github/workflows/pages.yml`). Gate output goes through `gate.redact` (home directories become `~`, user
  names become `user`), so keep any new logged output going through it.
- `ready.py` holds the shared text checks (section order, British spellings, reliability wording). `issue.py`
  reuses them, so a change there affects both `ready` and `issue-check`.
