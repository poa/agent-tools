# Agent-tools follow-ups

Status: in progress
Date: 2026-11-27

## Context

The merge of dot-claude, dot-codex and the Pi settings into agent-tools is done on branch `merge-agents-md`; see [ADR 0001](../decisions/0001-shared-rules-skills-private-layer.md). This plan lists what is still open.

## Steps

1. Decide on the OpenCode MCP tokens. The literal tokens in the machine `~/.config/opencode/opencode.jsonc` differ from the `JIRA_TOKEN`, `CONFLUENCE_TOKEN`, `GITLAB_TOKEN` and `TESTOPS_TOKEN` values Pi uses. If the env values are the right ones, move the `mcp` block to `agent-tools-priv/opencode/opencode.json` with `{env:NAME}` references, as Pi does, and remove it from `opencode.jsonc`.
2. Merge `merge-agents-md` into `master`.
3. Publish: rename the GitHub repo dot-claude to agent-tools, add it as the remote and push (a fast-forward from the old history). Check the privacy rule in `AGENTS.md` first.
4. Give agent-tools-priv a private remote and make its first commit.
5. After a few days of use, delete the old `dot-claude/` and `dot-codex/` folders and the backups: `~/AGENTS.md.backup`, `~/.codex/AGENTS.md.backup`, `~/.config/opencode/AGENTS.md.backup`, `~/.config/opencode/opencode.jsonc.pre-agent-tools`.
6. Run the full `./install.sh external-skills` once, watched. Only one source was installed by the script so far. Consider `@ref` pins in `skills/external.txt`.
7. Check that Claude Code applies `enabledPlugins` and `extraKnownMarketplaces` from `claude/settings.json` (passed with `--settings`) on a machine that doesn't have them in `~/.claude/settings.json`.
8. The nothing bootstrap rewrites `~/AGENTS.md`, which loads the user rules a second time in Claude Code and Pi. Decide whether to stop that step or remove the file after each bootstrap run.
9. Consider making the post-merge hook run `./install.sh all` instead of only `claude/install.sh`.
10. Move the ideas in [`2026-11-27-rule-ideas.md`](../ideas/2026-11-27-rule-ideas.md) into `rules/global.md` if wanted.

## Verification

- `./install.sh all` exits 0, and `readlink` of the four rule links shows `rules/global.md`.
- `opencode debug config --standalone` lists `opencode.json` and `opencode.jsonc` and still shows every MCP server.
- `pi --list-models` shows the private provider's models.
