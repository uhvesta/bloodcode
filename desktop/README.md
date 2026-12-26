# The desktop window

The Blood version of `crates/desktop`. It is drawn by our own `boxes` and Blood's `ui` instead of gpui, and is otherwise the same: every text, key, file and picture.

## Three packages

| Package | |
|---|---|
| `desktop` | What the window is at, what happens to it, and its pages in `boxes`. It has no window, no clock, no file and no thread, so everything in it is tested as plain values, and `blood test desktop` needs no C compiler. In `desktop/scene` is the server that answers from a script, with the days of work that the tests go through. |
| `scenes` | Goes through the same days and writes a picture wherever they ask for one, to hold against those of the Rust app. |
| `window` | The program `cheaphand-desktop`: opens the window by `easel` and `ui.app`, does what `desktop` asks for, and tells it what comes back. |

## State and drawing

As in the Rust app, and by the same library, `tca`:

- `Desk` holds all there is to know, an `Action` is something that happened, and `reduce(mut d, action, mut fx)` changes the one by the other.
- What is to be done outside is a `Request`, a plain value. In Rust it is a future that the reducer makes. Where that future had an answer, the request has a `Then`, which says what becomes of it: `then.said(answer)` gives the next `Action`, or a further `Request`. So a reducer can't reach anything, and a test sees everything that it asked for.
- What Rust's reducer asks of the computer at once comes otherwise: the time stands in `d.now`, which whoever has the clock sets before each `send`, and the earlier messages of a folder, the drafts and the answer of the GitHub Copilot app come by an action of their own.
- `Desk` never knows how it is drawn. What only the drawing knows is in `Sight`: the fields one writes in, how far each part is scrolled, where the keys are, what is marked, and what was laid out before.
- `Shell` holds the two and the page together, and is what somebody embeds. Its files draw a part each, as `fn part(mut p: Page, d: Desk, mut v: Sight)`: they read the state, may keep something in `Sight`, and write boxes into the page.

```
window ──hear(boxes.Heard)──► Shell ──Action──► Desk ──Request──► window (client.Fleet, files, clipboard)
   ▲                            │ draw                                      │
   └────── boxes.Frame ─────────┘ ◄──────────────── Action ─────────────────┘
```

### What a click does

A click on a box gives an `Act`, a value that was put there when the box was drawn: `p.on_click(v.does(.Fold(key)))`. Most are `.Send(Action)`. The others are what Rust does in a closure on the view alone: put the keys somewhere, open a page in the browser, go to the end of a conversation. `Shell.did` is the one place that carries them out.

`v.does(it)` is `Shell::does` of Rust: the same thing is done to the session in view, or to the conversation beside it when that is being drawn.

### Where the keys are

gpui has a focus handle for each thing. Here `v.at` is a `Seat`: one of the fields, a list, the tree, the terminal, a box that Tab stops at, by its name, or nothing. A box that Tab stops at says so by `v.reach(mut p, name)` right after it is begun, which draws the ring too; their order in the page is the order for Tab.

What a key does stands in one table, `bindings` in `shell/binds.blood`, with the words that gpui's have: the key, the `Command`, and where it holds, such as `Composer > Input`. `v.contexts(d)` says where the keys are in the same words. The innermost place wins, then the later line. A command that says `false` leaves the key to the field.

### What keeps it quick

- What the servers told is taken in as it comes, but the rows follow once for each picture (`Shell.catch_up`).
- `Shell.scrolls()` says whether something moves by itself, such as a mark that is drawn past the edge. Only then does the window come back every 16 ms.
- `chat_in(d, beside)` gives a look at a conversation. `d.in_view().chat` in a `let` copies all of it.

### Text

- A field is a `boxes.Field`, kept in `Sight`. When the state wants another text in it, a number changes (`refill`, `puts`), and `Shell.keep_step` puts it there.
- Whatever can be marked is a text with `p.reads()`, in the order in which it is written down. Marking and copying in `shell/copying.blood` go by that: `Sight.texts_at` says which text is whose, `Page.before` what goes before a line when it is copied.
- A long text or a file that was pasted is a `boxes.Token` of the field, a pill of one piece.
- What lies under a box with `blocks` and a colour that is seen through is drawn anew in the mixed colours: `ui` can't lay a colour over text.
- Markdown is laid out by `prose.blood`, as gpui-base's `TextView` does it with our style.
- A conversation is a `Scroller` of rows in `shell/rows.blood`: it measures only those that show, keeps their heights until they change, and stays at the end while it is there.

## From outside

