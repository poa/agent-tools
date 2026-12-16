/**
 * Cache warm ping: keep the provider prompt cache alive while a session sits idle.
 *
 * The internal proxy keeps a cached prompt prefix for ~55-58 min and a cache hit resets
 * that timer (measured 2026-12-10; see agent-tools-priv docs/ideas/2026-11-24-cache-miss-attribution.md).
 * Pi's built-in idle warming stops 30 min after the last request (CACHE_WARMING_MAX_IDLE_AGE_MS),
 * so a longer idle session's prefix would still expire. This extension replays the last session
 * context as a one-token request before expiry.
 *
 * Governance mirrors the Claude Code usage-footer keep-alive (claude/mods/usage-footer):
 * pings run only Mon-Fri 07:00-20:00 local time, at most 3 warm pings per user message,
 * a cold ping pauses immediately (the real TTL is shorter than assumed), and 3 failed
 * pings pause until the next user message. The footer status shows a live countdown to
 * cache end (`warm off 33m`, `warm 2/3 55m`, red `warm 0/3 cold` once expired), green
 * above 15 min and yellow below, like the Claude mod's `cache` segment; it is visible at
 * any time of day, only the pinging is limited to work hours. The whole text is dim,
 * like headroom's status. The judgment is billing, not the reply text.
 */

import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";

// Cache lifetime the extension assumes, like usage-footer's cacheTtlMinutes default of 60.
// The probe measured 55-58 min, so the ping at TTL - 5 min lands inside the real window.
const TTL_MS = 60 * 60_000;
const LEAD_MS = 5 * 60_000;
// Wait this long after a failed ping before trying again (a 429 waits its retry-after instead).
const RETRY_MS = 60_000;
// Stop retrying after this age of the cache: the probe saw a hit at 58 min and a miss at 60.
const DEADLINE_MS = 58 * 60_000;
// Random delay added to each scheduled ping, so idle sessions on one key do not ping in the same minute.
const JITTER_MS = 60_000;
// Live countdown refresh, like usage-footer's REDRAW_EVERY_MS.
const TICK_MS = 30_000;
// Warm pings per user message, like usage-footer's maxIdlePings (default 3).
const MAX_PINGS = 3;
// Failed pings in a row before keep-alive pauses, like usage-footer's MAX_FAILED_PINGS.
const FAIL_LIMIT = 3;
const REQUEST_TIMEOUT_MS = 120_000;
// Work-hours window in local time, like usage-footer's keepAliveFrom/Until/Days.
const WORK_START = 7 * 60;
const WORK_END = 20 * 60;
const WORK_DAYS = new Set([1, 2, 3, 4, 5]); // JS getDay(): 0 = Sunday
// Footer status key; the text carries its own short label so other statuses (e.g. headroom) stay intact.
const STATUS_KEY = "warm";

type Usage = { input: number; cacheRead: number; cacheWrite: number };

type PauseReason = "cold" | "failed" | "off-hours";

type Lease = {
  ctx: ExtensionContext;
  leaf: string;
  modelKey: string; // provider/id
  level: ExtensionContext["thinkingLevel"];
  lastRequestAt: number;
  nextPingAt: number;
  pings: number;
  failures: number;
  pausedBy: PauseReason | null;
  // "retry" awaits the next attempt after a failed ping; "running" counts down to cache end.
  mode: "running" | "retry";
  timer?: ReturnType<typeof setTimeout>;
};

let lease: Lease | undefined;

// A warm request reads most of its input from the cache; a cold one re-bills it uncached.
const isHit = (u: Usage | undefined) => {
  if (!u) return false;
  const prompt = u.input + u.cacheRead + u.cacheWrite;
  return prompt > 0 && u.cacheRead >= 0.5 * prompt;
};

const minutes = (ms: number) => Math.max(1, Math.round(ms / 60_000));
const oneMinute = 60_000;

const setStatus = (l: Lease, text: string) => {
  try {
    l.ctx.ui.setStatus(STATUS_KEY, text);
  } catch {
    // The session may be shutting down; the status text is best-effort.
  }
};

const countdownColor = (leftMin: number) => (leftMin > 15 ? "success" : leftMin > 0 ? "warning" : "error");

// One renderer for every state, so the tick and the events agree. The countdown to
// cache end always shows once a request anchored the TTL, like the Claude mod's `cache`
// segment; the dim qualifier names the keep-alive's state (off hours, paused, limit,
// retry). Only the pinging is limited to work hours, the countdown is not.
function updateStatus(l: Lease) {
  const leftMin = Math.ceil((l.lastRequestAt + TTL_MS - Date.now()) / oneMinute);
  const mins = leftMin <= 0 ? "cold" : `${leftMin}m`;
  let qualifier: string;
  if (l.pausedBy === "cold") qualifier = "paused cold";
  else if (l.pausedBy === "failed") qualifier = "paused failed";
  else if (l.pings >= MAX_PINGS) qualifier = `${l.pings}/${MAX_PINGS} limit`;
  else if (l.mode === "retry") qualifier = "retry";
  else if (!inWorkHours()) qualifier = "off";
  else qualifier = `${l.pings}/${MAX_PINGS}`;
  const label = `warm ${qualifier} `;
  try {
    setStatus(l, l.ctx.ui.theme.fg("dim", label) + l.ctx.ui.theme.fg(countdownColor(leftMin), mins));
  } catch {
    setStatus(l, label + mins);
  }
}

// Local time check: weekday and minutes since midnight inside the work window.
function inWorkHours(now = Date.now()) {
  const d = new Date(now);
  const mins = d.getHours() * 60 + d.getMinutes();
  return WORK_DAYS.has(d.getDay()) && mins >= WORK_START && mins < WORK_END;
}

