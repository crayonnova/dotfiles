#!/usr/bin/env python3
"""Generate site/data.json (apps + keybindings cheatsheet) from the dotfiles.

Run from the repo root:  python3 site/build.py [--check]
Stdlib only. Parsers are forgiving: lines they cannot parse are skipped.
"""
import json
import re
import shlex
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/crayonnova/dotfiles"
OUT = ROOT / "site" / "data.json"

# ---------------------------------------------------------------- helpers

def read(rel):
    try:
        return (ROOT / rel).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""

MODS = {"mod": "Mod", "super": "Super", "win": "Super", "logo": "Super", "cmd": "Super",
        "ctrl": "Ctrl", "control": "Ctrl", "c": "Ctrl", "alt": "Alt", "m": "Alt", "option": "Alt",
        "shift": "Shift", "s": "Shift"}
MOD_ORDER = ["Super", "Mod", "Ctrl", "Alt", "Shift"]
KEYS = {"slash": "/", "return": "Enter", "enter": "Enter", "escape": "Esc", "esc": "Esc",
        "page_down": "PageDown", "page_up": "PageUp", "pagedown": "PageDown", "pageup": "PageUp",
        "minus": "-", "equal": "=", "bracketleft": "[", "bracketright": "]", "comma": ",",
        "period": ".", "space": "Space", "tab": "Tab", "backspace": "Backspace",
        "wheelscrolldown": "Wheel Down", "wheelscrollup": "Wheel Up",
        "wheelscrollleft": "Wheel Left", "wheelscrollright": "Wheel Right",
        "mouse_down": "Wheel Down", "mouse_up": "Wheel Up",
        "mouse_left": "Wheel Left", "mouse_right": "Wheel Right",
        "mouse:272": "Left Drag", "mouse:273": "Right Drag"}

def fmt_key(mods, key):
    """mods: iterable of raw modifier names; key: raw key name -> 'Ctrl+Shift+H'."""
    ms = {MODS[m.lower()] for m in mods if m.lower() in MODS}
    k = key.strip()
    k = KEYS.get(k.lower(), k.upper() if len(k) == 1 else (k if k.startswith("XF86") else k[:1].upper() + k[1:]))
    return "+".join([m for m in MOD_ORDER if m in ms] + [k])

def humanize(s):
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", s).replace("-", " ").replace("_", " ").strip()
    return s[:1].upper() + s[1:].lower() if s else s

CAT_ORDER = ["Apps & launchers", "Windows & focus", "Monitors", "Workspaces", "Columns", "Sizing",
             "Floating", "Screenshots", "Media & hardware keys", "Mouse", "System", "Misc"]

def classify(keys, action, spawn=False):
    a = action.lower()
    if "wheel" in keys.lower() or "drag" in keys.lower():
        return "Mouse"
    if "XF86" in keys:
        return "Media & hardware keys"
    for pat, cat in [(r"screenshot", "Screenshots"), (r"monitor", "Monitors"),
                     (r"workspace", "Workspaces"),
                     (r"width|height|maximi|fullscreen|expand|center|fit |preset", "Sizing"),
                     (r"consume|expel|tabbed", "Columns"), (r"float", "Floating"),
                     (r"quit|lock|session|power|passthrough|inhibit|overview|hotkey", "System")]:
        if re.search(pat, a):
            return cat
    if spawn:
        return "Apps & launchers"
    if re.match(r"(focus|move|close|swap)", a):
        return "Windows & focus"
    return "Misc"

