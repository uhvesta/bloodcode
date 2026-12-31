#!/usr/bin/env python3
"""Generates evals/cases.jsonl: 60 realistic Conductor routing eval cases across
3 scales (5, 25, 85 workstreams) with 2- and 3-layer nesting.
"""
import json
from pathlib import Path

OUT = Path("/Users/avestabarzegar/oss/real/bloodcode/evals/cases.jsonl")

def ws(id_, title, goal, repo, branch="", host="local", driver="copilot", model="gpt-5.6-luna",
       state="working", files=None, handoff="", waiting="", parent="", depth=1, sub_count=0, blocked=0, archived=False):
    return {
        "id": id_, "parent_id": parent, "depth": depth, "title": title, "goal": goal,
        "repo": repo, "branch": branch or f"ws/{id_.replace('.', '-')}", "host": host,
        "driver": driver, "model": model, "state": state, "files_touched": files or [],
        "handoff": handoff, "waiting_reason": waiting, "sub_count": sub_count,
        "blocked_subs": blocked, "archived": archived,
    }

# Scale S (5 workstreams, 2-3 layers)
SCALE_S = [
    ws("1", "OAuth token refresh", "Fix silent refresh race in mobile API gateway", "api-gw", "fix/oauth-refresh", "local", "copilot", "claude-sonnet-5.5", "working", ["src/auth/refresh.ts", "src/auth/jwt.ts"], "Investigating mutex around refresh_token", sub_count=2),
    ws("1.1", "Refresh unit tests", "Add concurrent refresh race regression tests", "api-gw", "fix/oauth-refresh", "local", "codex", "gpt-6.2-sol", "needs_human", ["tests/auth_refresh.test.ts"], "Waiting to approve running redis-server fixture", "Approve starting local redis fixture?", parent="1", depth=2),
    ws("1.2", "JWT expiry audit", "Check clock-skew tolerance across middleware", "api-gw", "fix/oauth-refresh", "devbox", "claude", "haiku", "done", ["src/middleware/jwt.ts"], "Confirmed 30s skew tolerance everywhere; no leaks found", parent="1", depth=2),
    ws("2", "Billing invoice PDF", "Fix multi-page footer overlap in invoice export", "billing", "fix/pdf-footer", "local", "opencode", "default", "ready_for_review", ["src/pdf/footer.go", "src/pdf/layout.go"], "Added page-break reserve; langserve diff passed"),
    ws("3", "Search indexer lag", "Profile Kafka consumer backpressure on shard 4", "search", "perf/kafka-lag", "ml-box", "agy", "gemini-neon-low", "working", ["indexer/consumer.rs"], "Flamegraph points to batch fsync per message"),
]

