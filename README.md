# Agent Tools

Personal settings for several coding agents, kept in one git repo and shared between workstations. Each tool has its own folder and installer. The root `install.sh` runs them: `./install.sh <agent>` sets up one agent, `./install.sh all` sets up every agent. Run `./install.sh --help` for details.

| Agent | Folder | `./install.sh <agent>` runs |
| --- | --- | --- |
| `claude` | [`claude/`](claude/README.md) | `claude/install.sh` with your options, for example `./install.sh claude --agents`. It also links the user rules as `~/.claude/CLAUDE.md`. |
| `codex` | [`codex/`](codex/README.md) | `codex/install.sh`, then `rules/install.sh codex` |
| `opencode` | `opencode/` | `opencode/install.sh`, then `rules/install.sh opencode` |
| `pi` | [`pi/`](pi/) | `pi/install.sh`, then `rules/install.sh pi` |

The user rules shared by all agents are in [`rules/global.md`](rules/global.md). `rules/install.sh` links them as the agent's `AGENTS.md` and skips an agent whose config folder does not exist. Every agent also gets the skills in [`skills/`](skills/): `skills/install.sh` links each skill folder into `~/.agents/skills`, which Codex, OpenCode and Pi all read, and into `~/.claude/skills` for Claude Code, which does not read `~/.agents/skills`. It leaves other skills there alone and deletes links to skills removed from the repo. Run `./install.sh all` again after you add or remove a skill.

External skills from other repos are listed in [`skills/external.txt`](skills/external.txt). A plain `<owner/repo>` line installs every skill in that repo. `<owner/repo> --skill <name>...` selects skills, and `<owner/repo>@<ref>` pins a tag or commit for a `skills` CLI install. Private sources go in `agent-tools-priv/skills/external.txt`. `./install.sh external-skills` installs both lists globally, and `--dry-run` previews the install. Pass a source such as `erwinete/asd-ste100-ru` to install only that source. `--project <dir>` uses the `skills` CLI for the named sources and records them in the project's `skills-lock.json`. `./install.sh all` leaves this network step separate. The nothing bootstrap installs the `raquezha/nothing` skills.

A `--git` line uses a Git checkout instead of the `skills` CLI for global installs. The installer clones the repo to `~/.agents-git/<repo>` and links the selected skills into `~/.agents/skills`. `--claude` also links them into `~/.claude/skills`, and `--references` links the checkout's `references/` folder to `~/.agents/references`. Supermatt (`--git --references`) and Addy's Agent Skills (`--git --claude`) use this. Claude Code loads Supermatt through its configured plugin. The other sources use the pinned `skills` CLI.

Run `./install.sh external-skills --update` to update all `--git` checkouts with `git pull --ff-only` and refresh their links. The command clones a checkout if it is missing. Add `--dry-run` to preview, or pass a source such as `svyatov/supermatt` to update one source. If a previous install left real Addy skill directories, move the reported directories aside before rerunning. Move any older Addy skills you no longer want out of the skill folders as well.

Codex plugins need a separate step with network access: `codex/install-extras.sh`.

## Private configs

Work endpoints, provider names and other private settings live in a separate private repo with the same layout. The installers find it through `AGENT_TOOLS_PRIVATE`, or as the sibling folder `../agent-tools-priv`. Without it, a machine gets only the public setup. Secret values stay in neither repo: configs reference them as `$NAME` environment variables.

`lib/merge-json.sh` writes a merged JSON file from layers: the file's current content, then the public layer, then the private layer. Later layers win, objects merge deeply, and one named list (Pi `packages`, OpenCode `plugins`) is joined, so an item added only on the machine stays. It writes only when the result changes, and keeps the old file as `.bak`. Each agent gets the private layer this way:

