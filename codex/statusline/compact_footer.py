"""A Codex statusline provider using newline-delimited MCP over stdio."""

import getpass
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time


URI = "ui://compact-footer/footer"
CODEX_DIR = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
PONYTAIL_FLAG = CODEX_DIR / "plugins/data/ponytail-ponytail/.ponytail-active"
HOST = f"{getpass.getuser()}@{socket.gethostname().split('.', 1)[0]}"
TOOL = {
    "name": "statusline",
    "title": "Compact footer",
    "description": "Show compact context, quota, cache, token, and Ponytail usage.",
    "inputSchema": {"type": "object", "properties": {}},
    "_meta": {
        "openai/ui": {"entrypoints": [{"type": "statusline", "resourceUri": URI}]}
    },
}


def short_tokens(count):
    if count < 1_000:
        return str(count)
    if count < 10_000:
        return f"{count / 1_000:.1f}k"
    if count < 1_000_000:
        return f"{count / 1_000:.0f}k"
    return f"{count / 1_000_000:.1f}M"


BRIGHT_BLACK = "#777777"
BRIGHT_BLUE = "#99AAFF"
BRIGHT_GREEN = "#99FFAA"
BRIGHT_RED = "#FF9999"
DIM = "#949494"
BULLET = "\u2022"
EFFORT_COLORS = {
    "low": "yellow", "medium": "green", "high": BRIGHT_RED,
    "xhigh": "red", "max": "red",
}
output_sample = None


def usage_field(text, percent, *, higher_is_better=False):
    if higher_is_better:
        color = "green" if percent >= 80 else "yellow" if percent >= 50 else "red"
    else:
        color = "red" if percent >= 80 else "yellow" if percent >= 50 else "green"
    return colored(text, color)


def output_rate(thread, tokens):
    global output_sample
    thread_id = thread.get("id")
    if not thread_id:
        output_sample = None
        return None

    now = time.monotonic()
    active = thread.get("agent", {}).get("state") in {"thinking", "working", "waiting"}
    rate = None
    if output_sample and output_sample[0] == thread_id:
        _, previous_tokens, sampled_at, was_active, previous_rate = output_sample
        if tokens == previous_tokens and active == was_active:
            return previous_rate
        if was_active and tokens >= previous_tokens:
            rate = previous_rate
            if tokens > previous_tokens and now > sampled_at:
                rate = (tokens - previous_tokens) / (now - sampled_at)

    # shortcut: time between observed usage changes, replace with decode timing if available
    output_sample = (thread_id, tokens, now, active, rate)
    return rate


def ponytail_field():
    try:
        mode = PONYTAIL_FLAG.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        return None
    if mode in {"lite", "full", "ultra"}:
        return f"pony {mode}"
    return None


def colored(text, color):
    return {"type": "text", "props": {"color": color}, "children": [text]}


def workspace_git(cwd):
    try:
        result = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--show-toplevel", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, errors="replace", timeout=0.2,
        )
        if result.returncode == 0:
            root, _, branch = result.stdout.rstrip("\n").rpartition("\n")
            return Path(root).name, branch
    except (OSError, subprocess.TimeoutExpired):
        pass
    return Path(cwd).name, ""


def workspace_row(cwd, branch, project):
    path = Path(cwd)
    if path.is_relative_to(Path.home()):
        path = Path("~") / path.relative_to(Path.home())
    display_path = str(path)
    # shortcut: use a 60-column budget until Codex exposes the pane width
    budget = 60 - len(HOST) - len(branch) - len(project) - 8
    if len(display_path) > budget and len(path.parts) > 2:
        display_path = str(Path(path.parts[0], *(part[0] for part in path.parts[1:-1]), path.name))
        if len(display_path) > budget:
            display_path = str(Path(path.parts[0], "..", path.name))
    location = [colored(HOST, BRIGHT_GREEN), colored(":", DIM), colored(display_path, BRIGHT_BLUE)]
    fields = [{"type": "row", "props": {"gap": 0}, "children": location}]
    if branch:
        git_fields = [colored(f"\uf1d3 \uf126 {branch}", BRIGHT_GREEN)]
        try:
            status = subprocess.run(
                ["git", "-C", cwd, "status", "--porcelain"],
                capture_output=True, timeout=0.2,
                env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
            )
            if status.returncode == 0:
                git_fields.append(colored("\u2717", BRIGHT_RED) if status.stdout else colored("\u2713", BRIGHT_GREEN))
        except (OSError, subprocess.TimeoutExpired):
            pass
        fields.append({"type": "row", "props": {"gap": 1}, "children": git_fields})
    if project:
        project_field = colored(project, "blue")
        if branch:
            project_field = {"type": "row", "props": {"gap": 1}, "children": [colored(BULLET, DIM), project_field]}
        fields.append(project_field)
    return {"type": "row", "props": {"gap": 1, "wrap": "wrap"}, "children": fields}


