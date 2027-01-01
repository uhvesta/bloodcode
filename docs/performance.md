# Speed and size

What a user waits for, and the most it may take. The limits are those of the Rust app. No test holds the times and the memory to them: the tests count steps, allocations and runtimes on values, and `scripts/measure.py` measures the rest ([below](#beside-the-rust-app)). All numbers here come from this program, built with `--release`, on a Linux machine with 4 cores that had other work. How it does beside the Rust app is in [parity.md](parity.md).

| | At most | Measured |
|---|---|---|
| First picture, with the server running | 60 ms | 4.5 ms |
| The session takes messages | 1.5 s, without a sign-in to check | 0.04 s |
| Of one processor, the window while nothing goes on | 1% | 0% |
| What an idle window writes to the terminal | nothing | nothing |
| Opening a session of 3,000 turns again, until its end shows | 4 s | 0.64 to 0.96 s |

In a session of 1,000 turns a new turn is drawn in 0.1 ms and a letter in 0.14 ms. Everything is opened in 36 ms, and a file of 100,000 lines in 88 ms.

On a runner with macOS 15, the server of a session at work grew by 2.8 to 3.0 MB with each 50 turns up to the 320th, where it held 24 MB, and by less the longer it went on. It isn't what a session keeps: `malloc` had under 4 MB of it all the while. The rest must be what Blood's own store for small things has mapped, whose pages are 16 KB there and 4 KB here, where the same took 0.7 MB. Once the session rests, all of it goes back: 3.4 MB were left.

## Many sessions at once

Sessions share what they need. Up to 16 of them are on one process of the Copilot runtime, and a session in which nothing happens for a minute lets go of it. From then on it is a file on the disk, a thread that sleeps and a little memory in the server.

| 100 sessions in one folder | At most | Measured |
|---|---|---|
| Opening all of them at once | 6 s | 0.84 s |
| All at work at once, until the last is done | 44 s | 6.1 s |
| Memory of the server and all runtimes, while all are at work | 840 MB | 540 MB |
| Runtimes then | 8 | 7 |
| The server's own memory while they rest | 45 MB | 15.9 MB |

The tests count what the program does on values, which is the same on each machine: limits on steps and allocations, and how many runtimes a number of sessions gets.

```sh
blood test term/quick_tests.blood agent/core/many_stage_tests.blood agent/core/long_stage_tests.blood
```

## The prompt cache

What a request costs depends most on how much of it the provider still has. A session's requests all begin with the very words of the one before, also after it rested or was opened again. A new session or a sub-agent in the same folder begins with the same words too, down to the last paragraph, which has the path of its own context.

While tools work, [a tiny request](../README.md#keeping-the-cache-warm) keeps it. The program goes by these times, where the runtime says nothing else. They are what others have measured or said, and nothing that was measured with this program:

| Models | It stays | By |
|---|---|---|
| Claude | 5 minutes | [Measured in Copilot CLI](https://github.com/github/copilot-cli/issues/5220) in October 2026; the runtime says 5 minutes too, and may say an hour |
| GPT-5.6 and later | 30 minutes at least | [OpenAI](https://developers.openai.com/api/docs/guides/prompt-caching), December 2026, and the runtime |
| MAI | 30 minutes | [What the runtime said](https://github.com/microsoft/copilot-sdk/issues/2934) in November 2026 |
| Older GPT, Gemini, Grok, Kimi | Not known | |

Each time it is read it stays that long again. That such a request finds the cache with a real account isn't tested yet; if it doesn't, the first one is the last, and `/usage` shows what it cost.

## Beside the Rust app

`scripts/measure.py RUST OURS` takes both programs through one list of measurements, in turns and several times: Rust first, then ours, and the next time the other way round. Each measurement has a home, a project and a server of its own, the real Copilot runtime, and a scripted model in a process of its own that answers at once, or word by word where an answer is long. A small client on the socket opens the sessions and says things to them. The windows run in a pseudo-terminal whose screen the script keeps, so "until it shows" means that it stands there. Memory that is a program's own is what Linux calls anonymous, heap and stacks; "all" has the pages of the program as well. "Woken" is how often its threads began to run again by themselves. The servers have the environment that the front ends give them.

This run is of `fbcf778` beside the Rust app at `95e387d`, both release builds, on 2026-12-26, with 4 cores of an Intel Xeon at 2.10 GHz, 16 GB and Linux 6.18. **The machine was shared with other work** (a load of 5.9 at the start and 6.9 at the end), so times go up and down by half, and a difference of less than the spread says nothing. A run on a quiet machine is still to come. Each cell has the median of 5 and, in brackets, the least and the most.

| | | Rust app | Ours | Ours / Rust |
|---|---|---|---|---|
| `bloodcode --version` | ms | 2.51 (2.22–3.69) | 1.42 (1.30–1.61) | 0.57 |
| `bloodcode --help` | ms | 2.62 (2.32–3.71) | 1.55 (1.46–1.88) | 0.59 |
| the server, until its first answer | ms | 3.25 (2.85–4.16) | 2.62 (2.52–6.21) | 0.81 |
| `bloodcode sessions` with none | ms | 2.54 (2.28–3.97) | 1.83 (1.48–3.04) | 0.72 |
| server without a session, own | MB | 1.13 (1.12–1.15) | 0.55 (0.54–0.55) | 0.48 |
| server without a session, all | MB | 12.8 (12.6–13.0) | 11.6 (11.5–11.7) | 0.90 |
| the first session, until it is ready (starts a runtime) | ms | 56.0 (34.2–59.7) | 43.3 (36.5–50.4) | 0.77 |
| a second one | ms | 23.6 (18.1–32.7) | 21.0 (17.6–43.9) | 0.89 |
| a turn without a tool | ms | 16.0 (7.74–17.1) | 15.3 (8.85–18.2) | 0.96 |
| a turn with 20 commands that do nothing | ms | 408 (198–452) | 413 (239–460) | 1.01 |
| server with five sessions, own | MB | 3.35 (3.28–3.38) | 2.24 (2.18–2.29) | 0.67 |
| server with five sessions, all | MB | 22.7 (22.4–22.7) | 16.3 (16.1–16.3) | 0.72 |
| server at rest, of a processor | ms/s | 12.0 (10.0–14.0) | 8.00 (8.00–10.0) | 0.67 |
| server at rest, woken | a second | 79.0 (73.6–97.4) | 17.0 (15.2–18.4) | 0.22 |
| window, the first picture | ms | 7.23 (6.04–12.9) | 6.24 (5.98–7.58) | 0.86 |
| window, until messages are taken | ms | 42.3 (40.7–63.1) | 39.4 (38.3–43.1) | 0.93 |
| a key, until it shows | ms | 0.32 (0.19–0.38) | 0.35 (0.22–0.42) | 1.09 |
| an answer of 700 paragraphs, until its end shows | ms | 4398 (4200–5517) | 4370 (4281–5484) | 0.99 |
| the window's work for the answer | ms | 560 (490–630) | 610 (540–670) | 1.09 |
| the server's work for the answer | ms | 1070 (790–1250) | 780 (690–920) | 0.73 |
| what went to the terminal for it | KB | 96.2 (89.0–111) | 98.5 (93.7–113) | 1.02 |
| a paste of 1 MB, until it shows | ms | 43.4 (36.7–45.1) | 47.7 (42.7–64.5) | 1.10 |
| the window's work for the paste | ms | 30.0 (10.0–30.0) | 20.0 (20.0–40.0) | 0.67 |
| window after that, own | MB | 6.23 (6.02–6.31) | 5.09 (5.06–5.23) | 0.82 |
| window after that, all | MB | 20.0 (19.6–20.1) | 18.1 (18.1–18.2) | 0.91 |
| window at rest, woken | a second | 0.00 (0.00–0.00) | 0.00 (0.00–0.00) |  |
| 100,000 files, the list after an `@` | ms | 228 (204–337) | 199 (189–261) | 0.87 |
| a key after that `@` | ms | 5.83 (5.61–7.46) | 5.24 (5.04–7.78) | 0.90 |
| 100,000 files, the first command, with a copy of them | ms | 203 (197–213) | 199 (193–252) | 0.98 |
| a change of 100,000 lines for the review | ms | 1027 (973–1312) | 1029 (917–1255) | 1.00 |
| server after these changes, own | MB | 5.12 (4.99–5.18) | 1.24 (1.20–1.48) | 0.24 |
| a turn that changes 100,000 lines | ms | 310 (296–599) | 319 (281–450) | 1.03 |
| that change, until the client has it | ms | 174 (162–272) | 180 (168–233) | 1.03 |
| server after that change, own | MB | 1.82 (1.80–1.93) | 1.09 (1.09–1.10) | 0.60 |
| 100 sessions opened at once, all | ms | 650 (554–795) | 597 (499–1243) | 0.92 |
| a turn in each at once, all | ms | 425 (337–468) | 344 (332–808) | 0.81 |
| server with 100 sessions that rest, own | MB | 18.1 (17.9–18.8) | 16.1 (15.8–16.4) | 0.89 |
| server with 100 sessions that rest, all | MB | 37.4 (36.5–38.1) | 29.8 (29.7–30.3) | 0.80 |
| server with 100 sessions at rest, woken | a second | 1.00 (1.00–1.20) | 0.20 (0.20–0.20) | 0.20 |
| an answer of one that rested | ms | 37.6 (33.3–45.6) | 41.3 (30.5–69.0) | 1.10 |
| all 100 at work with three commands and a long answer | ms | 4977 (4505–5508) | 4473 (4210–8939) | 0.90 |
| the server's work for all that | ms | 2820 (2640–3210) | 2440 (2290–2620) | 0.87 |
| memory at most then, with all runtimes | MB | 465 (452–468) | 467 (456–473) | 1.00 |
| 100 opened again after the server was killed | ms | 928 (855–1028) | 1239 (865–1669) | 1.34 |
| server after 20 sessions had 12 rounds of work, own | MB | 12.7 (12.6–12.9) | 7.32 (7.15–8.68) | 0.58 |
| server after 20 sessions had 12 rounds of work, all | MB | 32.0 (31.9–32.4) | 21.4 (21.3–22.7) | 0.67 |
| a session of 3000 turns, until its end shows | ms | 532 (482–788) | 553 (450–698) | 1.04 |
| the server's work to open it | ms | 150 (130–190) | 120 (100–150) | 0.80 |
| server with that session, own | MB | 7.41 (7.30–8.01) | 4.43 (4.38–4.75) | 0.60 |
| server with that session, all | MB | 26.4 (26.1–27.0) | 18.1 (18.0–18.4) | 0.68 |
| window with it, own | MB | 7.97 (7.86–8.33) | 9.97 (9.76–11.2) | 1.25 |
| a second window on it | ms | 44.4 (41.1–62.1) | 29.1 (26.6–32.7) | 0.66 |
| server after the second window, own | MB | 9.63 (9.42–9.83) | 9.67 (9.43–10.2) | 1.00 |
| a list of 1,000 sessions, the first | ms | 23.5 (20.4–29.9) | 25.4 (21.0–47.2) | 1.08 |
| that list again | ms | 16.8 (14.4–23.6) | 20.6 (17.3–25.3) | 1.22 |
| `bloodcode sessions` with 1,000 | ms | 21.1 (19.7–31.5) | 17.1 (16.3–21.9) | 0.81 |
| words looked for in 1,000 sessions | ms | 15.4 (12.5–21.2) | 13.1 (11.7–17.6) | 0.85 |
| `-p hello`, from start to end | ms | 85.7 (68.3–191) | 92.2 (67.8–143) | 1.08 |
| `-p` with 20 commands that do nothing | ms | 352 (265–592) | 429 (274–569) | 1.22 |

What differs beyond the spread:

- Memory. The server's own is a quarter to nine tenths of what the Rust one has at the same moment, and the same after a second window on a very long session. Only a window on such a session has more here (10 MB against 8), since an entry of the conversation is larger.
- At rest nothing here looks at a clock: a thread that waits for a socket, a command or a runtime sleeps until that has something to say (`rt.wait_any`, `rt.Groups.end_of`).
- 100 sessions opened again after the server was killed took longer here in this table. Held against each other in turns without anything else between, five times, the Rust app took 798 to 1,326 ms and ours 841 to 1,119; with a longer record, three times, 1,091 to 1,514 and 1,037 to 1,404. Nearly all of it is the work of the Copilot runtimes, about 3 s of processor time, where the server has 0.4 s.
- A list of 1,000 sessions that was made before takes 4 ms longer here. `-p` with 20 commands took 0.08 s longer in the middle, within a spread of 0.3 s.

The server is started with `BLOOD_RT_NOCACHE=1`, which has Blood give small blocks straight to the C library. Without it a thread that ended keeps about 30 KB for a small thing that it left, and the server had 18.9 MB after the 12 rounds, and 8.8 with it, in a run of a build shortly before this one. It costs about a quarter more instructions, which are in the table.

Some of what is left is Blood's own (`0.0.25`), and `testkit/limits.blood` shows it with a few lines each:

- `std.sync.wait_any` with a descriptor and a channel looks once a second, whatever the deadline: 6 times in 5.5 s. `rt.wait_any` stands in for its `Poll` and wakes once.
- A channel never gives back the room of its longest queue, and has it twice: 20 MB after 10 MB went through at once, until it is released. So large things go through as a `Box`, and many events of one session as one `Vec`.
- `deflate_level` gives what it made smaller with room for half of what it was made from: 986 bytes in 500,064. We copy it.

## Blood `0.0.25`, `tca-blood-v2`, memory layout, and iteration speed

With Blood `0.0.25`, `tca-blood-v2` (`0.2.0`), event-driven `POLLOUT` non-blocking stdin pipe writes to the Copilot runtime (`rt.launch_io` + `rt.Pipes`, eliminating the old 2 ms pipe-full polling retry), boxed `view.Body.Call(Box<Call>)` (`view.Entry` shrunk by ~63%, from ~496 B to ~184 B per entry), boxed `protocol.Event.Permission(Box<PermissionAsk>)` with `@serde.Json(flatten: true)` (`protocol.Event` shrunk from ~160 B to ~136 B with identical wire JSON), deduplicated `Engine.on.env` + shared `Hub.env` across default-env `server.Live` sessions, zero-allocation `Entry.each_text`, and `centrifuge`-guided packing across hot state and layout structs (`view.Chat` -112 B, `agent.Core` -120 B, `desktop.Sight` -80 B, `review.State` -72 B, `server.Live` -48 B, `term.Planner` -40 B, `desktop.Desk` -32 B, `agent.Engine` -32 B + 1 fewer `Map`, `term.Screen` -24 B, `boxes.{Node,St,Span,Line}` -8 to -24 B each):

| Benchmark (`--release` on Linux) | Measured | Peak RSS / Memory |
|---|---|---|
| `bloodcode --version` / `--help` / `sessions` | 2.12 / 2.23 / 2.21 ms | — |
| Idle server (`BLOOD_RT_NOCACHE=1`, 2 threads) | — | **496 KiB** own (`RssAnon`), **9.24 MiB** total (`VmRSS`) |
| `term.bench_a_frame` (200×60 full redraw) | **0.19 ms** median (p95 0.22 ms) | **2.5 MiB** peak RSS |
| `term.bench_scroll_a_long_conversation` (2,000 entries) | **0.15 ms** median (p95 0.16 ms) | **6.5 MiB** peak RSS |
| `term.bench_lay_out_a_long_conversation` (2,000 entries) | **6.77 ms** median | **2.6 MiB** peak RSS |
| `term.bench_widths` (Unicode / CJK / ZWJ) | **81.3 ns/iter** | **1.4 MiB** peak RSS |
| Desktop `scenes --speed` (all 40/40 checks pass) | `1.28 ms` key / `0.95 ms` scroll / `1.30 ms` delta (10k entries); `0.18 ms` key (2k sessions); `110.5 ms` 60k-line diff; `55.3 ms` 20k-line review; `0.21 ms` tree key (3k sessions + 500 intents) | — |

### Dev & test iteration times (`scripts/test.py`)

On a Mac with Blood 0.0.30 and four jobs, next to how it was on Blood 0.0.25 (commit `5414a7a`):

| What | Before | Now |
|---|---|---|
| Nothing changed | 249 s | 3–8 s |
| A first run, nothing kept | 890 s | 297 s |
| After an edit in `server/intents/pages.blood` | 232 s | 13–16 s |
| After an edit in `agent/core/words.blood` | 322 s | 12–39 s |
| After an edit in `desktop/shell/rows.blood` | 274 s | 24–25 s |
| After an edit in `protocol/lay.blood`, which 2,840 tests reach | 239 s | 14–73 s, by function; once 276 s |

- Of 3,200 tests Blood keeps the results of 3,043: they touch nothing of the machine. The 98 in `scripts/real_tests.txt` hold what those play to the real machine, and 63 need the Copilot runtime.
- `scripts/fast_tests.py` refuses a new test that Blood can't keep, unless `docs/slow-tests.txt` or `scripts/real_tests.txt` says why.
- `scripts/honest.py` holds the recordings of Copilot and of the commands to the real runtime, in about a minute.
- The tests of a package run alone with `scripts/test.py view/`; `--fast` leaves out `blood check`.
