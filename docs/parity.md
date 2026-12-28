# What was compared by running both

Each part says how it was done, so that it can be done again. The Rust app has another name, cheaphand. So that the two can be held against each other word for word, build it from a copy of its source with our name in it, which `scripts/rust.py` lays out.

## What the runtime is sent

A program that writes down all that passes stood between the Rust app and the runtime (`BLOODCODE_RUNTIME`), while the app had three conversations with a scripted model: plain ones with a tool call, and a long one with a server that asks for a form, hooks, permissions given and refused with a reason, a picture as the result of a tool, a second model that judges, a turn that is stopped, another model with long context, a summary and what goes before it, and a session that is let go of and taken up again. Then a second program played the runtime's side of that to `copilot.Client`, which was told to do the same.

All 62 messages were the same to the byte, with their numbers and their order: `connect`, `session.create`, `session.options.update`, `session.send`, `session.permissions.handlePendingPermissionRequest`, `session.tools.handlePendingToolCall`, `session.ui.handlePendingElicitation`, `session.sendAndWait`, `session.delete`, `session.abort`, `session.model.switchTo`, `session.history.compact`, `session.history.truncate`, `session.history.importConversation`, `session.getMessages`, `session.detach`, `session.resume` and the lists that the app asks for. So were the arguments that the runtime is started with. The parameters of calls that the engine makes came from the recording; those of opening a session, and all answers, were made anew. `copilot/types_tests.blood` keeps the messages that open a session.

## Whole conversations through the engine

`scripts/sessions.py` has both engines run the same conversations with the real runtime: `testkit/drive.blood` with `agent`, and `scripts/drive.rs` with the Rust app's core. Both do what lines of JSON tell them, and say what their sessions tell. Each has a model of its own that says the same, a home that has the same path for both, and between it and its runtime a program that writes down every frame. Compared is what the app sends to the runtime, in its order and with its numbers, what the runtime then sends to the model, and all that the user is told. The head of the script says how both are built.

Its 31 scenes are a talk with pictures, a question beside it, other models and the user's own commands; permissions given, refused with a reason and judged by a second model; sub-agents by themselves, side by side, in each other, in the background and named; one that was handed on and let go of; a goal, and autopilot; commands in the background, killed, stopped and with a limit; summaries by themselves and by hand, with checkpoints, put aside, taken back, and then a rewind and a fork; requests that keep a cache warm; a session that rests between any two things; the chats beside a session with an intent; a runtime that is killed; the small profile with files, tools and hooks of a plugin; a model that fails; and messages that wait or are forced. A scene that is a number is a conversation thought up from that: 6 to 12 turns, each with its own replies, commands, pictures, sub-agents and failures, and in between summaries, pills, rewinds with and without files, forks, sessions closed and opened again, rests, plan mode, intents and lists.

16 of the scenes came with `95e387d`. Nine have MCP servers: with a form, tools looked up, a tool more than before, one and all off and on; asked about and forbidden; one that dies in a call and never answers another; a call that is stopped while its server starts; three servers of which one runs on use, one is shared by two sessions and one runs with its session, with the processes that are left; tools listed whole; some that never start; one on the web with a sign-in that runs out and is renewed or isn't, one that refuses its key and an address where nobody answers; servers of sub-agents and of named agents; and one that stays while its session rests. The others are skills named in a message, a fork of a session at work and of one whose answer was stopped, agents on a model named with its effort, a command in the background that keeps the cache warm only for a while, what the session above forbids, a runtime that is killed while it asks something, and a command that is stopped while it waits for the copy of the files.

At `95e387d` the 31 scenes and the conversations 1 to 88 came to 6,251 frames, 1,845 requests to the model and 19,620 events. Every frame and every request was the same but for ids, times and sizes, which are masked. So was everything that was told, but for two things that are chance in both. One is whether the end of a command that was stopped is told, and with which words: that differed in the scenes `jobs` and `waiting`. The other is whether a message that comes at the very end of a turn is told of as waiting: that differed in conversation 62, and in a second run of it didn't. Where several are at work at once, such as two sub-agents or servers, who comes first is chance as well, and then only the lines were compared and not their order.

