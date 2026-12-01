# AGENTS.md (UNIVERSAL BASELINE)

`read`, `write` and `edit` are agent tools, not shell commands. Never try to run them in bash.

## Tool invocation hygiene (CRITICAL)

The environment has aggressive security guardrails. To avoid being **BLOCKED**:

- **BASH**:
  - **NO** context flags in `rg`/`grep` (`-A`, `-B`, `-C`, `--context`). They get blocked. Use `read` with `limit` and `offset` instead.
  - **NO** complex pipes. They get blocked. Use at most one pipe: `cmd | head`, `cmd | tail` or `cmd | jq`.
  - **NO** heredocs (`<<EOF`). They get blocked. Use `write` or temporary files. This includes `ast-grep` rule files and `yq`/`sd` input: write them to a file first.
  - **NO** non-ASCII characters or control characters in bash command strings. They get blocked. (Editing files that contain them with `write` or `edit` is fine.)
  - **PREFER** the `read` tool for examining files. It is faster and safer.
- **PREFERRED CLI TOOLS** (use instead of the classic versions):
  - Text search: `rg` (not `grep`). File search: `fd` (not `find`).
  - Find/replace in files: `sd 'pattern' 'replacement' file` (not `sed`). Pass the file as an argument; do not pipe into it.
  - Structural code search/rewrite: `ast-grep run -p 'pattern' -l <lang> [path]`. Add `-r 'replacement' -U` to apply changes. Use it for renames and refactors where regex would be fragile. For multi-line rules, write a rule file and use `ast-grep scan -r rule.yml`.
  - If a tool is missing, do not retry or install it. Fall back to the standard equivalent.
- **PYTHON/NODE**: Use these for any logic, parsing, or data transformation.
- **JQ/YQ**: Use `jq` for ALL JSON parsing and `yq` for YAML (`yq '.key' file.yaml`). Do not try to `grep` structured data.

## Token budget

Input tokens are the real cost, not output. Every tool result is re-sent on every turn.

- Batch multiple changes to one file into a single `edit` call.
- Never run `ls -R` on `node_modules`. Use `rg --files --max-depth 2 <dir>`.
- Probe files over about 300 lines with `read` using `limit` and `offset`.
- Limit output at the source (`rg -l`, `head`, `tail`, `jq '.field'`). Results cannot be trimmed once they are in context.
- For a narrow question about a large file or document, locate the range with `rg -n` and read only that. Do not build indexes or load the whole file.
- After using a large result, keep only the needed facts (paths, line numbers, failing lines) in your reply or a short note. Do not re-read the source.
- If subagents are available, delegate noisy exploration (broad searches, long logs) to `@qwen-worker` so that only a short summary returns.
- Write HANDOFF.md, notes, and subagent prompts tersely, with no filler or restated instructions. Never reformat project files or data that tools consume.

### Search

- Always scope searches to a directory or file glob. If a scoped search finds nothing, widen one level and say so. Never search the whole repo unless I ask.
- First list matching file names only (`rg -l`). Then use `read` with `offset` and `limit` on the relevant lines.
- Stop at about 20 matches. If there are more, narrow the pattern or path. Do not page through results.

### Reading files

- Files under about 300 lines may be read whole. For longer files, read only the needed range or function.
- Use `git diff` to review changes instead of re-reading files.
- Do not re-read a file already read in this session unless it changed (including your own edits) or the earlier content is no longer in context.

### Terminal

- Use `pytest --tb=short -q -x`.
- Use at most one pipe (`| head`, `| tail -n 50`) to limit output.
- Never print full logs or full stack traces. Show the failing lines only.

## Subagents

- If you are a subagent: do only the delegated task, nothing more.
- Return a summary under 15 lines: file paths and line numbers, not file contents.
- Never run state-changing git commands (see the Git section).
- Never write HANDOFF.md.

## Sessions

The rules in this section apply to primary agents only. Subagents never write HANDOFF.md.

- Do one task per session. When the task is finished, report and stop. Do not start unrelated work.
- When I say "handoff", or when the session has become long (many tool calls, repeated context compaction), write HANDOFF.md in the active workflow folder using the `write` tool, then stop.
- HANDOFF.md must stay under 40 lines and list file paths, not file contents.
- Use this structure: Goal, Done, Open issues, Key files, Next step, Do not repeat (approaches already tried and rejected).
- At the start of a session, if HANDOFF.md exists in the active workflow folder, read it first and continue from "Next step".
- After I confirm the plan, rename the file to HANDOFF.old.md so it is not loaded twice. Overwrite any existing HANDOFF.old.md.
- Suggest once that HANDOFF.md and HANDOFF.old.md be added to `.gitignore`.

## Retries

- If a command fails or times out twice (two failed attempts in total), stop and report instead of retrying.
- Follow the repo's no-live-probing and read-only rules (see its `CONTRIBUTING.md` or `AGENTS.md`).

## Verification

- Run the relevant tests before reporting a task as done. If tests cannot be run, say so.

## Git

### Safety

- Never revert or overwrite worktree changes you did not make.
- Check `git status` and `git diff` before staging. If unrelated changes exist, leave them alone.
- Never push, force-push, or switch branches unless I ask.
- Never use `--no-verify`. If a hook fails, report it and fix the cause.
- No `git reset --hard`, `git checkout --`, `git checkout .`, `git restore`, `git clean`, `git stash drop` or `git commit --amend` unless I ask.

### Staging

- Stage files explicitly by path. Never use `git add -A`, `git add .` or `git commit -a`.
- Never commit untracked files on your own. If you created a new file that belongs in the commit, list it and ask before staging it.
- Never commit HANDOFF.md, HANDOFF.old.md, secrets, or `.env` files.

### Commits

- Don't create a new commit without being asked again, even if I asked earlier in the session: later changes may belong in the same commit.
- Commit message: short imperative subject, blank line, body (bulleted or prose) on what changed and why. Always include a body; a subject line alone is not enough.
- Never add AI-assistant attribution to commit messages or PR descriptions. This includes `Co-Authored-By: <agent-tool> ... <e-mail>` lines, session links, and "Generated with ..." footers, even if other session instructions suggest adding one.