const clearTimer = (l: Lease) => {
  if (l.timer) clearTimeout(l.timer);
  l.timer = undefined;
};

const arm = (l: Lease, at: number, mode: "running" | "retry") => {
  clearTimer(l);
  if (mode === "running") at += Math.random() * JITTER_MS;
  l.nextPingAt = at;
  l.mode = mode;
  const delay = at - Date.now();
  if (delay <= 0) return;
  l.timer = setTimeout(() => void ping(l), delay);
  l.timer.unref?.();
};

async function ping(l: Lease) {
  l.timer = undefined;
  if (l.pausedBy || Date.now() < l.nextPingAt) return;
  if (l.pings >= MAX_PINGS || !inWorkHours()) {
    updateStatus(l);
    return;
  }
  if (!l.ctx.isIdle()) return; // a run is active: its own requests refresh the cache
  const model = l.ctx.model;
  if (!model || model.provider + "/" + model.id !== l.modelKey) return;
  if (l.ctx.sessionManager.getLeafId() !== l.leaf || l.ctx.thinkingLevel !== l.level) return;
  const proj = l.ctx.sessionManager.buildSessionProjection();
  if (!proj.messages.length) return;

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  timeout.unref?.();
  let usage: Usage | undefined;
  let retryAfterMs = 0;
  try {
    const message = await l.ctx.modelRegistry
      .streamSimple(model, proj.messages, {
        maxTokens: 1,
        reasoning: l.level,
        disableContinuation: true,
        maxRetries: 0,
        signal: controller.signal,
        onResponse: (r) => {
          const s = Number(r.headers["retry-after"]);
          if (r.status === 429 && Number.isFinite(s)) retryAfterMs = s * 1000;
        },
      })
      .result();
    // An error or abort resolves with a zero-usage message; it is a failed ping, not a cold one.
    usage = message.stopReason === "error" || message.stopReason === "aborted" ? undefined : message.usage;
  } catch {
    usage = undefined;
  }
  clearTimeout(timeout);

  if (usage && isHit(usage)) {
    // A hit resets the TTL, so keep the schedule alive from this ping.
    l.failures = 0;
    l.pings += 1;
    l.lastRequestAt = Date.now();
    updateStatus(l);
    arm(l, l.lastRequestAt + TTL_MS - LEAD_MS, "running");
    return;
  }
  if (usage) {
    // Cold: the ping rebuilt the cache instead of refreshing it, so the real TTL is
    // shorter than assumed; further pings would each pay a full rebuild, so stop.
    l.pausedBy = "cold";
    updateStatus(l);
    l.ctx.ui.notify(
      "cache-warm-ping: the ping rebuilt the cache (real TTL shorter than expected); paused until your next message",
      "error",
    );
    return;
  }
  l.failures += 1;
  if (l.failures >= FAIL_LIMIT) {
    l.pausedBy = "failed";
    updateStatus(l);
    l.ctx.ui.notify(
      `cache-warm-ping: ${l.failures} failed pings in a row; paused until your next message`,
      "error",
    );
    return;
  }
  const retryAt = Date.now() + Math.max(RETRY_MS, retryAfterMs);
  if (retryAt > l.lastRequestAt + DEADLINE_MS) {
    l.pausedBy = "failed";
    updateStatus(l);
    l.ctx.ui.notify("cache-warm-ping: no retry fits before the cache ends; paused until your next message", "error");
    return;
  }
  updateStatus(l);
  arm(l, retryAt, "retry");
}

export default function (pi: ExtensionAPI): void {
  // Anchor the timer to the most recent real model request.
  pi.on("message_start", (_event, ctx) => {
    const model = ctx.model;
    if (!model) return;
    const modelKey = model.provider + "/" + model.id;
    if (!lease) {
      lease = {
        ctx,
        leaf: ctx.sessionManager.getLeafId(),
        modelKey,
        level: ctx.thinkingLevel,
        lastRequestAt: Date.now(),
        nextPingAt: 0,
        pings: 0,
        failures: 0,
        pausedBy: null,
        mode: "running",
      };
    } else {
      clearTimer(lease);
      lease.leaf = ctx.sessionManager.getLeafId();
      lease.modelKey = modelKey;
      lease.level = ctx.thinkingLevel;
      lease.lastRequestAt = Date.now();
      lease.mode = "running";
    }
    arm(lease, lease.lastRequestAt + TTL_MS - LEAD_MS, "running");
    updateStatus(lease);
  });

  // A new user message resets the idle stretch; only it can unpause.
  pi.on("input", () => {
    if (!lease) return;
    lease.pings = 0;
    lease.failures = 0;
    lease.pausedBy = null;
    lease.mode = "running";
    if (inWorkHours() && lease.lastRequestAt) {
      const at = lease.lastRequestAt + TTL_MS - LEAD_MS;
      if (at > Date.now()) arm(lease, at, "running");
    }
    updateStatus(lease);
  });

  // Live countdown to cache end, like usage-footer's 30 s tick.
  const tick = setInterval(() => {
    if (!lease) return;
    updateStatus(lease);
  }, TICK_MS);
  tick.unref?.();

  // Drop the lease when the session goes away or is replaced.
  const drop = () => {
    if (!lease) return;
    try {
      lease.ctx.ui.setStatus(STATUS_KEY, undefined);
    } catch {
      // Session may be gone already.
    }
    clearTimer(lease);
    lease = undefined;
  };
  const dropOn = pi.on as (event: string, handler: () => void) => void;
  for (const event of [
    "session_shutdown",
    "session_before_switch",
    "session_before_fork",
    "session_before_compact",
    "session_before_tree",
  ] as const) {
    dropOn(event, drop);
  }
}