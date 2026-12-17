# tmux-which-key contributor guide

## What This Project Does

tmux-which-key is a tmux plugin that displays a customizable popup menu for discovering and executing tmux commands. Users write a YAML config; a Python builder transpiles it to a tmux script; that script is sourced at tmux startup.

## Build

The core build step converts `config.yaml` → `plugin/init.tmux`:

```bash
python3 plugin/build.py config.yaml plugin/init.tmux
```

For a local config, reload through the plugin to reconcile changed bindings:

```bash
./plugin.sh.tmux
```

Python 3.8 is the minimum supported version — CI tests a 3.8 + 3.13 matrix, and `.python-version` pins 3.8.16 so local version managers pick a compatible interpreter (version managers without 3.8 installed will fall through to a newer one, which is fine for running; just keep `build.py` 3.8-compatible). PyYAML is the only dependency and is **not** bundled with Python — install it with `python3 -m pip install pyyaml`. If `make test` (or `git release`, which runs it) fails with "PyYAML not found" and installing isn't an option, run the suite without touching the environment: `make test PYTHON="uv run --no-project --with pyyaml python3"`.

Run the Python unit tests with:

```bash
python3 -m unittest discover -s tests
```

Or use the `Makefile`, which is what CI runs — `make test` chains `unit` (the unittest
suite), `validate` (`build.py --validate config.example.yaml`, a parse/validate pass that
emits no output), `generated-init` (checks `plugin/init.example.tmux` matches generated
output), `shellcheck`, and `smoke` (integration tests with private tmux servers and
an attached terminal client). Override `TMUX_BIN` to test another tmux executable.
CI also runs against tmux 3.8 to check synchronized menu redraws. To validate a config
without building, run `python3 plugin/build.py --validate config.yaml`.

## Architecture

```
plugin.sh.tmux      # TPM entry point — copies example configs, runs build.py, sources init.tmux
plugin/build.py     # Python builder: parses config.yaml, emits tmux script
config.example.yaml # User-facing config template (gitignored config.yaml is the live copy)
config.schema.yaml  # JSON Schema for the config — editor/tooling validation, not wired into the build
plugin/init.tmux    # User-local generated output — do not edit by hand (gitignored)
plugin/init.example.tmux # Checked-in fallback generated from config.example.yaml
tests/test_build.py # Unit tests for build.py
demo/*.tape         # VHS tapes that generate the README demo gifs
```

### Data flow

1. On tmux start, `plugin.sh.tmux` resolves the config and output paths, including XDG overrides.
2. If `config.yaml` is missing, it copies `config.example.yaml` → `config.yaml`.
3. Unless `@tmux-which-key-disable-autobuild` is set, it invokes `build.py` when
   the config or builder is newer than the output, or config/output was created.
4. `build.py` reads `config.yaml`, validates it, and writes `plugin/init.tmux`; the
   plugin replaces the generated file only after a successful build. Disabled
   autobuild uses the checked-in example if the output is missing.
5. `plugin.sh.tmux` sources `plugin/init.tmux` into tmux, then retires previous shortcuts only if their definitions still match the plugin’s saved bindings.

### build.py internals

Key classes: `Config`, `Menu`, `MenuItem`, `Macro`, `Keybindings`, `Position`, `UserOption`, `CustomVariable`.

The builder outputs three kinds of tmux constructs:
- **User options** (`@wk_cfg_*`) — runtime settings (colors, position, keybinding names)
- **Menu definitions** (`@wk_menu_*`) — stored as tmux user options, referenced by key
- **Command aliases** — macros are registered as `command-alias` entries starting at `command_alias_start_index` (≥ 200 to avoid tmux built-ins)

### Naming conventions

| Prefix | Meaning |
|---|---|
| `@wk_cfg_*` | Config user options |
| `@wk_menu_*` | Menu definition user options |
| `show-wk-menu` | Exposed tmux command aliases |

### XDG support

When `@tmux-which-key-xdg-enable` is set, the plugin reads config from `$XDG_CONFIG_HOME/tmux/plugins/tmux-which-key/` and writes generated files to `$XDG_DATA_HOME/…` instead of the plugin directory. Check `@tmux-which-key-xdg-plugin-path` for a custom relative directory. Validate the active YAML before reloading. Menus that launch Orbit should pass `--client #{q:client_name}` so the popup targets the invoking client.

## Config reference

The YAML config requires:
- `command_alias_start_index` — integer ≥ 200
- `keybindings.prefix_table` — key string (e.g. `Space`)
- `items` — root menu items

Optional: `keybindings.root_table`, `title`, `position`, `custom_variables`, `macros`.

Item types: `command` (single tmux command), `submenu` (nested `Menu`), `macro` (named sequence), separator (`-`).

`transient: true` on an item re-shows the parent menu after execution (useful for resize loops).

## Pre-commit

`.pre-commit-config.yaml` runs the same `make test` chain as CI. Enable it once
with `pre-commit install` (requires [pre-commit](https://pre-commit.com), plus
python3 with PyYAML and `shellcheck` on PATH).

## Versioning and releases

SemVer, with the current version in `VERSION` and notes in a Keep a Changelog `CHANGELOG.md`.

**Keep the changelog current:** every user-facing change adds a bullet to the `## [Unreleased]` section of `CHANGELOG.md` in the same commit that makes the change. `git release` promotes and dates that section but does **not** author the notes — write them as work lands.

Cut a release with the maintainer's `git release <x.y.z>` helper (bumps `VERSION`, promotes the changelog `[Unreleased]` section, runs the tests, commits, and tags) — or do those steps by hand. Pushing a `v*` tag triggers `.github/workflows/release.yml`, which re-runs the checks, verifies the tag matches `VERSION`, and publishes a GitHub release from that version's changelog section.