The same comparison found that a runtime's late answer to a session that was closed while it opened could take the events from the next one that opened it. That is put right, with a test in `copilot/client_tests.blood`.

A hundred sessions in one program, each with one turn, on the same machine, both built as a release is (the whole of it, and what is only its own):

| | The Rust app's engine | Ours |
|---|---|---|
| Before the first | 4.3 MB, 0.5 MB | 3.8 MB, 0.2 MB |
| All have answered, after | 3.0 s | 3.1 s |
| Memory then | 32.9 MB, 20.5 MB | 36.3 MB, 29.9 MB |
| Memory once all rest | 30.1 MB, 17.6 MB | 26.1 MB, 19.7 MB |
| Processor time in 5 s of rest | none | none |
| An answer from one that rested, on a new runtime | 0.18 s | 0.13 s |

`testkit/leftovers_tests.blood` opens and closes a hundred sessions one after another, some in the middle of their work, and finds as many threads, open files and child processes after the last as after the fifth, and after the end of all as before the first.

## A session that goes to another machine

Two small programs, one linked with the Rust core and one with `agent`, each do one step of a move: look, say how there is room, pack, lay out, let go, take up, drop. A script made the same two home directories for each run and had the session go from one to the other and back, in all four pairings of the two programs as the one that sends and the one that receives. Steps in between were done by the other program than the one before, on the same folder of `moves` and the same copies in `snapshots`: whether all is still as it was packed, whether the parcel of the other is as good, and putting back what was laid out.

It was done with a checkout with changes of every kind, a repository in it and files with keys, going to a folder that wasn't there, to a clean one of the same repository, to one with changes and to one with commits of its own; a merge under way, a rebase under way, a space with two checkouts of one repository, submodules, an index in two parts without a branch, a folder without Git, the home directory itself, a folder that is gone, and a session that isn't there.

What both said was the same to the byte: the answers to `move.look` and `move.room`, the list at the end of the parcel with all ids of trees and commits and all lengths, `left.json`, the notes and the refusals. So were all files in the home directory that received them, their modes, and what Git says of each repository: status, index, branches, tags and settings. `agent/carry/from_rust` keeps a parcel of the Rust app, which `agent/carry/rust_tests.blood` lays out.

Lines are compared by Blood's `diff`, no longer as the crate `similar` does it. Of 1,062 changes to files of ycode and Bloodcode 928 have the same steps. Nearly all of the others mark another one of two equal lines as the changed one.

## What a command may do

`testkit/verdicts.blood` and `scripts/verdicts.rs` say what each program makes of the commands in a file: how it reads them, whether they only look or only change files of the project, which keys they would show, what is dangerous in them, and what a rule could be. The head of each says how it is built. Both were given a project with files with keys, links that lead inside it, out of it, to nothing and to hooks, ignored files and a repository, and commands that were put together from those of the Rust tests by a program: words taken out, put in, exchanged and joined.

Of 192,357 such commands and 30,006 more that copy and move folders with links in them, every line was the same at `afe19a6`. Where links lead in a circle, the order in which the disk names files shows, so there were none.

## What a chat shows and wants

`testkit/views.blood` and `scripts/views.rs` go through a file of steps, one after another: what the session tells, what the server answers, what the user types, picks and presses, and what is done to the tree of intents, to the editor beside the conversation and to a session on its way to another machine. After each step they say all that `view` has to show for it: the message box, the list in view with its lines and keys, the question and its answers, what waits, each entry of the conversation that changed, the settings, and what is to be done, down to the methods of the server and their parameters. `scripts/views.py` makes up the steps, some at random and some as they follow each other in use, has both go through them and shows the first line in which they differ. Its head says how both are built, the Rust one with the library of a release build.

The seeds 41 to 45, with 800 scripts each, gave 4,420,422 lines at `95e387d`, which were the same but for one script, in which the Rust app ends with the panic that differences.md names (`stands_after`). Runs before that had found two faults, now put right: the level of a model that is twice in the list, and the key Esc called "back" where no list had led to the one in view.

`scripts/chats.py` makes up other steps for the same two programs: whole conversations. A turn has text, thoughts, tools and agents with tools of their own, permissions and questions with what someone does about them, and messages that wait. Between turns lists are opened, gone through and picked from, slash commands typed, texts pasted, opened and changed, words looked for, and the line breaks and comes back. Every slash command and every other name of one is typed, but there is no server behind them: its answers are made up.