def group(pairs, order=None):
    """pairs: [(category, keys, action)] -> groups list; dedupes, collapses 1..9 runs."""
    cats = {}
    for cat, keys, action in pairs:
        if (keys, action) not in [(b["keys"], b["action"]) for b in cats.setdefault(cat, [])]:
            cats[cat].append({"keys": keys, "action": action})
    for cat, binds in cats.items():  # collapse "Mod+1".."Mod+9" style runs
        runs = {}
        for b in binds:
            km, am = re.match(r"^(.*?)([1-9])$", b["keys"]), re.match(r"^(.*?)([1-9])$", b["action"])
            if km and am and re.search(r"\D$", am.group(1)) is not None:
                runs.setdefault((km.group(1), am.group(1)), []).append(b)
        for (kp, ap), bs in runs.items():
            if len(bs) >= 3:
                cats[cat] = [b for b in cats[cat] if b not in bs]
                cats[cat].append({"keys": f"{kp}1–9", "action": f"{ap}1–9"})
    names = sorted(cats, key=lambda c: (order.index(c) if order and c in order else 99, c))
    return [{"category": c, "binds": cats[c]} for c in names if cats[c]]

CMD_NAMES = [(r"set-volume .*\+", "Volume up"), (r"set-volume .*-", "Volume down"),
             (r"set-mute @DEFAULT_AUDIO_SINK@", "Mute audio"),
             (r"set-mute @DEFAULT_AUDIO_SOURCE@", "Mute microphone"),
             (r"playerctl play-pause", "Play / pause"), (r"playerctl stop", "Stop playback"),
             (r"playerctl previous", "Previous track"), (r"playerctl next", "Next track"),
             (r"brightnessctl.*\+", "Brightness up"), (r"brightnessctl.*-", "Brightness down"),
             (r"orca", "Toggle screen reader (orca)"),
             (r"handy --toggle", "Toggle Handy transcription"), (r"handy --cancel", "Cancel Handy transcription"),
             (r"screenshot-region", "Screenshot region"), (r"screenshot-fullscreen", "Screenshot screen"),
             (r"session lock", "Lock screen"), (r"panel-toggle session", "Session menu"),
             (r"hypr-ws\.sh next", "Focus workspace down"), (r"hypr-ws\.sh prev", "Focus workspace up"),
             (r"hypr-ws\.sh movenext", "Move column to workspace down"),
             (r"hypr-ws\.sh moveprev", "Move column to workspace up"),
             (r"hypr-ws\.sh switch (\d)", "Focus workspace {0}"), (r"hypr-ws\.sh move (\d)", "Move column to workspace {0}"),
             (r"hypr-ws\.sh reconcile", "Re-sync workspaces to monitors"),
             (r"hypr-cycle-size\.sh height", "Cycle preset window height"),
             (r"hypr-cycle-size\.sh reset", "Reset window height"),
             (r"hypr-screenshot-window", "Screenshot window")]

def describe_cmd(cmd):
    cmd = cmd.strip()
    for pat, name in CMD_NAMES:
        m = re.search(pat, cmd)
        if m:
            return name.format(*m.groups("")) if "{" in name else name
    return "Run " + (cmd if len(cmd) <= 40 else Path(cmd.split()[0]).name)

# ------------------------------------------------------------------- niri

def depth(s):
    s = re.sub(r'"(?:\\.|[^"\\])*"', '""', s)
    return s.count("{") - s.count("}")

def niri_action(body):
    name = body.split()[0]
    q = re.findall(r'"((?:\\.|[^"\\])*)"', body)
    if name == "spawn":
        return describe_cmd(" ".join(q)), True
    if name == "spawn-sh":
        return describe_cmd(q[0] if q else ""), True
    if name == "set-column-width" and q:
        return ("Shrink" if q[0].startswith("-") else "Grow") + f" column width {q[0].lstrip('+-')}", False
    if name == "set-window-height" and q:
        return ("Shrink" if q[0].startswith("-") else "Grow") + f" window height {q[0].lstrip('+-')}", False
    if name == "quit":
        return "Quit niri (asks to confirm)", False
    arg = body.split(None, 1)[1].rstrip("; ") if len(body.split(None, 1)) > 1 else ""
    return humanize(name) + (" " + arg.strip('"') if arg else ""), False

