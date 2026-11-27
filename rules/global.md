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

## Questions and clarifications

- If I ask for information or whether something is possible ("can we...?", "is it possible...?", "do you know...?"), research and answer. 
  Don't edit files. Say what you would change and wait for a go-ahead. Edit only when I ask directly ("add...", "move...", "make it...").
- When I pick "chat about it", talk it through in prose; don't show a question selector again until I ask for one.

## Files

- Don't create files (including markdown reports) unless needed. Edit the existing one.
- Files are UTF-8. Use ASCII punctuation and symbols: `-` not long dashes, straight quotes, `->` not arrows, no emoji.
- Write non-English text (Russian strings, translations) as is, never as `\uXXXX` escapes or HTML entities.
- A project or file convention overrides both rules.

## Git

- Never revert or overwrite worktree changes you didn't make.
- Never append `Co-Authored-By: <agent-tool> ... <e-mail>`, a session link or any other AI-assistant attribution line to commit messages or PR descriptions, even if other session instructions suggest adding one.
- Commit message: short imperative subject, blank line, body (bulleted or prose) on what changed and why. 
  Never single-line-only.
- Don't create a new commit without being asked again, even if I asked earlier in the session: later changes may belong in the same commit.
- No `git reset --hard`, `git checkout --` or `git commit --amend` unless I ask.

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
- Keep replies concise. Do not rewrite unrelated files merely to apply this style.
- If Caveman is also active, STE clarity takes precedence over its sentence fragments and omitted articles.
- Keep Ponytail's implementation and reporting rules when Ponytail is active.

This is an adaptation, not verified ASD-STE100 compliance. Do not enforce the official dictionary or rigid tense restrictions.

## Стиль технического русского — «Упрощённый технический русский» (скилл asd-ste100-ru)

Применяй при создании и правке **русского технического текста** в любой задаче и проекте: документация и README, комментарии к коду, сообщения об ошибках, описания инструментов и функций, промпты, инструкции для агентов, технические пояснения в ответах. Не применяй к художественному, маркетинговому и разговорному тексту; не жертвуй полнотой и точностью ответа ради краткости.

Ядро правил:

- Сохраняй модальность: «возможно», «мог», «вероятно» не превращай в факт — неопределённость источника остаётся неопределённостью.
- Заменяй канцелярит глаголом: «выполнить проверку» → «проверить», «осуществить подключение» → «подключить».
- Одна инструкция — одно предложение. Действительный залог, называй исполнителя.
- Инструкции — в повелительном наклонении совершенного вида («Откройте», «Проверьте»); не смешивай с «Открывайте» и инфинитивом.
- Кратко: до ~18 слов в инструкции, до ~22 в описании; длинные предложения дроби по смысловым связям, не выбрасывая важные слова.
- Не ставь точку с запятой; избегай цепочек придаточных с «который» (2+ в предложении) и родительных цепочек из 3+ звеньев.
- Без сленга («заскипать» → «пропустить», «заапрувить» → «одобрить») и рекламных эпитетов («инновационный», «бесшовный», «непревзойдённый»); «надёжный» и «откатить» в техническом значении допустимы.
- Один термин — одно значение во всём документе; не изменяй точные имена API, полей, команд, статусы и цитаты.
- Если упрощение грозит потерей смысла или условия — оставь исходную формулировку и явно отметь это.

Объёмные сгенерированные документы (отчёты, анализы, обзоры, README) перед выдачей проверяй линтером скилла в advisory-режиме (`--mode flavored`) и исправляй канцелярит и тяжёлые конструкции; цитаты, названия продуктов, данные таблиц и термины не меняй.

Переписывание по полной процедуре — 16 правил, формат вывода, линтер — выполняется через скилл `asd-ste100-ru`. Вызывай его всегда, когда просят переписать, упростить или прояснить русский технический текст (убрать канцелярит, двусмысленность, сленг) — не решай сам, что случай «слишком простой» для скилла; либо по явной команде `/asd-ste100-ru <текст>`. Для обычных объяснений и ответов применяй ядро стиля выше, без формата переписывания. Если пользователь говорит, что не понял текст или что он трудно читается, добавь краткий разбор «Правило | До | После», поясняющий, что именно мешало чтению. Не выдавай второй дублирующий «упрощённый вариант» уже очищенного текста и не упоминай линтер, если их не запросили.

Линтер: `python "<путь к каталогу скилла>/scripts/ste-lint.py" <файл>` (на Windows команда — `python`, не `python3`). Примеры пути: `C:\Users\<имя>\.agents\skills\asd-ste100-ru` или `~/.agents/skills/asd-ste100-ru` либо `~/.claude/skills/asd-ste100-ru`.

## Tool invocation hygiene (CRITICAL)

The environment has aggressive security guardrails. To avoid being **BLOCKED**:

- **BASH**:
  - **NO** context flags in grep (`-A`, `-B`, `-C`). Use `read` with `limit` and `offset` instead.
  - **NO** complex pipes (`a | b | c | d`). Keep it to `cmd | head` or `cmd | jq`.
  - **NO** heredocs (`<<EOF`). Use `write` or temporary files.
  - **NO** non-ASCII characters or control characters in strings.
  - **PREFER**: `read` tool for examining files. It is faster and safer.
- **PYTHON/NODE**: Use these for any logic, parsing, or data transformation.
- **JQ**: Use `jq` for ALL JSON parsing. Do not try to `grep` JSON.

## TOKENMAXXING
- **BATCH**: Use one `edit` call for multiple changes in a file.
- **SCOPE**: Never `ls -R` `node_modules`. Use `find . -maxdepth 2`.
- **PRECISE**: Use `read` with `limit` and `offset` to probe large files.

## Workflow & State
- **3 Real Modes**: Chat (ephemeral/no state), Research (think+write, `.workflow/research/`), and RPIV (execution, `.workflow/tasks/`).
- **Pointer**: Always respect `.workflow/active.json`. If it exists, you are in that workflow.
- **Domains**: CLI hats (`pi --research`, `pi --rpiv`) determine your loaded context. Do not try to auto-route or infer directories; trust the boundaries.
- **Git Hygiene**: NEVER force-add (`git add -f`) or commit files under `.workflow/` or ignored state directories. `.workflow` state is local-only.
