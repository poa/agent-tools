# Codex

Portable personal settings for the Codex CLI, modeled on the split between shared and machine-local settings in [`claude/`](../claude/README.md).

## Install

On Linux or WSL, install Bash, Codex CLI, Python 3 (for the footer) and Git. This setup was developed for Codex CLI 0.171.0.

```sh
bash codex/install.sh
codex -p poa
```

Run these commands from the repo root. The installer generates `poa.config.toml` in `$CODEX_HOME` (default `~/.codex`). Codex layers it over the machine's `config.toml`. Sign in through Codex on each machine. The branch icons use a Nerd Font.

## Marketplaces and plugins

Run `bash codex/install-extras.sh` to register the GreenPT, Supermatt, Agent Skills, and Ponytail marketplaces and install the two enabled plugins, Supermatt and Ponytail. This step needs network access. Codex stores the registrations and installations in the active `$CODEX_HOME`, so they also apply when you launch without `-p poa`.

## Files

| Path | Purpose |
| --- | --- |
| [profile.toml](profile.toml) | Shared model, reasoning effort, composer keybindings and Compact footer settings |
| [statusline/compact_footer.py](statusline/compact_footer.py) | MCP statusline provider, run from this checkout |
| [install.sh](install.sh) | Generates the profile with paths for this machine |
| [install-extras.sh](install-extras.sh) | Registers the shared marketplaces and installs the selected plugins |
| [customization.md](../customization.md#windows-terminal-palette) | Windows Terminal palette used by the footer |
| [rules/global.md](../rules/global.md) | User rules, linked as `$CODEX_HOME/AGENTS.md` by `bash rules/install.sh` |

Keep credentials, project trust, hook approvals, plugin installations and session history in the machine's Codex home. This repo contains only the portable settings and footer source.

After editing `profile.toml` or moving the checkout, rerun the installer. After editing the footer script, restart Codex. Launch ordinary `codex` to use the machine's default profile. To remove this setup, delete the generated `poa.config.toml`.