| | |
|---|---|
| The servers | `client.Fleet`, whose mail is the window's own `rt.Mail<Mailed>`. A `Request.Call` becomes `fleet.ask(..)`, and the window keeps its `Then` under the number until the `Heard.Answer` comes. `Heard.Told` becomes `Action.Link` for this machine's server and `Action.Far` for the others. |
| Conversations | `view.Chat`. What a chat wants comes out of `chat.effects()` and becomes requests or actions in `Desk.carry_out`. |
| Terminals | They run on the server, which has the `pkg/pty`: `shell.open`, `shell.write`, `shell.size`, `shell.close`, and `Event.Shell` with what they write. So they outlive the window by themselves, for which ycode has its `hold`. Here `Screen` reads what comes with `pkg/vt`, which also puts lines together again when the size changes, and `boxes.Page.grid` draws it. |
| A review | `review.Piece`, fed by `parts.blood`: Rust answers it by HTTP in memory, here each `review.Request` is answered with a `review.Action`. |

### What of macOS is used

| | |
|---|---|
| The menu bar | Blood's `ui` can't set one yet: it has menus only for the tray. Every item of the Rust app's bar has its key here already. |
| Notifications, and a press on one | `ui.desktop`: `notify`, `poll_notification_click`. The identifier is the number of the conversation. |
| The folder panel | `ui.desktop.open_files` with `directories` |
| A picture on the clipboard, and copied files | `ui.desktop.clipboard_read_png`, `clipboard_read_files`. Text goes by `ui.engine.host_clipboard_read` and `_write`. On Linux `term.clipboard` asks `wl-paste` or `xclip`. |
| A picture in the page | `boxes.Page.picture` names its file, a `Wish.Picture` has the window read it by Blood's `image`, `Easel.keep_picture` gives it to `ui`, and `Shell.pictured` says how large it is |
| Pages in the browser, a file in its folder | `ui.desktop.open_url`, which takes nothing but pages, and `reveal_file` |
| Files let go of over the window | The capability `file_drop` of `ui` is there by name only: nothing comes of it yet |
| The badge | `ui.desktop.set_dock_badge`. The Rust app has none, and so nor does this one. |

On Linux `ui.desktop` can do none of it.

## Which file is which

A file of `src/` has the same name here, and so has one of `src/shell/`. Tests at the end of a Rust file are in `NAME_tests.blood` beside it. Those in `tests/` are in `desktop/scene`: `tests/flow.rs` is `scene/flow.blood`, a function that goes through the day, checks what it finds and asks for pictures, and `scene/flow_tests.blood`, which runs it.

