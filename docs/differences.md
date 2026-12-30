# Where the two differ

What the Blood version does otherwise than the Rust one, and why. Bugs of the Rust app that were ported on purpose are here too.

## JSON

- A struct is only read from an object. serde also takes a list with the fields in their order, which nobody writes.
- Where a text has more than one fault, the Rust app names the one that comes first in it. Here a fault in the JSON itself is named before one in what it says. A key that stands twice in a struct is a failure there; here the last one counts, as in a map.

## Files on the disk

- A program has no global variable in Blood. What the Rust app remembers for the whole program of the records it listed (`SEEN` in `store.rs` and `elsewhere.rs`) is a value here, `agent.Records` and `agent.Foreigners`, which whoever lists again and again holds. Without one, everything is read anew.
- Where the settings, the profiles, a snapshot or a program that is to be started meet something that the system forbids for good, such as a file marked `chattr +i`, the reason is "Permission denied (os error 13)" and not "Operation not permitted (os error 1)". The services of Blood have one name for both; everywhere else the number is asked for (`rt.io_told`).
- A file that is written whole goes through a name with a random number beside it, where the Rust app counts.
- The sandbox asks for the user that the program acts as, not for the one that started it. They are the same unless somebody makes the program setuid.

## Its name

- It is called `bloodcode`, with `~/.bloodcode` and variables that begin with `BLOODCODE_`. Until December 2026 the source had the Rust app's name, cheaphand, and only what was installed had this one. By the old name it still knows a project's folder `.cheaphand`, sessions in the runtime's records, `.cheaphand-source` in a plugin's folder and the value `cheaphand` of `background`; and it still gives `CHEAPHAND`, `CHEAPHAND_TOOLS` and those for `notify_command` to the user's commands, beside the new ones.
- `agent/neighbour.blood` takes the Rust app's settings over once, uses its Copilot runtime where that is of the same version, and lists its sessions, which are gone on with in a copy. `BLOODCODE_NEIGHBOUR` names another folder than `~/.cheaphand`, or none with `-`.
- `.bloodcode` and `.cheaphand` are among the folders with keys, and `bloodcode` and `cheaphand` among the programs that run anything if they are told to.

## Profiles, skills, plugins and trust

- Where front matter has a value of the wrong kind and further down a fault in the YAML itself, the Rust app names the first and this one the second. The commoner faults of YAML are named in the same words and places; for rare ones the words are those of Blood's own reader.
- A file with a name that isn't UTF-8 is no skill, hook or command. Trust tells of it as the Rust app does.
- (From the Rust app) The keys of a profile that one takes out on the page of kinds change places in its file: the last one goes where the one that left was.

## What is set up in other programs

- `/use-config` is only here. It was written for the Rust app (its branch `use-config`), which was never released with it. What it does was ported from there with its tests.
- A command that a hook lets run, and that may hide something the user has a rule about, is asked about, such as `sh -c "$(cat f)"` with a rule against `rm`. The Rust app refuses it.
- `bloodcode use` is short for `bloodcode use-config`.
- The session in which a shared MCP server runs is kept in `cache/servers` of Bloodcode's folder, where the runtime doesn't find the servers of Copilot CLI. It is deleted once the runtime has let go of it, as it would write its record again otherwise.

## Other sessions

- Sessions that were used in the same millisecond are listed by their ids, and not as the disk happens to list them.

## What a command may do

- `testkit/verdicts.blood` and `scripts/verdicts.rs` print what each program makes of the commands in a file, for a comparison line by line.
- A file or folder whose name isn't UTF-8, or that a link leads to over such a name, counts as one that nobody can tell. A command that would come to it is asked about, and a search leaves it out. The Rust app reads such names as they are.
- Folders are read in the order of their names, there in the one that the system gives them. Where links lead in a circle, that can change which files are named as left out, though not whether a command is asked about.

## Intents

- The list with what needs you on top, the chat that goes along (`@ask`), due dates, what an agent shows, the agent that tries it, chains of pull requests and what agents begin by themselves are only here. With the setting `intents` off there are no intents at all, and with it on the sessions, their tree and the inbox are as in the Rust app.
- `/intent` makes the chat itself an intent. In the Rust app it opens the chat beside it that finds out what to build, which is `@intent` here. `/intents` opens the list with the intents alone, and `/tree` with all chats.
- `@ask` in the message box opens a chat. In the Rust app it only answers comments on a change, which it does here as well.
- An intent is a page of Markdown with versions, and nothing has to stand in it. One with lines such as `Done when:`, as the Rust app and earlier versions kept them, becomes a page with headings when the server starts. Its first version is what it was, and the file stays as `intents.json.before-pages`.
- An agent begins with an intent that was signed off without Run, and has shown something of it before it says that it is done.

