# The desktop window

It is drawn by our own `boxes` and Blood's `ui`. It began as the Blood version of `crates/desktop`, whose reviews, message box, terminal and keys it still has. The frame around them is its own: one sidebar, one bar at the top, and one page at a time.

## The window

`Sight.one_frame` in `shell/one_frame.blood` draws all of it, and there is no other. `d.one.nav` says which page shows:

| | |
|---|---|
| `shell/one_side.blood` | The sidebar: the pages, the tickets that agents work on, and the chats. Its lines are `Desk.chat_rows` in `listed.blood`, a flat list that the keys go through as well |
| `shell/one_top.blood` | The bar at the top: the title, the folder, what can be done, and how many agents work |
| `shell/one_needs.blood` | All that needs its user |
| `shell/one_tickets.blood`, `shell/one_ticket.blood`, `shell/one_talk.blood` | The tickets, the page of one, and the chat of its agent |
| `shell/side.blood` | What the sidebar and the list of reviews share |

Chats don't nest and can't be dragged: they stand by when they were used. What the server keeps of their order (`session.place`) is for the terminal.

## Its packages

| Package | |
|---|---|
| `desktop` | What the window is at, what happens to it, and its pages in `boxes`. It has no window, no clock, no file and no thread, so everything in it is tested as plain values, and `blood test desktop` needs no C compiler. In `desktop/scene` is the server that answers from a script, with the days of work that the tests go through. |
| `scenes` | Goes through the same days and writes a picture wherever they ask for one, to hold against those of the Rust app. |
| `mac` | What a Mac has and `ui` doesn't: see [below](#what-of-macos-is-used). |
| `bus` | D-Bus, as far as the window needs it on Linux: see [below](#what-of-linux-is-used). It gets bytes and gives bytes, so all of it is tested without a desktop. |
| `window` | The program `bloodcode-desktop`: opens the window by `easel` and `ui.app`, does what `desktop` asks for, and tells it what comes back. |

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

`v.does(it)` is `Shell::does` of Rust: the same thing is done to the chat in view, or to the conversation beside it when that is being drawn.

### Where the keys are

gpui has a focus handle for each thing. Here `v.at` is a `Seat`: one of the fields, a list, the terminal, a box that Tab stops at, by its name, or nothing. A box that Tab stops at says so by `v.reach(mut p, name)` right after it is begun, which draws the ring too; their order in the page is the order for Tab.

What can be done in the window stands in one table, `Desk.says` in `deeds.blood`: what a `Command` is called, the words that people look for it with, whether it can be done now, and the `Action` that does it. The menu bar, the small menu of the right button (`shell/menu.blood`) and the box that Ctrl-K opens all take it from there. A test finds everything of it in the menu bar.

What a key does stands in one table, `bindings` in `shell/binds.blood`, with the words that gpui's have: the key, the `Command`, and where it holds, such as `Composer > Input`. `v.contexts(d)` says where the keys are in the same words. The innermost place wins, then the later line. A command that says `false` leaves the key to the field.

### Notes of buttons

A button that is only a picture says what it does once the pointer rests on it: `v.tells(mut p, "Hide the sessions", .ToggleSessions)` right after its `on_click`, or `p.note(says, keys)` in the pages of `review`. The key comes from the table, so it is written down once. `boxes/note.blood` knows when a note is due, where it goes and how it is drawn, also for a button in the page with a review, and a screen reader calls the button by the same words. `Shell.unsaid` finds buttons without one, and every scene that is played fails by it.

### What stands beside the chat

`Desk.right()` in `right.blood` is the one place that says what stands there, and `Desk.makes_way` closes what is in the way of something new. `Sight.rooms(d)` in `shell/room.blood` is the one place that says how wide the list, the middle and that are, and what a narrow window does. Whatever it is begins with `v.right_begins(..)`, so all have the same head. A width that somebody dragged is in the file with the drafts, by `Region`.

### What an agent did

`Chat.lines` in `view/gathered.blood` says which steps share a line and what is open, for this window and for the terminal. What opens has a number: an entry its key, the line over steps `view.over(key)`, and a file on a card `view.file_of(key, n)`. `Chat.turn_fold` takes any of them. The card of the turn at work is `view.EDITS`, the last row of a `Pane` while there is one.

### What keeps it quick

- What the servers told is taken in as it comes, but the rows follow once for each picture (`Shell.catch_up`).
- `Shell.scrolls()` says whether something moves by itself, such as a mark that is drawn past the edge. Only then does the window come back every 16 ms.
- `chat_in(d, beside)` gives a look at a conversation. `d.in_view().chat` in a `let` copies all of it.

### Places and sizes

gpui puts every box on a whole dot of the screen, and `boxes` does the same, by `Page.dots` and `Page.zoom`. Lengths grow with `text_size`, but for those that gpui-base counts in `rem`: they are written `R + n` here, with `R` for `boxes.REM`.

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
| The menu bar | `ui` sets one of its own and takes no items, so `mac` puts another in its place: `Shell.menu_bar` says what stands in it, how that is called now and whether it can be done, all of it from `deeds.blood`. A key goes to the window first, as in gpui; the bar shows it. What the system does by itself, such as `hide:`, goes by the bar's own keys. |
| Notifications, and a press on one | `ui.desktop`: `notify`, `poll_notification_click`. The identifier is the number of the conversation. |
| The folder panel | `ui.desktop.open_files` with `directories` |
| A picture on the clipboard, and copied files | `ui.desktop.clipboard_read_png`, `clipboard_read_files`. Text goes by `ui.engine.host_clipboard_read` and `_write`. On Linux `term.clipboard` asks `wl-paste` or `xclip`. |
| A picture in the page | `boxes.Page.picture` names its file, a `Wish.Picture` has the window read it by Blood's `image`, `Easel.keep_picture` gives it to `ui`, and `Shell.pictured` says how large it is |
| Pages in the browser, a file in its folder | `ui.desktop.open_url`, which takes nothing but pages, and `reveal_file` |
| Files let go of over the window | `mac`, since the capability `file_drop` of `ui` is there by name only. `Shell.files_over`, `files_away` and `files_dropped`. |
| The window's place | `mac` says where it stands, and whether it fills a screen; `WindowSpec` of `ui` takes the place at the start |
| Light or dark, and when that changes | `mac` |
| What stands in the window, for a screen reader | `Shell.aloud` reads the page: its texts, buttons, fields and boxes, each with its name. `mac` gives them to VoiceOver, and only once something asks. A press by it comes back as `Shell.press_aloud`. |
| Input methods, and the pointer's shape | `ui` has both, on Linux too: `set_ime_cursor` where `Shell.writes_at` says, and `set_cursor` with what `Shell.pointer` says. `mac` keeps the letters with Option from an input method while they mean something here (`option_letters`). |
| The badge | `ui.desktop.set_dock_badge`. The Rust app has none, and so nor does this one. |

`mac` is one file of Objective-C, `mac/csrc/mac.m`, and a service in Blood, `mac.Sys`, that asks it. It gives the view and the window of `ui` the methods that they lack and what happens there waits in a list that the window goes through at each of its steps. On Linux the package has nothing in it: `mac.Sys` says nothing, and no C is compiled.

### What of Linux is used

`ui.desktop` can do none of that on Linux, so `window/bus.blood` asks the desktop by D-Bus. The window sends and reads at each of its steps, and waits for nobody. Without a bus, what is in brackets stands in.

| | |
|---|---|
| Notices, and a press on one | `org.freedesktop.Notifications` (nothing) |
| The folder dialog | `org.freedesktop.portal.FileChooser` (the box for a path) |
| Light or dark, and when that changes | `org.freedesktop.portal.Settings` (`gsettings`, each time the window comes to the front) |
| A file in its folder | `org.freedesktop.FileManager1` (its folder, by `xdg-open`) |
| Pages in the browser | `xdg-open` |
| Copied files and pictures | `term.clipboard` |
| To the front, when `/app` in a terminal or a notice asks for it | `window/csrc/front.c`, on X11. On Wayland no program may do that by itself. |

The workflow `app` builds Bloodcode.app on a runner by `scripts/mac-app.sh`, goes through its window by `scripts/mac/try.sh` (keys, the menus, files let go of, the pointer, a terminal, a review, its place, as the Finder opens it), and keeps the app and the pictures.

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
| (gpui-base's scroll bars) | `shell/bar.blood` | |
| `tests/scene/mod.rs` | `scene/scene.blood` | |
| `tests/speed.rs` | `scene/speed.blood` | run by `scenes --speed`; the one that needs no clock is a test |
| | `scene/rest.blood` | keys and boxes that the Rust app has no tests for |
| | `pulls.blood`, `shell/pulls.blood`, `shell/pullbar.blood`, `shell/sheet.blood`, `scene/prs.blood` | pull requests without a chat, which is ours alone: those that each machine knows, the page of one and what is done with it; its line in every list; the bar over a page of changes; what is asked before one lands or is published. The words come from `view/pulls.blood` |
| | `pages.blood`, `shell/leaf.blood`, `shell/card.blood`, `scene/page.blood` | the page of an intent, which is ours alone: what is done to it, how it stands beside the chat, the card that offers one, and the days with them. What a passage is and what the card says comes from `view/pages.blood` and `view/passages.blood`, which the terminal goes by too |

## What is left

All files of `crates/desktop` are here, and all of its tests. What isn't:

- **On Linux, files let go of over the window, and names for a screen reader.** `ui` reads what is dropped on Wayland but tells nobody, and on X11 it doesn't take part at all; for the names there would have to be AT-SPI by D-Bus. Files can be pasted there. The place of the window is kept on X11; Wayland tells no program where it stands.

## Pictures

```
BLOOD_CC=$PWD/scripts/cc blood build scenes -o /tmp/scenes
/tmp/scenes /tmp/shots [NAME..]
scripts/shots.py /tmp/shots PATH/TO/Bloodcode/crates/desktop/tests/pictures
```

`shots.py` says for each picture how many of its points differ, and with `--out DIR` puts the two side by side with what differs marked. Where text stands there is always some: HarfBuzz and the renderer of gpui round the edges of letters otherwise. The second number says how much is left once each point is the mean of those around it, which is where to look for a mistake of ours. [parity.md](../docs/parity.md#the-pages-of-the-desktop-app) has what the 232 came to.

## How quick it is

```
BLOOD_CC=$PWD/scripts/cc blood build scenes --release -o /tmp/scenes
/tmp/scenes --speed [session] [answer] [sessions] [diff] [paste] [page] [tree]
```

It has the numbers of `tests/speed.rs` with its limits, and ends with 1 where one is over.


## In the desktop app

Its keys are in [the README of all](../README.md#in-the-desktop-app), which a test holds against `keys.blood`.
