#!/usr/bin/env bash
# Set up one agent, or all of them, from this repo. Safe to re-run.
set -uo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)

usage() {
  cat <<'EOF'
Usage: install.sh <agent> [options]
       install.sh all
       install.sh -d|--diff [<agent>...]
       install.sh external-skills [--dry-run] [--update | --project <dir>] [<owner/repo>...]

Agents:
  claude    claude/install.sh: links into ~/.claude, shell rc lines,
            user rules as ~/.claude/CLAUDE.md. Options go to it,
            see: claude/install.sh --help
  codex     codex/install.sh, then user rules as AGENTS.md
  opencode  opencode/install.sh, then user rules as AGENTS.md
  pi        pi/install.sh, then user rules as AGENTS.md
  all       every agent above, without options

--diff changes nothing. For each agent (default: all), it compares the
live config with the repo layers. Merged JSON keys: live-only (copy it
back by hand), differs (the next install overwrites the live value),
repo-only (the next install adds it). Codex config.toml: a diff of the
private backup and the live file, with the live lines as +; save it
with codex/install.sh --backup. An install prints each live JSON value
it overwrites and keeps the previous file as .bak.

Each agent also gets the repo skills (skills/*/) and the private
skills (agent-tools-priv/skills/*/) linked into its skills folder.
Re-run after you add or remove a skill.

Separate steps that need network access and run third-party code:
  external-skills  skills/install-external.sh: the skills in skills/external.txt
                   (and the private list), with Git links or the skills CLI
                   --update refreshes the Supermatt and Addy Git checkouts and links
  Codex plugins    codex/install-extras.sh
EOF
}

# install_agent <agent> [options]: runs that agent's steps, returns non-zero if one failed
install_agent() {
  local agent=$1
  shift
  link_docs
  echo "== $agent"
  case $agent in
    claude) bash "$root/claude/install.sh" "$@" ;;
    codex) bash "$root/codex/install.sh" && bash "$root/rules/install.sh" codex ;;
    opencode) bash "$root/opencode/install.sh" && bash "$root/rules/install.sh" opencode ;;
    pi) bash "$root/pi/install.sh" && bash "$root/rules/install.sh" pi ;;
  esac
  local rc=$?
  bash "$root/skills/install.sh" "$agent" || rc=1
  return $rc
}

# Project docs live in the private repo: link them as docs/ (ignored by git here)
link_docs() {
  local priv=${AGENT_TOOLS_PRIVATE:-$root/../agent-tools-priv}
  [[ -d $priv/docs && ! -e $root/docs ]] || return 0
  local src
  src=$(cd "$priv/docs" && pwd -P)
  case $OSTYPE in
    # Git Bash: ln -s copies without Developer Mode; a junction needs no rights
    msys* | cygwin*) MSYS_NO_PATHCONV=1 cmd.exe /c mklink /J "$(cygpath -w "$root/docs")" "$(cygpath -w "$src")" >/dev/null ;;
    *) ln -s "$src" "$root/docs" ;;
  esac && echo "Linked docs/ to $src" || echo "Could not link docs/ to $src; agents see no project docs" >&2
}

case ${1:-} in
  -h | --help) usage; exit 0 ;;
  -d | --diff)
    shift
    [[ $# -gt 0 ]] || set -- claude codex opencode pi
    rc=0
    for agent; do
      case $agent in claude | codex | opencode | pi) ;; *) usage >&2; exit 2 ;; esac
      echo "=== $agent"
      bash "$root/$agent/install.sh" --diff || rc=1
    done
    exit $rc
    ;;
  claude) install_agent "$@"; exit ;;
  external-skills) shift; exec bash "$root/skills/install-external.sh" "$@" ;;
  codex | opencode | pi)
    [[ $# -eq 1 ]] || { echo "$1 takes no options" >&2; usage >&2; exit 2; }
    install_agent "$1"; exit
    ;;
  all)
    [[ $# -eq 1 ]] || { echo "all takes no options; set up claude alone to pass them" >&2; exit 2; }
    rc=0 failed=()
    for agent in claude codex opencode pi; do
      install_agent "$agent" || { rc=1; failed+=("$agent"); }
    done
    [[ $rc = 0 ]] || echo "Failed: ${failed[*]}" >&2
    exit $rc
    ;;
  *) usage >&2; exit 2 ;;
esac
