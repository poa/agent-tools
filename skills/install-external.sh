#!/usr/bin/env bash

# Install the external skills listed in skills/external.txt, then the private skills/external.txt
# ($AGENT_TOOLS_PRIVATE, or ../agent-tools-priv), with Git links or the skills CLI.
# Needs network access and runs third-party code, so ./install.sh all does not run it.
# Usage: skills/install-external.sh [--dry-run] [--update | --project <dir>] [<owner/repo>...]
#   --dry-run          preview the install
#   --update           update the global checkouts of the --git sources and refresh their links
#   --project <dir>    install into that project (its .agents/skills and .claude/skills, and the CLI
#                      records them in its skills-lock.json) instead of globally; needs <owner/repo>
#   <owner/repo>...    install only these sources from the lists
set -euo pipefail

cli=skills@1.9.0                 # shortcut: pinned by hand; bump it after reading the CLI changelog
agents=(claude-code codex pi)    # OpenCode reads ~/.agents/skills: -a opencode would add a second copy in ~/.config/opencode/skills

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
private=${AGENT_TOOLS_PRIVATE:-$repo/../agent-tools-priv}
usage() { echo "Usage: skills/install-external.sh [--dry-run] [--update | --project <dir>] [<owner/repo>...]" >&2; exit 2; }
dry=0 update=0 project="" only=()
while [[ $# -gt 0 ]]; do
  case $1 in
    --dry-run) dry=1 ;;
    --update) update=1 ;;
    --project) [[ $# -ge 2 && -d $2 ]] || { echo "--project needs an existing folder" >&2; usage; }; project=$(cd "$2" && pwd -P); shift ;;
    -*) usage ;;
    *) only+=("$1") ;;
  esac
  shift
done
[[ $update = 0 || -z $project ]] || { echo "--update applies to the global Git checkouts" >&2; usage; }
# A whole list in one project would load every skill there too: name the sources
[[ -z $project || ${#only[@]} -gt 0 ]] || { echo "--project needs the sources to install, for example: erwinete/asd-ste100-ru" >&2; usage; }
scope=(-g)
[[ -z $project ]] || scope=()
found=()

case $OSTYPE in
  msys* | cygwin*) export MSYS="${MSYS:-} winsymlinks:nativestrict" CYGWIN="${CYGWIN:-} winsymlinks:nativestrict" ;;
esac

link_checkout_path() {
  local target=$1 dst=$2
  if [[ -e $dst && ! -L $dst ]]; then
    echo "skipped $dst: move the existing file or directory aside and rerun" >&2
    return 1
  fi
  [[ $(readlink "$dst" 2>/dev/null) = "$target" ]] || ln -sfn "$target" "$dst"
}

install_checkout() {
  # $refs and $claude come from the source's line in the list
  local source=$1 checkout=$HOME/.agents-git/${1#*/}
  shift
  local url=https://github.com/$source manifest skill dir origin result=0
  local dirs=("$HOME/.agents/skills") manifests=()
  [[ $claude = 0 ]] || dirs+=("$HOME/.claude/skills")
  if [[ $dry = 1 ]]; then
    printf 'git clone %q %q (if missing)\n' "$url" "$checkout"
    if [[ $update = 1 ]]; then
      printf 'git -C %q pull --ff-only (if present)\n' "$checkout"
    fi
    printf 'Link skills (%s) into' "$*"
    printf ' %q' "${dirs[@]}"
    printf '\n'
    if [[ $refs = 1 ]]; then
      printf 'Link %q into %q\n' "$checkout/references" "$HOME/.agents/references"
    fi
    return 0
  fi

  mkdir -p "$HOME/.agents-git" "${dirs[@]}" || return 1
  # </dev/null: git must not read the rest of the list from stdin
  if [[ ! -d $checkout ]]; then
    git clone "$url" "$checkout" </dev/null || return 1
  else
    [[ -e $checkout/.git ]] || { echo "not a Git checkout: $checkout" >&2; return 1; }
    # The folder is named after the repo only: make sure another owner's clone is not there
    origin=$(git -C "$checkout" remote get-url origin 2>/dev/null) || origin=""
    [[ ${origin%.git} = "$url" ]] || { echo "$checkout: origin is '$origin', expected $url" >&2; return 1; }
    if [[ $update = 1 ]]; then
      echo "Updating $source"
      git -C "$checkout" pull --ff-only </dev/null || return 1
    fi
  fi
  if [[ $refs = 1 ]]; then
    [[ -d $checkout/references ]] || { echo "missing: $checkout/references" >&2; return 1; }
    link_checkout_path "$checkout/references" "$HOME/.agents/references" || return 1
  fi
  if [[ $1 = '*' ]]; then
    manifests=("$checkout"/skills/*/SKILL.md)
  else
    for skill; do manifests+=("$checkout/skills/$skill/SKILL.md"); done
  fi
  for manifest in "${manifests[@]}"; do
    if [[ ! -f $manifest ]]; then
      echo "missing: $manifest" >&2
      result=1
      continue
    fi
    skill=${manifest%/SKILL.md}
    if [[ -d $repo/skills/${skill##*/} ]]; then
      echo "skipped $skill: ${skill##*/} is also a repo skill in skills/" >&2
      result=1
      continue
    fi
    for dir in "${dirs[@]}"; do
      link_checkout_path "$skill" "$dir/${skill##*/}" || result=1
    done
  done
  if [[ $result = 0 ]]; then
    printf 'Linked %s. To update, run ./install.sh external-skills --update %q\n' "$source" "$source"
  fi
  return "$result"
}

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
    source=${words[0]} skills=('*') git=0 refs=0 claude=0 bad=0
    if [[ ${#only[@]} -gt 0 ]]; then
      match=0
      for o in "${only[@]}"; do [[ $o == "$source" || $o == "${source%@*}" ]] && match=1 && found+=("$o"); done
      [[ $match = 1 ]] || continue
    fi
    set -- "${words[@]:1}"
    while [[ $# -gt 0 ]]; do
      case $1 in
        --git) git=1 ;;
        --references) refs=1 ;;
        --claude) claude=1 ;;
        --skill) shift; [[ $# -gt 0 ]] || bad=1; skills=("$@"); break ;;
        *) bad=1; break ;;
      esac
      shift
    done
    # --skill takes the rest of the line: an option after it would be read as a skill name
    for s in "${skills[@]}"; do [[ $s != -* ]] || bad=1; done
    # A checkout follows its default branch: @ref works only with the skills CLI
    [[ $git = 1 && $source != *@* ]] || [[ $git = 0 && $refs = 0 && $claude = 0 ]] || bad=1
    if [[ $bad = 1 ]]; then
      echo "$list:$n: expected <owner/repo>[@ref] [--git [--references] [--claude]] [--skill <name>...], no @ref with --git" >&2
      rc=1
      continue
    fi
    if [[ $git = 1 && -z $project ]]; then install_checkout "$source" "${skills[@]}" || rc=1; continue; fi
    if [[ $refs = 1 ]]; then echo "$source: install globally to link its shared references" >&2; rc=1; continue; fi
    if [[ $update = 1 ]]; then
      # Without named sources, --update covers only the --git lines
      [[ ${#only[@]} -eq 0 ]] || { echo "$source: --update supports only --git sources" >&2; rc=1; }
      continue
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