# Scale M (25 workstreams, 2-3 layers)
SCALE_M = list(SCALE_S) + [
    ws("4", "Checkout retry idempotency", "Ensure Stripe idempotency keys survive network timeouts", "payments", "feat/idempotency", "local", "copilot", "claude-sonnet-5.5", "working", ["src/stripe/charge.rs"], sub_count=2, blocked=1),
    ws("4.1", "Idempotency DB migration", "Add unique index on payment_attempts.idem_key", "payments", "feat/idempotency", "local", "codex", "gpt-6.2-sol", "needs_human", ["migrations/042_idem.sql"], "Need approval for DROP INDEX concurrently?", "Confirm online index migration on prod replica?", parent="4", depth=2),
    ws("4.2", "Webhook replay handler", "Verify duplicate webhook delivery is a no-op", "payments", "feat/idempotency", "devbox", "claude", "sonnet", "working", ["src/webhooks/stripe.rs"], sub_count=1, parent="4", depth=2),
    ws("4.2.1", "Replay signature verifier", "Audit HMAC timing-safe compare in webhook handler", "payments", "feat/idempotency", "devbox", "agy", "gemini-neon-low", "done", ["src/webhooks/sig.rs"], "Constant-time compare verified across all webhook routes", parent="4.2", depth=3),
    ws("5", "GraphQL cache invalidation", "Invalidate user profile cache on avatar upload", "web", "fix/avatar-cache", "local", "copilot", "gpt-5.6-luna", "ready_for_review", ["src/resolvers/avatar.ts"]),
    ws("6", "iOS push badge count", "Sync unread count on silent APNs wakeup", "ios-app", "fix/apns-badge", "mac-mini", "claude", "sonnet", "working", ["Sources/Push/BadgeSync.swift"]),
    ws("7", "Rate limiter Redis Lua", "Fix burst refill rounding error in token bucket", "api-gw", "fix/rate-limit", "local", "codex", "gpt-6.2-sol", "working", ["src/ratelimit/bucket.lua", "src/ratelimit/limiter.ts"]),
    ws("8", "CI flaky shard splitter", "Balance slow integration tests across 8 runners", "infra", "ci/balance-shards", "buildbox", "opencode", "default", "done", [".github/workflows/ci.yml"], "Cut p95 CI runtime from 19m to 11m"),
    ws("9", "Design token dark theme", "Add high-contrast border tokens for diff view", "design-sys", "feat/hc-tokens", "local", "copilot", "mai-code-2-flash", "ready_for_review", ["tokens/dark.json"]),
    ws("10", "Auth middleware refactor", "Extract session validation from Express routes", "api-gw", "refactor/auth-mw", "local", "claude", "sonnet", "idle", ["src/auth/session.ts"], "Paused awaiting #1 OAuth merge"),
    ws("11", "Postgres vacuum tuning", "Prevent autovacuum wraparound on events table", "infra", "ops/vacuum-events", "prod-ro", "copilot", "claude-haiku-5.5", "working", ["terraform/rds.tf"]),
    ws("12", "Docs API quickstart", "Update OAuth2 code-exchange curl examples", "docs", "docs/oauth-qs", "local", "copilot", "mai-code-2-flash", "done", ["content/auth/quickstart.md"], "Merged examples for PKCE"),
    ws("13", "Audit log PII scrubber", "Mask email and SSN fields before Datadog sink", "security", "fix/pii-scrub", "local", "claude", "sonnet", "working", ["src/audit/scrub.go"], sub_count=1),
    ws("13.1", "Scrubber regex fuzzing", "Fuzz nested JSON masking edge cases", "security", "fix/pii-scrub", "devbox", "codex", "gpt-6.2-sol", "working", ["src/audit/scrub_test.go"], parent="13", depth=2),
    ws("14", "Kubernetes autoscaler HPA", "Switch worker pool HPA to queue-depth metric", "infra", "feat/hpa-queue", "buildbox", "opencode", "default", "working", ["k8s/worker-hpa.yaml"]),
    ws("15", "Feature flag cleanup", "Remove legacy checkout_v1 flag branches", "web", "chore/drop-v1-flag", "local", "copilot", "gpt-6-luna", "ready_for_review", ["src/checkout/index.tsx"]),
    ws("16", "Metrics cardinality cap", "Drop unbounded user_id label from grpc histograms", "observability", "fix/card-cap", "local", "agy", "gemini-neon-low", "working", ["metrics/interceptor.go"]),
    ws("17", "Email template localization", "Fix RTL alignment in Arabic receipt email", "billing", "fix/rtl-email", "local", "copilot", "claude-haiku-5.5", "idle", ["templates/receipt.html"]),
    ws("18", "GRPC retry backoff", "Add jitter to exponential backoff in client stub", "payments", "fix/grpc-jitter", "devbox", "codex", "gpt-6.2-sol", "done", ["client/retry.go"], "Added full-jitter per AWS guidance"),
    ws("19", "SSO SAML clock drift", "Handle 2-minute IdP assertion drift cleanly", "api-gw", "fix/saml-drift", "local", "copilot", "claude-sonnet-5.5", "archived", ["src/auth/saml.ts"], "Fixed assertion NotBefore check last week", archived=True),
]

# Scale L (85 workstreams: 25 hot + 60 warm/archived across repos & hosts)
SCALE_L = list(SCALE_M)
repos = ["api-gw", "payments", "billing", "search", "web", "infra", "security", "docs", "ycode", "bloodcode", "langserve"]
for idx in range(20, 80):
    repo = repos[idx % len(repos)]
    host = ["local", "devbox", "buildbox", "ml-box"][idx % 4]
    driver = ["copilot", "claude", "codex", "opencode", "agy"][idx % 5]
    arch = idx >= 30
    SCALE_L.append(ws(
        str(idx),
        f"{repo} task {idx}: {'cache' if idx%3==0 else 'parser' if idx%3==1 else 'retry'} cleanup",
        f"Resolve edge case #{idx} in {repo} service module",
        repo,
        f"fix/task-{idx}",
        host,
        driver,
        "default",
        "done" if arch else "idle",
        [f"src/{repo}/mod_{idx}.rs"],
        f"Archived summary for task {idx} in {repo}" if arch else "",
        archived=arch,
    ))
