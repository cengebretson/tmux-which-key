# tmux-which-key

A plugin for tmux that allows users to select actions from a customizable popup
menu. Inspired by the likes of
[vscode-which-key](https://github.com/VSpaceCode/vscode-which-key),
[emacs-which-key](https://github.com/justbur/emacs-which-key), and
[which-key.nvim](https://github.com/folke/which-key.nvim), this plugin aims to
make users more effective at using tmux by reducing keyboard shortcut
memorization and increasing feature discoverability.

![Demo](https://vhs.charm.sh/vhs-7cpM1K8aaWiy7CTJ8Odide.gif)

## ✨ Features

- An action menu with many of the common tmux commands
- Mnemonic layout for easy memorization
- Easily customizable and extensible via YAML configuration
- Support for user macros (multiple commands in one action)
- Transient states (menus that stay open for repeated commands)
- Runs in pure tmux script for speed

### Demo

Here are a few examples of the plugin in action:

<!-- markdownlint-disable MD033 -->
<details>
<summary>Navigation</summary>

![Navigation](https://vhs.charm.sh/vhs-5COoRwS1Qd83LpJkVGgRUq.gif)

<blockquote>
<details>
<summary>Key presses</summary>

| Key | Action           |
| --- | ---------------- |
| w   | Windows menu     |
| /   | Split horizontal |

| Key | Action        |
| --- | ------------- |
| w   | Windows menu  |
| c   | Create window |

| Key | Action          |
| --- | --------------- |
| w   | Windows menu    |
| p   | Previous window |

| Key | Action        |
| --- | ------------- |
| w   | Windows menu  |
| w   | Select window |
| 2   | Window 2      |

</details>
</blockquote>

</details>

<details>
<summary>Changing layouts</summary>

![Layouts](https://vhs.charm.sh/vhs-5AcYRFnaoxilrEOxZPNYGn.gif)

<blockquote>
<details>
<summary>Key presses</summary>

| Key | Action           |
| --- | ---------------- |
| w   | Windows menu     |
| /   | Split horizontal |

| Key | Action         |
| --- | -------------- |
| w   | Windows menu   |
| -   | Split vertical |

| Key         | Action       |
| ----------- | ------------ |
| w           | Windows menu |
| l           | Layouts menu |
| l (6 times) | Next layout  |

| Key | Action      |
| --- | ----------- |
| p   | Panes menu  |
| p   | Select pane |
| 0   | Pane 0      |

</details>
</blockquote>

</details>

<details>
<summary>User macros</summary>

![Macros](https://vhs.charm.sh/vhs-22Bo8WL6Dyntg6grCXJ5R8.gif)

<blockquote>
<details>
<summary>Key presses</summary>

| Key | Action         |
| --- | -------------- |
| C   | Client menu    |
| P   | Plugins menu   |
| u   | Update plugins |

| Key | Action      |
| --- | ----------- |
| C   | Client menu |
| r   | Reload      |

</details>
</blockquote>

</details>
<!-- markdownlint-enable MD033 -->

## 📦 Installation

Requirements:

- tmux>=3.0
- Python 3.8+ with PyYAML for rebuilding YAML menus. XDG path resolution also requires Python.

### TPM ([Tmux Plugin Manager](https://github.com/tmux-plugins/tpm/tree/master#installing-plugins))

Add the plugin to the list of TPM plugins in your `~/.tmux.conf`:

```tmux
set -g @plugin 'cengebretson/tmux-which-key'
```

Hit `prefix` + <kbd>I</kbd> to install and load the plugin. On first load, the
plugin copies the example config into place and builds the tmux init script.

By default TPM tracks the `main` branch. To pin to a specific release, append the
tag to the plugin name:

```tmux
set -g @plugin 'cengebretson/tmux-which-key#v0.4.4'
```

### Manual installation

<!-- markdownlint-disable MD033 -->
<details>
<summary>Installation steps</summary>

1. Clone this repository:

```sh
git clone https://github.com/cengebretson/tmux-which-key "$HOME/.tmux/plugins/tmux-which-key"
```

2. Register the plugin in your `~/.tmux.conf`:

```tmux
run-shell '~/.tmux/plugins/tmux-which-key/plugin.sh.tmux'
```

3. Reload your tmux config to load the plugin:

```sh
tmux source-file $HOME/.tmux.conf
```

</details>
<!-- markdownlint-enable MD033 -->

## 🎬️ Quickstart

Once you've installed the plugin and reloaded your tmux config, you can open the
action using:

- The default root keybinding <kbd>ctrl</kbd> + <kbd>space</kbd>, or
- The default prefix keybinding `prefix` + <kbd>space</kbd>

## ⚙️ Configuration

Menus can be customized either by:

1. Editing `config.yaml` (requires python3), or
2. Editing `plugin/init.tmux` directly

### YAML config

> [!NOTE]
>
> This method requires python3 to be installed on your system. Most Unix systems
> ship with it installed by default these days, but the builder also requires
> PyYAML. If you don't have python3/PyYAML installed and aren't willing to use
> them, you'll need to edit `plugin/init.tmux` directly.

The default configuration is defined in `config.example.yaml`. Here's the
structure:

```yaml
# The starting index to use for the command-alias option, used for macros
# (required). This value must be at least 200
command_alias_start_index: 200
# The keybindings that open the action menu (required)
keybindings:
  prefix_table: Space # The keybinding for the prefix key table (required)
  root_table: C-Space # The keybinding for the root key table (optional, must not be your prefix)
# The menu title config (optional)
title:
  style: align=centre,bold # The title style
  prefix: tmux # A prefix added to every menu title
  prefix_style: fg=green,align=centre,bold # The prefix style
# The menu position (optional)
position:
  x: R
  y: P
# tmux-only environment variables that can be used in commands and macros
# (optional)
custom_variables:
  - name: my_var
    value: my_value
# User-defined macros that can be triggered by the menu (optional)
macros:
  - name: restart-pane # The macro name
    commands: # The macro commands
      - "respawnp -k -c #{pane_current_path}"
      - display "#{log_info} Pane restarted"
# The root menu items (required)
items:
  - name: Next pane
    key: space # The key that triggers this action
    command: next-pane # A command to run
  - name: Respawn pane
    key: R
    macro: restart-pane # A custom macro (defined above)
  - separator: true # A menu separator
  - name: +Layout # A submenu
    key: l
    menu: # The submenu items
      - name: Next
        key: l
        command: nextl
        transient: true # Whether to keep the menu open until ESC is pressed
```

> [!IMPORTANT]
>
> `keybindings.root_table` must not be the same key as your tmux prefix. tmux
> matches the prefix first and never consults the root table for that key, so
> the binding is created but can never fire — the menu simply does not open.
> The shipped default is `C-Space`, which collides for anyone who uses
> `C-Space` as their prefix; pick another key (or open the menu with
> `prefix` + <kbd>Space</kbd>). The plugin prints a warning at load time when
> it detects the collision.

#### User options

##### @tmux-which-key-disable-autobuild

By default, TPM initialization rebuilds the menu when `config.yaml` or the
builder is newer than the generated script, or when config/output files are
first created. A failed rebuild stops initialization rather than loading stale
menus. If you manage the generated script yourself, disable automatic rebuilds
by adding this to your `~/.tmux.conf` **before** loading the plugin:

```tmux
set -g @tmux-which-key-disable-autobuild 1
# ...
set -g @plugin 'cengebretson/tmux-which-key'
```

##### @tmux-which-key-xdg-enable

Changes the location of configuration and init files to use XDG directories. By
default, these paths will be used instead of this plugin's installation
directory:

- `$XDG_CONFIG_HOME/tmux/plugins/tmux-which-key/config.yaml`
- `$XDG_DATA_HOME/tmux/plugins/tmux-which-key/init.tmux`.

The relative path from `XDG_*_HOME` can be changed using the
`@tmux-which-key-xdg-plugin-path` option for additional customization.

```tmux
set -g @tmux-which-key-xdg-enable 1
set -g @tmux-which-key-xdg-plugin-path tmux/plugins/tmux-which-key # default

# ...

set -g @plugin 'cengebretson/tmux-which-key'
```

This allows the plugin to also be used with immutable or declarative operating
systems.

> [!NOTE]
>
> XDG path support uses python3 for portable path resolution on macOS, Linux,
> and other Unix-like systems.

### Manual config

Set `@tmux-which-key-disable-autobuild 1` before loading the plugin if you
maintain the init script by hand. Otherwise a later rebuild can overwrite
your edits. With XDG enabled, use the configured data directory.

> [!TIP]
>
> I strongly recommend using the YAML config to customize your action menu because
> editing tmux script can be error-prone and difficult to debug.

### Open Orbit from a menu

Add this entry under `items` using a free key. Adjust the plugin path for
your TPM installation. Passing the client name keeps the popup on the
terminal that opened the menu.

```yaml
- name: Orbit Workspace
  key: j
  command: 'run-shell -b "~/.config/tmux/plugins/tmux-orbit/scripts/launch.sh --client #{q:client_name} --workspace"'
```

Use `--inbox` for attention requests with tmux-attention installed. Reload
your tmux config after editing the active YAML file.

## 🧪 Development

Run the local check suite with:

```sh
make test
```

This runs the Python unit tests, validates the example config, verifies
`plugin/init.example.tmux` matches generated output, checks `plugin.sh.tmux`
with ShellCheck when available, and exercises generated menus in private tmux
servers. The smoke tests attach a terminal client to check submenu navigation,
transient actions, idle redraws, and status updates. On tmux 3.7 and newer they
also check that transitions use a single synchronized output frame. CI covers
the distribution's tmux and tmux 3.8.

Run `make unit` for builder-only tests, or `make smoke` for tmux integration
tests. Override `TMUX_BIN` to test another tmux executable. Smoke tests allocate
their own temporary sockets and files and clean them up when finished.

Validate a config without writing generated output:

```sh
python3 plugin/build.py --validate config.yaml
```

### Zsh

You can open tmux-which-key from the command line by running its tmux alias:

```sh
tmux show-wk-menu-root
```

You can trigger the menu with <kbd>Space</kbd> from vicmd mode--similarly to
[Spacemacs](https://github.com/syl20bnr/spacemacs) or
[VSpaceCode](https://github.com/VSpaceCode/VSpaceCode)--by adding a ZLE widget
and keybinding to your `~/.zshrc`:

```sh
tmux-which-key() { tmux show-wk-menu-root ; }
zle -N tmux-which-key
bindkey -M vicmd " " tmux-which-key
```

## ❓ Known issues

### Menu or submenu doesn't appear

Menus will silently fail to open if the number of items causes them to exceed
the height of the terminal. If you run into this issue frequently, consider
breaking your menu into multiple submenus.

### Plugin overrides custom aliases

tmux-which-key uses tmux `command-alias` to execute certain actions, such as
macros, quickly. `command-alias` is a global option, though, so these actions
can collide with user aliases or ones defined by other plugins.

This plugin's aliases start at index 200 by default, but if there are already
aliases mapped in this range, you can change the default starting index in
`config.yaml`.

## Similar projects

- [tmux-modal](https://github.com/whame/tmux-modal)
- [tmux-menus](https://github.com/jaclu/tmux-menus)
- [tmux-easy-menu](https://github.com/ja-sonyun/tmux-easy-menu)
- [tmux-pain-control](https://github.com/tmux-plugins/tmux-pain-control)

## Resources

- `man tmux`
- [Tmux Wiki](https://github.com/tmux/tmux/wiki)
- [How to create Tmux plugins](https://github.com/tmux-plugins/tpm/blob/master/docs/how_to_create_plugin.md)
- [The Tao of tmux](https://leanpub.com/the-tao-of-tmux/read)
