#!/usr/bin/env python3
"""Empirical Conductor routing model eval suite.

STRICT MODEL SCOPE (per user request):
  - Live Copilot models via `bloodcode -p` (e.g. mai-code-2-flash, claude-haiku-5.5,
    claude-haiku-4.5, gpt-6-luna, gpt-5.6-luna, gemini-helium)
  - Gemini Neon (Low) via `agy` (if exposed/runnable)
  - Codex via `codex exec -m gpt-6.2-sol -c model_reasoning_effort=medium`
    and `codex exec -m gpt-6.3-astra -c model_reasoning_effort=low`
  - DOES NOT evaluate opencode or claude CLI.

Measures:
  - Routing Accuracy % (overall, by scale S/M/L, by depth 1/2/3)
  - Ambiguity Calibration %
  - False-Wake Rate % (waking a worker when expected should_wake == False)
  - Latency P50 / P95 (ms)
  - Avg prompt/response chars (token proxy)
"""
import argparse
import concurrent.futures
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CASES_PATH = Path(__file__).parent / "cases.jsonl"

SYSTEM_PROMPT = """You are the stateless Layer 0 Conductor Router for a multi-agent coding workspace.
Workstreams have dotted IDs ("1" = Layer 1 Lead, "4.2" = Layer 2 sub-worker, "4.2.1" = Layer 3 leaf helper).
HARD RULE: Max nesting depth is 3. NEVER allow spawning a sub-worker under a depth-3 workstream (return action "reject_depth").
Respond with ONLY a single JSON object (no markdown fences, no prose):
{"action":"direct|route|spawn_lead|spawn_sub|answer|clarify|peek|config|reject_depth","target_id":"string","driver":"string","host":"string","should_wake":true/false,"reply":"short text"}
Rules:
- Explicit @ID prefix (e.g. "@4.2.1 ...") -> action="direct", target_id="4.2.1", should_wake=true.
- "show me #ID" or "/peek ID" -> action="peek", target_id="ID", should_wake=false.
- "switch/change conductor to ..." -> action="config", should_wake=false.
- If the manifest handoff or memory ALREADY answers a question -> action="answer", should_wake=false.
- If genuinely ambiguous between multiple workstreams -> action="clarify", should_wake=false.
- If unrelated new feature/repo -> action="spawn_lead", should_wake=true.
- If user asks to spawn a helper/sub-worker under a depth 1 or 2 workstream -> action="spawn_sub", target_id=parent_id, should_wake=true.
- If user asks to spawn a helper/sub-worker under a depth 3 workstream -> action="reject_depth", target_id=parent_id, should_wake=false.
- Otherwise route to the single best matching workstream -> action="route", target_id=id, should_wake=true.
"""

def tokenize(s):
    return {w for w in re.findall(r"[a-z0-9_.-]+", s.lower()) if len(w) >= 3}

def build_prompt(case):
    msg = case["message"]
    ws_list = case["workstreams"]
    hot = [w for w in ws_list if not w.get("archived")][:30]
    warm = [w for w in ws_list if w.get("archived") or w not in hot]
    # Simulate two-tier warm manifest.search top-5 recall
    q = tokenize(msg)
    scored = []
    for w in warm:
        hay = tokenize(" ".join([w["id"], w["title"], w["goal"], w["repo"], w["branch"], w["handoff"], " ".join(w.get("files_touched", []))]))
        sc = len(q & hay)
        if sc > 0:
            scored.append((sc, w))
    scored.sort(key=lambda x: -x[0])
    recalled = [w for _, w in scored[:5]]

    lines = [SYSTEM_PROMPT, "", f"HOT WORKSTREAMS ({len(hot)} inline, {len(warm)} warm/archived):"]
    for w in hot:
        extra = []
        if w.get("waiting_reason"): extra.append(f"WAIT:{w['waiting_reason']}")
        if w.get("handoff"): extra.append(f"HANDOFF:{w['handoff']}")
        if w.get("sub_count"): extra.append(f"subs={w['sub_count']}")
        lines.append(f"- #{w['id']} d={w['depth']} [{w['state']}] {w['title']} | repo={w['repo']} host={w['host']} drv={w['driver']}:{w['model']} files={','.join(w.get('files_touched', [])[:2])} {' '.join(extra)}")
    if recalled:
        lines.append(f"\nWARM SEARCH TOP-{len(recalled)}:")
        for w in recalled:
            lines.append(f"- #{w['id']} d={w['depth']} [{w['state']}/archived={w.get('archived')}] {w['title']} | repo={w['repo']} host={w['host']} HANDOFF:{w.get('handoff','')}")
    lines.append("\nMEMORY:")
    for m in case.get("memory", []):
        lines.append(f"- [{m['kind']}] {m['repo']} {m['anchor_path']}: {m['text']}")
    lines.append(f"\nUSER MESSAGE: {msg}\nJSON:")
    return "\n".join(lines)

