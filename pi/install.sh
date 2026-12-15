#!/usr/bin/env bash
#
# Install agent-tools pi customizations into ~/.pi/agent.
#
# What it does:
#   - Symlinks pi/extensions/*.ts into ~/.pi/agent/extensions/
#   - Installs pi/keybindings.json; renames any existing file to .backup first
#   - Writes settings.json: the machine's file, then pi/settings.json, then the private
#     pi/settings.json on top; packages lists are joined. Keeps the old file as settings.json.bak.
#   - Links models.json and mcp.json from the private repo, if it has them
# With --diff it only prints the settings.json keys that differ from the repo layers (see lib/merge-json.sh).
#
# Private repo: $AGENT_TOOLS_PRIVATE, or ../agent-tools-priv beside this repo. Without it, only the
# public part is installed. settings.json is a regular file, not a link: Pi writes to it, and the
# nothing bootstrap copies over it with cp (re-run this script after the bootstrap).
# It does NOT touch mindsets.json (nothing-bootstrap).
# It does NOT apply the nopaste clipboard patch (separate repo; see patches/).
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
AGENT_DIR="${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}"
PRIVATE_DIR="${AGENT_TOOLS_PRIVATE:-$REPO_DIR/../agent-tools-priv}"
if [[ -d $PRIVATE_DIR ]]; then PRIVATE_DIR="$(cd "$PRIVATE_DIR" && pwd)"; else PRIVATE_DIR=""; fi
EXT_DIR="$AGENT_DIR/extensions"

# settings.json: machine file < public < private. Later layers win; packages are joined in order.
merge_settings() {
  bash "$REPO_DIR/lib/merge-json.sh" "$@" "$AGENT_DIR/settings.json" packages \
    "$REPO_DIR/pi/settings.json" ${PRIVATE_DIR:+"$PRIVATE_DIR/pi/settings.json"}
}
# -d, --diff: show settings.json keys that differ from the repo layers, change nothing
if [[ ${1:-} == -d || ${1:-} == --diff ]]; then merge_settings --diff; exit; fi

mkdir -p "$EXT_DIR"

# 1. Symlink extensions (live updates after git pull on another machine).
for src in "$REPO_DIR"/pi/extensions/*.ts; do
  name="$(basename "$src")"
  ln -sf "$src" "$EXT_DIR/$name"
  echo "linked: $EXT_DIR/$name -> $src"
done

# 2. Keybindings: back up existing, then install ours.
if [[ -f "$AGENT_DIR/keybindings.json" && ! -L "$AGENT_DIR/keybindings.json" ]]; then
  mv "$AGENT_DIR/keybindings.json" "$AGENT_DIR/keybindings.json.backup"
  echo "backed up: $AGENT_DIR/keybindings.json -> keybindings.json.backup"
fi
ln -sf "$REPO_DIR/pi/keybindings.json" "$AGENT_DIR/keybindings.json"
echo "linked: $AGENT_DIR/keybindings.json"

# 3. settings.json
merge_settings

# 4. Private files Pi only reads: link them. A different existing file is kept as .backup.
for name in models.json mcp.json; do
  src="$PRIVATE_DIR/pi/$name" dst="$AGENT_DIR/$name"
  [[ -n $PRIVATE_DIR && -f $src ]] || continue
  [[ $(readlink "$dst" 2>/dev/null) = "$src" ]] && continue
  if [[ -e $dst && ! -L $dst ]]; then
    if cmp -s "$src" "$dst"; then rm "$dst"
    elif [[ -e $dst.backup ]]; then echo "DRIFT: $dst differs and $dst.backup exists; merge them into $src, remove both and re-run" >&2; exit 1
    else mv "$dst" "$dst.backup"; echo "backed up: $dst -> $name.backup"
    fi
  fi
  ln -sfn "$src" "$dst"
  echo "linked: $dst -> $src"
done
[[ -n $PRIVATE_DIR ]] || echo "No private repo (AGENT_TOOLS_PRIVATE or ../agent-tools-priv): installed the public settings only"
[[ -d $HOME/.agents-git/nothing ]] || echo "warning: ~/.agents-git/nothing is missing, so pi has no nothing skills or shell function. See \"Install on another machine\" in README.md." >&2

cat <<'EOF'

Done. Run `/reload` in pi, then `/status-bar` to enable the custom footer.

Reminder: the nopaste clipboard fix is NOT installed by this script. To apply it
after cloning this repo (and pulling the nothing repo), run:
  git apply patches/nopaste-wsl.patch   # inside ~/.agents-git/nothing
See "nopaste clipboard fix (WSL)" in README.md.
EOF