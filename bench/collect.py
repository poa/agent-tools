#!/usr/bin/env python3
"""Turn the runs saved by bench/run.sh into one row per run, and print medians per task, agent and variant.

Usage: bench/collect.py [--csv] [results dir]   (default: $BENCH_OUT or ~/.cache/agent-bench)

Token columns per run, summed over all API calls:
  in       uncached input (Codex reports cached tokens inside input; they are subtracted here)
  cache_r  cache reads, cache_w  cache writes, out  output (includes reasoning), reason  reasoning
  first_in full prompt of the first API call (system prompt + tools + rules + task): the fixed cost of a rules file
  peak_in  largest full prompt of one main-thread API call: the context the main session had to carry
  last_out output of the last API call, usually the final reply
"""
import csv
import json
import os
import shutil
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

COLS = ["task", "agent", "variant", "id", "model", "check", "exit", "wall_s", "calls", "tool_calls", "tools",
        "tool_out_chars", "first_in", "peak_in", "in", "cache_r", "cache_w", "out", "reason", "last_out", "cost", "diff"]
SUM = ["first_in", "peak_in", "in", "cache_r", "cache_w", "out", "reason", "last_out", "calls", "tool_calls",
       "tool_out_chars", "cost", "wall_s"]


def events(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith("{"):
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    pass


def text_len(content):
    if isinstance(content, str):
        return len(content)
    if isinstance(content, list):
        return sum(text_len(c.get("text") or c.get("content") or "") if isinstance(c, dict) else 0 for c in content)
    return 0


def call(inp=0, cr=0, cw=0, out=0, reason=0):
    return {"in": inp or 0, "cache_r": cr or 0, "cache_w": cw or 0, "out": out or 0, "reason": reason or 0}


def parse_claude(path):
    calls, tools, tool_out, model, cost, reason = {}, Counter(), 0, "", None, 0
    for e in events(path):
        if e.get("type") == "assistant":
            m = e["message"]
            u = m.get("usage") or {}
            model = m.get("model") or model
            # stream-json repeats a message once per content block, with the same id and usage
            calls[m["id"]] = call(u.get("input_tokens"), u.get("cache_read_input_tokens"),
                                  u.get("cache_creation_input_tokens"), u.get("output_tokens"))
            calls[m["id"]]["main"] = e.get("parent_tool_use_id") is None  # subagent events carry the Agent call id
            for c in m.get("content") or []:
                if c.get("type") == "tool_use":
                    tools[c["name"]] += 1
        elif e.get("type") == "user":
            for c in (e.get("message") or {}).get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_result":
                    tool_out += text_len(c.get("content"))
        elif e.get("type") == "result":
            cost = e.get("total_cost_usd")
            reason = ((e.get("usage") or {}).get("output_tokens_details") or {}).get("thinking_tokens") or 0
    calls = list(calls.values())
    if calls:
        calls[-1]["reason"] += reason  # Claude reports thinking only as a session total
    return calls, tools, tool_out, model, cost


def capture_codex(stream, sessions):
    root = next((e["thread_id"] for e in events(stream) if e.get("type") == "thread.started"), None)
    if root is None:
        return
    sessions = sessions.resolve()
    rollouts, children = {}, defaultdict(list)
    for path in sorted(sessions.glob("*/*/*/*.jsonl")):
        if path.is_symlink() or not path.resolve().is_relative_to(sessions):
            continue
        meta = next(events(path), {})
        if meta.get("type") != "session_meta":
            continue
        payload = meta["payload"]
        thread = payload.get("id")
        if not thread:
            continue
        rollouts[thread] = path
        source = payload.get("source")
        subagent = source.get("subagent") if isinstance(source, dict) else None
        spawn = subagent.get("thread_spawn") if isinstance(subagent, dict) else None
        if isinstance(spawn, dict) and spawn.get("parent_thread_id"):
            children[spawn["parent_thread_id"]].append(thread)
    if root not in rollouts:
        return

    pending, copied = [root], set()
    while pending:
        thread = pending.pop()
        if thread in copied:
            continue
        suffix = "rollout" if thread == root else f"worker-{len(copied)}.rollout"
        shutil.copyfile(rollouts[thread], stream.with_suffix(f".{suffix}.jsonl"))
        copied.add(thread)
        pending.extend(children[thread])


def parse_codex(path):
    rollout = path.with_suffix(".rollout.jsonl")
    calls, tools, tool_out, model = [], Counter(), 0, ""
    if not rollout.exists():
        # fallback: the exec stream has only the turn total
        for e in events(path):
            if e.get("type") == "turn.completed":
                u = e["usage"]
                calls.append(call(u["input_tokens"] - u.get("cached_input_tokens", 0), u.get("cached_input_tokens"),
                                  0, u.get("output_tokens"), u.get("reasoning_output_tokens")))
        return calls, tools, tool_out, model, None
    response_ids = set()
    for source in [rollout, *sorted(path.parent.glob(f"{path.stem}.worker-*.rollout.jsonl"))]:
        main = source == rollout
        usage, legacy = {}, []
        for e in events(source):
            p = e.get("payload") or {}
            if main and e.get("type") == "turn_context":
                model = p.get("model") or model
            elif e.get("type") == "token_usage_record" and p.get("response_id") and p.get("usage"):
                usage.setdefault(p["response_id"], p["usage"])
            elif p.get("type") == "token_count" and p.get("info"):
                legacy.append(p["info"]["last_token_usage"])
            elif p.get("type") in ("function_call", "custom_tool_call", "local_shell_call"):
                tools[p.get("name") or p["type"]] += 1
            elif p.get("type") in ("function_call_output", "custom_tool_call_output"):
                out = p.get("output")
                tool_out += text_len(out.get("content") if isinstance(out, dict) else out)
        # Current rollouts record both forms. Prefer response IDs so forks never count shared calls twice.
        records = [u for key, u in usage.items() if key not in response_ids] if usage else legacy
        response_ids.update(usage)
        for u in records:
            cached = u.get("cached_input_tokens", 0)
            calls.append(call(u["input_tokens"] - cached, cached, u.get("cache_write_input_tokens"),
                              u.get("output_tokens"), u.get("reasoning_output_tokens")) | {"main": main})
    return calls, tools, tool_out, model, None


def parse_opencode(path):
    calls, tools, tool_out, cost = [], Counter(), 0, 0.0
    for e in events(path):
        part = e.get("part") or {}
        if e.get("type") == "step_finish":
            t = part.get("tokens") or {}
            c = t.get("cache") or {}
            calls.append(call(t.get("input"), c.get("read"), c.get("write"), t.get("output"), t.get("reasoning")))
            cost += part.get("cost") or 0
        elif e.get("type") == "tool_use":
            tools[part.get("tool", "?")] += 1
            tool_out += text_len((part.get("state") or {}).get("output"))
    return calls, tools, tool_out, "", cost


def parse_pi(path):
    calls, tools, tool_out, model, cost = [], Counter(), 0, "", 0.0
    for e in events(path):
        if e.get("type") != "message_end":
            continue
        m = e.get("message") or {}
        if m.get("role") == "assistant" and m.get("usage"):
            u = m["usage"]
            calls.append(call(u.get("input"), u.get("cacheRead"), u.get("cacheWrite"), u.get("output"),
                              u.get("reasoning")))
            cost += (u.get("cost") or {}).get("total") or 0
            model = m.get("model") or model
            for c in m.get("content") or []:
                if c.get("type") == "toolCall":
                    tools[c.get("name", "?")] += 1
        elif m.get("role") == "toolResult":
            tool_out += text_len(m.get("content"))
    return calls, tools, tool_out, model, cost


PARSERS = {"claude": parse_claude, "codex": parse_codex, "opencode": parse_opencode, "pi": parse_pi}


def row(meta_path):
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    stream = meta_path.with_name(meta["id"] + ".jsonl")
    calls, tools, tool_out, model, cost = PARSERS[meta["agent"]](stream)
    r = {k: meta.get(k) for k in ("task", "agent", "variant", "id", "check", "exit", "wall_s", "diff")}
    for k in ("in", "cache_r", "cache_w", "out", "reason"):
        r[k] = sum(c[k] for c in calls)
    main = [c for c in calls if c.get("main", True)]
    first = main[0] if main else call()
    r.update(model=model, cost=cost, calls=len(calls), tool_calls=sum(tools.values()),
             tools=" ".join(f"{k}:{v}" for k, v in tools.most_common()), tool_out_chars=tool_out,
             first_in=first["in"] + first["cache_r"] + first["cache_w"], last_out=main[-1]["out"] if main else 0,
             peak_in=max((c["in"] + c["cache_r"] + c["cache_w"] for c in main), default=0))
    return r


def summary(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["task"], r["agent"], r["variant"])].append(r)
    out = []
    for (task, agent, variant), rs in sorted(groups.items()):
        checked = [r["check"] for r in rs if r["check"] is not None]
        s = {"task": task, "agent": agent, "variant": variant, "n": len(rs),
             "pass": f"{sum(checked)}/{len(checked)}" if checked else "-"}
        for k in SUM:
            vals = [r[k] for r in rs if r[k] is not None]
            s[k] = round(statistics.median(vals), 4 if k == "cost" else None) if vals else ""
        out.append(s)
    return out


def main():
    args = [a for a in sys.argv[1:] if a != "--csv"]
    root = Path(args[0] if args else os.environ.get("BENCH_OUT", Path.home() / ".cache/agent-bench")) / "runs"
    rows = [row(p) for p in sorted(root.glob("*/*/*/*.meta.json"))]
    if not rows:
        sys.exit(f"no runs in {root}")
    data, cols = (rows, COLS) if "--csv" in sys.argv else (summary(rows), ["task", "agent", "variant", "n", "pass"] + SUM)
    w = csv.DictWriter(sys.stdout, cols, extrasaction="ignore")
    w.writeheader()
    w.writerows(data)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--capture-codex"]:
        capture_codex(*map(Path, sys.argv[2:]))
    else:
        main()
