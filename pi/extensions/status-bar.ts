/**
 * Custom Status Bar Extension
 * Two-line footer:
 *   user@host:cwd  ⎇ branch            time: 23m, done: 16:26  session
 *   ↑in ↓out RcacheRead CH% t/s ctx%:used/window    RL 8/10 • model • thinking
 * ctx % colored: green 0-49, yellow 50-79, red 80-100
 * CH % colored:  green 80-100, yellow 50-79, red 0-49
 * Usage: /status-bar to toggle. Installed as a global extension.
 */

import os from "node:os";
import path from "node:path";
import type { AssistantMessage } from "@earendil-works/pi-ai";
import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { truncateToWidth, visibleWidth } from "@earendil-works/pi-tui";

function sanitizeStatusText(text: string) {
	return text
		.replace(/[\r\n\t]/g, " ")
		.replace(/ +/g, " ")
		.trim();
}

// Render text in an exact RGB color via theme.style (fg accepts Color values).
function rgb(theme: any, hex: string, text: string) {
	const r = parseInt(hex.slice(1, 3), 16);
	const g = parseInt(hex.slice(3, 5), 16);
	const b = parseInt(hex.slice(5, 7), 16);
	return theme.style(text, { fg: { kind: "rgb", r, g, b } });
}

const GREEN = { user: "#99FFAA", sep: "#949494", path: "#99AAFF", branch: "#99FFAA" };

function formatTokens(count: number) {
	if (count < 1000) return `${count}`;
	if (count < 10000) return `${(count / 1000).toFixed(1)}k`;
	if (count < 1000000) return `${Math.round(count / 1000)}k`;
	return `${(count / 1000000).toFixed(1)}M`;
}

function ctxColor(pct: number) {
	if (pct >= 80) return "error";
	if (pct >= 50) return "warning";
	return "success";
}

function chColor(pct: number) {
	if (pct >= 80) return "success";
	if (pct >= 50) return "warning";
	return "error";
}

// Shorten cwd adaptively so it fits maxWidth: home -> ~, then collapse
// interior segments to first letters, then to a leading … and finally to an
// ellipsis-only guard that truncateToWidth can finish.
function shortenPath(cwd: string, home: string, maxWidth: number) {
	let p = cwd;
	const h = home.endsWith(path.sep) ? home : home + path.sep;
	if (cwd.startsWith(h)) p = `~${cwd.slice(h.length - 1)}`;
	if (p.length <= maxWidth) return p;
	// split, dropping the drive/root prefix so "~" and "/" are not segments
	const isTilde = p.startsWith("~");
	const prefix = isTilde ? "~" : "";
	const body = (isTilde ? p.slice(1) : p).replace(/^\/+|\/+$/g, "");
	const segs = body.split(path.sep).filter(Boolean);
	const joinSegs = (list: string[]) => `${prefix ? prefix + "/" : ""}${list.join("/")}`;

	// level 1: keep the trailing (current) folder, collapse the rest to first
	// letters; the leading segments are least important
	let last = segs[segs.length - 1] ?? "";
	let lead = segs.slice(0, -1).map((s) => s[0] || "");
	let s = joinSegs([...lead, last]);
	if (s.length <= maxWidth) return s;

	// level 2: keep trailing two folders, collapse everything before them
	const lastTwo = segs.slice(-2).join("/");
	const lead2 = segs.slice(0, -2).map((x) => x[0] || "").join("/");
	s = joinSegs([lead2, lastTwo]);
	if (s.length <= maxWidth) return s;

	// level 3: keep the current folder, ellipsize everything before it
	s = joinSegs(["…", last]);
	if (s.length <= maxWidth) return s;

	// level 4: ellipsize the current folder itself
	return joinSegs(["…", last[0] || ""]);
}

const state = {
	enabled: false,
	lastMsgTime: 0, // ms epoch of last completed assistant message
	lastOutput: 0, // output tokens of last assistant message
	tps: 0, // smoothed tokens/second
	startTime: 0, // ms epoch of the current task (agent_start)
	doneTime: 0, // ms epoch when the task settled (agent_settled)
	tui: null as any, // set by the footer factory, used to re-render on task end
	ratelimit: "", // "RL 8/10, 461k/500k" from provider response headers
};

function pad2(n: number) {
	return String(n).padStart(2, "0");
}

// "time: 23m" / "time: 1h5m" (hour omitted when zero; minute granularity)
function formatDuration(ms: number) {
	const mins = Math.max(0, Math.floor(ms / 60000));
	const h = Math.floor(mins / 60);
	const m = mins % 60;
	return h > 0 ? `time: ${h}h${m}m` : `time: ${m}m`;
}

