#!/usr/bin/env bash
# Run one agent N times on one task with one global rules variant, and keep the raw JSON event stream of each run.
# Usage: bench/run.sh <claude|codex|opencode|pi> <rules-file|none> <task-file> <n> [-- <extra agent args>]
#   rules-file  replaces the user-level CLAUDE.md / AGENTS.md for these runs only; "none" means an empty file.
#   task-file   the prompt text; its name without extension is the task name.
# Env:
#   BENCH_REPO   git repo the agent works in (default: the repo of the current folder)
#   BENCH_REF    commit each run starts from (default: HEAD)
#   BENCH_CHECK  shell command run in the worktree after each run; exit 0 = task passed (default: none)
#   BENCH_OUT    results folder (default: ~/.cache/agent-bench)
# Each run gets a fresh detached worktree of BENCH_REF at the same path, and a shadow config dir:
# links to every entry of the real config dir except the rules file. Live sessions keep their rules.
# The agent runs without permission prompts (it can edit and run anything in the worktree), so review the task first.
set -euo pipefail

usage() { sed -n '2,6p' "$0" >&2; exit 2; }
[[ $# -ge 4 ]] || usage
agent=$1 rules=$2 task_file=$3 n=$4
shift 4
bench_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
[[ ${1:-} == -- ]] && shift
extra=("$@")
case $agent in claude | codex | opencode | pi) ;; *) usage ;; esac
[[ $rules == none || -f $rules ]] || { echo "no rules file: $rules" >&2; exit 2; }
[[ -f $task_file ]] || { echo "no task file: $task_file" >&2; exit 2; }
[[ $n =~ ^[1-9][0-9]*$ ]] || usage

repo=$(git -C "${BENCH_REPO:-.}" rev-parse --show-toplevel)
ref=$(git -C "$repo" rev-parse "${BENCH_REF:-HEAD}")
out=${BENCH_OUT:-$HOME/.cache/agent-bench}
mkdir -p "$out"
out=$(cd "$out" && pwd -P)
# Claude Code silently skips a user CLAUDE.md when CLAUDE_CONFIG_DIR is under /tmp, so every variant would run with no rules
case $out/ in /tmp/* | "${TMPDIR:-/tmp}"/*) echo "BENCH_OUT must not be under /tmp: $out" >&2; exit 2 ;; esac
variant=$(basename "${rules%.*}")
task=$(basename "${task_file%.*}")
prompt=$(cat "$task_file")
dest=$out/runs/$task/$agent/$variant
wt=$out/wt   # one fixed path, so Claude Code makes one projects/ folder for all runs
shadow=$out/shadow/$agent
mkdir -p "$dest"

# make_shadow <real dir> <shadow dir> <rules file name>
make_shadow() {
  local real=$1 sh=$2 name=$3 e
  rm -rf "$sh"
  mkdir -p "$sh"
  for e in "$real"/* "$real"/.*; do
    [[ -e $e || -L $e ]] || continue
    case ${e##*/} in . | .. | "$name") continue ;; esac
    [[ $agent != codex || ${e##*/} != sessions ]] || continue
    ln -s "$e" "$sh/${e##*/}"
  done
  if [[ $rules == none ]]; then : >"$sh/$name"; else cp "$rules" "$sh/$name"; fi
}

envs=()
case $agent in
  claude)
    make_shadow "${CLAUDE_CONFIG_DIR:-$HOME/.claude}" "$shadow" CLAUDE.md
    [[ -n ${CLAUDE_CONFIG_DIR:-} || ! -e $HOME/.claude.json ]] || ln -s "$HOME/.claude.json" "$shadow/.claude.json"
    envs=(CLAUDE_CONFIG_DIR="$shadow")
    cmd=(claude -p --output-format stream-json --verbose --permission-mode bypassPermissions)
    # same settings and mods as the claude shell function in claude/shell/claude.sh
    if [[ -n ${CLAUDE_SETUP_DIR:-} ]]; then
      envs+=(CLAUDE_CODE_PLUGIN_DIRS="$CLAUDE_SETUP_DIR/mods")
      cmd+=(--settings "$CLAUDE_SETUP_DIR/settings.json")
    fi
    ;;
  codex)
    make_shadow "${CODEX_HOME:-$HOME/.codex}" "$shadow" AGENTS.md
    envs=(CODEX_HOME="$shadow")
    cmd=(codex exec --json -s workspace-write)
    ;;
  opencode)
    # XDG_CONFIG_HOME also moves the config of every tool OpenCode runs, so shadow all of ~/.config
    real_xdg=${XDG_CONFIG_HOME:-$HOME/.config}
    make_shadow "$real_xdg" "$shadow" opencode
    rm "$shadow/opencode"
    make_shadow "$real_xdg/opencode" "$shadow/opencode" AGENTS.md
    envs=(XDG_CONFIG_HOME="$shadow")
    cmd=(opencode run --standalone --format json --auto)   # the background service ignores our XDG_CONFIG_HOME; without --auto, run rejects every permission ask
    ;;
  pi)
    make_shadow "${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}" "$shadow" AGENTS.md
    envs=(PI_CODING_AGENT_DIR="$shadow")
    cmd=(pi -p --mode json)
    ;;
esac
cmd+=("${extra[@]}" "$prompt")   # prompt last, after extra options

for ((i = 1; i <= n; i++)); do
  id=$(date +%Y%m%d-%H%M%S)-$i
  [[ ! -e $wt ]] || git -C "$repo" worktree remove --force "$wt"
  git -C "$repo" worktree add --detach -q "$wt" "$ref"
  echo "[$agent/$variant/$task] run $i/$n -> $dest/$id.jsonl" >&2
  start=$(date +%s)
  set +e
  (cd "$wt" && env "${envs[@]}" "${cmd[@]}" </dev/null >"$dest/$id.jsonl" 2>"$dest/$id.err")
  code=$?
  set -e
  wall=$(($(date +%s) - start))
  check=null
  if [[ -n ${BENCH_CHECK:-} ]]; then
    if (cd "$wt" && bash -c "$BENCH_CHECK") >"$dest/$id.check" 2>&1; then check=true; else check=false; fi
  fi
  git -C "$wt" add -A
  diff=$(git -C "$wt" diff --cached --shortstat)
  # Keep the Codex parent and worker rollouts next to the stream.
  if [[ $agent == codex ]]; then
    python3 "$bench_dir/collect.py" --capture-codex "$dest/$id.jsonl" "$shadow/sessions"
  fi
  # extra goes in as JSON: jq 1.6 parses "--model" after --args as its own option
  extra_json=$(for a in "${extra[@]}"; do printf '%s\n' "$a"; done | jq -Rnc '[inputs]')
  jq -n --arg agent "$agent" --arg variant "$variant" --arg task "$task" --arg id "$id" --arg ref "$ref" \
    --arg diff "$diff" --argjson exit "$code" --argjson wall "$wall" --argjson check "$check" --argjson extra "$extra_json" \
    '{$agent, $variant, $task, $id, $ref, exit: $exit, wall_s: $wall, check: $check, diff: $diff, extra: $extra}' \
    >"$dest/$id.meta.json"
done
git -C "$repo" worktree remove --force "$wt"