## Going back

- `/unrewind` is only here, and so are the numbers and times in the lists of `/rewind` and `/fork`. `turns.json` has three more fields for it (`left`, `steps`, `came`) and one for a copy (`began`), which the Rust app leaves out when it writes the file.

## Changes and reviews

- The look of ycode (`review_look`), a review over the window in the terminal, what langserve finds in a change with its settings (`langserve_…`), and the themes for code (`code_dark`, `code_light`) are only here. Code has its colors from ycode's highlighter, wherever it shows, and from a small reader of our own (`codes`) in languages that ycode has no grammar for. By themselves changes look as in the Rust app, with langserve's words beside the code.
- Going to a change, by the arrows, a key or its row in the list, lights its lines up for a moment. The row of the change that one is at is tinted, and goes along while one scrolls.
- Ask over a comment sends the question to the chat that goes along. In the Rust app a question is only typed, as `@ask`, and answered in the thread, which works here as well.

## The window in the terminal

- When the program ends by a trap, what the trap says is printed before the window is left, so that some terminals don't keep it. The Rust app leaves the window first.
- A program that is started for a notice, or for the user's own command there, and still runs when the app ends, is let go. In the Rust app a thread of its own waits for each.
- The list of all machines' sessions waits 1.5 seconds for the slowest of them, counted from when it was asked for, on the window's own clock. The Rust app has a task for each question.
- SIGQUIT leaves the window as SIGHUP does, and gives the terminal back. It ends the Rust app at once.
- (From the Rust app) `Menu.set_size` turns forever where two lines of a list stand for the same thing. No list has two such lines.

## The runtime

- What happens in a session that nobody has open is dropped. The SDK keeps a little of it for whoever opens the session next, which this app never relied on.
- When a runtime's output ends, calls fail up to a second later: the client waits that long for the process to say how it ended, so that a failure and the reason come together. The Rust app hears of the failure first and of the end after it.
- A runtime without `session.sendAndWait` can't be used for the second model: the SDK would send a message and wait for the events instead. The runtime that `bloodcode setup` installs has it.
- The variables that an MCP server gets from the terminal are in the order of their names. In the Rust app they are in any order.
- `$/cancelRequest` goes out for a call that isn't waited for any more under the same methods as with the SDK. One that opens a session is given up at once, also where it was only at the settings that come after.
- In the server, sessions without environment overrides share `Hub.env` via `Live.own_env: Option<Map<str, str>>` (`Hub.env_of_live`), and each `agent.Engine` keeps a single map in `on.env`. Where a session or helper thread needs its own owned copy, it clones the map (the Rust app shares an `Arc<HashMap<..>>`).
- When a runtime is over, memory that is free goes back to the system at once. The Rust app does that a second later, once for all that end together.

## Copies of files, checkouts and moves

- All sessions that copy a project at the same time share one copy by a value, `agent.turns.Takers`, which whoever runs them holds. In the Rust app that is a variable of the whole program.
- While something is laid out, taken up or taken away of a move, its folder `moves` is locked, so another program waits too. The Rust app only keeps its own threads apart. Of the folders in a project one is locked after the other, and not all until the end.
- Folders are gone through by the names in them, and not as the disk happens to list them. That shows where several losses are told in one line.
- A program whose output is longer than 128 MB counts as one that failed, so there is no review of a change that large. The Rust app takes all of it.

## The page with a review

