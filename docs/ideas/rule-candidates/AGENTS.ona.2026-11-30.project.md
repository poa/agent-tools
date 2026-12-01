# Project agent rules for Ona

Apply this candidate with the [universal agent rules](AGENTS.ona.2026-11-30.universal.md) when working in Ona. Continue to follow the target repository's `AGENTS.md` and `CONTRIBUTING.md`, including any read-only or no-live-probing rules.

## Shell

- Run `rg` and `grep` without context flags (`-A`, `-B`, `-C`, `--context`). Find the line number and read the range with the file tool.
- Use at most one pipe per shell command. Use a file tool or a temporary file for multiline input, including multiline `ast-grep` rules. Keep shell command strings free of heredocs, non-ASCII characters, and control characters. File contents may use UTF-8.

## Delegation

- For broad searches or long logs, use `@qwen-worker` if the project permits delegation and the worker is available. Ask for relevant paths, line numbers, and a short summary.

## Workflow state

- Use `.workflow/active.json` to identify the active workflow folder when the repository has that pointer.
- In agent-tools, keep `.workflow/` out of Git.
