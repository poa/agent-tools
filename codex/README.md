# Codex

Personal settings for the Codex CLI. Codex reads only `$CODEX_HOME/config.toml` (default `~/.codex/config.toml`), so plain `codex` gets every setting, also when another agent starts it. The repo keeps a backup copy of that file in the private repo, plus the footer source.

## Install

On Linux or WSL, install Bash, Codex CLI, Python 3 (for the footer) and Git. This setup was developed for Codex CLI 0.172.0.

```sh
bash codex/install.sh            # restore the backup when the machine has no config.toml
bash codex/install.sh -b         # --backup: save the live config.toml to the private repo
bash codex/install.sh -d         # --diff: show what changed since the last backup (live lines are +)
```

Run these commands from the repo root. The backup is `codex/config.toml` in the private repo (see [Private configs](../README.md#private-configs)): it holds work project paths, so it never goes in this public repo. It is a copy, not a link, because Codex writes to `config.toml` itself (project trust, hook approvals, plugin state).

The installer never overwrites an existing `config.toml`. When the live file differs from the backup, it says so: run `--diff`, then `--backup` and commit in the private repo. The backup stores this checkout's path as `@AGENT_TOOLS@` and the home folder as `@HOME@`, and a restore puts this machine's paths back. Sign in through Codex on each machine: credentials are not backed up. The branch icons use a Nerd Font.

The first run renames the profile that an earlier version generated, `custom.config.toml`, to `.bak`: `codex -p custom` no longer works.

## Marketplaces and plugins

Run `bash codex/install-extras.sh` to register the Ponytail marketplace and install Ponytail. This step needs network access. Codex stores the registrations and installations in `$CODEX_HOME`. The backup restores the `[marketplaces]` and `[plugins]` entries.

Run `./install.sh external-skills svyatov/supermatt addyosmani/agent-skills` from the repo root to load both collections through `~/.agents/skills`. If the Supermatt plugin is already enabled, set `enabled = false` under `[plugins."supermatt@supermatt"]` in the live `config.toml` to avoid duplicate skills.

## Files

| Path | Purpose |
| --- | --- |
| [statusline/compact_footer.py](statusline/compact_footer.py) | MCP statusline provider, run from this checkout |
| [install.sh](install.sh) | Backs up and restores `config.toml` through the private repo |
| [install-extras.sh](install-extras.sh) | Registers the shared marketplaces and installs the selected plugins |
| [guides/customization.md](../guides/customization.md#windows-terminal-palette) | Windows Terminal palette used by the footer |
| [rules/global.md](../rules/global.md) | User rules, linked as `$CODEX_HOME/AGENTS.md` by `bash rules/install.sh` |

Credentials, session history and plugin installations stay in the machine's Codex home. After editing the footer script, restart Codex. After moving the checkout, edit the footer path in `config.toml`, then run `--backup`.
