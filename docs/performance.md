# Speed and size

What a user waits for, and the most it may take. The tests check these limits, which are those of the Rust app, with the real Copilot runtime; CI allows more time where its machines are slow. All numbers here come from this program, built with `--release`, on a Linux machine with 4 cores that had other work. How it does beside the Rust app is in [parity.md](parity.md).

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
| The server's own memory while they rest | 45 MB | 23.9 MB |

The limits are in the tests, which also write down what they measured:

```sh
CHEAPHAND_TEST_NUMBERS=numbers.txt blood test cli/speed_tests.blood cli/many_tests.blood
blood test term/quick_tests.blood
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