def render(state):
    """Return the UI tree for this resource read's thread."""
    thread = state.get("thread", {})
    usage = thread.get("usage", {})
    context = usage.get("context", {})
    model = thread.get("model", {})
    cwd = thread.get("workspace", {}).get("cwd")
    project, branch = workspace_git(cwd) if cwd else ("", "")
    fields = []
    total = usage.get("total")
    output_tokens = total["output_tokens"] if total is not None else 0
    rate = output_rate(thread, output_tokens)
    if total is not None:
        input_tokens = total["total_input_tokens"]
        cache_read = total["cache_read_input_tokens"]
        # The total includes cache reads; up shows the rest, so CH = R / (up + R).
        fields.extend([
            f"\u2191{short_tokens(input_tokens - cache_read)}",
            f"\u2193{short_tokens(output_tokens)}",
            f"R{short_tokens(cache_read)}",
        ])
        if input_tokens > 0:
            cache_hits = 100 * cache_read / input_tokens
            fields.append(usage_field(f"CH{cache_hits:.1f}%", cache_hits, higher_is_better=True))
        if rate is not None:
            fields.append(colored(f"~{rate:.0f}t/s", DIM))
    if (cost := usage.get("cost", {}).get("total_cost_usd")) is not None:
        if (price := f"{cost:.2f}") != "0.00":
            fields.append(colored(f"${price}", "yellow"))

    used = context.get("used_tokens")
    size = context.get("context_window_size")
    if (ctx_percent := context.get("used_percentage")) is not None:
        current = f"{ctx_percent:.1f}%"
        if used is not None and size:
            fields.append({"type": "row", "props": {"gap": 0}, "children": [
                usage_field(f"{current}:{short_tokens(used)}", ctx_percent),
                colored(f"/{short_tokens(size)}", BRIGHT_BLACK),
            ]})
        else:
            fields.append(usage_field(current, ctx_percent))
    elif size:
        fields.append(colored(f"?/{short_tokens(size)}", BRIGHT_BLACK))

    snapshots = state.get("account", {}).get("rate_limits", [])
    codex_limits = next((snapshot for snapshot in snapshots if snapshot.get("limit_id") == "codex"), {})
    windows = [codex_limits.get("primary_limit"), codex_limits.get("secondary_limit")]
    percentages = {window["window_minutes"]: window["used_percent"] for window in windows if window}
    separate_usage = ctx_percent is not None or bool(size)
    for label, minutes in (("5h", 300), ("7d", 10080)):
        if (percent := percentages.get(minutes)) is not None:
            field = {"type": "row", "props": {"gap": 1}, "children": [
                usage_field(f"{int(percent)}%", percent),
                colored(label, BRIGHT_BLACK),
            ]}
            if separate_usage:
                field = {"type": "row", "props": {"gap": 1}, "children": [colored(BULLET, DIM), field]}
                separate_usage = False
            fields.append(field)

    if ponytail := ponytail_field():
        if fields:
            ponytail = {"type": "row", "props": {"gap": 1}, "children": [colored(BULLET, DIM), ponytail]}
        fields.append(ponytail)
    if model_name := model.get("id") or model.get("display_name"):
        model_parts = [colored(model_name, "magenta")]
        if ponytail:
            model_parts.insert(0, colored(BULLET, DIM))
        if (effort := model.get("reasoning_level")) and effort not in {"off", "none"}:
            model_parts.extend([colored(BULLET, DIM), colored(effort, EFFORT_COLORS.get(effort, "cyan"))])
        fields.append({"type": "row", "props": {"gap": 1}, "children": model_parts})
    rows = []
    if cwd:
        rows.append(workspace_row(cwd, branch, project))
    if fields:
        rows.append({"type": "row", "props": {"gap": 1, "wrap": "wrap"}, "children": fields})
    if len(rows) < 2:
        return rows[0] if rows else None
    # Codex 0.171 exposes wrapping rows. A gap wider than the pane forces a new band.
    return {"type": "row", "props": {"gap": 65535, "wrap": "wrap"}, "children": rows}


def respond(method, params):
    if method == "initialize":
        return {
            "protocolVersion": "2025-06-18",
            "capabilities": {"tools": {}, "resources": {}},
            "serverInfo": {"name": "compact-footer", "version": "1.0"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call":
        if params.get("name") != TOOL["name"]:
            raise ValueError("Unknown tool name")
        return {
            "content": [{"type": "text", "text": f"The statusline resource is {URI}."}]
        }
    if method == "resources/list":
        return {
            "resources": [
                {"name": "footer", "uri": URI, "mimeType": "application/json"}
            ]
        }
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read":
        if params.get("uri") != URI:
            raise ValueError("Unknown resource URI")
        state = params.get("_meta", {}).get("com.openai/codex-statusline-state", {})
        return {
            "contents": [
                {
                    "uri": URI,
                    "mimeType": "application/json",
                    "text": json.dumps(render(state), ensure_ascii=False),
                }
            ]
        }
    raise KeyError(method)


def main():
    for line in sys.stdin.buffer:
        reply = {"jsonrpc": "2.0", "id": None}
        try:
            request = json.loads(line)
            if not isinstance(request, dict) or not isinstance(
                request.get("method"), str
            ):
                reply["error"] = {"code": -32600, "message": "Invalid request"}
            elif "id" not in request:
                continue
            else:
                reply["id"] = request["id"]
                reply["result"] = respond(request["method"], request.get("params", {}))
        except json.JSONDecodeError:
            reply["error"] = {"code": -32700, "message": "Parse error"}
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Method not found"}
        except (TypeError, ValueError, AttributeError):
            reply["error"] = {"code": -32602, "message": "Invalid parameters"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
