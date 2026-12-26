# How the Rust app becomes the Blood app

The reference is [CheapHand](https://github.com/uhvesta/CheapHand) at commit `59e647d`. The Blood version does the same, to the letter: every text, key, setting, file on the disk and line on the wire. Whoever knows one of them finds their way in the other, so files, types and functions keep their names.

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
| `server` | `server` | |
| `client` | `client` | |
| `view` | `view` | |
| `tui` | `term` | Blood has a package `tui` |
| `cli` | `cli` | the program `cheaphand` |
| `testkit` | `testkit` | |
| `desktop`, and what it uses of review-base | `desktop`, `review` | |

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

## Work in progress

One package, one worker, one branch. Push small, finished pieces to `main`, rebased, with `blood check` and the tests of what changed passing. [parity.md](parity.md) says what was compared with the Rust app by running both.
