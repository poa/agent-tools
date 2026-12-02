#!/usr/bin/env bash
# Install agent-tools OpenCode settings into ~/.config/opencode. Safe to re-run. Skipped when OpenCode has no config folder.
#
# OpenCode 2.x loads opencode.json, then opencode.jsonc on top. This script:
#   - Writes opencode.json: its current content, then opencode/opencode.json, then the private
#     opencode/opencode.json on top; plugins lists are joined. Keeps the old file as opencode.json.bak.
#     A regular file, not a link: `opencode mcp add --global` writes to it.
#   - Links opencode/cli.json (TUI settings) as cli.json. A different existing file is kept as .backup.
# opencode.jsonc stays machine-only: keep literal tokens there (MCP headers, indexing key). Any key it sets
# overrides the repo layers, so don't repeat repo keys in it.
# Private repo: $AGENT_TOOLS_PRIVATE, or ../agent-tools-priv beside this repo.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG_DIR="$HOME/.config/opencode"    # OpenCode 2.x builds it from the home folder, not XDG_CONFIG_HOME
PRIVATE_DIR="${AGENT_TOOLS_PRIVATE:-$REPO_DIR/../agent-tools-priv}"
if [[ -d $PRIVATE_DIR ]]; then PRIVATE_DIR="$(cd "$PRIVATE_DIR" && pwd)"; else PRIVATE_DIR=""; fi

if [[ ! -d $CONFIG_DIR ]]; then echo "skipped: $CONFIG_DIR does not exist"; exit 0; fi

# -d, --diff: only print the opencode.json keys that differ from the repo layers (see lib/merge-json.sh)
diff=()
[[ ${1:-} != -d && ${1:-} != --diff ]] || diff=(--diff)
bash "$REPO_DIR/lib/merge-json.sh" "${diff[@]}" "$CONFIG_DIR/opencode.json" plugins \
  "$REPO_DIR/opencode/opencode.json" ${PRIVATE_DIR:+"$PRIVATE_DIR/opencode/opencode.json"}
[[ ${#diff[@]} = 0 ]] || exit 0

src="$REPO_DIR/opencode/cli.json" dst="$CONFIG_DIR/cli.json"
if [[ $(readlink "$dst" 2>/dev/null) != "$src" ]]; then
  if [[ -e $dst && ! -L $dst ]]; then
    if cmp -s "$src" "$dst"; then rm "$dst"
    elif [[ -e $dst.backup ]]; then echo "DRIFT: $dst differs and $dst.backup exists; merge them into opencode/cli.json, remove both and re-run" >&2; exit 1
    else mv "$dst" "$dst.backup"; echo "backed up: $dst -> cli.json.backup"
    fi
  fi
  ln -sfn "$src" "$dst"
  echo "linked: $dst -> $src"
fi
[[ -n $PRIVATE_DIR ]] || echo "No private repo (AGENT_TOOLS_PRIVATE or ../agent-tools-priv): installed the public settings only"
