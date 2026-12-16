#!/usr/bin/env bash
# Report disk usage, Nix storage (store size, generations, collectable garbage)
# and the largest directories in $HOME and common cache dirs. Read-only by default.
#
# Usage: storage-report.sh [--clean] [--top N]
#   (no flags)  print the report and a hint about --clean
#   --clean     after the report, offer each cleanup action with a y/N prompt
#   --deep      also measure exact /nix/store size and garbage count (slow, minutes)
#   --top N     how many largest directories to list per section (default 10)
#
# Nothing is deleted without an explicit "y" at a prompt. System generations need
# root; the script prints the sudo command instead of running it.
set -uo pipefail

CLEAN=0
DEEP=0
TOP=10
while [ $# -gt 0 ]; do
  case "$1" in
    --clean) CLEAN=1 ;;
    --deep) DEEP=1 ;;
    --top) TOP="${2:?--top needs a number}"; shift ;;
    -h|--help) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

hr() { printf '\n== %s ==\n' "$1"; }
human() { numfmt --to=iec --suffix=B "$1" 2>/dev/null || echo "$1"; }

# --- 1. Filesystems ----------------------------------------------------------
hr "Filesystems"
df -h -x tmpfs -x devtmpfs -x squashfs -x overlay 2>/dev/null

# --- 2. Nix ------------------------------------------------------------------
hr "Nix store"
if command -v nix-store >/dev/null; then
  if [ "$DEEP" -eq 1 ]; then
    echo "store size : $(du -sh /nix/store 2>/dev/null | cut -f1)"
    dead=$(nix-store --gc --print-dead 2>/dev/null | wc -l)
    echo "garbage    : $dead paths unreferenced (collectable)"
  else
    echo "store fs   : $(df -h /nix/store 2>/dev/null | tail -1)"
    echo "(run with --deep for exact store size and garbage count; slow)"
  fi
  echo "system gens: $(ls -d /nix/var/nix/profiles/system-*-link 2>/dev/null | wc -l)"
  echo "user gens  : $(nix-env --list-generations 2>/dev/null | wc -l)"
  if command -v home-manager >/dev/null; then
    echo "HM gens    : $(home-manager generations 2>/dev/null | grep -c ' : ' )"
  fi
else
  echo "nix-store not found; skipping Nix section"
fi

# --- 3. Large directories ----------------------------------------------------
hr "Largest in \$HOME (top $TOP)"
du -xh --max-depth=1 "$HOME" 2>/dev/null | sort -rh | head -n $((TOP + 1))

hr "Largest cache/data dirs"
for d in "$HOME/.cache" "$HOME/.local/share" "$HOME/.local/state" "$HOME/.var" \
         "$HOME/.npm" "$HOME/.cargo" "$HOME/.rustup" "$HOME/.gradle" "$HOME/.m2" \
         "$HOME/.bun" "$HOME/.nvm" "$HOME/.docker" "$HOME/.lmstudio" "$HOME/.ollama"; do
  [ -d "$d" ] && du -sh "$d" 2>/dev/null
done | sort -rh | head -n "$TOP"

hr "Largest inside ~/.cache (top $TOP)"
[ -d "$HOME/.cache" ] && du -xh --max-depth=1 "$HOME/.cache" 2>/dev/null | sort -rh | head -n $((TOP + 1))

# --- 4. Docker / uv / Ollama -------------------------------------------------
has() { command -v "$1" >/dev/null; }

hr "Docker"
DOCKER_OK=0
if has docker && timeout 10 docker system df 2>/dev/null; then DOCKER_OK=1
else echo "docker not installed or daemon unreachable"; fi

hr "uv cache"
UV_OK=0
if has uv; then
  UV_DIR=$(uv cache dir 2>/dev/null)
  [ -d "$UV_DIR" ] && { du -sh "$UV_DIR" 2>/dev/null; UV_OK=1; }
else echo "uv not installed"; fi

hr "Ollama models"
OLLAMA_OK=0
OLLAMA_MODELS_DIR=${OLLAMA_MODELS:-$HOME/.ollama/models}
if has ollama && timeout 10 ollama list 2>/dev/null; then OLLAMA_OK=1
elif [ -d "$OLLAMA_MODELS_DIR" ]; then
  echo "server not running (start with 'ollama serve' to list/remove models)"
  echo "models dir : $(du -sh "$OLLAMA_MODELS_DIR" 2>/dev/null | cut -f1)  $OLLAMA_MODELS_DIR"
else echo "ollama not installed or no models"; fi

# --- 5. Actions --------------------------------------------------------------
hr "Cleanup actions"
echo "1) Delete unreferenced Nix paths (nix-collect-garbage)     [user]"
echo "2) Delete user gens older than 14d + GC                    [user]"
echo "   home-manager expire-generations '-14 days'               [user]"
echo "3) Deduplicate the Nix store (nix store optimise)          [user, slow]"
echo "4) Delete old system generations (needs root)              [sudo, printed only]"
echo "   sudo nix-collect-garbage --delete-older-than 14d"
[ "$DOCKER_OK" -eq 1 ] && {
echo "5) docker system prune: stopped containers, dangling images, build cache"
echo "   then optionally: unused images (-a) and unused volumes (data loss!)"; }
[ "$UV_OK" -eq 1 ] && \
echo "6) uv cache prune (unused entries), then optionally uv cache clean (all)"
[ "$OLLAMA_OK" -eq 1 ] && \
echo "7) ollama rm: pick models to remove one by one"

if [ "$CLEAN" -eq 0 ]; then
  echo
  echo "Run with --clean to pick actions interactively."
  exit 0
fi

ask() { read -r -p "$1 [y/N] " ans; [ "${ans,,}" = "y" ]; }

ask "Run 'nix-collect-garbage' (removes unreferenced paths)?" && nix-collect-garbage
ask "Expire user and HM generations older than 14d, then GC?" && {
  home-manager expire-generations "-14 days" 2>/dev/null
  nix-collect-garbage --delete-older-than 14d
}
ask "Run 'nix store optimise' (dedupe, can be slow)?" && nix store optimise
ask "Print sudo command for system generations?" && \
  echo "  sudo nix-collect-garbage --delete-older-than 14d"

if [ "$DOCKER_OK" -eq 1 ] && ask "Run 'docker system prune' (stopped containers, dangling images, build cache)?"; then
  docker system prune -f
  ask "  Also remove ALL unused images (docker image prune -a)?" && docker image prune -af
  ask "  Also remove unused volumes? Volume data is lost." && docker volume prune -af
fi

if [ "$UV_OK" -eq 1 ] && ask "Run 'uv cache prune' (unused entries only)?"; then
  uv cache prune
  ask "  Also wipe the whole uv cache (uv cache clean)?" && uv cache clean
fi

if [ "$OLLAMA_OK" -eq 1 ]; then
  # Read the list first so the per-model prompts can use stdin.
  mapfile -t models < <(ollama list 2>/dev/null | awk 'NR>1 {print $1 "\t" $3 " " $4}')
  for m in "${models[@]}"; do
    name=${m%%$'\t'*}
    ask "Remove ollama model $name (${m#*$'\t'})?" && ollama rm "$name"
  done
fi

echo
echo "Done. Re-run without --clean to see the new numbers."
