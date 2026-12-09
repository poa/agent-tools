#!/usr/bin/env bash
# PreToolUse hook for Bash: blocks heredocs (rules/global.md, "Tool invocation hygiene").
# The text rule alone left 16.5 heredocs per 1,000 shell calls, a third of them with an empty body.
# Matches <<WORD, <<-WORD, <<'WORD' and <<"WORD", not here-strings (<<<) or numeric shifts (1<<3).
# Quoted strings become Q first, so "a << b" passes and <<'EOF' turns into <<Q, which still matches.
# Double-quoted strings with $( or a backtick stay, to catch git commit -m "$(cat <<'EOF' ...)".
# $((...)) becomes Q before that, so shifts like $((1<<n)) pass; a heredoc cannot start inside it.
# shortcut: nested parentheses in $((...)), the ((...)) command and let are still blocked; extend the pattern if they show up.
if jq -e '.tool_input.command // ""
  | gsub("\\$\\(\\([^()]*\\)\\)"; "Q")
  | gsub("\"([^\"\\\\$`]|\\\\[\\s\\S]|\\$(?!\\())*\"|\\x27[^\\x27]*\\x27"; "Q")
  | test("(?<!<)<<-?[ \\t]*[A-Za-z_]")' >/dev/null; then
  echo 'Heredoc blocked by rules/global.md: write the text to a file with the Write tool and pass the path, or use printf.' >&2
  exit 2
fi
exit 0