def parse_niri():
    pairs, buf, inside = [], "", False
    for line in read("stow/niri/.config/niri/config.kdl").splitlines():
        s = line.strip()
        if not inside:
            inside = s == "binds {"
            continue
        if not buf and (not s or s.startswith("//")):
            continue
        if not buf and s == "}":
            break
        buf += line + "\n"
        if depth(buf) > 0:
            continue
        stmt, buf = buf.strip(), ""
        try:
            m = re.match(r'^(\S+)((?:\s+[\w-]+=(?:"[^"]*"|\S+))*)\s*\{\s*(.*?)\s*;?\s*\}$', stmt, re.S)
            if not m:
                continue
            key, props, body = m.groups()
            if not body:
                continue
            action, spawn = niri_action(body)
            t = re.search(r'hotkey-overlay-title="([^"]*)"', props)
            if t:
                action = t.group(1)
            parts = key.split("+")
            keys = fmt_key(parts[:-1], parts[-1])
            pairs.append((classify(keys, action, spawn), keys, action))
        except Exception:
            continue
    return {"tool": "Niri", "id": "niri", "source": "stow/niri/.config/niri/config.kdl",
            "note": "Mod = Alt (Super when niri runs nested)", "groups": group(pairs, CAT_ORDER)}

# --------------------------------------------------------------- hyprland

DIRS = {"l": "left", "r": "right", "u": "up", "d": "down"}

def hypr_action(disp, arg):
    a = arg.strip()
    d = DIRS.get(a[-1:], "") if len(a) == 1 or a[-2:-1] in (" ", ":") else ""
    if disp == "exec":
        return describe_cmd(a), True
    if disp == "killactive":
        return "Close window", False
    if disp == "layoutmsg":
        if a.startswith("focus"):
            return f"Focus {'window' if d in ('up', 'down') else 'column'} {d}", False
        if a.startswith("swapcol"):
            return f"Move column {d}", False
        table = {"consume_or_expel prev": "Consume or expel window left", "consume_or_expel next": "Consume or expel window right",
                 "consume": "Consume window into column", "expel": "Expel window from column",
                 "colresize +conf": "Cycle preset column width", "colresize -0.1": "Shrink column width 10%",
                 "colresize +0.1": "Grow column width 10%", "fit active": "Maximize column",
                 "fit expand": "Expand column to available width", "fit visible": "Fit visible columns",
                 "center": "Center column"}
        return table.get(a, humanize(a)), False
    if disp == "movewindow":
        return (f"Move column to monitor {d}" if a.startswith("mon:") else f"Move window {d}"), False
    if disp == "focusmonitor":
        return f"Focus monitor {d}", False
    table = {"togglegroup": "Toggle tabbed column", "togglefloating": "Toggle floating",
             "fullscreen": "Fullscreen window", "cyclenext": "Switch focus between floating and tiling",
             "dpms": "Power off monitors", "resizeactive": ("Shrink" if "-" in a else "Grow") + " window height 10%"}
    if disp == "submap":
        return ("Pass all keys through (inhibit shortcuts)" if a == "passthrough" else "Leave passthrough mode"), False
    return table.get(disp, humanize(disp)), False

def parse_hypr():
    pairs = []
    for line in read("stow/hypr/.config/hypr/hyprland.conf").splitlines():
        try:
            line = re.sub(r"\s+#.*$", "", line.strip())
            m = re.match(r"^bind([a-z]*)\s*=\s*(.*)$", line)
            if not m:
                continue
            flags, rest = m.groups()
            f = [x.strip() for x in rest.split(",", 4 if "d" in flags else 3)]
            mods, key = f[0], f[1]
            if "m" in flags:  # mouse binds
                disp, desc = f[2], None
                action, spawn = ("Drag to move window" if disp == "movewindow" else "Drag to resize window"), False
            elif "d" in flags:
                desc, disp, arg = f[2], f[3], f[4] if len(f) > 4 else ""
                action, spawn = hypr_action(disp, arg)
            else:
                f += [""] * (4 - len(f))
                desc, (disp, arg) = None, (f[2], f[3])
                action, spawn = hypr_action(disp, arg)
            if desc:
                action = desc
            mlist = [{"$mod": "mod", "$sup": "super"}.get(x.lower(), x) for x in mods.split()]
            keys = fmt_key(mlist, key)
            if "m" in flags:
                keys = fmt_key(mlist, key)
            pairs.append((classify(keys, action, spawn), keys, action))
        except Exception:
            continue
    return {"tool": "Hyprland", "id": "hyprland", "source": "stow/hypr/.config/hypr/hyprland.conf",
            "note": "Mod = Alt, Super = Super (same layout as the niri binds)", "groups": group(pairs, CAT_ORDER)}

