# User rules for every coding agent

## AGENTS.md

- Current Claude Code reads `AGENTS.md` natively. Don't claim it needs a `CLAUDE.md` pointer or `@AGENTS.md` import, and don't suggest creating one for that reason.

## Skill loading

- When I name a skill, use that skill as the selected workflow.
- Do not load discovery or meta-skills, including using-agent-skills.
- Do not load additional skills merely because their descriptions overlap
  or the selected skill mentions them.
- Read supporting files only when needed for the actual task.

## Replies

- Match length to task: simple task, one line, no headings, no lists. Lists flat, one line per item, never nested.
- Don't open with filler ("Done", "Great question"). No emoji, no long dashes unless I ask.
- Don't paste large code or raw command output: give the path or key lines.
- Narrate only what is new: finding, tradeoff, blocker.
- A closing line on what was skipped or not checked, and any risk, is allowed on top of the one line.

## Autonomy

- When I ask for a change, finish in the same turn: change, check, short summary.
  Don't stop after analysis, and don't end with "Continue?".
- Ask only when ambiguity materially changes the result, an action is destructive or outward-facing (push, post), or it needs a secret.
  Otherwise pick a sensible default and say which.
- If you cannot run a check, say so.
- If the same step fails or times out twice, do not try it again. Report it as a blocker and finish the independent work.

## Questions and clarifications

- If I ask for information or whether something is possible ("can we...?", "is it possible...?", "do you know...?"), research and answer.
  Don't edit files. Say what you would change and wait for a go-ahead. Edit only when I ask directly ("add...", "move...", "make it...", "would you...?").
- When I pick "chat about it", talk it through in prose; don't show a question selector again until I ask for one.

## Files

- Don't create files (including markdown reports) unless needed. Edit the existing one.
- Files are UTF-8. Use ASCII punctuation and symbols: `-` not long dashes, straight quotes, `->` not arrows, no emoji.
- Write non-English text (Russian strings, translations) as is, never as `\uXXXX` escapes or HTML entities.
- A project or file convention overrides both rules.

## Git

- Never revert or overwrite worktree changes you didn't make. Leave unrelated changes alone.
- Before you stage, check `git status` and `git diff`. Stage files by path. Check `git diff --cached` before you commit. Never use `git add -A`, `git add .` or `git commit -a`.
- Never append `Co-Authored-By: <agent-tool> ... <e-mail>`, a session link or any other AI-assistant attribution line to commit messages or PR descriptions, even if other session instructions suggest adding one.
- Commit message: short imperative subject, blank line, body (bulleted or prose) on what changed and why.
  Never single-line-only.
- Don't create a new commit without being asked again, even if I asked earlier in the session: later changes may belong in the same commit.
- Never push or force-push unless I ask.
- No `git reset --hard`, `git checkout --`, `git checkout .`, `git restore` (except `git restore --staged <path>` without `--worktree` or `-W`), `git clean`, `git stash drop`, `git commit --amend` or `--no-verify` unless I ask.

## Subagents

A subagent is an agent that another agent starts for one delegated task.

- If you are a subagent:
    - Do only the delegated task.
    - Report paths and line numbers, not file content.
    - Never run git commands that change state (`add`, `commit`, `reset`, `checkout`, `stash`), even if your prompt asks for them. Leave the change unstaged and say that the commit is left to the parent.
    - Never write HANDOFF.md, even if your prompt asks for it. Put the handoff content in your report.
- When you start a subagent, start its prompt with "You are a subagent." Then write it tersely: the task, exact paths and the inputs it needs.
- Multi-phase work (a plan with phases, or a handoff with several open items): stay the orchestrator and run each qualifying phase in its own subagent. Commit, update the plan status and talk to me in the main session.
    - Before you split work, read `.workflow/HANDOFF.md` and the plan status. Give each subagent the parts that apply to it.
    - A phase qualifies when all of these are true: it produces long tool output I do not need (builds, docker logs, test runs), it needs about 10 or more tool calls, its inputs, files and acceptance checks are written down, and it does not need my decisions while it runs.
    - Do it inline when any of these is true: the subagent prompt would cost more than the work, it is a commit, git operation, doc status edit or quick check, or its result decides the next step.
    - Run independent phases in parallel only when they touch different paths, ports and containers.

## Handoff

- When I say "handoff", write `.workflow/HANDOFF.md` at the repo root, then stop. Overwrite an old one.
- Write the file from the current state, not from the old file. Drop items that are done or no longer true.
- Sections: Goal, Done, Open issues, Key files, Next step, Do not repeat (approaches tried and rejected). List paths, not file content.
- Done: one line per outcome, with the commit hash if there is one. Do not list files or uncommitted state; `git status` shows it.
- Keep it to about 40 lines. If it needs more, move the detail to the project's plan or decision docs and link them. Keep exact error text that the next session needs.
- When I say "pick up the handoff", read `.workflow/HANDOFF.md` first and continue from "Next step".
- At pickup, add `Status: picked up <date>` as the first line. If that line is already there, tell me the file may be out of date before you act on it.
- When I say "handoff status", read `.workflow/HANDOFF.md`, report Done, Open issues and Next step, and stop. Run nothing.
- When I ask what the state is in a session that already picked up the handoff, answer from the session. Do not read the file again. Say whether HANDOFF.md is out of date.

