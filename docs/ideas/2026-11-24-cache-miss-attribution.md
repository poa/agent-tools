# Cache miss attribution — how to find the reason of strange cache behavior

Date: 2026-11-24
Status: open idea / observation note
Context: billion-context (v0.1.216) installed for pi; observation from a live session
followed by the diagnostic how-to produced during the investigation.

## Observation

Prompt-cache behavior is bimodal:

- Sometimes the cache hit rate reaches 96–99% (billion-context README calls a
  healthy session one that keeps 96–99% prefix-cache hit rate; compression costs ≤2%),
- but mostly there are multiple cache misses **per prompt processing**.

The "misses per prompt" pattern is not a single cause — it is a mix of at least
three contributors that show up in different attribution buckets.

## The diagnostic commands

With the billion-context extension loaded (run `/reload` after install), use:

- `/acp` — live status panel of the current session.
- `/acp-cache` (or `/acp-cache full`) — cache ledger: per-request hit%, and every
  miss split by **cause**.
- Web UI — `http://127.0.0.1:<port>/__bili/#/session/<id>` (port printed in the
  report header; loopback-only listener; serves only `/__bili/` and `/__acp/`).
- `bili.log` — grep for `client aborted mid-stream`, `cache miss`.

### Miss taxonomy (mutually exclusive buckets)

Every stable-prefix miss is classified into one of:

| Bucket | Meaning |
|---|---|
| `model switch` | Host switched model between requests. |
| `effort switch` | Host changed reasoning effort / thinking config; provider re-partitions its prompt cache. |
| `key switch` | Relay account rotation, fingerprinted headers. |
| `prompt rewrite` | Host rewrote its system prompt between requests. |
| `projection switch` | Proxy switched compression mode/projection. |
| `wire switch` | Client-side wire format changed. |
| `upstream switch` | Upstream endpoint changed. |
| `restart/refork` | Proxy/host process restarted. |
| `unmeasured` | Provider reported no cache tokens; excluded from hit rate. |
| `abort-correlated` | Miss within 30s of a client mid-stream abort (abort/retry churn rewrites the resent tail). Correlation, not necessarily causation. |
| `unattributed` | Stable-prefix miss the kernel cannot attribute: **upstream TTL expiry / eviction** or client-side wire rewrite. |

Whatever is wrong, one bucket dominates — that bucket is the answer.

## Live example (this conversation, 6 requests)

```
hit 20.7%   miss 121.8K = 10.0K new content + 111.8K compress re-pay + 0 upstream-TTL
folds:      5 folds, verdict 2 paid back / 3 not (gross saved 532.7K, net +418.6K)
abort:      4 misses within 30s of client mid-stream abort
ttl/eviction: 0 tok  ← provider is NOT evicting
```

Interpretation:

- `compress re-pay` 111.8K (≈92% of misses) — every fold (compression of consumed
  history) makes the *next* request re-send the folded region: one big one-shot miss.
- `abort-correlated` 4 — client-side aborts/retries rewrite the resent tail → miss,
  then re-warm.
- `new content` 10K — the user's own output tokens; not an invalidation at all.
- `unattributed` = 0 → in this session the provider **is not** evicting, so the
  earlier suspicion of a 5–10 s upstream TTL does not apply here (it can in other
  sessions — see below).

## Why "sometimes 96%+, mostly miss" — the seesaw

96–99% only holds while the request prefix stays **byte-identical between requests**:

- Good stretches: several consecutive requests with nothing changing → prefix
  re-warms → hit rate climbs toward 96%+.
- A fold (compression) breaks the prefix once → next request re-pays the whole
  folded chunk (one large miss).
- Abort/retry churn (common with multi-tool prompts) rewrites the tail → another miss.
- Idle gaps → provider-side TTL expiry → cold start per turn.

Multiple misses per prompt processing: each tool call is a separate request; if the
prefix broke mid-prompt (fold or abort), every subsequent call in that prompt pays
until it re-warms.

## How to confirm each candidate hypothesis

1. `/reload`, then `/acp-cache full` after a miss-heavy prompt; read the buckets.
2. **Provider TTL hypothesis** → watch `unattributed (upstream TTL/eviction)`.
   If it is large in interactive pi sessions, the fix is upstream (raise the
   LiteLLM/proxy cache TTL), not in billion-context.
3. **Abort hypothesis** → `abort-correlated` count + `bili.log: client aborted mid-stream`.
4. **Fold hypothesis** → `compress re-pay` vs `new content` split.
5. Compare a *good* window vs a *bad* window the same way; the bucket that appears
   only in bad windows is the culprit.

## Open questions / follow-ups

- Does the upstream (<upstream proxy URL>) TTL show up as
  `unattributed` misses in real interactive pi sessions (vs. this harness session)?
- If yes: raise `cache_params.ttl` upstream; nothing in pi/billion-context can
  extend a 5–10 s provider TTL, and billion-context refuses to warm TTL ≤ 10 s by
  design (`getCacheWarmingDelayMs` returns `undefined` for `ttlMs <= 1e4`).