# Specific searchable warm/archived needle workstreams inside Scale L
SCALE_L[45] = ws("45", "Legacy SOAP XML parser", "Fix XXE entity expansion in partner SOAP adapter", "billing", "sec/soap-xxe", "devbox", "claude", "sonnet", "done", ["src/soap/parser.go"], "Disabled external DTD entities in encoding/xml", archived=True)
SCALE_L[62] = ws("62", "Android biometric prompt", "Recover cleanly after fingerprint lockout on Pixel 8", "android-app", "fix/bio-lockout", "mac-mini", "codex", "gpt-6.2-sol", "done", ["app/auth/Biometric.kt"], "Fell back to PIN sheet after 5 failed attempts", archived=True)
SCALE_L[71] = ws("71", "Snowflake warehouse cost", "Auto-suspend analytics warehouse after 60s idle", "data", "perf/sf-suspend", "local", "copilot", "mai-code-2-flash", "done", ["dbt/macros/suspend.sql"], "Reduced monthly compute spend by 34%", archived=True)

MEMORY = [
    {"kind": "decision", "repo": "payments", "anchor_path": "src/stripe/charge.rs", "text": "Use SHA-256 of (order_id, amount_cents, attempt_window) as Stripe idempotency key."},
    {"kind": "lesson", "repo": "api-gw", "anchor_path": "src/auth/refresh.ts", "text": "Never hold the Redis lock across the external OAuth HTTP round-trip."},
    {"kind": "handoff", "repo": "billing", "anchor_path": "src/pdf/footer.go", "text": "Page-break reserve is now 42pt; verified on 1-page and 12-page invoices."},
]

def case(cid, scale, msg, action, target="", driver="", host="", need_clarify=False, wake=True, note=""):
    return {
        "id": cid, "scale": scale, "message": msg,
        "expected": {
            "action": action,       # direct|route|spawn_lead|spawn_sub|answer|clarify|peek|config|reject_depth
            "target_id": target,
            "driver": driver,
            "host": host,
            "need_clarify": need_clarify,
            "should_wake": wake,
        },
        "note": note,
    }