| Rust | Here | |
|---|---|---|
| `world.rs` | `world.blood` | `Request` and `Then` in place of the two traits |
| `main.rs`, `live.rs` | `window/main.blood`, `window/live.blood` | |
| `start.rs` | `start/start.blood` | in `desktop`, so that its tests need no C compiler |
| `look.rs` | `look.blood`, and `boxes/fonts` | |
| `parts.rs`, `shell/parts.rs` | `parts.blood`, `shell/parts.blood` | |
| `marks.rs`, `shell/copying.rs` | `shell/copying.blood` | `boxes` has most of it |
| `desk.rs` | `desk.blood`, `act.blood`, `doing.blood`, `link.blood`, `json.blood` | the state; what changes it; what is done to a conversation; what comes from the servers; reading answers |
| `shell.rs` | `shell.blood`, `sight.blood`, `shell/hands.blood`, `shell/bits.blood` | the window; what only the drawing knows; what the keys do; small things that stand in several places |
| (gpui-base's text views) | `prose.blood` | |
| (gpui's list) | `shell/rows.blood` | |
| (gpui's key bindings) | `shell/binds.blood` | |
| `tests/scene/mod.rs` | `scene/scene.blood` | |
| `tests/speed.rs` | `scene/speed.blood` | run by `scenes --speed`; the one that needs no clock is a test |
| | `scene/rest.blood` | keys and boxes that the Rust app has no tests for |

## What is left

All files of `crates/desktop` are here, and all of its tests. What isn't:

- **Files let go of over the window.** `Shell.dropped_files` does what follows for the message box; `shell/panel.blood` and `shell/aim.blood` say with `TODO(port)` where they are attached. `ui` tells of none.
- **The menu bar of a Mac.** `ui` puts up its own and takes no items.
- **Where the window stood.** Its size is kept; `ui` neither says nor takes its place.
- **Names for a screen reader.** `boxes` knows the names of all that can be pressed, but `easel` hands `ui` one picture.
- `window` has been tried on Linux by hand, and not yet on a Mac.

## Pictures

```
BLOOD_CC=$PWD/scripts/cc blood build scenes -o /tmp/scenes
/tmp/scenes /tmp/shots [NAME..]
scripts/shots.py /tmp/shots PATH/TO/CheapHand/crates/desktop/tests/pictures
```

`shots.py` says for each picture how many of its points differ, and with `--out DIR` puts the two side by side with what differs marked. Where text stands there is always some: HarfBuzz and the renderer of gpui round the edges of letters otherwise. The 229 pictures differ in 1.9 % of their points on the average, and small windows with much text in up to 4.4 %.

## How quick it is

```
BLOOD_CC=$PWD/scripts/cc blood build scenes --release -o /tmp/scenes
/tmp/scenes --speed [session] [answer] [sessions] [diff] [paste] [page] [tree]
```

It has the numbers of `tests/speed.rs` with its limits, and ends with 1 where one is over.


## In the desktop app

What it shows and does is the same as in the terminal, with the sessions as a tree at the left and, in a panel that Ctrl-Shift-I opens, what you keep about a session at the right. Under the title stands the folder that the session works in: a click copies its path, opens it or picks another. On a Mac it is Cmd in place of Ctrl, but for Ctrl-Tab and the terminal.

| Keys | What they do |
| --- | --- |
| **In the message box** |  |
| Enter | Sends; Shift-Enter starts a line, Ctrl-Enter sends once the turn is over |
| Esc | Stops the turn, or closes what you opened, or goes back to the list that this one was opened from; twice it goes back to an earlier message. The first line of what is open stays at the top while you scroll in it. A click anywhere in it closes it too, and a drag marks text |
| Up, Ctrl-R | Takes back what waits, then earlier messages, one by one; or searches them |
| Alt-M | Sends what is typed and what waits right now, without waiting for the turn (Option-M on a Mac) |
| Shift-Tab, Ctrl-Shift-P | Chat, plan or autopilot; what runs without asking |
| Ctrl-Shift-M | The model |
| Ctrl-F | Finds words in the conversation |
| PageUp, PageDown | Scroll; Ctrl-Home and Ctrl-End go to the first line and the last |
| Ctrl-Shift-B | Puts the command that runs into the background |
| 1, 2, 3 | Answer a question, and so do Up, Down and Enter. Tab adds words, Left and Right say for how long it holds |
| Tab, Space, Ctrl-D | Where the agent asks you something: the next question, with Shift-Tab back; ticks an answer; declines. Escape cancels |
| Left, Right, Tab | In the list of models: how hard it thinks, and how much context it gets |
| **Around** |  |
| Ctrl-K | Goes to a session, a review, a command or a setting |
| Ctrl-N, Ctrl-O | A new session, or one in another folder |
| Ctrl-Tab, Ctrl-Shift-Tab | The next session and the one before |
| Ctrl-Alt-Down, Ctrl-Alt-Up | The next line at the left and the one before: sessions, and the reviews, sub-agents and chats under them |
| Ctrl-Alt-Left | Back to where you were, and there again |
| Tab | Goes to what can be opened or pressed, Up and Down from block to block, Enter opens, Esc goes back |
| Ctrl-0 | To the tree of sessions: arrows move and fold, Enter opens, N makes one under it, F2 renames, A archives, Delete deletes, Space shows all that can be done. With an intent, R is ready and D draft, and Alt with the arrows moves it |
| Ctrl-B, Ctrl-Shift-I | Show or hide the sessions, and the panel of this one |
| Ctrl-Shift-X, Ctrl-, | The archive, and the settings |
| Ctrl +, Ctrl - | Everything larger, or smaller |
| Ctrl-W, Ctrl-Q | Close the window, and leave |
| **Beside the conversation** |  |
| Ctrl-Shift-R | All changes of the checkout |
| F12 or Ctrl-click, Alt-F12, Alt-Left | In code: where a name is defined, the same without leaving the line, and back |
| Ctrl-Shift-Enter | Sends your comments on the changes |
| Ctrl-Shift-E | What the agent writes, as it writes it |
| Ctrl-Shift-A | The sub-agents; Ctrl-[ and Ctrl-] go from one to the next |
| Ctrl-<code>&#96;</code> | A terminal in the session's folder. In there, keys without Shift are for what runs in it, but for this one and Ctrl-Tab |
| Ctrl-Shift-U | Marks the session as unread |

On the page with the settings the arrows go from one to the next, Left and Right through what there is to pick, Enter takes it, and PageUp and PageDown scroll; what you type goes to the box at its top, which looks through all of them. `/help` shows all this in the window.