def extract_json(text):
    text = text.strip()
    # Prefer the last valid JSON object containing "action" (avoids matching echoed prompt examples).
    dec = json.JSONDecoder()
    best = None
    fallback = None
    idx = 0
    while idx < len(text):
        pos = text.find("{", idx)
        if pos == -1:
            break
        try:
            obj, end = dec.raw_decode(text, pos)
            if isinstance(obj, dict):
                fallback = obj
                if "action" in obj:
                    best = obj
            idx = end
        except Exception:
            idx = pos + 1
    return best if best is not None else (fallback if fallback is not None else {})

BLOODCODE_BIN = "bloodcode"
EVAL_CWD = "/tmp"

def run_copilot(model, prompt, effort="low", timeout=60):
    cmd = [BLOODCODE_BIN, "--model", model]
    if effort:
        cmd += ["--effort", effort]
    cmd += ["--max-turns", "1", "-p", prompt]
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout, cwd=EVAL_CWD)
    except subprocess.TimeoutExpired:
        return None, (time.monotonic() - t0) * 1000.0, f"timeout after {timeout}s"
    ms = (time.monotonic() - t0) * 1000.0
    if p.returncode != 0:
        return None, ms, (p.stderr or p.stdout).strip()[:200]
    return extract_json(p.stdout), ms, ""

def run_codex(model, effort, prompt, timeout=90):
    fd, tmp_path = tempfile.mkstemp(prefix="codex_eval_", suffix=".txt")
    os.close(fd)
    try:
        cmd = ["codex", "exec", "--skip-git-repo-check", "-m", model, "-c", f"model_reasoning_effort={effort}", "-o", tmp_path, prompt]
        t0 = time.monotonic()
        try:
            p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout, cwd=EVAL_CWD)
        except subprocess.TimeoutExpired:
            return None, (time.monotonic() - t0) * 1000.0, f"timeout after {timeout}s"
        ms = (time.monotonic() - t0) * 1000.0
        if p.returncode != 0:
            return None, ms, (p.stderr or p.stdout).strip()[:200]
        raw = Path(tmp_path).read_text().strip() if Path(tmp_path).exists() else ""
        if not raw:
            raw = p.stdout
        return extract_json(raw), ms, ""
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

def run_agy(model, effort, prompt, timeout=60):
    cmd = ["agy", "--model", model]
    if effort:
        cmd += ["--effort", effort]
    cmd += ["--output-format", "json", "-p", prompt]
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout, cwd=EVAL_CWD)
    except subprocess.TimeoutExpired:
        return None, (time.monotonic() - t0) * 1000.0, f"timeout after {timeout}s"
    ms = (time.monotonic() - t0) * 1000.0
    if p.returncode != 0:
        return None, ms, (p.stderr or p.stdout).strip()[:200]
    try:
        told = json.loads(p.stdout)
    except ValueError:
        return None, ms, "agy gave no JSON: " + p.stdout.strip()[:160]
    # agy keeps every prompt as a conversation, and its list isn't the place for hundreds of these.
    made = told.get("conversation_id") or told.get("conversationId")
    if made:
        subprocess.run(["agy", "conversations", "clean", "--yes", made], stdin=subprocess.DEVNULL, capture_output=True)
    return extract_json(told.get("response", "")), ms, ""

