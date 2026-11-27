# Agent Tools

Personal settings for several coding agents, kept in one git repo and shared between workstations. Each tool has its own folder and installer. The root `install.sh` runs them: `./install.sh <agent>` sets up one agent, `./install.sh all` sets up every agent. Run `./install.sh --help` for details.

| Agent | Folder | `./install.sh <agent>` runs |
|---|---|---|
| `claude` | [`claude/`](claude/README.md) | `claude/install.sh` with your options, for example `./install.sh claude --agents`. It also links the user rules as `~/.claude/CLAUDE.md`. |
| `codex` | [`codex/`](codex/README.md) | `codex/install.sh`, then `rules/install.sh codex` |
| `opencode` | `opencode/` | `opencode/install.sh`, then `rules/install.sh opencode` |
| `pi` | [`pi/`](pi/) | `pi/install.sh`, then `rules/install.sh pi` |

The user rules shared by all agents are in [`rules/global.md`](rules/global.md). `rules/install.sh` links them as the agent's `AGENTS.md` and skips an agent whose config folder does not exist. Every agent also gets the skills in [`skills/`](skills/): `skills/install.sh` links each skill folder into `~/.agents/skills`, which Codex, OpenCode and Pi all read, and into `~/.claude/skills` for Claude Code, which does not read `~/.agents/skills`. It leaves other skills there alone and deletes links to skills removed from the repo. Run `./install.sh all` again after you add or remove a skill.

External skills from other repos are listed in [`skills/external.txt`](skills/external.txt), one source per line, as you would type it after `npx skills add`. A plain `<owner/repo>` line installs every skill in that repo. `<owner/repo> --skill <name>...` installs only the named ones, and `<owner/repo>@<ref>` pins a tag or commit. Private sources go in `agent-tools-priv/skills/external.txt`. `./install.sh external-skills` installs both lists globally with a pinned `skills` CLI, for Claude Code, Codex and Pi (OpenCode reads `~/.agents/skills`). `--dry-run` prints the commands. Name sources to install only those: `./install.sh external-skills erwinete/asd-ste100-ru`. `--project <dir>` installs the named sources into one project instead (its `.agents/skills` and `.claude/skills`, recorded in its `skills-lock.json`), so only sessions in that project load them: `./install.sh external-skills --project ~/git/app erwinete/asd-ste100-ru`. `all` does not run it: it needs network access and runs third-party code. The `raquezha/nothing` skills are not listed, because the nothing bootstrap installs them.

Codex plugins need a separate step with network access: `codex/install-extras.sh`.

## Private configs

Work endpoints, provider names and other private settings live in a separate private repo with the same layout. The installers find it through `AGENT_TOOLS_PRIVATE`, or as the sibling folder `../agent-tools-priv`. Without it, a machine gets only the public setup. Secret values stay in neither repo: configs reference them as `$NAME` environment variables.

`lib/merge-json.sh` writes a merged JSON file from layers: the file's current content, then the public layer, then the private layer. Later layers win, objects merge deeply, and one named list (Pi `packages`, OpenCode `plugins`) is joined, so an item added only on the machine stays. It writes only when the result changes, and keeps the old file as `.bak`. Each agent gets the private layer this way:

- **Pi:** `~/.pi/agent/settings.json` is merged from `pi/settings.json` and the private `pi/settings.json` (provider, default model). It is a regular file because Pi writes to it and the nothing bootstrap copies over it: run `./install.sh pi` again after the bootstrap. The private `pi/models.json` and `pi/mcp.json` are linked: Pi only reads them.
- **Claude Code:** the public `claude/settings.json` (privacy flags, status line, theme, the enabled plugins and their marketplaces) is passed with `--settings` and wins over everything. The private `claude/settings.json` (`autoMode`, which names work repos) is merged into `~/.claude/settings.json`. A plugin enabled in the public file can't be turned off with `/plugin`: remove it from `claude/settings.json`.
- **OpenCode:** it loads `opencode.json`, then `opencode.jsonc` on top. `~/.config/opencode/opencode.json` is merged from `opencode/opencode.json` (permissions, compaction, public plugins) and the private `opencode/opencode.json` (username, models, agents, provider, a local plugin). `opencode.jsonc` stays machine-only, for keys with literal tokens (`mcp`, `indexing`). A key there overrides the repo layers. `opencode/cli.json` (TUI settings) is linked.
- **Codex:** the private `codex/profile.toml` is appended to the generated `poa.config.toml`. It may only add new tables, such as `[mcp_servers.<name>]`. The installer rejects top-level keys and duplicates. The private repo has no Codex file yet.