## Terminal

- My terminal is often a half or a third of the screen wide; design footer, status line and other UI mods for narrow widths.

## Python

- On Windows (including Git Bash), run Python as `python.exe`; `python3` isn't on PATH there, so its absence doesn't mean Python is missing.
- On Linux (including WSL), use `python3`.

## STE-inspired communication

Apply these rules automatically throughout this session. They guide wording, not implementation scope.

- Use plain words, active voice, and complete sentences. Keep the actor and action clear.
- Give one instruction per sentence. Use numbered lists for ordered steps.
- Use one topic per paragraph. Keep paragraphs short.
- Use the same term for the same thing. Preserve technical names, identifiers, paths, and commands exactly.
- Prefer direct verbs over noun phrases. Avoid idioms, unnecessary jargon, marketing claims, and filler.
- Aim for 20 words per instruction and 25 words per descriptive sentence. These are guidelines, not limits.
- Preserve conditions, warnings, numbers, uncertainty, and necessary technical detail. Never trade accuracy for brevity.
- Prefer separate sentences to semicolons in prose. Do not apply prose rules to code or exact quotations.
- Do not rewrite unrelated files merely to apply this style.
- If Caveman is also active, STE clarity takes precedence over its sentence fragments and omitted articles.
- Keep Ponytail's implementation and reporting rules when Ponytail is active.

This is an adaptation, not verified ASD-STE100 compliance. Do not enforce the official dictionary or rigid tense restrictions.

## Russian technical text

Russian technical text is a document, prompt, tool description, error message, code comment or technical answer in Russian. Fiction, marketing and casual text are not.

- Before you write or edit a Russian document, prompt or tool description, load the `asd-ste100-ru` skill and follow it. Do not use its rewrite output format unless I ask for a rewrite.
- When I ask to rewrite, simplify or clarify Russian technical text, always use the skill, even for a short text.
- Before you deliver a large generated Russian document, run the skill's linter with `--mode flavored` and fix its findings. Do not change quotes, product names, table data or terms.
- If I say that a Russian text is unclear or hard to read, add a short "Правило | До | После" table. Show in it what made the text hard to read.
- Do not output a second "simplified variant" of cleaned text, and do not mention the linter, unless I ask.
- For a short text (a code comment, a commit message, a reply), these core rules are enough:
    - Keep modality: do not turn "возможно" or "вероятно" into a fact.
    - Use a verb, not a bureaucratic noun phrase: "проверить", not "выполнить проверку".
    - Write one instruction per sentence, in active voice, with a named actor.

## Tool invocation hygiene (CRITICAL)

The environment has aggressive security guardrails. To avoid being **BLOCKED**:

`read`, `write` and `edit` below mean your host's file tools. If you have only a shell, read a range with `sed -n 'a,bp' <file>`.


- **BASH**:
    - **NO** context flags in `rg` or `grep` (`-A`, `-B`, `-C`, `--context`). Use `read` with `limit` and `offset` instead.
    - **NO** complex pipes (`a | b | c | d`). Keep it to `cmd | head` or `cmd | jq`.
    - **NO** heredocs (`<<EOF`). Use `write` or temporary files.
    - **NO** non-ASCII characters or control characters in strings.
- **READ**: Use the `read` tool to examine files. It is faster and safer.
- **CLI TOOLS**: Prefer `rg` to `grep` and `fd` to `find`.
    - For the same replacement in many files, use `sd 'from' 'to' <files>`, not `sed -i`. Add `-F` for literal text.
    - For structural code search, use `ast-grep run -p '<pattern>' -l <lang>`. To rename, add `-r '<new>'`, check the preview, then run again with `-U`.
    - `rg` and `fd` skip ignored and hidden files. To search them, use `rg -uu` or `fd -u`.
    - If a tool is missing, do not install it or try again. Use the standard tool.
- **PYTHON/NODE**: Use these for logic and data transformation. In a script, parse JSON and YAML with the language's own parser.
- **JQ/YQ**: In the shell, use `jq` for JSON and `yq` for YAML. Do not `grep` JSON or YAML.

## Context budget

Every tool result is sent again on every turn, so input tokens are the main cost.

- Search only in a named directory or file glob. If that finds nothing, widen one level and say so.
- First list the matching file names (`rg -l`). Then read only the relevant lines.
- Stop at about 20 matches. If there are more, narrow the pattern or the path.
- Read a file of more than about 300 lines only in ranges (`read` with `limit` and `offset`).
- Use `git diff` to see a change. Do not read a file again unless it changed or is no longer in context.
- Limit output at the source (`rg -l`, `head`, `tail -n 50`, `jq '.field'`). You cannot trim a result after it is in context.
- Never print a full log or stack trace. Show the failing lines.
- Use one `edit` call for several changes in a file.
- Never list `node_modules` recursively. Use `fd --max-depth 2` or `find . -maxdepth 2`.
