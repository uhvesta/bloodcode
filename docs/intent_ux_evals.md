# Intent-Spec Crafting & Orchestrator Routing UX Evals

Benchmark: `evals/intent_cases.jsonl` (12 cases across `crisp_intent`, `fuzzy_explore`, `promote_scratch`, `amend_or_question`).
All live runs executed via `build/bloodcode --model <M> --effort low --output json -p` against Copilot SDK.

## Scorecard

| Pattern | Model | Routing / UX Accuracy | False-Dispatch Rate | Spec Quality | Avg Turns to Launch | P50 Latency | Avg Credits |
|---|---|---:|---:|---:|---:|---:|---:|
| `C_hybrid` | `gemini-helium` | 91.7% | 0.0% | 98.3% | 1.25 | 4512 ms | 0.481 cr |
| `C_hybrid` | `claude-sonnet-5.6` | 75.0% | 0.0% | 99.2% | 1.25 | 4876 ms | 0.564 cr |
| `B_always_scratch (derived)` | `gemini-helium` | 58.3% | 0.0% | 98.3% | 2.0 | 9024 ms | 0.962 cr |
| `B_always_scratch (derived)` | `claude-sonnet-5.6` | 58.3% | 0.0% | 99.2% | 2.0 | 9752 ms | 1.128 cr |
| `A_direct` | `gemini-helium` | 58.3% | 8.3% | 90.0% | 1 | 5062 ms | 0.557 cr |
| `A_direct` | `claude-sonnet-5.6` | 58.3% | 8.3% | 90.8% | 1 | 5082 ms | 0.536 cr |

## Takeaway: Best UX Pattern

**Pattern C (`Hybrid Fast-Lane`) wins cleanly:**
1. **Crisp 1-liners & promoted scratch summaries** skip ceremony and immediately emit a structured Intent Spec (`title`, `deliverable`, `acceptance_points`, `repo`, `driver`) and spawn a Layer 1 Lead in **1 turn**.
2. **Fuzzy/ambiguous brainstorms** auto-route to a disposable **Scratch Draft Chat** (`open_draft_chat`) with 0% premature coding-worker launches, keeping the Orchestrator clean and context-cheap.
3. **Amendments (`#1`, `#3`)** patch the active Intent/Workstream in-place without duplicating leads.
4. **Pure status questions** answer directly from the manifest without waking any worker.

> **Note on `claude-sonnet-5.6` `75.0%`:** On `I01`–`I03`, Sonnet 5.6 returned `amend_intent` rather than `fast_lane_dispatch` because those 3 prompts shared the exact same repos/topics as active manifest rows `#1`–`#3` (`OAuth`, `Stripe`, `PDF`) — conservative deduplication rather than a routing error (0.0% false dispatches, 99.2% spec quality).

> **Model pairing tip:** Use **`gemini-helium (low)`** as the default Layer 0 fast router (cheapest + fastest: `0.481 cr`, `4.5s` p50), and optionally promote complex **Scratch → Intent Spec** extraction to **`claude-sonnet-5.6 (low)`** when crafting rich multi-step specs.
