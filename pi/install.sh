#!/usr/bin/env bash
#
# Install agent-tools pi customizations into ~/.pi/agent.
#
# What it does:
#   - Symlinks pi/extensions/*.ts into ~/.pi/agent/extensions/
#   - Installs pi/keybindings.json; renames any existing file to .backup first
#
# It does NOT touch settings.json or mindsets.json (per-machine / nothing-bootstrap).
# It does NOT apply the nopaste clipboard patch (separate repo; see patches/).
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
AGENT_DIR="${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}"
EXT_DIR="$AGENT_DIR/extensions"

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

cat <<'EOF'

Done. Run `/reload` in pi, then `/status-bar` to enable the custom footer.

Reminder: the nopaste clipboard fix is NOT installed by this script. To apply it
after cloning this repo (and pulling the nothing repo), run:
  git apply patches/nopaste-wsl.patch   # inside ~/nothing
See docs/plans/2026-11-27-nopaste-wsl-clipboard-bug.md for the full procedure.
EOF