# ------------------------------------------------------------------- tmux

TMUX_NAMES = [(r"new-window", "New window"), (r"kill-window", "Kill window"),
              (r"split-window -h", "Split pane side by side (keeps cwd)"),
              (r"split-window -v", "Split pane top/bottom (keeps cwd)"),
              (r"select-pane -([LDUR])", None), (r"resize-pane -([LDUR]) (\d+)", None),
              (r"source-file", "Reload tmux config"), (r"send-prefix", "Send prefix to nested tmux"),
              (r"begin-selection", "Begin selection"), (r"copy-selection", "Copy selection")]
TMUX_DIR = {"L": "left", "D": "down", "U": "up", "R": "right"}

def tmux_action(cmd):
    for pat, name in TMUX_NAMES:
        m = re.search(pat, cmd)
        if m:
            if name:
                return name
            d = TMUX_DIR[m.group(1)]
            return f"Focus pane {d}" if "select" in pat else f"Resize pane {d} by {m.group(2)}"
    return humanize(cmd.split()[0]) if cmd.split() else cmd

def tmux_key(k):
    m = re.match(r"^(?:([CMS])-)+", k)
    mods = re.findall(r"([CMS])-", m.group(0)) if m else []
    base = k[len(m.group(0)):] if m else k
    return fmt_key(mods + (["shift"] if len(base) == 1 and base.isupper() else []), base)

def parse_tmux():
    pairs = []
    for line in read("stow/tmux/.tmux.conf").splitlines():
        s = line.strip()
        if not re.match(r"^bind(-key)?\s", s):
            continue
        try:
            toks = shlex.split(s.replace("\\;", ";"), comments=True)[1:]
            root, table, i = False, "prefix", 0
            while i < len(toks) and re.match(r"-[a-zA-Z]+$", toks[i]):
                if toks[i] == "-n":
                    root = True
                elif toks[i] == "-T":
                    i += 1
                    table = toks[i]
                i += 1
            key, cmd = toks[i], toks[-1] if toks[i + 1].startswith(("if-shell",)) else " ".join(toks[i + 1:])
            k = tmux_key(key)
            action = tmux_action(cmd)
            if root:
                cat, disp = "Pane navigation (vim-aware)", k
            elif table == "copy-mode-vi":
                cat, disp = "Copy mode (vi)", k
            else:
                disp = "Prefix " + k.replace("Ctrl+", "Ctrl+")
                cat = ("Windows" if "window" in action.lower() else "Panes" if "pane" in action.lower() else "General")
            pairs.append((cat, disp, action))
        except Exception:
            continue
    return {"tool": "tmux", "id": "tmux", "source": "stow/tmux/.tmux.conf", "note": "Prefix = Ctrl+A",
            "groups": group(pairs, ["General", "Windows", "Panes", "Pane navigation (vim-aware)", "Copy mode (vi)"])}

# ---------------------------------------------------------------- wezterm

