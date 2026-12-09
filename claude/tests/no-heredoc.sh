#!/usr/bin/env bash
# Checks claude/hooks/no-heredoc.sh: exit 2 blocks the command, exit 0 lets it run.
hook="$(dirname "$0")/../hooks/no-heredoc.sh"
fails=0
check() {
  local want=$1 command=$2 got
  jq -n --arg c "$command" '{tool_name: "Bash", tool_input: {command: $c}}' | bash "$hook" 2>/dev/null
  got=$?
  if [[ $got != "$want" ]]; then
    echo "FAIL: want $want, got $got: $command"
    fails=$((fails + 1))
  fi
}
check 2 $'cat <<EOF\na\nEOF'
check 2 $'python3 - x <<\'X\'\nX'
check 2 $'cat <<-"END"\nEND'
check 2 $'git commit -m "$(cat <<\'EOF\'\nit\'s "done"\nEOF\n)"'
check 2 $'echo "$HOME" && cat <<EOF\na\nEOF'
check 0 'grep x <<< "$text"'
check 0 'echo "a << b"'
check 0 "echo 'x <<EOF y'"
check 0 'git commit -m "fix <<EOF parsing in $HOME"'
check 2 $'x=$((1<<2)); cat <<EOF\na\nEOF'
check 0 'echo $((1<<3))'
check 0 'echo $((1<<n))'
check 0 'echo "$((x<<y))"'
check 0 'v=$(( a << b ))'
check 0 'git status --short'
check 0 ''
((fails == 0)) && echo 'no-heredoc: all checks passed'
exit $((fails > 0))
