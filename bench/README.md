# bench

Measure how a global rules file changes token usage. Run the same task several times with different rules, then compare medians.

- `run.sh <claude|codex|opencode|pi> <rules-file|none> <task-file> <n> [-- <extra agent args>]` runs the agent headless `n` times and saves the raw JSON event stream of each run.
- `collect.py [--csv] [results dir]` reads the saved runs. Without `--csv` it prints medians per task, agent and variant. With `--csv` it prints one row per run.

## Example

```shell
echo 'Add a --version flag to cli.py and a test for it.' > ~/bench-tasks/version-flag.md
export BENCH_REPO=~/git/app BENCH_REF=main BENCH_CHECK='pytest -q'
for v in none rules/global.md my-variant.md; do
  bench/run.sh claude "$v" ~/bench-tasks/version-flag.md 5 -- --model sonnet
  bench/run.sh codex "$v" ~/bench-tasks/version-flag.md 5
done
bench/collect.py | column -ts,
```

The variant name is the rules file name without extension. The task name is the task file name without extension. Results go to `~/.cache/agent-bench/runs/<task>/<agent>/<variant>/`.

## How a run is isolated

- Each run starts in a fresh detached worktree of `BENCH_REF`, always at `$BENCH_OUT/wt`. Claude Code therefore creates one `projects/` folder for all runs.
- Each agent gets a shadow config folder. The folder has links to every entry of the real config folder, plus a copy of the rules variant in place of the user-level `CLAUDE.md` or `AGENTS.md`. Sessions you have open keep their rules. The env var for each agent is `CLAUDE_CONFIG_DIR`, `CODEX_HOME`, `XDG_CONFIG_HOME` (OpenCode, all of `~/.config` shadowed) or `PI_CODING_AGENT_DIR`.
- Claude runs with the settings and mods of the `claude` shell function, if `CLAUDE_SETUP_DIR` is set.
- The agents run without permission prompts. Claude uses `bypassPermissions`, Codex `-s workspace-write`, OpenCode `--auto`. Pi has no prompts. Only the Codex sandbox limits writes to the worktree. Claude, OpenCode and Pi can run any command as your user, so read the task first.

## Columns

Token columns are sums over all API calls of a run. `in` is uncached input on every agent. Codex counts cached tokens inside `input_tokens`, so `collect.py` subtracts them.

| Column | Meaning |
|---|---|
| `first_in` | Full input of the first API call: system prompt, tools, rules and task. This is the fixed cost of a rules file. |
| `peak_in` | Largest full input of one main-session API call. Claude and Codex subagent calls count only toward totals. |
| `in`, `cache_r`, `cache_w` | Uncached input, cache reads, cache writes. They are billed at different prices. |
| `out`, `reason` | Output (reasoning included) and the reasoning part. Claude gives reasoning only as a session total. |
| `last_out` | Output of the last API call, usually the final reply. Reply-style rules change this. |
| `calls`, `tool_calls`, `tools`, `tool_out_chars` | API calls, tool calls by name, and the size of tool results. Behavior rules change these. |
| `pass` | Runs where `BENCH_CHECK` passed. A variant that saves tokens by doing less fails here. |
| `cost`, `wall_s` | Cost as the agent reports it (Codex: none), wall time in seconds. |

## Pitfalls

- `BENCH_OUT` must not be under `/tmp`. Claude Code silently skips a user `CLAUDE.md` when `CLAUDE_CONFIG_DIR` is there. `run.sh` refuses such a path.
- `opencode run` normally connects to the background `opencode serve --service`, which reads the real config. `run.sh` adds `--standalone` so the shadow config takes effect.
- Codex prints "could not update marketplace ... escapes Codex home" for each plugin marketplace, because the shadow links them. The runs still complete. It is not verified that the plugins load the same as in a normal session.
- Pin the model and effort with extra args. Keep hooks, MCP servers, skills and proxies the same for all variants of a comparison. The headroom proxy compresses tool output and changes `in` and `cache_r`.
- Run 5 to 10 times for each variant. Turn count varies a lot between runs. Include a `none` variant as the baseline.