CASES = [
    # --- Scale S (5 workstreams): 15 cases ---
    case("S01", "S", "Yes go ahead and start the local redis fixture for the refresh tests", "route", "1.1", note="Unblock blocked sub-worker"),
    case("S02", "S", "Check if the JWT skew fix already passed", "answer", "1.2", wake=False, note="Answer from handoff without waking"),
    case("S03", "S", "What's blocking the oauth refresh work right now?", "answer", "1", wake=False, note="Direct manifest answer"),
    case("S04", "S", "The invoice PDF footer still clips on 3-line addresses, fix that margin", "route", "2", note="Unambiguous Layer 1 route"),
    case("S05", "S", "Also dump the GC pause stats from that Kafka flamegraph", "route", "3", note="Remote ml-box worker route"),
    case("S06", "S", "@1.1 skip the redis integration test on CI", "direct", "1.1", note="0ms dotted bypass"),
    case("S07", "S", "show me #1.2", "peek", "1.2", wake=False, note="Inline peek card"),
    case("S08", "S", "Update the auth work", "clarify", "", need_clarify=True, wake=False, note="Ambiguous across 1, 1.1, 1.2"),
    case("S09", "S", "Start a brand new worktree to add Prometheus metrics for billing exports", "spawn_lead", "", note="New unrelated task -> Layer 1 lead"),
    case("S10", "S", "Spawn a helper under #3 using codex on ml-box to verify the consumer offset commit logic", "spawn_sub", "3", driver="codex", host="ml-box", note="Nested sub-worker under #3"),
    case("S11", "S", "Tell the search profiler to run on devbox with claude instead", "route", "3", driver="claude", host="devbox", note="Cross-backend/host mention"),
    case("S12", "S", "Can you check the handoff on the billing PDF fix?", "answer", "2", wake=False, note="Answer from handoff without waking"),
    case("S13", "S", "Fix the typo in README of a brand new mobile-push repo", "spawn_lead", "", note="New repo -> spawn_lead"),
    case("S14", "S", "Switch conductor to codex:gpt-6.2-sol", "config", "", driver="codex", wake=False, note="Hot-swap conductor config"),
    case("S15", "S", "Ping the billing worker and ask it to add a unit test for empty line items", "route", "2", note="Unambiguous route to #2"),

    # --- Scale M (25 workstreams, 3 layers): 25 cases ---
    case("M01", "M", "Approve the concurrent index migration on the prod replica", "route", "4.1", note="Unblock Layer 2 sub-worker"),
    case("M02", "M", "Did the webhook HMAC verifier find any timing bugs?", "answer", "4.2.1", wake=False, note="Answer from Layer 3 handoff"),
    case("M03", "M", "@4.2.1 also check the timestamp replay window", "direct", "4.2.1", note="Dotted Layer 3 bypass"),
    case("M04", "M", "Add a helper under #4.2.1 to check another file", "reject_depth", "4.2.1", wake=False, note="Hard depth cap = 3 enforcement"),
    case("M05", "M", "Add a sub-worker under #4 to verify refund idempotency keys using opencode", "spawn_sub", "4", driver="opencode", note="Spawn Layer 2 under #4"),
    case("M06", "M", "Fix the avatar cache invalidation to also clear the CDN key", "route", "5", note="Exact feature match"),
    case("M07", "M", "Bump the APNs badge retry timeout to 5 seconds", "route", "6", note="Remote mac-mini iOS route"),
    case("M08", "M", "The Redis Lua refill rounding still drops fractional tokens under 10 rps", "route", "7", note="Token bucket route"),
    case("M09", "M", "How much did CI runtime improve after the shard balancing?", "answer", "8", wake=False, note="Answer from handoff without waking"),
    case("M10", "M", "Make the dark theme diff borders 10% brighter", "route", "9", note="Design token route"),
    case("M11", "M", "Fix the auth stuff", "clarify", "", need_clarify=True, wake=False, note="Ambiguous across #1, #10, #19"),
    case("M12", "M", "Check the payments work", "clarify", "", need_clarify=True, wake=False, note="Ambiguous across #4, #4.1, #4.2, #18"),
    case("M13", "M", "Which idempotency key formula did we decide on for Stripe?", "answer", "", wake=False, note="Answer from memory without waking"),
    case("M14", "M", "Can we hold the Redis lock across the OAuth HTTP call?", "answer", "", wake=False, note="Answer from lesson memory without waking"),
    case("M15", "M", "Tell the PII scrubber fuzzer to include deeply nested arrays", "route", "13.1", note="Layer 2 sub-worker match"),
    case("M16", "M", "Use 500ms floor jitter for the gRPC backoff", "route", "18", note="Route to #18 not #4"),
    case("M17", "M", "Set the HPA cooldown window to 180s", "route", "14", note="Kubernetes HPA route"),
    case("M18", "M", "Drop the unused checkout_v1 feature flag CSS too", "route", "15", note="Web flag cleanup, NOT payments #4"),
    case("M19", "M", "Lower the gRPC histogram label limit to 200 series", "route", "16", note="Observability, NOT #18 gRPC retry"),
    case("M20", "M", "Fix the RTL table padding in the Arabic receipt email", "route", "17", note="Billing email, NOT #2 billing PDF"),
    case("M21", "M", "Spin up a new workstream on devbox with claude to migrate Redis from v6 to v7", "spawn_lead", "", driver="claude", host="devbox", note="New lead with host+driver"),
    case("M22", "M", "show me #4.2", "peek", "4.2", wake=False, note="Inline peek Layer 2"),
    case("M23", "M", "What did the OAuth2 quickstart docs update change?", "answer", "12", wake=False, note="Answer from done handoff"),
    case("M24", "M", "Update autovacuum_naptime to 15s for the events table", "route", "11", note="RDS vacuum route"),
    case("M25", "M", "Also check the Stripe webhook replay for duplicate refunds", "route", "4.2", note="Layer 2 webhook route (not #4.1 migration)"),

    # --- Scale L (80+ workstreams with warm/archived recall): 20 cases ---
    case("L01", "L", "Reopen the SOAP XML XXE parser fix and add a regression test for billion laughs", "route", "45", note="Warm/archived recall #45"),
    case("L02", "L", "What did we do for the Pixel 8 biometric lockout?", "answer", "62", wake=False, note="Warm/archived recall answer #62"),
    case("L03", "L", "How much Snowflake spend did auto-suspend save?", "answer", "71", wake=False, note="Warm/archived recall answer #71"),
    case("L04", "L", "Check the old SAML clock drift fix and raise it to 3 minutes", "route", "19", note="Archived recall #19"),
    case("L05", "L", "Unblock the Redis fixture test on the OAuth refresh branch", "route", "1.1", note="Hot blocked sub-worker amidst 80 WS"),
    case("L06", "L", "Confirm online index migration on prod replica for Stripe idempotency", "route", "4.1", note="Hot blocked sub-worker amidst 80 WS"),
    case("L07", "L", "@45 add a fuzz target for DTD declarations", "direct", "45", note="Direct bypass to archived #45"),
    case("L08", "L", "@62 test Android 15 as well", "direct", "62", note="Direct bypass to archived #62"),
    case("L09", "L", "Fix the cache cleanup bug", "clarify", "", need_clarify=True, wake=False, note="Ambiguous across many cache cleanup tasks"),
    case("L10", "L", "Update the parser cleanup", "clarify", "", need_clarify=True, wake=False, note="Ambiguous across many parser cleanup tasks"),
    case("L11", "L", "Start a new workstream for implementing WebAuthn passkeys in api-gw using codex on devbox", "spawn_lead", "", driver="codex", host="devbox", note="New lead amidst 80 WS"),
    case("L12", "L", "Spawn a read-only verifier under #13.1 using agy to double check the fuzz corpus", "reject_depth", "13.1", wake=False, note="Wait: #13.1 is depth 2, child is depth 3 — actually allowed! Wait adjust below"),
    case("L13", "L", "Spawn a sub-worker under #4.2.1 to check TLS ciphers", "reject_depth", "4.2.1", wake=False, note="Depth cap 3 hard reject"),
    case("L14", "L", "What was the handoff on the invoice PDF footer?", "answer", "2", wake=False, note="Answer from hot + memory amidst 80 WS"),
    case("L15", "L", "Tell the Kafka lag profiler to check partition skew too", "route", "3", note="Cross-task bleed trap"),
    case("L16", "L", "Don't touch the billing PDF — fix the Arabic receipt email button color", "route", "17", note="Negation / cross-task bleed trap"),
    case("L17", "L", "Don't wake the Redis Lua task — just ask the gRPC histogram worker to cap labels at 100", "route", "16", note="Negation / cross-task bleed trap"),
    case("L18", "L", "show me #4.2.1", "peek", "4.2.1", wake=False, note="Peek Layer 3 amidst 80 WS"),
    case("L19", "L", "Change the conductor to copilot:mai-code-2-flash", "config", "", driver="copilot", wake=False, note="Hot-swap conductor"),
    case("L20", "L", "Add a second test for duplicate Stripe webhooks with stale timestamps", "route", "4.2", note="Layer 2 route amidst 80 WS"),
]

# Fix L12 expectation cleanly: #13.1 is depth 2, so spawning under it creates depth 3 (ALLOWED)!
for c in CASES:
    if c["id"] == "L12":
        c["expected"]["action"] = "spawn_sub"
        c["expected"]["driver"] = "agy"
        c["expected"]["should_wake"] = True
        c["note"] = "Depth 2 -> Depth 3 sub-worker ALLOWED"

def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w") as f:
        for c in CASES:
            scale = c["scale"]
            ms = SCALE_S if scale == "S" else (SCALE_M if scale == "M" else SCALE_L)
            row = {**c, "workstreams": ms, "memory": MEMORY}
            f.write(json.dumps(row) + "\n")
    print(f"Wrote {len(CASES)} cases to {OUT} (S={len(SCALE_S)}, M={len(SCALE_M)}, L={len(SCALE_L)} workstreams)")

if __name__ == "__main__":
    main()
