#!/usr/bin/env bash
# Link each skill folder in skills/ into the user skills folders the agents read. Safe to re-run.
# Usage: skills/install.sh [claude|codex|opencode|pi]...   (no names: all four)
# Codex, OpenCode and Pi share ~/.agents/skills. Claude Code doesn't read it: it gets ~/.claude/skills, if ~/.claude exists.
# Other skills in those folders stay as they are; a real folder with the same name as a repo skill is never replaced.
# Links to skills removed from the repo are deleted.
set -euo pipefail

src_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
rc=0

# link_skills <skills folder>
link_skills() {
  local dst_dir=$1 skill name dst
  mkdir -p "$dst_dir"
  for skill in "$src_dir"/*/; do
    skill=${skill%/}
    [[ -f $skill/SKILL.md ]] || continue
    name=${skill##*/} dst=$dst_dir/$name
    if [[ -e $dst && ! -L $dst ]]; then
      echo "DRIFT: $dst is not a link; merge it into skills/$name, remove it and re-run" >&2
      rc=1
      continue
    fi
    [[ $(readlink "$dst" 2>/dev/null) = "$skill" ]] && continue
    ln -sfn "$skill" "$dst"
    echo "linked: $dst -> $skill"
  done
  for dst in "$dst_dir"/*; do
    if [[ -L $dst && $(readlink "$dst") = "$src_dir"/* && ! -e $dst ]]; then
      rm "$dst"
      echo "removed stale link: $dst"
    fi
  done
}

[[ $# -gt 0 ]] || set -- claude codex opencode pi
for agent; do
  case $agent in
    claude)
      if [[ -d $HOME/.claude ]]; then link_skills "$HOME/.claude/skills"; else echo "skipped: $HOME/.claude does not exist"; fi
      ;;
    codex | opencode | pi) link_skills "$HOME/.agents/skills" ;;
    *) echo "Usage: skills/install.sh [claude|codex|opencode|pi]..." >&2; exit 2 ;;
  esac
done
exit $rc
