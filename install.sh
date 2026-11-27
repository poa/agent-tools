#!/usr/bin/env bash
# Set up one agent, or all of them, from this repo. Safe to re-run.
set -uo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)

usage() {
  cat <<'EOF'
Usage: install.sh <agent> [options]
       install.sh all
       install.sh external-skills [--dry-run] [--project <dir>] [<owner/repo>...]

Agents:
  claude    claude/install.sh: links into ~/.claude, shell rc lines,
            user rules as ~/.claude/CLAUDE.md. Options go to it,
            see: claude/install.sh --help
  codex     codex/install.sh, then user rules as AGENTS.md
  opencode  opencode/install.sh, then user rules as AGENTS.md
  pi        pi/install.sh, then user rules as AGENTS.md
  all       every agent above, without options

Each agent also gets the repo skills (skills/*/) linked into its
skills folder. Re-run after you add or remove a skill.

Separate steps that need network access and run third-party code:
  external-skills  skills/install-external.sh: the skills in skills/external.txt
                   (and the private list), with the skills CLI
  Codex plugins    codex/install-extras.sh
EOF
}

# install_agent <agent> [options]: runs that agent's steps, returns non-zero if one failed
install_agent() {
  local agent=$1
  shift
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

case ${1:-} in
  -h | --help) usage; exit 0 ;;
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
