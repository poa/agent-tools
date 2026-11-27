"""A Codex statusline provider using newline-delimited MCP over stdio."""

import getpass
import json
import os
from pathlib import Path
import socket
import subprocess
import sys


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


def short_tokens(count, whole=False):
    for step, suffix in ((1_000_000, "M"), (1_000, "k")):
        if count >= step:
            if whole:
                return f"{count // step}{suffix}"
            return f"{count / step:.1f}".removesuffix(".0") + suffix
    return str(count)


GREEN = "green"
BLUE = "blue"
BRIGHT_BLUE = "#99AAFF"
EFFORT_COLORS = {
    "low": "yellow", "medium": "green", "high": "#FF9999",
    "xhigh": "red", "max": "red",
}


def usage_field(label, percent, suffix="", *, higher_is_better=False):
    if higher_is_better:
        color = "green" if percent >= 80 else "yellow" if percent >= 50 else "red"
    else:
        color = "red" if percent >= 80 else "yellow" if percent >= 50 else "green"
    return colored(f"{label} {int(percent)}%{suffix}", color)


def ponytail_field():
    try:
        mode = PONYTAIL_FLAG.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        return None
    if mode in {"lite", "full", "ultra"}:
        return f"pony {mode}"
    return None


def colored(text, color, *, bold=False):
    props = {"color": color}
    if bold:
        props["weight"] = "bold"
    return {"type": "text", "props": props, "children": [text]}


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


def workspace_row(cwd, branch):
    path = cwd
    # shortcut: statusline state has no pane width, use the renderer's wrapping until it does
    if len(HOST) + len(cwd) + len(branch) > 76:
        path = f".../{Path(cwd).name}" if Path(cwd).name else cwd
    fields = [colored(HOST, GREEN), ":", colored(path, BRIGHT_BLUE)]
    if branch:
        fields.append(colored(f"    {branch}", "#99FFAA"))
    return {"type": "row", "props": {"gap": 0, "wrap": "wrap"}, "children": fields}


def dotted_row(fields):
    children = []
    for field in fields:
        if children:
            children.append(colored("·", "white"))
        children.append(field)
    return {"type": "row", "props": {"gap": 1, "wrap": "wrap"}, "children": children}


def render(state):
    """Return the UI tree for this resource read's thread."""
    thread = state.get("thread", {})
    usage = thread.get("usage", {})
    context = usage.get("context", {})
    model = thread.get("model", {})
    cwd = thread.get("workspace", {}).get("cwd")
    project, branch = workspace_git(cwd) if cwd else ("", "")
    model_fields = []
    if model_name := model.get("display_name"):
        model_parts = [colored(model_name, "magenta", bold=True)]
        if effort := model.get("reasoning_level"):
            model_parts.append(colored(effort, EFFORT_COLORS.get(effort, "cyan"), bold=effort == "max"))
        model_fields.append({"type": "row", "props": {"gap": 1}, "children": model_parts})
    limits = []
    if (ctx_percent := context.get("used_percentage")) is not None:
        used = context.get("used_tokens")
        size = context.get("context_window_size")
        counts = f"({short_tokens(used, whole=True)}/{short_tokens(size, whole=True)})" if used is not None and size else ""
        limits.append(usage_field("ctx", ctx_percent, counts))

    snapshots = state.get("account", {}).get("rate_limits", [])
    codex_limits = next((snapshot for snapshot in snapshots if snapshot.get("limit_id") == "codex"), {})
    windows = [codex_limits.get("primary_limit"), codex_limits.get("secondary_limit")]
    percentages = {window["window_minutes"]: window["used_percent"] for window in windows if window}
    for label, minutes in (("5h", 300), ("7d", 10080)):
        if (percent := percentages.get(minutes)) is not None:
            limits.append(usage_field(label, percent))

    tokens = []
    if (total := usage.get("total")) is not None:
        input_tokens = total["total_input_tokens"]
        tokens.append(f"↑{short_tokens(input_tokens)} ↓{short_tokens(total['output_tokens'])}")
        if input_tokens > 0:
            cache_hits = 100 * total["cache_read_input_tokens"] / input_tokens
            tokens.append(usage_field("CH", cache_hits, higher_is_better=True))
    if ponytail := ponytail_field():
        model_fields.append(ponytail)
    if project:
        model_fields.append(colored(project, BLUE))
    rows = []
    if cwd:
        rows.append(workspace_row(cwd, branch))
    if model_fields:
        rows.append(dotted_row(model_fields))
    if tokens or limits:
        rows.append(dotted_row(tokens + limits))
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
