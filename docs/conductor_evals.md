# Conductor Routing Model Evaluations

Empirical evaluation of stateless **Layer 0 Conductor** routing models for `bloodcode`'s 3-layer nested workstream architecture (Layer 1 leads `#1..#N`, Layer 2 sub-workers `#4.2`, Layer 3 leaf helpers `#4.2.1`).

## Methodology

- **Benchmark:** 60 realistic routing cases ([evals/cases.jsonl](../evals/cases.jsonl)) across 3 workstream scales:
  - **S** (15 cases): 5 hot workstreams
  - **M** (25 cases): ~25 workstreams with 2- and 3-layer nesting
  - **L** (20 cases): 80+ workstreams (top 30 hot inline + warm inverted-index `manifest.search` top-5 recall)
- **Action mix:** `route` (26), `answer` (11), `clarify` (5), `direct` (4), `spawn_lead` (4), `peek` (3), `spawn_sub` (3), `config` (2), `reject_depth` (2).
- **Deterministic fast-path:** Explicit `@ID`, `/peek ID` / `show me #ID`, and `/conductor <driver:model>` / `switch conductor to ...` bypass the LLM in `0.1 ms` (9/60 cases).
- **Strict model scope:** Evaluated **only** live Copilot models via `bloodcode --max-turns 1 -p`, `agy` (`Gemini Neon (Low)`), and `codex exec` (`gpt-6.2-sol` medium, `gpt-6.3-astra` low). `opencode` and `claude` CLIs were intentionally excluded from evaluation.
- **Metrics:**
  - **Overall Acc %:** Exact match on `action`, `target_id` (when applicable), and requested `driver` (for spawn/config).
  - **S / M / L %:** Accuracy by manifest scale.
  - **L1 / L2 / L3 %:** Accuracy by target nesting depth (including depth-cap rejection under L3).
  - **Amb Cal %:** Accuracy of recognizing when clarification is vs. is not required.
  - **False-Wake %:** Fraction of cases where the router wrongly sets `should_wake: true` when the task should have been answered, peeked, clarified, reconfigured, or rejected.
  - **P50 / P95 (ms):** End-to-end CLI wall-clock latency (6 workers, fresh empty working directory, `stdin=DEVNULL`).
  - **Avg Prompt Chars:** Mean prompt size sent to the LLM across all 60 cases (deterministic bypasses contribute `0`).
- **Runner:** [evals/conductor_eval.py](../evals/conductor_eval.py) · Raw results: [evals/results.json](../evals/results.json)

## Ranked Scorecard

Sorted by `(-accuracy, false_wake, p50_ms)`:

| Rank | Model | Overall | S / M / L | L1 / L2 / L3 | Amb Cal | False-Wake | P50 (ms) | P95 (ms) | Avg Prompt Chars | Context / Tier | Errs |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| 1 | **`copilot:gemini-helium (low)`** | **98.3%** | 93.3 / 100.0 / 100.0% | 97.7 / 100.0 / 100.0% | **100.0%** | **0.0%** | **3,712** | **4,771** | 4,582 | Copilot · 983k ctx · fast low tier | 0 |
| 2 | `codex:gpt-6.2-sol (medium)` | **98.3%** | 93.3 / 100.0 / 100.0% | 97.7 / 100.0 / 100.0% | **100.0%** | **0.0%** | 5,725 | 49,296 | 4,582 | Codex CLI · medium effort | 0 |
| 3 | `agy:Gemini Neon (Low)` | **98.3%** | 93.3 / 100.0 / 100.0% | 97.7 / 100.0 / 100.0% | **100.0%** | **0.0%** | 5,770 | 7,336 | 4,582 | Antigravity CLI · low tier | 0 |
| 4 | `codex:gpt-6.3-astra (low)` | **98.3%** | 93.3 / 100.0 / 100.0% | 97.7 / 100.0 / 100.0% | 98.3% | 1.7% | 6,229 | 43,097 | 4,582 | Codex CLI · low effort | 0 |
| 5 | `copilot:mai-code-2-flash (low)` | 96.7% | 93.3 / 96.0 / 100.0% | 95.3 / 100.0 / 100.0% | 96.7% | 3.3% | 5,042 | 6,572 | 4,582 | Copilot · 922k ctx · flash tier | 0 |
| 6 | `copilot:gpt-5.6-luna (low)` | 93.3% | 93.3 / 92.0 / 95.0% | 95.3 / 83.3 / 100.0% | 98.3% | 3.3% | 4,397 | 6,375 | 4,582 | Copilot · 200k ctx · low tier | 0 |
| 7 | `copilot:gpt-6-luna (low)` | 93.3% | 80.0 / 100.0 / 95.0% | 95.3 / 83.3 / 100.0% | 98.3% | 5.0% | 4,879 | 6,031 | 4,582 | Copilot · 272k ctx · low tier | 0 |
| 8 | `copilot:claude-haiku-5.5 (low)` | 91.7% | 86.7 / 92.0 / 95.0% | 90.7 / 91.7 / 100.0% | 95.0% | 5.0% | 3,972 | 5,500 | 4,582 | Copilot · 100k ctx · low tier | 0 |
| 9 | `copilot:claude-haiku-4.5` | 90.0% | 66.7 / 100.0 / 95.0% | 88.4 / 91.7 / 100.0% | 98.3% | 0.0% | 6,472 | 10,344 | 4,582 | Copilot · 128k ctx | 0 |

## Analysis & Default Selection

1. **Selected default:** **`copilot:gemini-helium` (`effort: "low"`)** (set in `protocol/conductor.blood` `ConductorConfig`).
   - Tied for **#1 accuracy (98.3%)** with perfect **100.0% M/L scale accuracy**, perfect **100.0% L2/L3 depth accuracy**, **100.0% ambiguity calibration**, and **0.0% false-wake rate**.
   - **Fastest model overall** at **3,712 ms P50 / 4,771 ms P95** — 35% lower P50 than `agy:Gemini Neon (Low)` (5,770 ms) and `codex:gpt-6.2-sol` (5,725 ms), and 9–10× better tail latency (P95) than Codex (`43–49 s`).
   - Zero external CLI dependency: runs directly via the built-in Copilot driver and supports hot-swapping anytime via `--conductor <driver:model>` or `/conductor <driver:model>`.
2. **Strong runner-ups:**
   - `agy:Gemini Neon (Low)` matched 98.3% / 100% amb / 0% false-wake with tight P95 (7.3 s) — best non-Copilot option if you run on Antigravity.
   - `copilot:mai-code-2-flash (low)` reached 96.7% (100% on L and L2/L3) and is a solid Copilot fallback.
   - `codex:gpt-6.2-sol (medium)` matched 98.3% / 100% amb / 0% false-wake but showed severe P95 tail latency (49.3 s), making it less ideal for interactive Omni-Convo routing.
3. **Operational note from benchmarking:** Running `bloodcode -p` with `cwd=/tmp` caused ~58 s startup delays versus `~3.8–5.7 s` in a clean empty directory; the eval harness isolates invocations in a fresh temp directory with `stdin=DEVNULL` and `--max-turns 1`.
4. **Reproducing:**
   ```sh
   python3 evals/conductor_eval.py --bloodcode-bin ./build/bloodcode --workers 6 --out evals/results.json
   ```
