# AGENTS.md

Instructions for AI agents working in this repository. The repo holds personal settings for several coding agents, one folder per tool: [`claude/`](claude/README.md) (Claude Code), [`codex/`](codex/README.md) (Codex CLI), `pi/` (Pi). The user rules shared by all agents are in `rules/`. [`README.md`](README.md) is the index.

## Repo-wide rules

- [`rules/global.md`](rules/global.md) is the user-level instruction file for every agent: `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.config/opencode/AGENTS.md` and `~/.pi/agent/AGENTS.md` link to it. Keep it agent-neutral. Change it only when asked.
- Private settings (work endpoints, internal hosts, provider names) go in the private repo `agent-tools-priv`, never here. See "Private configs" in [`README.md`](README.md#private-configs).
- The sibling repo `../agent-tools-priv` (its docs, scripts and configs) is approved for reads and edits from sessions started here. Commit its changes there, never here. Runtime access: `.claude/settings.json` (`additionalDirectories`) for Claude Code; the local, git-excluded `.codex/config.toml` (`writable_roots`) for Codex and `opencode.jsonc` (`external_directory` allow) for OpenCode, both with absolute paths; Pi has no permission system.
- The repo is public. Before every commit, check what will be committed (staged and new files, the commit message, the author email) for sensitive data: credentials or tokens, email addresses other than the GitHub noreply one, user, machine, host or work project names, absolute home paths, proxy addresses, internal IPs or URLs. If you find any, stop and ask instead of committing.
- Write all documentation in English. Exception: rule sets intentionally written in another language, such as the STE100-ru rule texts in `rules/`.
- Each tool keeps its own installer in its folder. `rules/install.sh` links the shared rules for Codex, OpenCode and Pi; `claude/install.sh` links them for Claude Code. `skills/install.sh` links each skill in `skills/` for every agent. `skills/install-external.sh` installs the skills listed in `skills/external.txt`; add an external skill there, not by copying it into `skills/`. Exception: a skill we change is a fork. It lives in `skills/<name>/` and not in `external.txt`, and its README has an "Upstream" section with the source link, the base commit and the update steps. The root `install.sh` runs them by agent name (`claude`, `codex`, `opencode`, `pi`, `all`): when you add an agent or an installer, add it there and to the table in `README.md`. When you add, move or rename a file that an installer links, update that installer and the tool's README, then run the installer.
- `INBOX.md` and `.workflow/` are local notes and are ignored by git. Never force-add them.

## Project documentation

`docs/` is a local link to `docs/` in the private repo (`agent-tools-priv`), made by `install.sh`. It is ignored by git here; commit docs changes in the private repo.
If `docs/` is missing, there are no project docs on this machine: do not create the folder.
Follow [docs/README.md](docs/README.md) for placement, naming, and lifecycle rules.
Skip `archive/` folders unless the task requires history.

## Rules scope

This root `AGENTS.md` is the only rules file. Do not add `AGENTS.md` or `CLAUDE.md` in subdirectories: OpenCode auto-loads them as rules when that area is explored. For the same reason, the shared user rules live in `rules/global.md`, not in a file named `AGENTS.md` or `CLAUDE.md`.

## claude

[`claude/README.md`](claude/README.md) describes how `claude/` is wired into `~/.claude`.

- Never hardcode the repo path. Use `$CLAUDE_SETUP_DIR` (the `claude/` folder), which the rc lines written by `claude/install.sh` export; in `claude/settings.json` only inside commands, which run in a shell.
- New mods go in their own folder under `claude/mods/`; the `claude` function loads all of them.
- `claude/settings.json` holds settings shared by every machine (privacy flags, `theme`, `editorMode`, the status line command). The proxy, `SHELL`, `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` and keys Claude Code writes itself stay in `~/.claude/settings.json`, outside git. See "Settings" in [`claude/README.md`](claude/README.md#settings).
- Never copy `~/.claude` runtime data into the repo: `.credentials.json`, `history.jsonl`, `projects/`, `file-history/`, `sessions/`.
- Session scripts go in `claude/bin/` with shared functions in `claude/lib/sessions.sh`. Scripts that change `~/.claude/projects` are dry runs unless given `--go`, back up what they rewrite or move, and skip running sessions (`live_sessions`). Build project folder names with `enc`, never by hand. Don't put user, machine or project names in them, including help examples. After changing them or `claude/lib/sessions.sh`, run `claude/tests/sessions.sh`, also in Git Bash when the change touches Windows paths.
- After changing the mod, run `claude plugin validate claude/mods/usage-footer` and `claude plugin test claude/mods/usage-footer`.
- Shell code must run in bash and zsh on Linux and in Git Bash on Windows (`$OSTYPE` is `msys`; `windows` in `claude/lib/sessions.sh`). There Claude Code, `jq`, `git` and `tasklist` are Windows programs: Git Bash rewrites their arguments that start with `/`, so give Claude Code paths through `cygpath -m`, and don't assume a drive letter: the repo may be a clone in WSL, `//wsl.localhost/<distro>/…`. Run a Windows program whose arguments include no paths with `MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*'` on that one command, never exported. Strip the `\r` a native `jq.exe` adds. Read session paths with `first_cwd` and write them with `json_path` (`C:\\Users\\…` in the files). Make links with `symlink` in `claude/install.sh`, which makes real Windows links or fails, never copies. See "Windows (Git Bash)" in [`claude/README.md`](claude/README.md#windows-git-bash).
- Footer and status line output must fit a terminal a half or a third of the screen wide.
- The `claude/bin/` scripts print plain tables (one row per item, no headings or grouping) so `cut`, `awk` and `sort` work on them. Only `fit` in `claude/lib/sessions.sh` handles narrow terminals, by cutting lines that are too long.
- Markdown in `claude/`: one line per paragraph or list item (no hard wrapping).
- Markdown in `claude/`: write references to other `.md` files in the repo as relative links, with a `#heading` anchor when they point to a section (`` [`README.md`](claude/README.md#settings) ``), so they work on the rendered page. Files outside the repo, such as `~/.claude/CLAUDE.md`, stay as code.
