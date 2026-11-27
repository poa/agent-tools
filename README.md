# Agent Tools

Personal settings for several coding agents, kept in one git repo and shared between workstations. Each tool has its own folder and installer. The root `install.sh` runs them: `./install.sh <agent>` sets up one agent, `./install.sh all` sets up every agent. Run `./install.sh --help` for details.

| Agent | Folder | `./install.sh <agent>` runs |
|---|---|---|
| `claude` | [`claude/`](claude/README.md) | `claude/install.sh` with your options, for example `./install.sh claude --agents`. It also links the user rules as `~/.claude/CLAUDE.md`. |
| `codex` | [`codex/`](codex/README.md) | `codex/install.sh`, then `rules/install.sh codex` |
| `opencode` | none | `rules/install.sh opencode` |
| `pi` | [`pi/`](pi/) | `pi/install.sh`, then `rules/install.sh pi` |

The user rules shared by all agents are in [`rules/global.md`](rules/global.md). `rules/install.sh` links them as the agent's `AGENTS.md` and skips an agent whose config folder does not exist. Every agent also gets the skills in [`skills/`](skills/): `skills/install.sh` links each skill folder into `~/.agents/skills`, which Codex, OpenCode and Pi all read, and into `~/.claude/skills` for Claude Code, which does not read `~/.agents/skills`. It leaves other skills there alone and deletes links to skills removed from the repo. Run `./install.sh all` again after you add or remove a skill.

Codex plugins need a separate step with network access: `codex/install-extras.sh`.

Shared parts: [`skills/`](skills/) (agent skills), [`patches/`](patches/) (patches for other repos), [`docs/`](docs/README.md) (ideas, plans, decisions). Palette and footer spec: [`customization.md`](customization.md). Rules for agents working in this repo are in [`AGENTS.md`](AGENTS.md).

## Pi

The portable Pi agent settings live in [`pi/`](pi/):

| Artifact | Purpose |
|---|---|
| `pi/extensions/status-bar.ts` | Custom footer: colored line 1 (`user@host:path ⎇ branch`) with the palette from `customization.md`, the session name aligned right, token and tok/s metrics, context from `getContextUsage()`, extension statuses. |
| `pi/extensions/titlebar-spinner.ts` | Spinner in the terminal tab title while the agent works. |
| `pi/extensions/dump-prompt.ts` | Command `/dump-prompt [path]`: writes the current effective system prompt to a file and prints a summary. Without `path`, it writes `/tmp/pi-system-prompt.txt`. |
| `pi/keybindings.json` | Key bindings: `ctrl+-`/`alt+z` undo and others. |
| `pi/install.sh` | Installer: symlinks the extensions and keybindings into `~/.pi/agent/`, backs up existing keybindings. Does not touch `settings.json`/`mindsets.json`. |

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