def parse_wezterm():
    pairs = []
    for line in read("stow/wezterm/.wezterm.lua").splitlines():
        s = line.strip()
        if s.startswith("--"):
            continue
        m = re.match(r'^\{\s*key\s*=\s*"([^"]+)"\s*,(?:\s*mods\s*=\s*"([^"]+)"\s*,)?\s*action\s*=\s*(.+?)\s*\}\s*,?\s*(?:--.*)?$', s)
        if not m:
            continue
        try:
            key, mods, act = m.groups()
            keys = fmt_key((mods or "").split("|") if mods else [], key)
            name = re.search(r"action\.(\w+)", act)
            name = name.group(1) if name else act
            arg = re.search(r'\("?(\w+)"?\)', act)
            if name == "SendKey":
                action = "Delete word backward"
            elif name == "ActivatePaneDirection":
                action = f"Focus pane {arg.group(1).lower()}" if arg else "Focus pane"
            elif name == "SplitHorizontal":
                action = "Split pane left/right"
            elif name == "SplitVertical":
                action = "Split pane top/bottom"
            elif name == "CloseCurrentPane":
                action = "Close pane (no confirmation)"
            elif name == "Search":
                action = "Search scrollback (case-insensitive)"
            else:
                action = humanize(name)
            cat = ("Panes" if "ane" in name or "Split" in name else "Font size" if "Font" in name
                   else "Search & copy" if re.search("Search|QuickSelect|Copy", name) else "Misc")
            pairs.append((cat, keys, action))
        except Exception:
            continue
    return {"tool": "WezTerm", "id": "wezterm", "source": "stow/wezterm/.wezterm.lua",
            "note": "Default WezTerm bindings stay enabled; only custom ones are listed",
            "groups": group(pairs, ["Panes", "Font size", "Search & copy", "Misc"])}

# ----------------------------------------------------------------- neovim

NV_SKIP = {"n", "v", "x", "i", "t", "o", "s", "c"}

def nv_key(lhs):
    def tok(m):
        t = m.group(1)
        if t.lower() == "leader":
            return "Space "
        if t.lower() == "space":
            return "Space "
        mm = re.match(r"^([CcAaMmSs])-(.+)$", t)
        if mm:
            return fmt_key([mm.group(1)], mm.group(2)) + " "
        return KEYS.get(t.lower(), t) + " "
    return re.sub(r"<([^>]+)>", tok, lhs).strip()

def nv_strip(text):
    text = re.sub(r"--\[\[.*?\]\]", "", text, flags=re.S)
    return "\n".join(l for l in text.splitlines() if not l.strip().startswith("--"))

def nv_action(chunk, rhs):
    d = re.search(r'desc\s*=\s*"([^"]*)"', chunk)
    if d and d.group(1) != "which_key_ignore":
        return d.group(1)
    if rhs and re.match(r"<cmd>", rhs, re.I):
        return re.sub(r"</?cmd>|<cr>", "", rhs, flags=re.I).strip()
    return None

def nv_file(rel):
    text = nv_strip(read(rel))
    if re.search(r"if true then return", text):
        return []
    out = []
    # lazy.nvim `keys = { { "lhs", rhs, desc = ... } }` entries
    starts = [m for m in re.finditer(r'(?:^|[{,])\s*\{\s*"([^"]+)"', text, re.M)]
    for i, m in enumerate(starts):
        lhs = m.group(1)
        if lhs in NV_SKIP or not re.match(r"^(<[^>]+>.*|\[\[|\]\]|[a-z]{1,3})$", lhs):
            continue
        chunk = text[m.end(): starts[i + 1].start() if i + 1 < len(starts) else m.end() + 800]
        rm = re.match(r'\s*,\s*("([^"]*)"|nil|false|function)?', chunk)
        if rm and rm.group(1) in ("nil", "false"):
            continue
        action = nv_action(chunk, rm.group(2) if rm else None)
        if action:
            out.append((nv_key(lhs), action))
    # vim.keymap.set(mode, "lhs", rhs, { desc = ... })
    ks = list(re.finditer(r'vim\.keymap\.set\(\s*(?:\{[^}]*\}|"[^"]*")\s*,\s*"([^"]+)"', text))
    for i, m in enumerate(ks):
        chunk = text[m.end(): ks[i + 1].start() if i + 1 < len(ks) else m.end() + 600]
        chunk = chunk[:600]
        rm = re.match(r'\s*,\s*"([^"]*)"', chunk)
        action = nv_action(chunk, rm.group(1) if rm else None) or (
            "Delete word backward" if rm and rm.group(1) == "<C-w>" else None)
        if action:
            out.append((nv_key(m.group(1)), action))
    return out

