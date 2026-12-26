# How the Rust app becomes the Blood app

The reference is [CheapHand](https://github.com/uhvesta/CheapHand) at commit `95e387d`. The Blood version does the same, to the letter: every text, key, setting, file on the disk and line on the wire. Whoever knows one of them finds their way in the other, so files, types and functions keep their names.

## Where things go

| Crate | Package and namespace | |
|---|---|---|
| (serde) | `serde` | `@derive(serde.Json)` |
| (tokio) | `rt` | threads, mail, deadlines |
| `text` | `text` | |
| `protocol` | `protocol` | |
| (copilot-sdk) | `copilot` | what of the SDK is used |
| `core` | `agent` | Blood has a package `core` |
| `names` | `names` | |
| (rb-names) | `names.code` | what a name in Go, Python, Rust, TypeScript and JavaScript is |
| (tree-sitter) | `trees` | the same grammars, whose tables `scripts/grammars.py` packs |
| `server` | `server` | |
| `client` | `client` | |
| `view` | `view` | |
| `tui` | `term` | Blood has a package `tui` |
| `cli` | `cli` | the program `cheaphand` |
| `testkit` | `testkit` | |
| (gpui) | `boxes` | layout, text and clicks as plain values, without a window |
| (gpui) | `easel` | draws that by Blood's `ui`, and hears its input |
| (gpui) | `mac` | what a Mac has and `ui` doesn't: the menu bar, files let go of over the window, where it stands, names for a screen reader. Empty on Linux |
| (review-base-app, knowledge-base-app) | `review` | the page with a pull request and the editor, see [its notes](../review/README.md) |
| | `pictures` | pictures of the pages without a display, to hold against those of the Rust app |
| `desktop` | `desktop` | |

`crates/core/src/shell/parse.rs` is `agent/shell/parse.blood`. A package has one namespace for what others use, `agent`, and a file whose private names would clash with another's has one of its own below it, such as `agent.shell.parse`. Tests stand in `parse_tests.blood` beside it, with the names of the Rust tests as their titles, in words: `a_file_comes_in` is `test "a file comes in"`.

## The same, not the like

- Port the Rust tests of a file with it, all of them, and make them pass. A test that can't be ported is named in the commit, with the reason. Golden files (`screens.txt`, `commands.txt`) are taken as they are.
- Texts for the user and the model are copied, not written anew. So are the comments, where they still hold.
- Port everything. If something has to wait for another package, leave a line `// TODO(port): what` and say so in the commit. `grep -rn 'TODO(port)'` has to be empty at the end.
- A bug in the Rust app is ported too, and written down in [differences.md](differences.md). So is what Blood makes different.
- Write Blood as its guide says (`blood guide language`, `ownership`, `traps`, `std`), not Rust with other brackets.

## How Rust becomes Blood

| Rust | Blood |
|---|---|
| `Result<T, E>`, `?`, `thiserror` | `fails { E }`, `?`; the error is an enum or struct with a function `text(e) -> str` for its words |
| `Option` | `Option`, `let .Some(x) = o else { .. }` |
| `String`, `&str`, `PathBuf` | `str`; paths are `str` too, by `std.path` |
| `Vec`, `HashMap`, `BTreeMap` | `Vec`, `Map` (keeps the order in which things came), a sorted `Vec` or `std.OrderedMap` where the order counts |
| `serde_json::Value` | `std.json.Value`, which keeps the order of keys |
| `#[derive(Serialize, Deserialize)]` | `@derive(serde.Json)`, see below |
| `std::fs`, `std::process`, time, randomness | the services `std.sys.Fs`, `Process`, `Clock`, `Random`, in `needs { .. }`. Tests use the real ones with `std.r#test.TempDir`, or `MemFs` |
| the environment | `agent.Env`, passed as a value. Nothing but `main` reads the real one |
| a task with an `mpsc` channel | an actor: a thread with an `rt.Mail`, see `rt/rt.blood` |
| `tokio::spawn` for some work | a thread kept by an `rt.Crew`, which sends its result to the actor's mail |
| `oneshot`, `Arc<Mutex<..>>` | a message to whoever owns it. `Shared.new_mutex` only where a message won't do |
| `timeout`, `sleep`, `select!` | the deadline of `Mail.next` |
| `Drop` | an explicit function that takes `move`, and a `linear struct` where forgetting it would hurt |
| `unwrap`, `expect` | a failure that says what is wrong. A trap ends the whole program, with every session in it |

Traps are the thing to look out for: `v[i]`, `a - b` on `u64`, `s[a..b]` inside a character. The Rust app has `get`, `saturating_sub` and `floor_char_boundary` in such places, and so has this one.

### JSON

```blood
@derive(serde.Json, Eq, Show) @serde.Json(tag: "event")
pub enum Event {
    Busy
    Error { @serde.Json(required: true) text: str, @serde.Json(skip: true) way: Way }
}
```

A field that is missing has its default unless it is `required` (in Rust: one without `#[serde(default)]` that isn't an `Option`). `skip` is `skip_serializing_if`. Variants are in snake case by themselves; `rename`, `alias: "a|b"`, `flatten`, `strict` (`deny_unknown_fields`) and `default` (of a variant) are there too.

## The runtime

`copilot` stands in for the crate copilot-sdk, with what this app needs of it. It needs no `async`:

```
engine's thread ── rt.Mail<M> ◄── events, questions, answers ── Link.run, one thread per runtime ◄──► the process
       └── copilot.Client<M>: ask, open, answer_tool ──────────────────────────────►┘
```

- `Link.run` is the only one that reads and writes the pipes. It waits for both the pipe and the messages of others at once (`std.sync.wait_any`), and writes without waiting. So nobody is ever held up by a runtime that doesn't read, and none of its threads outlives the process.
- `M` is the engine's own message type. It says by the trait `copilot.Hears` how a `copilot.Heard` becomes one of its messages, and so events, questions, answers and the end of the runtime are in one queue, in the order in which the runtime told them. In Rust they are in three, and the engine has to match them: a question comes right before the event that tells of it here, and an answer after all that was said before it.
- `client.join(mail.sink())` gives a port. `client.ask(port, method, params)` gives the number under which its `Heard.Answer` comes. `client.open(port, options, resume, needs)` does the same for a session, whose events come right after that answer. `client.call(..)` and `client.open_now(..)` wait instead, and are for threads that may.
- A question is answered with its `Ask`, by `client.answer_tool`, `answer_permit` or `answer_form`, or by `agent.dismiss` where nobody will.
- `Heard.Over` is the last that comes, however the runtime ended. Calls that had no answer have failed by then.
- `agent.Runtime` is one with its temporary folder and its thread, `agent.Runtimes` are those that sessions share, and an `agent.Lease` is a place on one. They are linear: the compiler sees to it that each place is left.

### MCP servers

The runtime starts MCP servers in the session that has them, one after another, and one that never answers holds up the rest. So each server has a session of its own on the runtime, which says nothing to a model:

```
engines ── agent.serving.Order ──► the Keeper, one thread for all ◄── events, questions, answers ── the runtimes
   ▲                                   │
   └── Said.Server, Served, Serves ────┘
```

- The [Keeper](../agent/serving/keeper.blood) is an actor that never waits. For every question to a runtime it notes what the answer is for, and goes on with something else. In Rust each call and each server is a task that waits.
- A server has a queue of its own for what must not happen at once: start, look, sign in, end. Only those for the same server wait for each other.
- `Common.shared` is what all sessions of a program have of it. The thread begins with the first order, and ends with the last session that has a share.
- A server that several sessions share ends with the last of them, one that runs on use with the session that used it. While that session rests, the server stays, and with it the runtime that it is on.
- The model has one tool, `mcp`, or all tools of the servers as they are where `mcp_listed` says so (`agent/toolset.blood`). What a server has is kept on the disk (`agent/served.blood`), so most sessions know it without starting anything.

## Work in progress

One package, one worker, one branch. Push small, finished pieces to `main`, rebased, with `blood check` and the tests of what changed passing. [checklist.md](checklist.md) has everything that there is to port, with what is done: whoever finishes something sets its marks there. [parity.md](parity.md) says what was compared with the Rust app by running both.