At `95e387d` 12,000 of these scripts (seeds 1 to 6) gave 3,495,703 lines, and all were the same. A run before had found one fault, now put right: a plan that was ready while a list was open led back into that list. The time that stands beside a message wasn't compared.

## What a session does with what comes in

`agent.Core` was held against the Rust app's `Core` by a script that plays the user, the engine and the runtime around both: `scripts/cores.py`, with `testkit/cores.blood` and `scripts/cores.rs`, whose heads say how they are built. It thinks up a session step by step. The runtime's part answers the calls that the core made, late, out of order or with a failure, writes messages down as it reads them, runs tools, summarizes, stops, and falls over in the middle. The user's part sends messages for now and for later, takes them back, stops, forces, picks models and modes, sets goals, pins intents, compacts parts of the conversation and puts them back. The engine's part ends jobs, starts background commands, edits the file with the context, takes the session's folder away, and closes the session and opens it again. It also opens the session with MCP servers whose tools are known or not, gives messages that name skills, stops calls before they run and answers in the middle, copies the session while it works, lifts and sets the rules of those that handed it off, and stops at a limit of credits.

After each step the two have to want the same done, every event, call and answer to the byte, and have to stand the same: 30 flags, 12 counts, the system prompt, the tools, how each MCP server is and what a rule says of its tools, the conversation, the messages to go back to, what is owed, held, parked and summarized. Files that one writes, only it reads, under the same path for both.

At `95e387d` there was no difference in 1,000 sessions with 296,271 steps (seeds 2000 to 2999), 21 of which ended early, since the Rust app falls over in the place that differences.md names. A run before that had found one fault, now put right: a command that waits was taken for a message where one before it had just been taken back.

`scripts/asks.py` does the same for what a session asks its user and lets run. Its runtime wants commands, edits, web pages, MCP tools and tools of the app, several at once; its user answers in any order, once, for good or with a refusal in words, adds and takes away rules, and changes what runs unasked while questions wait. In between, a second model judges, files change under a question, servers send forms with fields of every kind and get answers that fit and that don't, the session signs in, servers go on and off, intents are drafted and pinned, chats beside a session take over its bounds, and texts of 5,000 lines are pasted. The two then also have to have the same rules, the same questions open and the same answer for each tool.

At `95e387d` there was no difference in 700 sessions with 208,098 steps (seeds 3000 to 3699), which came to 12,694 steps with an answer about a tool, 6,424 questions about one and 4,905 forms and questions. In 15 of them the Rust app fell over in the same place.

## What the model is told before a conversation

`scripts/prompts.py` thinks up homes and projects: skills in all the folders that they may lie in, named agents with lists of tools, profiles that change others or stand by themselves, tools of one's own, instructions, settings, and MCP servers with what they told of their tools the last time, some of it nonsense. For every profile and kind of chat both programs of `scripts/cores.py` then say the whole prompt, how large each of its parts is, all tools with their descriptions and schemas, what the page of kinds shows of them, what the model hears that asks a server for its tools, and how 12 calls of servers, written as models write them, are read.

At `95e387d` there was no difference in 1,000 homes with 4,388 kinds of chat and 25,420 tools (seeds 5000 to 5999).

## What the server says

`scripts/wire.py` starts the server of the Rust app and ours in fresh homes, each with the real Copilot runtime and a scripted model, has clients say the same things to both over the socket, and compares every line that comes back, with its members in their order. Ids, times, numbers of processes and tokens, and the folder that all is in are masked first. A parcel of a session on its way is packed by another compressor, so its length and its sum are masked too.