def parse_nvim():
    base = ROOT / "stow/nvim/.config/nvim/lua"
    pairs = [("Core", k, a) for k, a in nv_file("stow/nvim/.config/nvim/lua/config/keymaps.lua")]
    for f in sorted((base / "plugins").glob("*.lua")):
        cat = f.stem
        pairs += [(cat, k, a) for k, a in nv_file(str(f.relative_to(ROOT)))]
    pairs = [p for p in pairs if p[1]]
    return {"tool": "Neovim", "id": "neovim", "source": "stow/nvim/.config/nvim/lua",
            "note": "LazyVim — defaults not listed; leader = Space",
            "groups": group(pairs, ["Core"])}

# ------------------------------------------------------------------ herdr

def parse_herdr():
    pairs, inkeys = [], False
    for line in read("stow/herdr/.config/herdr/config.toml").splitlines():
        s = line.strip()
        if s.startswith("["):
            inkeys = s == "[keys]"
            continue
        m = re.match(r"^(\w+)\s*=\s*(.+)$", s)
        if not inkeys or not m or s.startswith("#"):
            continue
        try:
            name, val = m.groups()
            if name == "prefix":
                continue
            action = humanize(name)
            cat = ("Workspaces" if "workspace" in name else "Tabs" if "tab" in name else
                   "Panes" if re.search("pane|split|zoom", name) else "Agents" if "agent" in name else "General")
            for k in re.findall(r'"([^"]+)"', val):
                parts = k.split("+")
                if parts[0] == "prefix":
                    disp = "Prefix " + fmt_key(parts[1:-1], parts[-1])
                else:
                    disp = fmt_key(parts[:-1], parts[-1])
                disp = disp.replace("1..9", "1–9").replace("..9", "–9")
                if disp.endswith("1–9"):
                    action_k = action + " 1–9"
                else:
                    action_k = action
                pairs.append((cat, disp, action_k))
        except Exception:
            continue
    return {"tool": "Herdr", "id": "herdr", "source": "stow/herdr/.config/herdr/config.toml",
            "note": "Prefix = Ctrl+B (herdr default); Super is the Win key",
            "groups": group(pairs, ["General", "Workspaces", "Tabs", "Panes", "Agents"])}

# ------------------------------------------------------------------- apps

APP_CATS = [("modules/features/desktop.nix", "Desktop apps"), ("modules/features/dev-tools.nix", "Dev tools"),
            ("modules/features/coding-agents.nix", "Coding agents"), ("modules/features/ollama.nix", "Coding agents"),
            ("modules/features/fonts.nix", "Fonts"), ("modules/wayland/packages.nix", "Wayland"),
            ("modules/base/cli-tools.nix", "CLI tools"), ("modules/features/noctalia.nix", "Desktop apps"),
            ("modules/base/shell.nix", "CLI tools"), ("modules/base/packages.nix", "Base"),
            ("modules/wayland/default.nix", "Wayland"), ("modules/wayland/hyprland.nix", "Wayland"),
            ("modules/features/mimeapps.nix", "Desktop apps"), ("modules/system/codespace.nix", "Codespaces")]
FEATURE_CATS = {"fonts": "Fonts", "desktop": "Desktop apps", "software": "Desktop apps",
                "devtools": "Dev tools", "codingAgents": "Coding agents"}
NOT_PKGS = {"lib", "stdenv", "writeShellScript", "writeShellScriptBin", "writeText", "runCommand", "mkShell",
            "fetchurl", "fetchFromGitHub", "system", "callPackage", "formats", "symlinkJoin", "makeWrapper"}
STOP = {"with", "pkgs", "in", "let", "if", "then", "else", "true", "false", "null", "inherit"}