Shared parts: [`skills/`](skills/) (agent skills), [`patches/`](patches/) (patches for other repos), [`docs/`](docs/README.md) (ideas, plans, decisions). Palette and footer spec: [`customization.md`](customization.md). Rules for agents working in this repo are in [`AGENTS.md`](AGENTS.md).

## Pi

The portable Pi agent settings live in [`pi/`](pi/):

| Artifact | Purpose |
|---|---|
| `pi/extensions/status-bar.ts` | Custom footer: colored line 1 (`user@host:path ⎇ branch`) with the palette from `customization.md`, the session name aligned right, token and tok/s metrics, context from `getContextUsage()`, extension statuses. |
| `pi/extensions/titlebar-spinner.ts` | Spinner in the terminal tab title while the agent works. |
| `pi/extensions/dump-prompt.ts` | Command `/dump-prompt [path]`: writes the current effective system prompt to a file and prints a summary. Without `path`, it writes `/tmp/pi-system-prompt.txt`. |
| `pi/keybindings.json` | Key bindings: `ctrl+-`/`alt+z` undo and others. |
| `pi/settings.json` | Public settings: packages, theme, thinking level, display flags. `pi/install.sh` merges it into `~/.pi/agent/settings.json` (see "Private configs"). |
| `pi/install.sh` | Installer: symlinks the extensions and keybindings into `~/.pi/agent/`, backs up existing keybindings. Writes `settings.json` and links the private `models.json`/`mcp.json`. Does not touch `mindsets.json`. |

The footer color palette is in [`customization.md`](customization.md#footer-info).

### Install on another machine

```bash
git clone <agent-tools remote>
cd agent-tools
./install.sh pi   # symlinks the extensions, keybindings and user rules
```

Then in Pi: run `/reload`, then `/status-bar` (turns on the custom footer).

### Notes

- **Symlinks, not copies**: `pi/install.sh` creates symlinks from `pi/extensions/` in `~/.pi/agent/extensions/`. Pi picks up repo changes after `git pull` (on another machine) and `/reload` (in Pi). Do not edit files through `~/.pi/agent/extensions/`. Edit the source in the repo.
- **Command activation**: the extensions are global, but new commands appear only after a Pi restart or `/reload`. Menu commands: `/status-bar` (footer toggle), `/dump-prompt [path]` (prompt dump).
- **`/dump-prompt`**: writes to `/tmp/pi-system-prompt.txt` by default. A given path is relative to the cwd. The summary (bytes, sections, number of tools and skills) comes as a notification. Pi builds the prompt at runtime from many sources. In the session JSONL, it is in the `message.sections` field of the first system record.
- **Footer**: line 1 is `user@host:path ⎇ branch` plus the session name on the right. The path shrinks to fit the window width, and the current folder has priority. Line 2 shows metrics (`↑in ↓out RcacheRead CH% t/s ctx%:used/window`). The `$` cost is hidden when it is zero. Line 3 shows extension statuses (headroom/ponytail/noleaks), if any. Palette: `#99FFAA` user/branch, `#949494` separator, `#99AAFF` path.
- **Context compaction**: `/compact` frees context and keeps the session. `/new` starts fully clean. `/clear` clears only the TUI screen.

### nopaste clipboard fix (WSL)

The patch for pasting screenshots in WSL is [`patches/nopaste-wsl.patch`](patches/nopaste-wsl.patch). The full description is in [`docs/plans/2026-11-27-nopaste-wsl-clipboard-bug.md`](docs/plans/2026-11-27-nopaste-wsl-clipboard-bug.md). `pi/install.sh` does NOT apply it, because the code lives in a separate repo, `~/nothing`:

```bash
cd ~/nothing && git apply <agent-tools>/patches/nopaste-wsl.patch
```
