# dotfiles — CLAUDE.md

Nix flake + Home Manager dotfiles for multiple users and machines. Application configs live under `stow/` and are linked by Home Manager (or GNU Stow as fallback).

## Core composition

```
flake.nix           # Declares homeConfigurations; composes user + profile + home.nix
home.nix            # Defines myconfig options, imports all modules
users/*.nix         # Sets username and stateVersion per user
profiles/*.nix      # Toggles feature flags (devtools, desktop, software, fonts)
modules/            # Feature implementations gated on myconfig.features.*
stow/               # Raw dotfiles, mirroring ~/ paths for Home Manager symlinks or stow
```

## Active targets (flake.nix)

| Target | User file | Profile |
|---|---|---|
| `crayon@nixos`, `crayon@nixie` | `users/crayon.nix` | `desktop` |
| `nova@nixos` | `users/nova.nix` | `desktop` |
| `kaungminkhant@DESKTOP-JA8S7GL` | `users/kaungminkhant.nix` | `desktop` |
| `crayon@nixoswsl` | `users/crayon.nix` | `cli-dev` |
| `vscode@codespaces` | `users/vscode.nix` | `codespace` |

## Feature flags (`myconfig.features`)

| Flag | Enables |
|---|---|
| `desktop` | Wayland/Niri, terminals, Noctalia bar, WezTerm, cursor |
| `devtools` | Dev language toolchains + LSPs |
| `software` | Spotify, Chrome, Obsidian, Brave, Discord, Steam |
| `codingAgents` | claude-code, OpenCode, fabric-ai, ollama, graphify, `ocd`/`kilo` aliases |
| `fonts` | JetBrains Mono Nerd, Cascadia Code, Inter, Noto |
| `hyprland` | Hyprland config symlink (the compositor itself comes from NixOS) |

`profiles/desktop.nix` sets all of them to `true`. `profiles/cli-dev.nix` sets only `devtools`, `fonts` and `codingAgents`.

## Module map

```
modules/base/
  packages.nix     # Base packages + per-flag optionals; cursor config
  shell.nix        # Shell config
  cli-tools.nix    # CLI tooling
modules/features/
  desktop.nix      # WezTerm; optional software packages (Spotify, browsers, etc.)
  dev-tools.nix    # Dev tools
  coding-agents.nix # AI coding agents (claude-code, opencode, fabric, ollama, graphify)
  fonts.nix        # Font packages
  noctalia.nix     # Noctalia bar (noctalia-flake homeModule + stow/noctalia symlink)
modules/system/
  codespace.nix    # Codespaces-specific overrides
modules/wayland/
  default.nix      # Niri homeModule import + niri config symlink
  hyprland.nix     # Hyprland config symlink, gated on features.hyprland
  packages.nix     # Wayland packages: terminals (alacritty/kitty/ghostty), fuzzel,
                   # swaylock/swayidle/swaybg, mako, grim/slurp, wl-clipboard
```

## Stow packages → home paths

| Package | Linked to |
|---|---|
| `nvim/` | `~/.config/nvim/` |
| `tmux/` | `~/.tmux.conf` |
| `wezterm/` | `~/.wezterm.lua` |
| `alacritty/` | `~/.config/alacritty/` |
| `ghostty/` | `~/.config/ghostty/` |
| `kitty/` | `~/.config/kitty/` |
| `fuzzel/` | `~/.config/fuzzel/` |
| `niri/` | `~/.config/niri/` |
| `hypr/` | `~/.config/hypr/` |
| `noctalia/` | `~/.config/noctalia/` |
| `starship/` | `~/.config/starship/` |
| `opencode/` | `~/.config/opencode/` |
| `bun/` | `~/.config/bun/` |

Home Manager links these via `mkOutOfStoreSymlink` so edits in `stow/` take effect immediately without rebuilding. Manual Stow: `cd stow && stow */`.

## Flake inputs

- `nixpkgs` — nixos-unstable
- `home-manager` — follows nixpkgs
- `niri` — sodiboo/niri-flake
- `noctalia` — noctalia-dev/noctalia (v5+; must not follow nixpkgs, or the cachix cache misses)

## Apply config

```bash
# From dotfiles root
home-manager switch --flake .#<user>@<host>
# e.g.
home-manager switch --flake .#nova@nixos
# Or with nh
nh home switch .
```

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- For codebase questions, first run `graphify query "<question>"` when graphify-out/graph.json exists. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