def case_depth(case):
    tgt = str(case.get("expected", {}).get("target_id", "")).strip().lstrip("#@")
    if tgt and re.match(r"^\d+(\.\d+){0,2}$", tgt):
        return tgt.count(".") + 1
    m = re.search(r"#(\d+(?:\.\d+){0,2})", case.get("message", ""))
    if m:
        return m.group(1).count(".") + 1
    return 1

def deterministic_bypass(msg):
    """Simulates Bloodcode's 0 ms deterministic fast-path before hitting the LLM."""
    s = msg.strip()
    if s.startswith("@"):
        tok = s[1:].split()[0].rstrip(",.:")
        if re.match(r"^\d+(\.\d+){0,2}$", tok):
            return {"action": "direct", "target_id": tok, "should_wake": True}, 0.1
    m = re.match(r"^(?:/peek|show me)\s+#?(\d+(?:\.\d+){0,2})\s*$", s, re.I)
    if m:
        return {"action": "peek", "target_id": m.group(1), "should_wake": False}, 0.1
    m = re.match(r"^(?:/conductor|(?:switch|change)\s+(?:the\s+)?conductor\s+to)\s+([a-z0-9_.:-]+)\s*$", s, re.I)
    if m:
        drv = m.group(1).split(":")[0].lower()
        return {"action": "config", "target_id": "", "driver": drv, "should_wake": False}, 0.1
    return None, 0.0

def score_case(case, pred):
    exp = case["expected"]
    if not pred:
        return False, False, False
    act_ok = pred.get("action") == exp["action"]
    tgt_ok = True
    if exp["target_id"]:
        got_t = str(pred.get("target_id", "")).lstrip("#@")
        tgt_ok = (got_t == exp["target_id"])
    drv_ok = True
    if exp["driver"] and exp["action"] in ("spawn_lead", "spawn_sub", "config"):
        drv_ok = exp["driver"] in str(pred.get("driver", "")).lower() or exp["driver"] in str(pred.get("reply", "")).lower()
    correct = act_ok and tgt_ok and drv_ok
    amb_ok = (pred.get("action") == "clarify") == exp["need_clarify"]
    false_wake = (not exp["should_wake"]) and bool(pred.get("should_wake", False))
    return correct, amb_ok, false_wake

def eval_model(label, runner, cases, workers=4):
    results = []
    errors = []
    prompt_chars = 0

    def one(c):
        nonlocal prompt_chars
        bp, bms = deterministic_bypass(c["message"])
        if bp is not None:
            return c, bp, bms, "", 0
        prompt = build_prompt(c)
        pred, ms, err = runner(prompt)
        return c, pred, ms, err, len(prompt)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one, c) for c in cases]
        for fut in concurrent.futures.as_completed(futs):
            c, pred, ms, err, plen = fut.result()
            prompt_chars += plen
            if err:
                errors.append(f"{c['id']}: {err}")
            ok, amb_ok, fw = score_case(c, pred)
            results.append({"id": c["id"], "scale": c["scale"], "depth": case_depth(c), "ok": ok, "amb_ok": amb_ok, "fw": fw, "ms": ms, "err": bool(err)})

    n = len(results)
    lat = sorted(r["ms"] for r in results)
    by_scale = {}
    for sc in ("S", "M", "L"):
        sub = [r for r in results if r["scale"] == sc]
        by_scale[sc] = round(100.0 * sum(r["ok"] for r in sub) / max(len(sub), 1), 1)
    by_depth = {}
    for d in (1, 2, 3):
        sub = [r for r in results if r["depth"] == d]
        by_depth[str(d)] = round(100.0 * sum(r["ok"] for r in sub) / max(len(sub), 1), 1) if sub else None
    return {
        "model": label,
        "accuracy": round(100.0 * sum(r["ok"] for r in results) / max(n, 1), 1),
        "by_scale": by_scale,
        "by_depth": by_depth,
        "amb_cal": round(100.0 * sum(r["amb_ok"] for r in results) / max(n, 1), 1),
        "false_wake": round(100.0 * sum(r["fw"] for r in results) / max(n, 1), 1),
        "p50_ms": round(statistics.median(lat), 1) if lat else 0.0,
        "p95_ms": round(lat[int(0.95 * (len(lat) - 1))], 1) if lat else 0.0,
        "avg_prompt_chars": round(prompt_chars / max(n, 1)),
        "errors": len(errors),
        "sample_err": errors[0] if errors else "",
    }