def nix_packages(text):
    text = re.sub(r"''.*?''", "", text, flags=re.S)           # shell/script blocks
    text = "\n".join(re.sub(r"(^|\s)#.*$", "", l) for l in text.splitlines())
    names = []
    for m in re.finditer(r"with pkgs;\s*\[", text):           # `with pkgs; [ a b ]`
        d, i = 1, m.end()
        while i < len(text) and d:
            d += {"[": 1, "]": -1}.get(text[i], 0)
            i += 1
        for t in text[m.end(): i - 1].split():
            if re.match(r"^[A-Za-z0-9_][\w.\-+]*$", t) and t not in STOP and not re.match(r"(inputs|config|lib|pkgs)\.", t):
                names.append(t)
    for m in re.finditer(r"\bpkgs\.([A-Za-z0-9_][\w\-]*(?:\.[\w\-]+)*)", text):
        if m.group(1).split(".")[0] not in NOT_PKGS:
            names.append(m.group(1))
    names += re.findall(r"\binputs\.([\w\-]+)\.packages", text)
    names += re.findall(r"\bprograms\.([\w\-]+)\.enable\s*=\s*true", text)
    names += re.findall(r"\bprograms\.([\w\-]+)\s*=\s*\{\s*enable\s*=\s*true", text)
    return names

def parse_apps():
    cats, seen = {}, set()
    for rel, cat in APP_CATS:
        # base/packages.nix mixes feature-gated blocks; file them under their feature's category
        segs = re.split(r"lib\.optionals config\.myconfig\.features\.(\w+)", read(rel)) if rel.endswith("base/packages.nix") else [read(rel)]
        for j, seg in enumerate(segs):
            if j % 2:
                continue
            c = cat if j == 0 else FEATURE_CATS.get(segs[j - 1], cat)
            for n in nix_packages(seg):
                if n not in seen:
                    seen.add(n)
                    cats.setdefault(c, []).append({"name": n, "source": rel})
    # any module not listed above
    listed = {r for r, _ in APP_CATS}
    for f in sorted((ROOT / "modules").rglob("*.nix")):
        rel = str(f.relative_to(ROOT))
        if rel not in listed:
            for n in nix_packages(read(rel)):
                if n not in seen:
                    seen.add(n)
                    cats.setdefault("Other", []).append({"name": n, "source": rel})
    stow = sorted(p.name for p in (ROOT / "stow").iterdir() if p.is_dir())
    out = [{"category": c, "items": it} for c, it in cats.items() if it]
    out.append({"category": "Configured apps", "items": [{"name": n, "source": f"stow/{n}"} for n in stow]})
    return out

# ------------------------------------------------------------------- main

def build():
    kb = [p() for p in (parse_niri, parse_hypr, parse_tmux, parse_wezterm, parse_nvim, parse_herdr)]
    return {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "repo": REPO, "apps": parse_apps(), "keybindings": [t for t in kb if t["groups"]]}

def check(data):
    assert set(data) == {"generated", "repo", "apps", "keybindings"}, "top-level keys"
    assert len(data["keybindings"]) >= 5, "expected at least 5 tools"
    for t in data["keybindings"]:
        assert {"tool", "id", "source", "note", "groups"} <= set(t), f"tool keys: {t.get('tool')}"
        n = sum(len(g["binds"]) for g in t["groups"])
        assert n > 0, f"{t['tool']} has no binds"
        for g in t["groups"]:
            assert g["category"] and all(b["keys"] and b["action"] for b in g["binds"]), f"empty field in {t['tool']}/{g['category']}"
    assert data["apps"], "no apps"
    for c in data["apps"]:
        assert c["category"] and c["items"] and all({"name", "source"} <= set(i) for i in c["items"]), c["category"]
    print("check ok")

if __name__ == "__main__":
    data = build()
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for t in data["keybindings"]:
        print(f"{t['tool']:9} {sum(len(g['binds']) for g in t['groups']):4} binds")
    for c in data["apps"]:
        print(f"{c['category']:16} {len(c['items']):4} apps")
    if "--check" in sys.argv:
        check(json.loads(OUT.read_text(encoding="utf-8")))