- Letters are drawn by other means, so their edges differ. In code of 13 points small letters are a pixel lower, and light text on dark is a little thinner. Places and colours are the same; of a page between 0.2 and 2 of a hundred points differ, all of them of letters and icons.
- `ui` can't turn off the joined letters of a font on every platform, so the fonts come without them. It doesn't slant a font either, as GPUI does for comments, so there is a slanted JetBrains Mono, made by `scripts/fonts.py`.
- Icons are letters of a font and not drawings, since `ui` draws no SVG. They stand up to half a pixel elsewhere.
- On Linux the page is one thing for the window, which reads no names of buttons or lines to somebody who can't see it. On a Mac it names them, as the Rust app does.
- What an input method has not finished yet isn't shown in the page's own fields. What it sends in the end is taken.
- Lines are broken by the rules of UAX #14 that matter to prose and code, and words are marked by those of UAX #29, not by all of both. Text that is cut ends after a whole character, not a whole cluster.
- The editor has no bars to scroll by. The wheel, two fingers and the keys scroll it.
- An editor moves to the side by as much as its longest line needs from the start. GPUI measures some lines and grows as others come into view.
- In Unified a mark over removed and added lines copies all of them. GPUI's copies those of the side where it began.
- Times of day go by the zone that whoever embeds the page says (`review.Now`), with the last 16 times that its clock was put forward or back.

## The desktop app

- JetBrains Mono is drawn as the font has it. On Linux gpui draws it with its hints, which makes it a little taller and bolder.
- PageUp and PageDown scroll at once by all that was asked for, however far, since the rows on the way are measured then. The Rust app goes on over some pictures, and by three pages at most.
- What is found in a long conversation shows at once with what stands above it. The Rust app draws the entry above a frame later.
- A list of sessions or intents that was asked for again before the first answer came counts only once: each asking has a number, and an answer to an older one is dropped. The Rust app stops waiting for it.
- The messages that were sent from a folder before come in a moment after a session is opened, and not with it: whoever has the disk reads them. What was sent meanwhile is put behind them.
- (From the Rust app) `/go` shows the box without the sessions of Copilot CLI and other programs, which Ctrl-K has: their list is asked for, and nobody waits for the answer. For the same reason `/go -` back to a page that wasn't kept shows it empty.
- The place of the window and its size are kept however it is left. The Rust app keeps them only when the window is closed, and not when the program is told to quit.
- On Linux files can't be let go of over the window, since `ui` tells of none there, and on Wayland the window stands where the system puts it. Files can be pasted.
- The app on a Mac is called `Bloodcode.app`, and `dev.bloodcode.desktop` to the system, so it can be there beside the Rust app's.
- HTML in an answer shows as the text in it, without its tags, and a picture in one by its words.
- Text that is fainter because something lies over it is drawn in the mixed colour, and not seen through a layer. What shows is the same but for pictures, which stay as bright.
- On Linux without D-Bus, or without a portal for settings, which colours the system has is asked for when the window comes to the front.
- On Wayland `/app` in a terminal shows the session in the window, but doesn't bring that to the front: the compositor would have to be asked by `ui`.
- After Ctrl-Home in a long session, whoever pulls the bar at the side goes where they pull it. In the Rust app the next page that comes takes them back to the begin.
- On a Mac all that can be read or pressed has a name for a screen reader. On Linux nothing has.

## The connection to the server

- Answers and what the server tells come in one queue, in the order in which they came, and an answer has the number of its question. The Rust app has a channel for each question.
- A carry of a session is stopped by its number (`Fleet.stop`), and not by letting go of a handle. A thread that waits for a program hears of it within 50 ms.
- The end of a connection that somebody waits for (`Client.end`) takes four seconds at most.

## Where names are defined