- **Pi:** `~/.pi/agent/settings.json` is merged from `pi/settings.json` and the private `pi/settings.json` (provider, default model). It is a regular file because Pi writes to it and the nothing bootstrap copies over it: run `./install.sh pi` again after the bootstrap. The private `pi/models.json` and `pi/mcp.json` are linked: Pi only reads them.
- **Claude Code:** the public `claude/settings.json` (privacy flags, status line, theme, the enabled plugins and their marketplaces) is passed with `--settings` and wins over everything. The private `claude/settings.json` (`autoMode`, which names work repos) is merged into `~/.claude/settings.json`. A plugin enabled in the public file can't be turned off with `/plugin`: remove it from `claude/settings.json`.
- **OpenCode:** it loads `opencode.json`, then `opencode.jsonc` on top. `opencode/opencode.jsonc` (permissions, compaction, public plugins) is linked as the global `opencode.jsonc`, which lets the ordered permissions block keep comments. The private `opencode/opencode.json` (username, models, agents, provider, a local plugin) is merged into the regular `~/.config/opencode/opencode.json`, which stays writable for `opencode mcp add --global`; an install prunes from it the keys the linked `opencode.jsonc` owns. Plugin lists join across the two files, and a key in the `jsonc` layer overrides the merged one. `opencode/cli.json` (TUI settings) is linked.
- **Codex:** no merge. The private `codex/config.toml` is a backup copy of `~/.codex/config.toml`, saved with `bash codex/install.sh --backup`. An install restores it only when the machine has no `config.toml`. See [`codex/README.md`](codex/README.md#install).

The merge goes one way: an edit you make in a live config does not reach the repo. To find such edits and to preview an install, run `./install.sh --diff [<agent>...]` (short: `-d`). It changes nothing.
- For a merged JSON file, it prints each live key that no layer has (`live-only`), each live key that a layer sets to another value (`differs`), and each layer key the live file lacks (`repo-only`). The next install overwrites a `differs` value and adds a `repo-only` key. For Claude Code, the public `claude/settings.json` is never written into the live file: it counts only for `live-only` and `differs`, and its value already wins at runtime.
- For Codex, it prints a diff of the private backup and the live `config.toml`, with the live lines as `+`. Save them with `bash codex/install.sh --backup`.

An install prints each live JSON value it overwrites (`overwrote` lines) and keeps the previous file as `.bak`. Each new install replaces that `.bak`. A Codex install never overwrites the live `config.toml`.

Copy each change you want to keep into the public or the private layer, then run `./install.sh <agent>`. Linked files (rules, keybindings, Pi extensions, OpenCode `cli.json` and `opencode.jsonc`) need no sync: you edit the repo file directly.

Shared parts: [`skills/`](skills/) (agent skills), [`patches/`](patches/) (patches for other repos), [`bench/`](bench/README.md) (token usage of rules variants). Project docs (ideas, plans, decisions) live in the private repo: `install.sh` links them as `docs/`. Palette and footer spec: [`guides/customization.md`](guides/customization.md). Rules for agents working in this repo are in [`AGENTS.md`](AGENTS.md).

## Bench: token usage of rules variants

[`bench/`](bench/README.md) runs one task several times per agent, each time with a different global rules file, and compares token usage. It works with `claude`, `codex`, `opencode` and `pi`.

1. Write the task prompt to a file. The file name without extension is the task name.
2. Set the repo the agent works in, the start commit and an optional pass check: `export BENCH_REPO=~/git/app BENCH_REF=main BENCH_CHECK='pytest -q'`.
3. Run each variant, for example 5 times: `bench/run.sh claude none task.md 5`, then `bench/run.sh claude rules/global.md task.md 5`. Put extra agent options after `--`, such as `-- --model sonnet`.
4. Compare medians: `bench/collect.py | column -ts,`. Add `--csv` for one row per run.

Results go to `~/.cache/agent-bench`. Do not set `BENCH_OUT` under `/tmp`: Claude Code ignores the rules file there. The agents run without permission prompts, so read the task first. Columns, isolation and pitfalls are in [`bench/README.md`](bench/README.md).

## Headroom

Enable user service and set http proxy (proxy must be available to install service successfully)

```shell
headroom install apply --preset persistent-service --env "HEADROOM_HTTP_PROXY=http://localhost:8181" --env "HTTPS_PROXY=http://localhost:8181/" --providers manual --target claude --target codex --target opencode --no-telemetry
```

## Windows Terminal: make Ctrl+Enter send

Windows Terminal sends `Ctrl+Enter` as plain `Enter`, so Claude Code can't tell them apart. A `sendInput` action makes it send `ESC[13;5u` (the extended-keys code for Ctrl+Enter) instead. Tested with Claude Code 2.1.289 under WSL, 2026-10-11.

1. Open Windows Terminal's `settings.json`: `Ctrl+Shift+,` in Windows Terminal, or `%LOCALAPPDATA%\Packages\Microsoft.WindowsTerminal_8wekyb3d8bbwe\LocalState\settings.json` (from WSL: `/mnt/c/Users/<user>/AppData/Local/Packages/Microsoft.WindowsTerminal_8wekyb3d8bbwe/LocalState/settings.json`).
2. Back it up, e.g. as `settings.json.bak-<date>` next to it.
3. Add one entry to the existing `actions` list and one to the existing `keybindings` list (create a list if it's missing; don't replace the other entries):

    ```json
    "actions": [
        { "command": { "action": "sendInput", "input": "\u001b[13;5u" }, "id": "User.sendInput.CtrlEnterCsiU" },
        …
    ],
    "keybindings": [
        { "id": "User.sendInput.CtrlEnterCsiU", "keys": "ctrl+enter" },
        …
    ]
    ```

4. Save. Windows Terminal reloads the file by itself; if it shows a settings error, the JSON is broken: restore the backup.
5. Run `exec zsh` (or `exec bash`) in open tabs so the shell binding from `claude/shell/claude.sh` loads.
6. If you use PowerShell in Windows Terminal, add a PSReadLine handler to your PowerShell profile. Without it, PowerShell reads `ESC` as the Escape key (which clears the line) and inserts the rest, `[13;5u`, as text. Paste this script once into each PowerShell you use (PowerShell 7 and Windows PowerShell 5.1 have separate profiles). It creates the profile file if it is missing, appends the handler and loads it into the current session. Not tested yet.

    ```powershell
    if (-not (Test-Path $PROFILE)) { New-Item -ItemType File -Path $PROFILE -Force | Out-Null }
    Add-Content -Path $PROFILE -Value @'

    # Windows Terminal sends Ctrl+Enter as ESC[13;5u (for Claude Code); treat it as Enter here.
    # sendInput writes the whole sequence at once, so a plain Escape press has nothing after it.
    Set-PSReadLineKeyHandler -Key Escape -ScriptBlock {
        $seq = ''
        while ($seq.Length -lt 6 -and [Console]::KeyAvailable) {
            $seq += [Console]::ReadKey($true).KeyChar
        }
        if ($seq -eq '[13;5u') {
            [Microsoft.PowerShell.PSConsoleReadLine]::AcceptLine()
        } else {
            [Microsoft.PowerShell.PSConsoleReadLine]::RevertLine()
            if ($seq) { [Microsoft.PowerShell.PSConsoleReadLine]::Insert($seq) }
        }
    }
    '@
    . $PROFILE
    ```

    If PowerShell says that running scripts is disabled, it can't load the profile: run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` first.
7. Test: in Claude Code (with [`claude/keybindings.json`](claude/keybindings.json)), `Ctrl+Enter` sends and `Enter` inserts a new line; at a zsh, bash or PowerShell prompt, `Ctrl+Enter` runs the command like `Enter`; in PowerShell, `Escape` still clears the line.

Notes:

- The mapping applies to every Windows Terminal tab, and Windows Terminal has no per-profile key bindings. `claude/shell/claude.sh` binds the code to `accept-line` in zsh and bash, and the step 6 handler makes PowerShell accept the line, so there it acts as `Enter`. In PowerShell, `Ctrl+Enter` no longer inserts a line above.
- The PowerShell handler replaces any Escape binding of your own. If the rest of the sequence arrives late, the line is cleared and `[13;5u` is inserted, as without the handler.
- If a future Claude Code version stops reading `ESC[13;5u` as Ctrl+Enter, try the other common encoding, `\u001b[27;5;13~`, in the action (and in the `claude/shell/claude.sh` bindings).
- To undo, restore the backup or delete the two entries. In PowerShell, run `notepad $PROFILE` and delete the handler block.
- Without the mapping, `Ctrl+Enter` inserts a new line; `Ctrl+X Enter` sends.

## Pi

The portable Pi agent settings live in [`pi/`](pi/):

| Artifact | Purpose |
| --- | --- |
| `pi/extensions/status-bar.ts` | Custom footer: colored line 1 (`user@host:path ⎇ branch`) with the palette from `guides/customization.md`, the session name aligned right, token and tok/s metrics, context from `getContextUsage()`, extension statuses. Line 2 shows the remaining provider quota (`RL 8/10, 461k/500k`, dim) before the model name, read from the `x-ratelimit-*` response headers (`after_provider_response`). |
| `pi/extensions/titlebar-spinner.ts` | Spinner in the terminal tab title while the agent works. |
| `pi/extensions/dump-prompt.ts` | Command `/dump-prompt [path]`: writes the current effective system prompt to a file and prints a summary. Without `path`, it writes `/tmp/pi-system-prompt.txt`. |
| `pi/extensions/cache-warm-ping.ts` | Idle prompt-cache keep-alive: replays the session context as a one-token request at TTL - 5 min (TTL 60 min, measured ~55-58) and reports `warm 2/3 55m` (live countdown to cache end, green > 15 min, yellow below) on the footer status line. Governance mirrors the Claude usage-footer: Mon-Fri 07:00-20:00 local, 3 warm pings per user message, cold ping pauses immediately, 3 failed pings pause until the next message. A failed ping (429, 5xx, timeout) retries after 60 s, or the 429 `retry-after`, until the cache is 58 min old. Each ping gets 0-60 s of random delay. A ping counts its full context against the provider token limit, cached tokens included. |
| `pi/keybindings.json` | Key bindings: `ctrl+-`/`alt+z` undo and others. |
| `pi/settings.json` | Public settings: packages, theme, thinking level, display flags. `pi/install.sh` merges it into `~/.pi/agent/settings.json` (see "Private configs"). |
| `pi/install.sh` | Installer: symlinks the extensions and keybindings into `~/.pi/agent/`, backs up existing keybindings. Writes `settings.json` and links the private `models.json`/`mcp.json`. Does not touch `mindsets.json`. |

The footer color palette is in [`guides/customization.md`](guides/customization.md#footer-info).

### Install on another machine

Pi also uses [nothing](https://github.com/raquezha/nothing): the `pi` shell function, mindsets and the pi-only skills. Its clone lives in `~/.agents-git/nothing`, and the private `pi/settings.json` loads its skills from `~/.agents-git/nothing/packages`, so Codex and OpenCode do not see them. No installer here clones it or runs its bootstrap: the bootstrap runs third-party code and resets `~/.agents/skills` and `~/.pi/agent/{skills,extensions,prompts,themes}`. Run the steps in this order:

1. `git clone https://github.com/raquezha/nothing ~/.agents-git/nothing`
2. `cd ~/.agents-git/nothing && ./bootstrap.sh`. It writes the `~/.zshrc` source line and the `~/.local/bin` links from the clone's own path. On a later run, add `--no-reset-pi`, or run steps 4 and 5 again.
3. Apply the WSL patch, see [nopaste clipboard fix (WSL)](#nopaste-clipboard-fix-wsl).
4. `git clone <agent-tools remote> && cd agent-tools && ./install.sh pi`: symlinks the extensions, keybindings and user rules, and merges the settings with the nothing skills path.
5. `skills/install-external.sh`: the external skills, see [`skills/external.txt`](skills/external.txt).

Then in Pi: run `/reload`, then `/status-bar` (turns on the custom footer). `pi/install.sh` warns when `~/.agents-git/nothing` is missing.

### Notes

- **Symlinks, not copies**: `pi/install.sh` creates symlinks from `pi/extensions/` in `~/.pi/agent/extensions/`. Pi picks up repo changes after `git pull` (on another machine) and `/reload` (in Pi). Do not edit files through `~/.pi/agent/extensions/`. Edit the source in the repo.
- **Command activation**: the extensions are global, but new commands appear only after a Pi restart or `/reload`. Menu commands: `/status-bar` (footer toggle), `/dump-prompt [path]` (prompt dump).
- **`/dump-prompt`**: writes to `/tmp/pi-system-prompt.txt` by default. A given path is relative to the cwd. The summary (bytes, sections, number of tools and skills) comes as a notification. Pi builds the prompt at runtime from many sources. In the session JSONL, it is in the `message.sections` field of the first system record.
- **Footer**: line 1 is `user@host:path ⎇ branch` plus the session name on the right. The path shrinks to fit the window width, and the current folder has priority. Line 2 shows metrics (`↑in ↓out RcacheRead CH% t/s ctx%:used/window`). The `$` cost is hidden when it is zero. Line 3 shows extension statuses (headroom/ponytail/noleaks), if any. Palette: `#99FFAA` user/branch, `#949494` separator, `#99AAFF` path.
- **Context compaction**: `/compact` frees context and keeps the session. `/new` starts fully clean. `/clear` clears only the TUI screen.
- **Rate limits and request pacing** (measured 2026-12-16 against a proxy with per-user x-ratelimit-* headers): the quota is requests per minute plus prompt tokens per minute, in a window that starts at the first request. Cached prompt tokens count in full, so a cache-warm ping costs its whole context. The remaining-tokens header lags one request behind. A failed request (429 or 5xx) also uses a request. The 429 `retry-after` follows the time left in the window, so pi's provider retry (`retry.provider.maxRetries` > 0, `maxRetryDelayMs` at least the window) already waits the shortest possible time. A pacer extension that sleeps in `before_provider_request` (awaited by pi 1.10.0) until the window resets worked, but gave the same wall time and only saved the one failed request, so it was dropped. The quota is the ceiling: to send more useful work, send fewer and lighter requests (parallel tool calls in one turn, compaction, no other sessions on the same key).

### nopaste clipboard fix (WSL)

The patch for pasting screenshots in WSL is [`patches/nopaste-wsl.patch`](patches/nopaste-wsl.patch). `pi/install.sh` does NOT apply it, because the code lives in a separate repo, `~/.agents-git/nothing`:

```bash
cd ~/.agents-git/nothing && git apply <agent-tools>/patches/nopaste-wsl.patch
```
