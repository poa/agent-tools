# Universal agent rules

## Tools and context

- Use the agent's file tools when available. Use a shell equivalent if the agent has no file tool for the operation.
- Prefer `rg` for text search and `fd` for file search. Use an available equivalent if a preferred tool is missing.
- Start searches with the most relevant path or file pattern. Widen the scope when needed to find callers, configuration, or tests. With `rg`, use `-n` for matching lines and `-l` when you only need file names.
- Prefer `sd` for text replacement and pass the file path directly. Use `ast-grep` for structural searches or rewrites when text matching is fragile.
- Use `jq` for JSON and `yq` for YAML when parsing structured data in the shell. When a Python or Node script already processes the data, use that script's parser.
- Read the relevant range of large files. Limit logs at the source and keep enough surrounding output to explain the failure. Reuse earlier reads while the file is unchanged and the contents remain available.
- If project rules permit delegation, give each subagent a clear scope. Keep summaries under 15 lines and include relevant paths and line numbers.
- Run the project's documented checks that cover the change. Report what passed, what failed, and which checks you could not run.
- After two attempts fail for the same reason, stop repeating the command. Try a different approach or finish independent work. Report the blocker if it still prevents completion.

## Sessions and handoffs

- Stay on the requested task. When it is complete, report the result and stop.
- If the task has an active workflow, the primary agent writes `HANDOFF.md` in its folder when the user asks for a handoff or unfinished work must pause.
- Keep the handoff under 40 lines. Record the goal, completed work, open issues, key paths, next step, and approaches already ruled out.
- Resume a handoff only when it matches both the current request and the active workflow.

## Git

- Preserve worktree and staged changes you did not make. Check `git status --short`, `git diff`, and `git diff --cached` before staging. Stage intended files by explicit path. Ask before staging an untracked file for a commit.
- Get a fresh request before creating each commit. After staging, review `git diff --cached` and confirm that the whole staged diff belongs in the requested commit. If it contains unrelated changes, leave the index intact and report the blocker.
- Keep secrets, `.env` files, and handoff files out of commits. Use a short imperative subject, a blank line, and a body that explains what changed and why. Omit AI attribution and session links from commits and PR descriptions.
- Keep Git hooks enabled. If a hook fails, report the failure and address its cause within the task scope.
- Ask before pushing, switching branches, discarding changes, or amending a commit.
- Subagents may inspect Git state. The primary agent handles Git changes.