- What follows names exactly is called langserve in the review and its editor, on the switch and in all that it says.
- Java and Starlark are read name by name here, by [langserve](https://github.com/uhvesta/langserve) where review-base's `rb` isn't installed. There they are only searched for what looks like a definition.
- (From the Rust app) In a checkout with some hundred `impl`s of Rust and more, the Rust app gives up on what later ones are of, and names of their methods lead nowhere or to a guess. Here every `impl` is looked at.
- (From the Rust app) In `typeof a.b.c` of TypeScript, `c` isn't a name there, and the type is that of `a.b`: its library has the wrong part of the tree. Here it is a name like any other.
- langserve makes the program about 1.7 MB larger.

## A chat

- `Chat.copy` is `Chat.copy_text`, since the language keeps `copy` for itself.
- The Rust app ends with a panic when a part of the conversation is folded into its pill while what stood there before the connection was lost still shows (`put_aside` in `chat/events.rs`, by the place that the entries had before). Here the pill stands at the end then. So does what is said right after such a thought or answer, which makes the Rust app panic too (`stands_after`).

## A session

- What was said is kept open or pressed as in the Rust app, but whoever looks at it has to open it first.
- (From the Rust app) A copy of a session, by `/rewind` or `/fork`, is told of before its record is written, and a window that opens it at once may hear that there is no such session. Here it is written first.
- Sending a message right now (Alt-M, `Command.Force`) stops nothing, unless it is asked for twice in the middle of a step of the model's: commands go on in the background as sub-agents do, a summary is written to its end, a question stays open, and commands that wait still wait. The Rust app stops the turn with its commands, gives the summary up, takes the question away, and does all that waits.
- (From the Rust app) Work on a file that is stopped or put into the background before its turn came is left out and never answered (`work_on_files` in `engine/jobs.rs`).
- What reaches a session comes in one queue, in the order in which it happened: commands, words of other sessions, what the runtime says and what helpers found. The Rust app has three, and takes any of them first that has something.
- What a session started for itself, such as the second model or a request that keeps a cache warm, ends with it. The Rust app lets that run to its end, which nobody hears any more.
- A session is one thread while it sleeps and two while it works. Memory that is free goes back to the system each time it falls asleep, and not a second later for all together.
- An error of `cache.toml` that no TOML could have is told in the words of Blood's reader. That a field is wrong is told as in the Rust app.
- A tool of an MCP server whose schema is no JSON object ends the Rust app with a panic of the SDK, where the tools of servers are listed one by one (`mcp_listed`). Here the model is told of it as the server told it.
- One thread looks after the MCP servers of all sessions of a program (`agent/serving/keeper.blood`). In the Rust app each server has tasks of its own, and whoever looks for a shared one holds up all others that look for any. Here nobody waits for that.
- When a session is closed in the middle of a call that hangs, its MCP server ends with it. In the Rust app the task that waits for the call keeps the server, until it answers or the program ends.
- `agent.install_runtime` lets only one install at a time by a lock on a file, also where two programs begin at once. In the Rust app that holds only within one program.

## The server

- One thread, the hub, owns every connection and every session, as one task does in the Rust app. What takes long is done by helpers, which send what came of it back to the hub, and the hub answers. In the Rust app such a helper answers the client itself. So an answer never overtakes what the hub said before.
- A server that starts while another is on its way out looks for its lock a thousand times a second, for a second at most. The Rust app waits in line for it in a thread that it leaves behind.
- The locks that keep two from writing the same record at once are of one server here, and of the whole program in the Rust app. It only makes a difference in tests, which have several servers in one program.
- A shell of the user's own has one thread, which reads and writes. In the Rust app it has two.
- A session that goes to another machine is packed by another compressor, so its parcel has another length and another sum. Either app unpacks what the other packed.
- `docs/parity.md` says which lines may come in another order: those of two sessions, or an answer and what other sessions do at the same moment. In one session, `title` and the first `usage` come in either order in both apps.
- The hub and a session are threads of their own, so a client can ask for the list of the sessions before one is through with the end of its turn. The record of the session is therefore written before that end is told of, and once more where the Rust app writes it. There it is written only afterwards, but in 100 tries nobody got a turn in between.
- (From the Rust app) Who stops a move while the session is being packed and begins another at once may have that one fail, since the parcel is gone: what comes of the first packing is taken for the second (`packed` in `carry.rs`). A second later it goes.

## The command line

- A plain word is a folder, as in `bloodcode .`. In the Rust app plain words are the first message, which `-i` takes here.
- In a folder whose own path isn't UTF-8 the program says so and does nothing. The Rust app begins there and goes by a path that doesn't exist, so its commands and files fail.
- An argument that isn't UTF-8 is read with a sign in place of what is wrong in it. The Rust app ends with a panic.
- `bloodcode --host` ends with code 130 when Ctrl-C comes before its window is there; the Rust app is ended by the signal, which a shell shows as the same.
- `bloodcode serve` that somebody starts by hand on Linux holds more memory than one that a window started, which gets `MALLOC_ARENA_MAX=2` in both apps: each session has a thread here. The tests of many sessions set it.
- A server that has read a very long conversation keeps more of the room for it: 44 to 60 MB after 3,000 turns, where the Rust app has 24. The test of that has a limit of 75 MB in place of 35.
- `stopping_is_heard_before_and_after` of the client is about two branches of one `select`. There is none here, and "stopping is heard while something is waited for" is in its place.

## How it looks

These are on purpose, and apart from the Rust app:

- What went well shares one line, `Read 6 files, ran 4 commands`, and what a turn changed stands on one card, file by file (`view/gathered.blood`, for both front ends). The setting `details` with `output` has a line for each step, and under a command the first lines of what it printed, or the last ones where it failed, since those say why (`view/few.blood`). The Rust app has a line for each, and one that several reads share.
- What a turn took stands on that card, or under its last answer. It doesn't come up under the pointer where `show_credits` is off.
- What is opened stays on its row, and only what is below it moves. Nothing stays at the top while one scrolls in it. On the last rows of the window it comes up by a few lines, so that it shows how it begins.
- A task has a screen of its own (`view/chat/tasks.blood`, `term/agents.blood`, `desktop/shell/beside.blood`), also a command: one of the turn while it runs, and one in the background, whose output is read with `file.end`. Escape leaves it and stops nothing.
- The terminal lists what is at work under the message box all the time (`term/tasks.blood`), five at once and the others by scrolling, with keys of its own, and a task takes the whole window above that. It takes two Escapes to stop a turn there, of which the first only says so. The desktop app keeps its list and the pane beside the chat.
- With nothing at work `/tasks` says so and leaves no line in the conversation.
- While the conversation is summarized, a line at its end says so and for how long (`Body.Compacting`), and what came of it takes its place. The line under the message box stays as it is. How full the context is afterwards shows at once.
- How many lines are left to the end stands in the middle over the message box, and no line stands over what is new.
- In the terminal a message has the half of a row under it as over it, also where it is the last thing said.
- In the terminal what can be picked stands on grey, and what is picked on a light blue with dark words: the tabs, the choices and buttons in a line, and the line of a list (`term/choice.blood`). In the Rust app an arrow, brackets or bold letters say it.
- Every foot, hint and question of the terminal says its keys the same way, in blue and with a dot between (`Line.key` in `term/choice.blood`).
- The window has five sizes of text, three corners, a few gaps, and three kinds of buttons, all from `desktop/look.blood` and `desktop/shell/bits.blood`. `scripts/looks.py` holds every file of it to them, and `desktop/look_tests.blood` sees that all words can be read on what they stand on, also with the colors for the colorblind. The page with a review keeps the looks of GitHub, VS Code and ycode.
- How a chat or a machine stands is a sign and a word in every place, and never only a color.
- A setting with more than three choices, or with long ones, has a menu; one with few has them side by side, and yes or no is a switch.
- What goes for good asks on a sheet over the window, where Enter keeps it (`Sight.last_word`). In the terminal the same words stand under the message box, or in a box on the page with the storage.
- `text_size` counts for the page with the changes too. In the Rust app that stays as it is.
- A button does what was pressed though something new pushes it away before the mouse is up, as long as the pointer stood still.

## `ycode`, multi-machine Fleet Management, and `tca-blood-v2`

- Instead of an embedded IDE, bloodcode integrates natively with `ycode` (`client/ycode.blood`): `/ycode [FILE[:LINE]]` and `/files [QUERY]` work across local and remote (`HOST:PATH`) sessions, knock on a running `ycode` door socket (`$XDG_STATE_HOME/ycode/*.sock`) when present, and reuse `~/.cache/ycode/far/HOST` mirrors for remote sessions. **Open in the ycode App** in the menu over a review and `/ycode diff` start `ycode review`: with the branch that the checkout is compared with, or with the patch where the change isn't checked out.
- Review views in `review/` include `ycode`-aligned diff navigation shortcuts (`y` open in `ycode`, `s` split/unified, `f` hunks/full, `j`/`k` scroll, `n`/`p` next/prev file, `v` viewed), a `Hunks`/`Full` toggle, and a strip at the right edge that shows where lines went and came (`change_strip`).
- `/fleet` lists all machines in both apps (`desktop/shell/fleet.blood`, `term/fleet.blood`): what runs on each, what is wrong with one, a session there, `ycode`, its files, and the machines that `~/.ssh/config` knows besides.
- `desktop` and `review` use `tca-blood-v2` (0.2.0) with typed `Key`/`Slot` effect management, zero-allocation steady-state reducer stepping, and deterministic `tca.Probe` / `tca.explore` verification.
- On Blood `0.0.25`, `EPERM` maps directly to `std.sys.IoKind.NotPermitted` (no longer conflated with `IoKind.Denied`).
