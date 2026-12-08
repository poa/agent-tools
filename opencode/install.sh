#!/usr/bin/env bash
# Install agent-tools OpenCode settings into ~/.config/opencode. Safe to re-run. Skipped when OpenCode has no config folder.
#
# OpenCode 2.x loads opencode.json, then opencode.jsonc on top. This script:
#   - Links opencode/opencode.jsonc (permissions, compaction, plugins) as the global opencode.jsonc;
#     JSONC allows the comments in the permissions block. A different existing file is kept as opencode.jsonc.backup.
#   - Merges the private opencode/opencode.json (username, models, agents, provider, a local plugin)
#     into the regular opencode.json, which stays writable for `opencode mcp add --global`.
#     Keys the repo opencode.jsonc owns are pruned from it first (see prune below).
#   - Links opencode/cli.json (TUI settings) as cli.json. A different existing file is kept as .backup.
# Private repo: $AGENT_TOOLS_PRIVATE, or ../agent-tools-priv beside this repo.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG_DIR="$HOME/.config/opencode"    # OpenCode 2.x builds it from the home folder, not XDG_CONFIG_HOME
PRIVATE_DIR="${AGENT_TOOLS_PRIVATE:-$REPO_DIR/../agent-tools-priv}"
if [[ -d $PRIVATE_DIR ]]; then PRIVATE_DIR="$(cd "$PRIVATE_DIR" && pwd)"; else PRIVATE_DIR=""; fi

if [[ ! -d $CONFIG_DIR ]]; then echo "skipped: $CONFIG_DIR does not exist"; exit 0; fi

json="$CONFIG_DIR/opencode.json"

# -d, --diff: only print the opencode.json keys that differ from the private layer (see lib/merge-json.sh)
diff=()
[[ ${1:-} != -d && ${1:-} != --diff ]] || diff=(--diff)

if [[ ${#diff[@]} = 0 ]]; then
  # Prune keys the linked opencode.jsonc now owns from the machine file, so a machine that ran the
  # old installer stops carrying the deprecated "permission" map and duplicate plugins.
  # shortcut: keep this list in sync with the keys and public plugins in opencode/opencode.jsonc
  if [[ -f $json ]]; then
    jq 'del(.permission, .permissions, .compaction, .["$schema"])
        | .plugins = ((.plugins // []) | map(select(. != "@dietrichgebert/ponytail" and . != "opencode-v2-token-usage")))' "$json" > "$json.tmp"
    if cmp -s "$json" "$json.tmp"; then rm "$json.tmp"; else mv "$json.tmp" "$json"; echo "pruned repo-owned keys from: $json"; fi
  fi
  bash "$REPO_DIR/lib/merge-json.sh" "$json" plugins ${PRIVATE_DIR:+"$PRIVATE_DIR/opencode/opencode.json"}
else
  bash "$REPO_DIR/lib/merge-json.sh" --diff "$json" plugins ${PRIVATE_DIR:+"$PRIVATE_DIR/opencode/opencode.json"}
  exit 0
fi

src="$REPO_DIR/opencode/opencode.jsonc" dst="$CONFIG_DIR/opencode.jsonc"
if [[ $(readlink "$dst" 2>/dev/null) != "$src" ]]; then
  if [[ -e $dst && ! -L $dst ]]; then
    if cmp -s "$src" "$dst"; then rm "$dst"
    elif [[ -e $dst.backup ]]; then echo "DRIFT: $dst differs and $dst.backup exists; merge them into opencode/opencode.jsonc, remove both and re-run" >&2; exit 1
    else mv "$dst" "$dst.backup"; echo "backed up: $dst -> opencode.jsonc.backup"
    fi
  fi
  ln -sfn "$src" "$dst"
  echo "linked: $dst -> $src"
fi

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