Its 39 scenes ask for every method that the docs of the Rust app name, with parameters that are missing, of the wrong kind or about things that aren't there, and as they are meant: files, folders, settings and kinds, sessions with turns, questions, rules and answers, two clients on one session, chats beside one, what waits and what is done with it, failures of the model, summaries and pills, rewinds, sub-agents, intents, comments, reviews, pull requests with a stand-in for `gh`, plugins, shells, a session that goes to a second server and comes back, connections that outlive their wire, the port with its token, a session that comes out of the archive when its user writes in it, what is forbidden later in one that was handed off, MCP servers that are looked up, called by the rules, shared, switched off and broken, a computer without a runtime, a fork while the model works, skills named within a message, what the model thinks, an answer that breaks off, a context that the model edits, a message that is taken back too late or comes to a session that is done, a summary that is given up and one that the runtime writes by itself, a sign-in to Copilot with a code, a page, a plain file and a refusal, one to an MCP server on the web, and stopping. Copilot itself is a script there that stands in for the runtime (`scripts/account.py`), as no test can have an account.

Once a scene is over, the files that are left in the home are compared as well, with their modes: sessions with what was said, used and noted, intents, copies of the project, folders and checkouts, settings, and what servers can do. Not the runtime's own, the logs, and what hangs on the moment at which a server is ended.

At `95e387d` that were 3,700 lines and 460 files, and none differed that doesn't differ by chance.

What isn't compared: how the runtime cuts an answer and a command's output into pieces, whether a command that is over at once has any before its end, and how often it is told that a list changed. What goes on at the same time in two sessions may come in another order, as may an answer and an event; the script names where. Within one session that happened only with `title` and the first `usage`, which race in both.

On a machine with four times as much to do as it has cores, one to eight lines differ in most runs. That isn't ours: held against itself in four of the scenes, the Rust app differs about as often. Whether the end of a command that is stopped is told is the most common: here in 6 of 6 runs, there in 4.

