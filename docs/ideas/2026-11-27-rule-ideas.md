# 2026-11-27 Rule ideas

## cli tools

Установил в систему тулзы rg, jq, yq, sd, fd и ast-grep, и прописал в рулы использовать их + fallback к другим, если что-то из этого не найдено или не работает


---
## Context budget rules

Search

- Always scope searches to a directory or file glob. Never search the whole repo.
- First list matching file names only (`rg -l`). Then search the relevant files with at most 1 line of context.
- Stop at ~20 matches. If there are more, narrow the pattern or path.

Reading files

- Don't read whole files over ~300 lines. Read the specific line range or function.
- Use `git diff` to review changes instead of re-reading files.
- Don't re-read a file you already read in this session unless it changed.

Terminal

- Use `pytest --tb=short -q -x`.
- Pipe long output through `tail -n 50` or filter with `grep`.
- Never print full logs or full stack traces. Show the failing lines only.

Sessions

- When a session passes ~100 messages, stop and write a short summary (goal, done, open issues, key file paths) so I can start a fresh session.
- Do one task per session.

Retries

- If a command fails or times out twice, stop and tell me instead of retrying.
- Don't run live probes. Follow the read-only rules.

---

# AGENTS.md (UNIVERSAL BASELINE)

## Tool invocation hygiene (CRITICAL)

The environment has aggressive security guardrails. To avoid being **BLOCKED**:

- **BASH**:
    - **NO** context flags in grep (`-A`, `-B`, `-C`). Use `read` with `limit` and `offset` instead.
    - **NO** complex pipes (`a | b | c | d`). Keep it to `cmd | head`, `cmd | tail` or `cmd | jq`.
    - **NO** heredocs (`<<EOF`). Use `write` or temporary files.
    - **NO** non-ASCII characters or control characters in strings.
    - **PREFER**: `read` tool for examining files. It is faster and safer.
- **PYTHON/NODE**: Use these for any logic, parsing, or data transformation.
- **JQ**: Use `jq` for ALL JSON parsing. Do not try to `grep` JSON.

## TOKENMAXXING (context budget)

Input tokens are the real cost, not output. Every tool result is re-sent on every turn.

- **BATCH**: Use one `edit` call for multiple changes in a file.
- **SCOPE**: Never `ls -R` `node_modules`. Use `find . -maxdepth 2`.
- **PRECISE**: Use `read` with `limit` and `offset` to probe large files.

Search

- Always scope searches to a directory or file glob. Never search the whole repo.
- First list matching file names only (`rg -l`). Then use `read` with `offset` and `limit` on the relevant lines.
- Stop at about 20 matches. If there are more, narrow the pattern or path.

Reading files

- Do not read whole files over about 300 lines. Read the needed range or function.
- Use `git diff` to review changes instead of re-reading files.
- Do not re-read a file already read in this session unless it changed.

Terminal

- Use `pytest --tb=short -q -x`.
- Use a single pipe (`| head`, `| tail -n 50`) to limit output.
- Never print full logs or full stack traces. Show the failing lines only.

Sessions

- After about 100 messages, or when I say "handoff", write HANDOFF.md in the active workflow folder using the `write` tool, then stop.
- HANDOFF.md must stay under 40 lines and list file paths, not file contents.
- Use this structure: Goal, Done, Open issues, Key files, Next step, Do not repeat (approaches already tried and rejected).
- At the start of a session, if HANDOFF.md exists in the active workflow folder, read it first and continue from "Next step".
- After I confirm the plan, rename the file to HANDOFF.old.md so it is not loaded twice.
- Do one task per session.

Retries

- If a command fails or times out twice, stop and report instead of retrying.
- Follow the repo's no-live-probing and read-only rules.

## Workflow & State

- **3 Real Modes**: Chat (ephemeral/no state), Research (think+write, `.workflow/research/`), and RPIV (execution, `.workflow/tasks/`).
- **Pointer**: Always respect `.workflow/active.json`. If it exists, you are in that workflow.
- **Domains**: CLI hats (`pi --research`, `pi --rpiv`) determine your loaded context. Do not try to auto-route or infer directories; trust the boundaries.
- **Git Hygiene**: NEVER force-add (`git add -f`) or commit files under `.workflow/` or ignored state directories. `.workflow` state is local-only.

---
## Answer length

These rules apply to your answer, not to the document you write.

- Do not restate the task, the plan or the file content. Report only results: what changed, what failed, what is open.
- Do not narrate your steps or tool calls.
- One line per item. No preamble, no closing summary, no offers of further help.
- Keep every condition, number, uncertainty and refusal reason. Brevity never removes them.