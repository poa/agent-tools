#!/usr/bin/env bash
# Install the external skills listed in skills/external.txt, then the private skills/external.txt
# ($AGENT_TOOLS_PRIVATE, or ../agent-tools-priv), with the skills CLI, globally (~/.agents/skills).
# Needs network access and runs third-party code, so ./install.sh all does not run it.
# Usage: skills/install-external.sh [--dry-run] [--project <dir>] [<owner/repo>...]
#   --dry-run          print the commands
#   --project <dir>    install into that project (its .agents/skills and .claude/skills, and the CLI
#                      records them in its skills-lock.json) instead of globally; needs <owner/repo>
#   <owner/repo>...    install only these sources from the lists
set -euo pipefail

cli=skills@1.9.0                 # shortcut: pinned by hand; bump it after reading the CLI changelog
agents=(claude-code codex pi)    # OpenCode reads ~/.agents/skills: -a opencode would add a second copy in ~/.config/opencode/skills

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
private=${AGENT_TOOLS_PRIVATE:-$repo/../agent-tools-priv}
usage() { echo "Usage: skills/install-external.sh [--dry-run] [--project <dir>] [<owner/repo>...]" >&2; exit 2; }
dry=0 project="" only=()
while [[ $# -gt 0 ]]; do
  case $1 in
    --dry-run) dry=1 ;;
    --project) [[ $# -ge 2 && -d $2 ]] || { echo "--project needs an existing folder" >&2; usage; }; project=$(cd "$2" && pwd -P); shift ;;
    -*) usage ;;
    *) only+=("$1") ;;
  esac
  shift
done
# A whole list in one project would load every skill there too: name the sources
[[ -z $project || ${#only[@]} -gt 0 ]] || { echo "--project needs the sources to install, for example: erwinete/asd-ste100-ru" >&2; usage; }
scope=(-g)
[[ -z $project ]] || scope=()
found=()

lists=("$repo/skills/external.txt")
[[ -f $private/skills/external.txt ]] && lists+=("$private/skills/external.txt")
# The CLI could write through a link to a repo skill; compare the repo skills before and after
before=$(git -C "$repo" status --porcelain -- skills)
rc=0

for list in "${lists[@]}"; do
  n=0
  while read -r -a words || [[ ${#words[@]} -gt 0 ]]; do
    n=$((n + 1))
    [[ ${#words[@]} -eq 0 || ${words[0]} == \#* ]] && continue
    source=${words[0]} skills=('*')
    if [[ ${#only[@]} -gt 0 ]]; then
      match=0
      for o in "${only[@]}"; do [[ $o == "$source" || $o == "${source%@*}" ]] && match=1 && found+=("$o"); done
      [[ $match = 1 ]] || continue
    fi
    if [[ ${#words[@]} -gt 1 ]]; then
      if [[ ${words[1]} != --skill || ${#words[@]} -lt 3 ]]; then
        echo "$list:$n: expected <source> [--skill <name>...]" >&2
        rc=1
        continue
      fi
      skills=("${words[@]:2}")
    fi
    # Only global installs share ~/.agents/skills with the repo skill links
    clash=()
    [[ -n $project ]] || for s in "${skills[@]}"; do [[ -d $repo/skills/$s ]] && clash+=("$s"); done
    if [[ ${#clash[@]} -gt 0 ]]; then
      echo "skipped $source: ${clash[*]} is also a repo skill in skills/" >&2
      rc=1
      continue
    fi
    cmd=(npx -y "$cli" add "$source" "${scope[@]}" -y -a "${agents[@]}" --skill "${skills[@]}")
    if [[ $dry = 1 ]]; then [[ -z $project ]] || printf 'cd %q && ' "$project"; printf '%q ' "${cmd[@]}"; echo; continue; fi
    echo "== $source${project:+ -> $project}"
    (cd "${project:-$PWD}" && "${cmd[@]}" </dev/null) || { echo "failed: $source" >&2; rc=1; }
  done < "$list"
done
for o in "${only[@]}"; do
  [[ " ${found[*]} " == *" $o "* ]] || { echo "not in the lists: $o" >&2; rc=1; }
done

if [[ $dry = 0 && $(git -C "$repo" status --porcelain -- skills) != "$before" ]]; then
  echo "WARNING: files in skills/ changed during the install; check git status before you commit" >&2
  rc=1
fi
exit $rc