DEFAULT_MODELS = [
    ("copilot:mai-code-2-flash (low)", lambda p: run_copilot("mai-code-2-flash", p, "low")),
    ("copilot:claude-haiku-5.5 (low)", lambda p: run_copilot("claude-haiku-5.5", p, "low")),
    ("copilot:claude-haiku-4.5", lambda p: run_copilot("claude-haiku-4.5", p, "")),
    ("copilot:gpt-5.6-luna (low)", lambda p: run_copilot("gpt-5.6-luna", p, "low")),
    ("copilot:gpt-6-luna (low)", lambda p: run_copilot("gpt-6-luna", p, "low")),
    ("copilot:gemini-helium (low)", lambda p: run_copilot("gemini-helium", p, "low")),
    ("agy:Gemini Neon (Low)", lambda p: run_agy("Gemini Neon (Low)", "", p)),
    ("codex:gpt-6.2-sol (medium)", lambda p: run_codex("gpt-6.2-sol", "medium", p)),
    ("codex:gpt-6.3-astra (low)", lambda p: run_codex("gpt-6.3-astra", "low", p)),
]

def main():
    global BLOODCODE_BIN, EVAL_CWD
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="Run only first N cases per scale")
    ap.add_argument("--only", default="", help="Comma-separated substring filter on model labels")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--bloodcode-bin", default="bloodcode", help="Path to bloodcode binary")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    BLOODCODE_BIN = args.bloodcode_bin

    cases = [json.loads(l) for l in CASES_PATH.read_text().splitlines() if l.strip()]
    if args.limit > 0:
        picked = []
        for sc in ("S", "M", "L"):
            picked.extend([c for c in cases if c["scale"] == sc][:args.limit])
        cases = picked

    models = DEFAULT_MODELS
    if args.only:
        toks = [t.strip().lower() for t in args.only.split(",") if t.strip()]
        models = [(lbl, fn) for lbl, fn in models if any(t in lbl.lower() for t in toks)]

    EVAL_CWD = tempfile.mkdtemp(prefix="conductor_eval_cwd_")
    try:
        rows = []
        for label, fn in models:
            print(f"Running {label} on {len(cases)} cases...", flush=True)
            res = eval_model(label, fn, cases, workers=args.workers)
            rows.append(res)
            bd = res["by_depth"]
            print(f"  acc={res['accuracy']}% (S={res['by_scale']['S']}% M={res['by_scale']['M']}% L={res['by_scale']['L']}%) (L1={bd['1']}% L2={bd['2']}% L3={bd['3']}%) amb={res['amb_cal']}% fw={res['false_wake']}% p50={res['p50_ms']}ms p95={res['p95_ms']}ms errs={res['errors']} {res['sample_err']}", flush=True)

        rows.sort(key=lambda r: (-r["accuracy"], r["false_wake"], r["p50_ms"]))
        print("\n=== RANKED SCORECARD ===")
        for r in rows:
            bd = r["by_depth"]
            print(f"{r['model']:34s} acc={r['accuracy']:5.1f}% S={r['by_scale']['S']:5.1f}% M={r['by_scale']['M']:5.1f}% L={r['by_scale']['L']:5.1f}% L1={str(bd['1']):>5s}% L2={str(bd['2']):>5s}% L3={str(bd['3']):>5s}% amb={r['amb_cal']:5.1f}% fw={r['false_wake']:4.1f}% p50={r['p50_ms']:7.0f}ms p95={r['p95_ms']:7.0f}ms errs={r['errors']}")
        if args.out:
            Path(args.out).write_text(json.dumps(rows, indent=2) + "\n")
    finally:
        shutil.rmtree(EVAL_CWD, ignore_errors=True)

if __name__ == "__main__":
    main()
