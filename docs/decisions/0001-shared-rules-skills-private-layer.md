# 0001. One public repo for all agents, with shared rules, shared skills and a private layer

Status: accepted
Date: 2026-11-27

## Context

Settings for Claude Code, Codex, OpenCode and Pi lived in separate repos (dot-claude, dot-codex) or only on the machine. The same user rules existed in four drifting copies. The repo is public, but some settings name work hosts, a work LLM proxy and work projects, and some configs hold tokens.

Facts checked on 2026-11-27 (Claude Code 2.1.332, Codex 0.172.0, OpenCode 2.3.0, Pi 1.6.1):

- Claude Code reads `AGENTS.md` only as project instructions: the project root, its parents, nested folders and `.claude/AGENTS.md`. User-level rules come only from `~/.claude/CLAUDE.md`. It does not load skills from `~/.agents/skills`, only from `~/.claude/skills`.
- Agents load a nested `AGENTS.md` when they work in that folder (Claude Code, OpenCode), or are told to obey it when they edit files there (Codex). A sentence in the root `AGENTS.md` does not stop a loader.
- Codex reads user rules from `$CODEX_HOME/AGENTS.md` and skills from `$CODEX_HOME/skills` and `~/.agents/skills`.
- Pi reads user rules from `<agent-dir>/AGENTS.md` and skills from `<agent-dir>/skills` and `~/.agents/skills`. It writes runtime keys into its `settings.json`. It only reads `models.json` and `mcp.json`, and resolves `$NAME` in their values.
- OpenCode reads user rules from `~/.config/opencode/AGENTS.md`, skills from `~/.agents/skills`, `~/.claude/skills` and `~/.config/opencode/skills`. It loads `~/.config/opencode/opencode.json`, then `opencode.jsonc` on top; it does not load `config.json`, and it builds the path from the home folder, not `XDG_CONFIG_HOME`. It drops an MCP entry that has only `headers`, so a partial entry can't add a token to another file's entry. It ignores the `indexing` key. `opencode debug config` asks the running managed service; use `--standalone` with another HOME.
- The nothing bootstrap copies its `settings.json` and `mindsets.json` into `~/.pi/agent` with `cp` (which writes through a symlink), and rewrites `~/AGENTS.md`.

## Alternatives

- Keep one repo per agent: simple, but the rules drift and every new machine needs several clones.
- Name the shared rules file `AGENTS.md` in a subfolder: agents would load it a second time as nested project rules.
- Symlink every settings file into the repo: agents and the nothing bootstrap write to some of them, so runtime keys would show up as repo changes or overwrite repo files.
- Keep private settings only on each machine: nothing to leak, but nothing synced either.
- Put private settings in the public repo with placeholders: work host names would still be public.

## Decision

- One public repo, agent-tools, with one folder per agent and one installer per folder. The root `install.sh <agent>|all` runs them. dot-claude history is kept (subtree under `claude/`).
- User rules for every agent live in `rules/global.md`. Each installer links it under the name its agent reads: `~/.claude/CLAUDE.md`, `$CODEX_HOME/AGENTS.md`, `~/.config/opencode/AGENTS.md`, `~/.pi/agent/AGENTS.md`. The file is not named `AGENTS.md` so no agent loads it as nested rules.
- Repo skills are linked one by one into `~/.agents/skills` (Codex, OpenCode, Pi) and `~/.claude/skills` (Claude Code). External skills are a list, `skills/external.txt`, installed with a pinned `skills` CLI.
- Private settings live in a separate private repo, agent-tools-priv, with the same layout. Installers find it through `AGENT_TOOLS_PRIVATE` or as the sibling folder. Secret values stay in neither repo.
- Files an agent writes are merged, not linked: `lib/merge-json.sh` writes the file from its current content, then the public layer, then the private layer. Files an agent only reads are linked.
- OpenCode literal tokens (`mcp`, `indexing`) stay in the machine-only `opencode.jsonc`.

## Consequences

- One clone and `./install.sh all` set up a machine. Without the private repo, a machine gets the public part only.
- Rules and skills change in one place for all agents.
- A merged file is a copy: edit the repo layer and re-run the installer. Run `./install.sh pi` again after the nothing bootstrap.
- A list joined by the merge (Pi `packages`, OpenCode `plugins`) never loses an item; removing one from the repo does not remove it from the machine.
- Claude Code applies `claude/settings.json` with `--settings`, which wins over `/config` and `/plugin` changes for the same keys.
- Installers use plain `ln` except `claude/install.sh`, so in Git Bash on Windows only Claude Code gets real symlinks.

## Related decisions

None.
