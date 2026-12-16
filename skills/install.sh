#!/usr/bin/env bash
# Link each skill folder in skills/ and in the private skills/ ($AGENT_TOOLS_PRIVATE, or
# ../agent-tools-priv) into the user skills folders the agents read. Safe to re-run.
# Usage: skills/install.sh [claude|codex|opencode|pi]...   (no names: all four)
# Codex, OpenCode and Pi share ~/.agents/skills. Claude Code doesn't read it: it gets ~/.claude/skills, if ~/.claude exists.
# Other skills in those folders stay as they are; a real folder with the same name as a repo skill is never replaced.
# Links to skills removed from the repo are deleted.
set -euo pipefail

src_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
src_dirs=("$src_dir")
priv_dir=${AGENT_TOOLS_PRIVATE:-$src_dir/../../agent-tools-priv}/skills
[[ -d $priv_dir ]] && src_dirs+=("$(cd "$priv_dir" && pwd -P)")
rc=0

# link_skills <skills folder>
link_skills() {
  local dst_dir=$1 dir skill name dst
  mkdir -p "$dst_dir"
  for dir in "${src_dirs[@]}"; do
    for skill in "$dir"/*/; do
      skill=${skill%/}
      [[ -f $skill/SKILL.md ]] || continue
      name=${skill##*/} dst=$dst_dir/$name
      if [[ $dir != "$src_dir" && -f $src_dir/$name/SKILL.md ]]; then
        echo "CLASH: private skill $skill has the name of a public skill; rename one and re-run" >&2
        rc=1
        continue
      fi
      if [[ -e $dst && ! -L $dst ]]; then
        echo "DRIFT: $dst is not a link; merge it into $skill, remove it and re-run" >&2
        rc=1
        continue
      fi
      [[ $(readlink "$dst" 2>/dev/null) = "$skill" ]] && continue
      ln -sfn "$skill" "$dst"
      echo "linked: $dst -> $skill"
    done
  done
  for dst in "$dst_dir"/*; do
    [[ -L $dst && ! -e $dst ]] || continue
    for dir in "${src_dirs[@]}"; do
      if [[ $(readlink "$dst") = "$dir"/* ]]; then
        rm "$dst"
        echo "removed stale link: $dst"
        break
      fi
    done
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