// 24h clock, e.g. "done: 16:26"
function formatDoneClock(ts: number) {
	const d = new Date(ts);
	return `done: ${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
}

function buildTiming(theme: any) {
	if (!state.startTime) return "";
	const end = state.doneTime || Date.now();
	const timing = `${formatDuration(end - state.startTime)}` + (state.doneTime ? `, ${formatDoneClock(state.doneTime)}` : "");
	return theme.fg("dim", timing);
}

export default function (pi: ExtensionAPI) {
	function totals(ctx: ExtensionContext) {
		let input = 0,
			output = 0,
			cacheRead = 0,
			cacheWrite = 0,
			cost = 0;
		for (const e of ctx.sessionManager.getBranch()) {
			if (e.type === "message" && e.message.role === "assistant") {
				const m = e.message as AssistantMessage;
				input += m.usage.input;
				output += m.usage.output;
				cacheRead += m.usage.cacheRead || 0;
				cacheWrite += m.usage.cacheWrite || 0;
				cost += m.usage.cost.total;
			}
		}
		return { input, output, cacheRead, cacheWrite, cost };
	}

	// Measure generation speed from real message_end timestamps. Each
	// interval spans one assistant turn; tool execution time dilutes it.
	pi.on("message_end", async (event) => {
		const msg = (event as { message: AssistantMessage }).message;
		if (msg.role !== "assistant") return;
		const now = Date.now();
		if (state.lastMsgTime > 0) {
			const dt = (now - state.lastMsgTime) / 1000;
			if (dt > 0 && state.lastOutput > 0) {
				const instant = state.lastOutput / dt;
				state.tps = state.tps === 0 ? instant : state.tps * 0.5 + instant * 0.5;
			}
		}
		state.lastMsgTime = now;
		state.lastOutput = msg.usage.output || 0;
	});

	// Track remaining provider quota from x-ratelimit-* response headers.
	pi.on("after_provider_response", (event) => {
		const headers = (event as { headers?: Record<string, string> }).headers;
		if (!headers) return;
		// Case-insensitive lookup: header names here are provider-dependent.
		const get = (k: string) => {
			if (headers[k] !== undefined) return headers[k];
			const lower = k.toLowerCase();
			for (const key of Object.keys(headers)) {
				if (key.toLowerCase() === lower) return headers[key];
			}
			return undefined;
		};
		const req = get("x-ratelimit-remaining-requests");
		const tok = get("x-ratelimit-remaining-tokens");
		if (req === undefined && tok === undefined) return;
		const fmt = (n: string | undefined) => {
			const v = Number(n);
			return n === undefined || !Number.isFinite(v) ? "?" : formatTokens(v);
		};
		const parts = [`RL ${req ?? "?"}/${get("x-ratelimit-limit-requests") ?? "?"}`];
		if (tok !== undefined || get("x-ratelimit-limit-tokens") !== undefined)
			parts.push(`${fmt(tok)}/${fmt(get("x-ratelimit-limit-tokens"))}`);
		state.ratelimit = parts.join(", ");
		if (state.enabled) state.tui?.requestRender();
	});

	function enable(ctx: ExtensionContext) {
		state.enabled = true;
		ctx.ui.setFooter((tui, theme, footerData) => {
			state.tui = tui;
			const unsub = footerData.onBranchChange(() => tui.requestRender());
			return {
				dispose: unsub,
				invalidate() {},
				render(width: number): string[] {
					const { input, output, cacheRead, cacheWrite, cost } = totals(ctx);
					// decay tps toward 0 after ~10s idle
					const idle = (Date.now() - state.lastMsgTime) / 1000;
					const tps = idle > 10 ? 0 : state.tps;

					const branch = footerData.getGitBranch();
					const model = ctx.model?.id || "no-model";
					const thinking =
						ctx.model?.reasoning && ctx.thinkingLevel !== "off"
							? ` • ${ctx.thinkingLevel}`
							: "";

					// ---- Line 1: colored user@host:path  ⎇ branch ----
					const user = os.userInfo().username || "user";
					const host = os.hostname();
					// room left for the path on row 1 = width minus fixed parts
					// (right block = timing + session name, the 'user@host:', branch)
					const timingStr = buildTiming(theme);
					const sessionName = ctx.sessionManager.getSessionName();
					const sessionStr = sessionName
						? `  ${theme.fg("accent", sessionName)}`
						: "";
					const right1 = (timingStr ? `  ${timingStr}` : "") + sessionStr;
					const fixed1 = `${user}@${host}:` + (branch ? `  ⎇ ${branch}` : "");
					const pathWidth = Math.max(4, width - visibleWidth(fixed1) - visibleWidth(right1) - 1);
					const path1 = shortenPath(process.cwd(), os.homedir(), pathWidth);
					let line1 =
						rgb(theme, GREEN.user, `${user}@${host}`) +
						rgb(theme, GREEN.sep, ":") +
						rgb(theme, GREEN.path, path1);
					const branchSuffix = branch
						? `  ${rgb(theme, GREEN.branch, "⎇")} ${rgb(theme, GREEN.branch, branch)}`
						: "";
					// right-align the timing (before the session name) and the
					// session name on row 1
					const left1 = truncateToWidth(
						line1 + branchSuffix,
						Math.max(20, width - visibleWidth(right1)),
						theme.fg("dim", "...")
					);
					const pad1 = " ".repeat(
						Math.max(0, width - visibleWidth(left1) - visibleWidth(right1))
					);
					line1 = left1 + pad1 + right1;

					// ---- Line 2: stats ----
					// ↑ is all input not read from the cache (uncached + written), so CH = R / (↑ + R).
					const fresh = input + cacheWrite;
					const cacheHit = fresh + cacheRead > 0 ? (cacheRead / (fresh + cacheRead)) * 100 : 0;

					const ctxUsage = ctx.getContextUsage();
					const window = ctxUsage?.contextWindow ?? ctx.model?.contextWindow ?? 128000;
					const ctxTokens = ctxUsage?.tokens ?? null;
					const ctxPct = ctxUsage?.percent !== null && ctxUsage?.percent !== undefined ? ctxUsage.percent : null;

					const parts: string[] = [];
					if (fresh) parts.push(theme.fg("text", `↑${formatTokens(fresh)}`));
					if (output) parts.push(theme.fg("text", `↓${formatTokens(output)}`));
					if (cacheRead) parts.push(theme.fg("text", `R${formatTokens(cacheRead)}`));
					if (cacheRead || cacheWrite)
						parts.push(theme.fg(chColor(cacheHit), `CH${cacheHit.toFixed(1)}%`));
					parts.push(theme.fg(tps > 0 ? "text" : "dim", tps > 0 ? `${tps.toFixed(0)}t/s` : ""));
					if (cost && cost.toFixed(2) !== "0.00") parts.push(theme.fg("warning", `$${cost.toFixed(2)}`));

					// context usage with level colors: green 0-49, yellow 50-79, red 80-100.
					// tokens/percent are null right after compaction until the next LLM response.
					if (ctxTokens === null) {
						parts.push(theme.fg("dim", `?/${formatTokens(window)}`));
					} else {
						const pct = ctxPct ?? (window > 0 ? (ctxTokens / window) * 100 : 0);
						const ctxStr = `${pct.toFixed(1)}%:${formatTokens(ctxTokens)}/${formatTokens(window)}`;
						parts.push(theme.fg(ctxColor(pct), ctxStr));
					}

					const statsLeft = parts.filter(Boolean).join(" ");
					const rl = state.ratelimit ? `${theme.fg("dim", state.ratelimit)}${theme.fg("dim", " • ")}` : "";
					const right = `${rl}${theme.fg("text", model)}${theme.fg("dim", thinking)}`;
					const pad = " ".repeat(Math.max(1, width - visibleWidth(statsLeft) - visibleWidth(right)));
					const line2 = statsLeft + pad + right;

					// ---- Extension status line ----
					const statuses = footerData.getExtensionStatuses();
					const lines = [line1, line2];
					if (statuses.size > 0) {
						const entries = Array.from(statuses.entries()).sort(([a], [b]) => a.localeCompare(b));
						// The cache-warm keep-alive goes right-aligned, like the model on line 2.
						const right = statuses.get("warm");
						const rightStr = right ? ` ${sanitizeStatusText(right)}` : "";
						const left = entries.filter(([key]) => key !== "warm").map(([, text]) => sanitizeStatusText(text)).join(" ");
						const leftWidth = Math.max(0, width - visibleWidth(rightStr));
						const leftStr = left
							? truncateToWidth(left, leftWidth, theme.fg("dim", "..."))
							: "";
						const pad = rightStr ? " ".repeat(Math.max(0, leftWidth - visibleWidth(leftStr))) : "";
						lines.push(leftStr + pad + rightStr);
					}
					return lines;
				},
			};
		});
		ctx.ui.notify("Status bar enabled", "info");
	}

	function disable(ctx: ExtensionContext) {
		state.enabled = false;
		state.tps = 0;
		ctx.ui.setFooter(undefined);
		ctx.ui.notify("Default footer restored", "info");
	}

	pi.registerCommand("status-bar", {
		description: "Toggle the custom status bar",
		handler: async (_args, ctx) => {
			state.enabled ? disable(ctx) : enable(ctx);
		},
	});

	pi.on("session_start", async (_event, ctx) => {
		if (!state.enabled) enable(ctx);
	});

	pi.on("agent_start", async () => {
		if (!state.enabled) return;
		state.startTime = Date.now();
		state.doneTime = 0;
		state.tui?.requestRender();
	});

	pi.on("agent_settled", async () => {
		if (!state.enabled) return;
		state.doneTime = Date.now();
		state.tui?.requestRender();
	});
}