#!/usr/bin/env bash
# Link rules/global.md as the user-level AGENTS.md of Codex, OpenCode and Pi. Safe to re-run.
# Usage: rules/install.sh [codex|opencode|pi]...   (no names: all three)
# Claude Code reads user-level rules only from ~/.claude/CLAUDE.md (AGENTS.md only per project): claude/install.sh links the same file there.
# An agent whose config folder does not exist is skipped. An existing different file is kept as <file>.backup.
set -euo pipefail

src="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/global.md"
rc=0

# link_rules <agent config dir>
link_rules() {
  local dir=$1 dst=$1/AGENTS.md
  if [[ ! -d $dir ]]; then echo "skipped: $dir does not exist"; return 0; fi
  if [[ -e $dst && ! -L $dst ]]; then
    if cmp -s "$src" "$dst"; then rm "$dst"
    elif [[ -e $dst.backup ]]; then
      echo "DRIFT: $dst differs and $dst.backup exists; merge them into rules/global.md, remove both and re-run" >&2
      return 1
    else
      mv "$dst" "$dst.backup"
      echo "backed up: $dst -> $dst.backup"
    fi
  fi
  ln -sfn "$src" "$dst"
  echo "linked: $dst -> $src"
}

codex_home=${CODEX_HOME:-$HOME/.codex}
case $codex_home in '~/'*) codex_home="$HOME/${codex_home#\~/}" ;; esac
[[ $# -gt 0 ]] || set -- codex opencode pi
for agent; do
  case $agent in
    codex) link_rules "$codex_home" || rc=1 ;;
    opencode) link_rules "${XDG_CONFIG_HOME:-$HOME/.config}/opencode" || rc=1 ;;
    pi) link_rules "${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}" || rc=1 ;;
    *) echo "Usage: rules/install.sh [codex|opencode|pi]..." >&2; exit 2 ;;
  esac
done
exit $rc