At rest, both take next to no time. Our server with 100 sessions that rest is woken 0.2 times a second and the Rust one once. Memory (all, and what is the program's own), release builds on Linux:

| | Rust app | here |
|---|---|---|
| one client, no session | 12.8 MB, 1.1 MB | 11.6 MB, 0.6 MB |
| five open sessions that had some turns | 22.7 MB, 3.4 MB | 16.3 MB, 2.2 MB |

## The command line

`scripts/cli.py RUST OURS [--runtime PATH]` runs both programs with the same arguments in equal folders at the same paths, made anew for each, and compares standard output, standard error, the exit code and every file that is left, with its mode. With the real runtime and a scripted model it compares what the model was asked as well. Ids, times, process numbers, ports and the commit of a build are evened out first.

Besides lines at random it has 1,611 cases: `--help` of every command, at several widths, in a terminal and with the variables that say something about colors; the completions for 5 shells; 177 wrong lines; each of the 57 settings with values that it takes and others, by `config` and with eleven kinds of things in the file; `sessions`, `skills`, `plugin`, `mcp`, `profiles`, `prompt`, `intents`, `review`, worktrees and `doctor` in an empty home, in a terminal and with a project; MCP servers with every way to run; folders beside the home whose names begin like it; the server started, asked, stopped and replaced by another build; `bridge`; a sign-in with a code, a page, a plain file, a refusal and tokens in the environment, `models` and `doctor` before and after it, and `setup` with an `npm` or a `curl` that works, fails, does nothing or isn't there, all with scripts in place of what is on the network; 74 tasks, each with other settings in the file; and tasks with `-p` in the three formats: with tools, refusals, failures of the model, piped input, goals, limits, sub-agents, MCP servers called by the rules, skills within a message, Ctrl-C once and twice, and a reader that is gone. The lines at random are put together from all commands, options, words and mistakes.

At `95e387d` all of them were the same but for what is chance in both, and so were 4,600 lines at random (seeds 77, 95 and 96). `models` without a sign-in ends as soon as the runtime refuses, and what is begun at the same time is there by then or isn't: a copy of the project, or a note. Output of a command that was over at once comes as `tool_output` as well about one time in ten there, and one in forty here. The record of a turn without changes (`turns.json`) isn't compared: whether a short task leaves one is chance in both.

This found four differences that are gone now. What a sub-agent answered was taken for the task's answer by `-p`, and counted as a turn. A command's shell went by its whole path, so the model read `/usr/bin/bash: line 1: ..` where it reads `bash: line 1: ..` there. A program that ended while its runtime began left that one's temporary folder behind. And what is wrong in a `cache.toml` was told in the words of another TOML library; 16 common faults have those of the Rust app's now.

Not compared is `names`, which is for programs and has [its own](#where-names-lead).

All 45 tests in `cli/tests` of the Rust app are in `cli`, and run the built program with the real runtime: in a pseudo-terminal, over a real `ssh` and `sshd` with a wire that is slow or cut, with 100 sessions at once, and against limits for time and memory. The tests take any program (`BLOODCODE_TEST_PROGRAM`), and pass with the Rust one too, so both were measured by them.

`scripts/measure.py` holds both against each other in time and memory; [performance.md](performance.md) has its method and a run. From it, with 100 sessions unless it says otherwise, on a machine that was shared with other work:

| | Rust app | here |
|---|---|---|
| all opened at once | 650 ms | 597 ms |
| all at work at once, until the last is done | 5.0 s | 4.5 s |
| memory at most then, with 7 runtimes | 465 MB | 467 MB |
| the server's own memory while they rest | 18.1 MB | 16.1 MB |
| opened again after the server was killed | 928 ms | 1,239 ms |
| 20 sessions, 12 rounds of work: the server's own memory | 12.7 MB | 7.3 MB |
| a session of 3,000 turns, until its end shows | 532 ms | 553 ms |
| the server's own memory after that | 7.4 MB | 4.4 MB |

## Where names lead

`scripts/names.py RUST OURS FOLDER` asks both programs what every name in a folder is, where it leads and how surely, and what every file defines. At `95e387d`:

| Code | Names | The same | The first names, Rust | here | Memory then, Rust | here |
|---|---|---|---|---|---|---|
| the Rust app itself | 398,182 | all | 2.22 s | 0.57 s | 114 MB | 74 MB |
| `net` of Go 1.27 | 271,568 | all | 0.76 s | 0.34 s | 76 MB | 60 MB |
| `cmd/compile` of Go 1.27 | 1,010,278 | all | 3.40 s | 1.23 s | 226 MB | 186 MB |
| `asyncio` of Python 3.12 | 20,842 | all | 0.11 s | 0.05 s | 19 MB | 12 MB |
| `zod`, in TypeScript | 327,592 | all, and 17 more are read here | 1.61 s | 0.41 s | 108 MB | 76 MB |
| `eslint`, in JavaScript | 87,873 | all | 0.25 s | 0.10 s | | |
| `syn` 2.0.119, in Rust | 101,856 | 97.0% | 0.23 s | 0.10 s | | |

differences.md says what is other in the last but one and in `syn`. More of Go's library, of Python's and of crates and packages were compared, with some 4 million names, and there were no other differences. Files in Java and Starlark, which are only searched there, aren't asked about.

The code is read by the grammars of tree-sitter for Go, Python, Rust, TypeScript and JavaScript, and by a parser of our own (`trees`). `scripts/trees.py CRATES OURS LANGUAGE PATH...` holds its trees against those of the C library, node by node: of 1,841 files of these with 5.5 million nodes all are the same, also of the 76 in which something is wrong. In 27,500 other files it was the same.

## The pages of the desktop app

The Rust app's tests take pictures of its window, from what a scripted server tells and from keys and clicks. The scenes in `desktop/scene` go through the same days with the same events, keys and clicks, hold the same values against what they find, and take the same pictures by `scenes`. `scripts/shots.py` lays each over that of the Rust app and says how many points differ, and how many still do once each point is the mean of the 7 by 7 around it, which leaves out the edges of letters.

All 232 pictures of `95e387d` were held against ours of `09836e9`: 1.53 % of the points differ on the average, and at most 4.24 % (`kind-ask`); smoothed, 0.28 % and at most 1.96 % (`found-in-long`). Those that differ most were looked at side by side. Everything stands at the same place. What is left is JetBrains Mono, which gpui draws on Linux with its hints, so taller and bolder, and Blood's `ui` as the font has it; in `found-in-long` the Rust app leaves the entry above out of the one frame that is pictured, and in `larger` one title is cut a letter later. The pictures are taken without a display, so they say nothing of a graphics card.

The program itself, with our server and a scripted model behind it, went through a day under a virtual display (Xvfb), by real keys and presses of the mouse: a message, tools and a sub-agent, a question about a command, one of the agent with three tabs, a review from the tree with a comment that the agent then worked on, the terminal, the inbox, the archive, marking and copying, a fork, the settings, all of it larger and smaller, a second session, closed and opened again with the draft still there, and the offer to install a runtime that is missing. It found that keys with Ctrl did nothing in the real window on Linux, which is mended (`easel/hear_tests.blood`). The Rust app wasn't run beside it. Notices, the dialogs of the system and other machines were not part of it.

How long our pages take to lay out, by `scenes --speed` at `a6d1ca6` in a release build, on a machine with much else to do. The limits are those of the Rust app's tests. Its own numbers are what its `docs/performance.md` says, **from another machine, and with the painting**, which ours leave out, so the two columns don't say which is quicker.

| | At most | The Rust app's own | Ours |
|---|---|---|---|
| Opening a session of 10,000 entries | 1 s | 0.34 s | 0.57 s |
| A key there | 16 ms | 6 ms | 1.0 ms |
| A step of the wheel there | 8 ms | 3 ms | 0.7 ms |
| A piece of an answer there | 60 ms | 13 ms | 1.1 ms |
| A piece of an answer after 3,000 paragraphs of it | 32 ms | 10 ms | 0.8 ms |
| Showing 2,000 sessions | 60 ms | 22 ms | 11 ms |
| A key, with 2,000 sessions | 16 ms | 6 ms | 0.2 ms |
| Opening a diff of 60,000 lines | 400 ms | 130 ms | 122 ms |
| A step of the wheel in it | 32 ms | 6 ms | 0.7 ms |
| Opening all changes, 20,000 lines | 400 ms | | 61 ms |
| Showing 3,000 sessions and 500 intents | 200 ms | | 26 ms |
| A list of them that changed | 60 ms | | 20 ms |

None of the 40 numbers that it prints was over its limit. What memory the window takes wasn't measured.

## The window in the terminal

`scripts/windows.py` runs both windows in terminals of the same size (tmux 3.4), each with a project and a scripted model of its own (`demo` of the Rust app's testkit). It gives both the same keys, pasted texts, clicks, drags, turns of the wheel and sizes, and after each step compares every cell with its colors and attributes, the caret, the title, and whether the terminal still tells of the mouse. This was done twice: with our window alone (`term/alone.blood`) and the Rust app's server behind both, and with the two whole programs, each with a server of its own. What is of one run alone is left out: ids, ports, commits, times, how long something took, and how many tokens the name of a temporary folder has.

There are 91 scenes: the start, typing and editing with letters of two columns, pasting, a whole task with its questions, forms, every slash command but `/login` and nearly all with what may stand behind them, the settings while they change the colors, all lists and the way back through them, the tree of intents with its keys and by words, laying out intents with the agent, an agent that takes one and asks from the inbox, chats beside a session, sub-agents and commands at work, reviews, pull requests with a stand-in for `gh`, plugins, skills, kinds of chats, rules, servers, messages that are sent later, summaries of a part, what is said before one, a session that is left and taken up again, sizes down to 3 by 2, marking and clicking also around the message box, vim's keys, the editor and Ctrl-Z, a terminal that is gone, SIGTERM, no runtime, what the agent writes while `/pair` shows it, and one long scene without colors, with 256 and with other backgrounds. Stand-ins take the place of what isn't there: a small `wl-paste` for the clipboard, a `cmux` and the names of other terminals for notices, which are held against each other as they are written, an `ssh` that asks for a password, one that finds no such machine, and one that starts the program in a second home, to which a session moves and from which it comes back. Fifteen scenes are about how the window begins: with `--host`, `--connect` to a socket and to a port with and without its token, a message, eight options at once, `--resume` and `--continue`, the question whether to trust a folder, and other settings in the file. A number in place of a scene is a seed: 200 keys, clicks, commands and sizes in any order, from 1000 on after a finished task.

At `95e387d` the two whole programs went through the scenes with 3,833 steps and 24 seeds (1 to 15 and 1001 to 1009) with 4,826, and there was no difference that isn't of one run alone. At `afe19a6` our window alone had gone through 80 other seeds. Where a stop falls while a file is being read, what is left standing there depends on a few milliseconds, in the Rust app too; stopped at 75 different moments, both come to the same few outcomes. The same goes for the order of two lines after a review was sent: the files that changed, and where the review is. On a machine with much else to do a key may fall just before what it was meant for in one of the two. Three scenes differed for that or for what other programs did in `/tmp`, and wait for the right moment now or keep to their own folders.

Not compared this way: `/login`, a server that wants a sign-in, a real desktop's clipboard and notices, `xclip` and `pbpaste`.

At `afe19a6`: both programs, the Rust one as it is released and ours built with `--release`, on the same machine with the server running already, 12 starts each: the first picture after 6.1 ms there and 4.5 ms here, the session ready after 44 and 38 ms (the middle ones). An idle window took no CPU time in 10 seconds and wrote nothing; the Rust one didn't wake at all, ours 10 times, all of it in the thread of the connection, where `std.sync.wait_any` turns once a second. It holds 6.7 MB in memory, where the Rust one holds 14.6. An answer of 40 words drew 42 pictures there and 43 here, with 6,024 and 6,105 bytes; 300 turns of the wheel drew 299 and 296, for 90 and 60 ms of CPU time. A session of 1,000 turns: a new turn is drawn in 0.1 ms, a letter in 0.14 ms, everything opened in 36 ms, a file of 100,000 lines in 88 ms (`term/quick_tests.blood`, whose limits are those of the Rust tests).

## Where things are odd

`scripts/odd.py` runs both programs where nothing is as it should be, and compares all that they print. Its 219 cases, at `95e387d`, are homes that aren't there, are files or links to nothing, can't be read or written; 18 files and folders of `~/.bloodcode`, each as a folder, unreadable, nonsense, empty and as a link to nothing; working folders that are gone, without rights, 1500 letters deep or with a name that isn't text; standard input, output and error that are closed, full or read by nobody; disks from 4 KB on that are full, fill up while a task runs, or can only be read; limits on files; words of 100,000 letters, settings of 20,000 rules and JSON 100,000 brackets deep; a clock that goes a year ahead, ten years back or before 1970, also while a task runs; tasks whose home, folder or settings go away under them, whose commands print 5 MB in one line, kill their own shell or leave programs behind, and whose runtime isn't there, isn't one, says nothing or talks nonsense; and every example of the README and the docs.

211 were the same. Of the others, three are where the Rust app does less: with room for six open files it ends with a panic, it doesn't start its server while an empty folder stands in the place of `server.sock`, and in a folder whose name isn't text it goes by a wrong path, which differences.md names. With room for twelve open files our server doesn't start and the Rust app's does. `server.lock` can be written by all where the umask is 0, and here by its user alone. On a disk of 100 KB a task ends before it begins where the disk is found full before the session is open, and goes on without copies where that is found after it: that is chance in both, but here the copies are made sooner, so it is the first more often. One case searched for a number that a random id had, and one printed where the program lies, which it doesn't any more. Seven faults were found that way and put right: files of ours that took the place of a closed standard output, a clock in 1970, the words of rarer failures, `Operation not permitted`, names that aren't text, times of day across the change to summer time, and a message of 40,000 letters that took 0.3 ms for each more.

With `--requests` it sends both servers requests by chance: any method, with ids, paths, texts and numbers that are right, wrong, huge, negative or of another kind. Of 14,545 answers (seeds 200 to 299) nine differ. Two are `session.later` with an unknown command, one is the random name of a new folder, and six fell while a turn was still on or saw folders that others made on the machine. Where a request has two faults, which one is named may differ, and that isn't counted.

With `--kills` it kills the server, or its runtime, at a moment by chance while an agent works, starts it again and goes on with the session. In 100 such runs with each program, and 500 more with ours, the session was there with all that was said before, answered again, no file was broken and nothing was left behind. In about one of ten the turn was one that `/retry` goes on with, in both. 1,440 more kills of the runtime alone, four in a row in each server, ended none of ours.

`scripts/windows.py` has 15 scenes of the same kind for the window, with programs that are killed and folders and settings that go away under it, and both windows showed the same in all of their 320 steps. In terminals that are nothing special, unknown, 0 by 0, 1 by 1 or 65,535 columns wide, and with bytes that no terminal sends, both began, drew, and gave the terminal back; that was looked at with a script that isn't here.
