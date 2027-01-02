# bloodcode

Bloodcode is a lean coding agent for the terminal and the desktop, written in [Blood](https://github.com/anomalyco/blood). It tells the model little and leaves it to work, asks before it changes something unless you choose otherwise, and shows you what it did as a diff that you can comment on.

- **One chat, any window.** The terminal and the desktop app show the same chats, and you can leave one while it works and come back to it.
- **Your machines together.** Chats on others are in the same list, over `ssh`.
- **Your model.** It runs on your GitHub Copilot account or a model provider of your own.

[What it is](#what-it-is) has the rest. Beside this page:

- [docs/checklist.md](docs/checklist.md) lists every command, setting and key, with what is tested.
- [docs/performance.md](docs/performance.md) says how long things take, and how much memory.
- [docs/differences.md](docs/differences.md) and [docs/parity.md](docs/parity.md) hold it against the app it came from.

It began as a port of [CheapHand](https://github.com/uhvesta/CheapHand), which is written in Rust, and has gone its own way since.

## Install

```sh
brew install uhvesta/tap/bloodcode                  # the terminal, on Linux and macOS 15 or later
brew install --cask uhvesta/tap/bloodcode-desktop   # the desktop app, for both kinds of Mac
```

The program is called `bloodcode` and the app Bloodcode, and what they keep is in `~/.bloodcode`.

If the Rust app is there, the first start takes over its settings, your own skills, agents, commands, hooks, profiles and plugins, and what you allowed in your projects. From then on each has its own. The Copilot runtime isn't fetched again. `/resume` lists the chats of the Rust app too, and going on with one makes a copy. Nothing in the Rust app's folder, `~/.cheaphand`, is changed.

<a id="the-old-name"></a>**The old name.** Until December 2026 this source was called cheaphand, as the Rust app is. What you have by that name goes on: a project's own folder may be `.cheaphand` in place of `.bloodcode`, or both, and then the new one comes first. Commands for notices and tools of your own get their variables as `CHEAPHAND_...` too.

Each push to `main` that passes the checks and changes the program becomes [a release](https://github.com/uhvesta/bloodcode/releases), with version numbers of its own, and goes into the tap by itself: [release.yml](.github/workflows/release.yml) says how. After `brew upgrade`, run `bloodcode setup`.

## What it is

It runs on GitHub's Copilot runtime, with your GitHub Copilot account or a model provider of your own, and follows [FreeHand](https://github.com/microsoft/freehand) in telling the model little and leaving it to work:

- **Few tools.** `bash`, `read`, `edit` and `write`, `agent` to hand a task to a sub-agent, and `ask` to put a question to you, plus one for all the MCP servers you add.
- **A prompt for the model.** Claude gets about 150 words, and a first request takes about 800 tokens. All others get more about how to work and what good code is, and a first request takes about 2,300. Neither says what bloodcode could do besides.
- **Nobody touches the context but you.** A long conversation is summed up by itself, and `/compact` and `/clear` are yours. No model changes what it sees of a conversation without your yes, each time.
- **Small models of Claude get plain rules.** A chat that starts with one gets a few of them.
- **Or as Copilot CLI.** `bloodcode config profile copilot` gives the model [the prompt and the tools of Copilot CLI](docs/profiles.md#as-copilot-cli) instead.
- **Yours to change.** The prompt, the tools and the models they are for are a [profile](docs/profiles.md), which you change in the settings or in a file. A tool of your own is a file with a command in it.
- **The rest is there.** Goals, autopilot, plan mode, permission modes and rules, chats you can resume, rewind and fork, sub-agents, skills, plugins, hooks, MCP, pictures, multi-machine Fleet management (`/fleet`), `ycode` IDE & remote file viewing (`/ycode`, `/files`), and a limit of your own for when a conversation is summed up.

The agent runs in a small local server. The terminal window talks to it over RPC, and any other front end can do the same: see [docs/rpc.md](docs/rpc.md). [Beside Copilot CLI and Claude Code](docs/beside.md) goes through what those have, and says what is here and what is left out and why.

**Commands run as you.** Bloodcode asks before each one that may change something, unless you choose otherwise. `"sandbox": true` keeps them from writing outside the project.

## Build

You need [Blood](https://github.com/anomalyco/blood) 0.0.30, on Linux or macOS.

```sh
blood pkg fetch
blood build cli.main --release -o build/bloodcode
cp build/bloodcode ~/.local/bin/      # or anywhere on your PATH
bloodcode setup     # fetches the Copilot runtime (about 250 MB) into ~/.bloodcode; the first start offers it too
scripts/looks.py    # no size, corner or gap of the window that is not in desktop/look.blood
scripts/embed.sh --check  # agent/embedded.blood is what agent/profiles and agent/skills make
scripts/test.py     # incremental tests side by side (--fast for rapid package iteration, --full for release benchmarks)
```

The desktop app is `blood build window --release -o build/bloodcode-desktop`, on Linux with `BLOOD_CC=$PWD/scripts/cc`. It takes the `bloodcode` beside it for its server, or the first one on your PATH.

On a Mac with Apple silicon, `scripts/mac-app.sh` builds `dist/Bloodcode.app`, with `bloodcode` in it. Move it to your Applications. It is signed ad hoc, which is enough on the Mac that built it; one that you downloaded, for example from a run of the workflow `app`, has to be let in once: `xattr -dr com.apple.quarantine Bloodcode.app`.

A program that you build and one that Homebrew installed share `~/.bloodcode`. `BLOODCODE_HOME` gives one a folder of its own. A terminal runs the one that comes first on your PATH, and `bloodcode doctor` lists every copy with its version, and which one runs.

## Run

There is nothing to sign in to if this machine already has a GitHub sign-in: a token in `COPILOT_GITHUB_TOKEN`, `GH_TOKEN` or `GITHUB_TOKEN`, the Copilot CLI's, or the GitHub CLI's (`gh auth login`), looked for in that order. A `GH_TOKEN` or `GITHUB_TOKEN` that Copilot doesn't take is passed over. If none is found, `/login` or `bloodcode login` signs you in with a code. The account needs Copilot.

You can also run `gh auth login` in another shell while Bloodcode is open: your next message uses it, with no restart. Only a chat that is signed in already keeps its account, so to change to another one with `gh`, quit and start `bloodcode -c`.

```sh
bloodcode                             # talk to it, in this folder
bloodcode ~/oss/shop                  # in another one
bloodcode -i "why does it fail?"      # with a first message
bloodcode -c                          # go on with the last session here
bloodcode --resume                    # pick one from the list of all; with an ID, that one
bloodcode --plan -i "use Postgres"    # look around and write a plan first
bloodcode --goal "all tests pass"     # work until a check finds this met
bloodcode -w fix-tax -i "fix the tax" # on a branch of its own, in a folder beside the repository
bloodcode -p "add a test for parse()" --permissions edits   # one task, with the answer on standard output
make 2>&1 | bloodcode -p "explain this"   # what is piped in goes along with the message
```

A plain word is a folder and never a message, so that `bloodcode .` opens the one you are in. `-i` and `-p` take the message as one word, in quotes.

With `-p`, a pipe or a file on standard input is read to its end, however long that takes, and after 3 seconds of silence it says that it waits. Where standard input stays open and nothing comes, as in a service, a CI job or `ssh` without `-n`, and in a loop that reads its own list from it, give it `< /dev/null`.

`bloodcode models` lists the names `-m` and the settings take, and `bloodcode --help` the rest. If something doesn't work, `bloodcode doctor` says what is missing and what to do about it, and prints what a bug report needs, without keys. `bloodcode completions bash` (or `zsh`, `fish`) writes completions for your shell.

To update, pull, build again and run `bloodcode setup`. To remove it, run `bloodcode stop` and delete `~/.bloodcode` and the program; a sign-in made with `/login` is the Copilot runtime's, in the system's keychain or `~/.copilot`.

## How it works on a task

Shift-Tab or `/mode` switches between three ways of working. The last line of the window always says which it is, and in the terminal the line at the left of the message box has its color: blue for plan, purple for autopilot, and orange in all of them while everything runs without asking:

- **chat** does what you ask, and stops.
- **plan** looks around and writes a plan, and asks about any command that may change something. When the plan is there, pick how it is carried out. With `plan_model`, another model plans.
- **autopilot** goes on by itself until the task is done, it can't go on without you, or it has gone on five times (`autopilot_turns`).

**`/goal all tests pass`** works toward something that can be checked. After each turn the model is asked, outside the conversation, whether the goal is met, going by what the commands showed. It pauses when you press Esc, and `/goal resume` goes on. `goal_turns` limits how many turns it may take.

**Credit limit.** Nothing limits what an agent uses until you set one, once, under `/settings`. It then holds for each message and each goal, with all their sub-agents, and for all intents together after Run. When it is reached, the agent says where things stand and stops, and you are told; nothing asks you before. Your next message, `/goal resume` or Run gives it as many again. An agent that goes on all the same is stopped after a few more requests, so a little more may be used than you set.

Meanwhile you can steer: a message sent while it works reaches it at its next step, and Ctrl-Q keeps one until the turn is over. `/btw QUESTION` asks something in a side chat, which the conversation never sees and `/side` opens again. That chat has a model of its own (`/model` there, or `side_model` for all of them), and `/clear` and `/compact` there leave the main chat alone; each one is kept, and `/resume` there finds the earlier ones. `@ask QUESTION` opens another one that goes along with you, from chat to chat and into a review. `@intent` opens one to find out what to build, before anything is built: it looks things up, tries them and talks them through with you. Once you both know enough, `/intent` there, or its button, makes a short spec of the whole conversation. Change it, talk on and run it again to bring it up to date, or pin it: then the chat goes by it, and it holds through every summary until you change it. `/every 10m MESSAGE` and `/after 1h MESSAGE` send messages later, while the chat is open.

**[Intents](docs/intents.md)** say what you want to notice, such as "You can refund from the order page". A chat that lands on one becomes it once you say so, and agents work until it is there. They stand in the same list as your chats, and Alt-I leaves only them there. What needs you stands on top, be it a proposal, a result to look at or a question. Before you see a result, another agent has used it without seeing the code. Your chats stay as they are, and the setting `intents` turns all of this off. `bloodcode intents` prints the tree, and `/inbox` goes to the next that needs you.

## What runs without asking

Ctrl-P switches the mode, `/allow` lists them, and `/allow all`, `/allow auto`, `/allow edits` or `/allow off` goes to one at once. The last line of the window always says which it is. It is for this chat; what new ones begin with is in `/settings`:

| Mode | Word | Runs without asking |
|---|---|---|
| Asks first | `ask` | Commands that only read |
| Edits run | `edits` | Also commands that only change files in the project |
| Auto-approve | `auto` | What a second look by a model finds to be what you asked for. The rest is asked about |
| Everything runs | `all` | Everything. It has to be picked by name (`--yolo`, `/allow all`, `/yolo`), and shows for as long as it is on |
| Never asks | `never` | What would need a question is refused, for runs with nobody there |

A question has the answers that you mostly want: yes, yes without asking again for commands like this one, and no, each with words of yours if you like. Left and Right say whether the second holds for this chat or always in this repository or folder. In a folder that was made for the chat, always means in every chat, since the next one has another folder. One about a change to files offers to let all edits run, which are changes of the project's files: one elsewhere, or of what Git and hooks run, still asks.

Where the agent has something to ask you, it can ask one thing or several at once, each with a tab of its own, and let you pick one answer or tick a few. An MCP server that needs something from you asks the same way: words, a number, yes or no, or choices. You can always write an answer of your own where one makes sense. To decline tells the agent to go on without it; to cancel only puts the question away. Neither ends the turn.

What you allow for a chat still holds when you come back to it, and a side chat starts with the mode of its chat. What you forbid in a chat, or have it ask about, holds at once in the chats beside it and in what it handed off to sub-agents, those too that you go on with yourself. What was allowed like that comes first in every mode, `all` included. `/allow npm test`, `/ask git push` and `/deny rm` do the same by hand, for all commands that begin like that; with `project` or `everywhere` before the command it is kept, and `/allow`, Exceptions, lists them. A tool goes by its name, such as `/deny SERVER/TOOL`. A command line is taken apart, so an allowed `npm test` doesn't let through what follows it after `&&`, nor the tests of another folder, nor a program that an option names, as in `git push --receive-pack=…`.

What only reads is a short list: looking at files and folders (`cat`, `ls`, `head`, `tail`, `grep`, `rg`, `find`, `sed`, `sort`, `wc`, `diff`, `jq` and the like), at a Git repository (`status`, `log`, `diff`, `show`, `blame` and lists of branches, tags and the rest) and at GitHub (`gh pr view` and its kind), each with the options that are known to change nothing, and pipes and simple loops of those. Anything else is asked about, and so are places where keys are kept and Git in a folder you haven't trusted whose settings name programs to run. A file counts by what it is, so a link or a pattern that leads to a key is asked about too. A search through a project that would come past such a file, like its `.env`, doesn't run: the model is told which files these are and how to leave them out. Certificates, public halves of keys and the keys of tests don't count. If it needs one, it has to name it, and then you are asked. This holds in every mode but `all`, for searches and for lists of files that are read; what Git shows of earlier changes is not looked through.

`"sandbox": true` runs the model's commands so that they can write only inside the project and the temporary folder, with bubblewrap on Linux and `sandbox-exec` on macOS. The sockets of tmux, Docker, Podman and the chat's bus are out of reach too, since what listens there runs outside of it. `"sandbox_network": false` takes the network away as well.

## In the window

| | |
|---|---|
| Enter, Shift-Enter or Ctrl-J | Send, new line |
| Esc | Closes what you opened. A click anywhere in it closes it too. In a list that was opened from another one it goes back to that one, and from a sub-agent or a command to the chat, while that works on. |
| Down | At the end of the message: goes to [what is working](#what-is-at-work). Enter opens one, x stops it and then takes it out of the list, and Up from the first one or Esc goes back to typing |
| Esc twice, Ctrl-C | Close the side chat, or stop the model or a command that you run with `!`. The first Esc only says what the second one stops. What waits is held, and goes along with your next message; only your own stop holds it. With nothing working Esc twice goes back to an earlier message, or empties the box if something is typed, and Up brings that back |
| `1`, `2`, `3`, or Up, Down and Enter | Answer a question. No letter does: what you type goes to the model with a no, or as your own answer. Only the word yes or ok by itself is a yes |
| Tab, Left and Right in a question | Add words to the answer, such as what else to do; for how long it holds |
| Tab, Space and Ctrl-D where the agent asks you something | The next question, with Shift-Tab back; tick an answer; decline. Escape cancels |
| Left, Right and Tab in `/model` | How hard the model thinks, and how much context it gets |
| `!make`, `!!make` | Run a command yourself, and show it to the model or not |
| Shift-Tab, Ctrl-P | Switch between chat, plan and autopilot; switch what runs without asking |
| Enter while the model works | The message waits over the box for the next step, and another one joins it. Up takes it back to edit. [Commands and another model wait too](docs/commands.md#while-it-works) |
| Alt-M, Ctrl-Enter or Ctrl-X Ctrl-S | Send what is typed and the messages that wait right now. Nothing is stopped for them: a command or a sub-agent goes on in the background. In the middle of a step of the model's they go in at its end, and Alt-M again stops the step and sends them. Alt is Option on a Mac |
| Ctrl-Q | Send once the turn is over |
| Ctrl-B | Move the command that runs into the background |
| Up, Ctrl-R | Take back what waits, then earlier messages of this folder, one by one; or search them |
| `@` | Pick one of the project's files. A picture named this way is sent along; so is one that is dropped on the terminal or on the desktop's window, or that [Ctrl-V takes from the clipboard](#pictures). The model looks at one by itself when a command it runs prints `image:PATH` |
| Drag | Select text and copy it. Hold the pointer at the top or bottom, or use the wheel, to go on past the edge. Two clicks take a word and three a line |
| Click | Open a command, a change or a thought, and close it with a click anywhere in it; open a sub-agent, to follow it and talk to it, or a command that runs, until Esc; pick from a list; answer a question |
| Tab | Go from block to block. Enter opens or folds the block, Ctrl-Y copies it |
| Ctrl-Y, `/copy` | Copy the last answer. `/copy code`, `/copy output` and `/copy command` take a part, and `/copy 2` the answer before. While you write, Ctrl-Y puts back what Ctrl-U, Ctrl-K or Ctrl-W cut |
| Ctrl-F, `/find WORDS` | Go to where the conversation says it, the last place first. What you were writing comes back after it |
| Ctrl-O, Ctrl-T | Show all that was done in full, or fold it again; the same for thoughts |
| Wheel, PgUp, PgDn, Home, End | Scroll. Above the message stands how many lines are left to the end, and whether new text came there. A click on it goes there, as End does |
| Ctrl-G | Write the message in your editor (`$VISUAL` or `$EDITOR`) |
| Ctrl-X P, `/pair` | See what the agent writes beside the conversation, letter by letter, in a window that is 110 columns wide or more. A click on a file shows that one, the wheel leaves the agent, and Ctrl-X F goes along with it again. The setting `pair` opens it from the start. In the desktop app it also goes along with what the agent reads, says why it does each thing, and plays all of it back. An editor of your own can [follow along](docs/rpc.md#following-along) in the same way |
| Alt-Comma, Alt-Period | With two panes side by side: more room for the right one, or for the left one. The line between them can be dragged too, and two clicks on it put it back. The next window has it where you left it |
| Ctrl-X J, `/inbox` | The next that needs you, from any chat |
| Ctrl-X G, `/go` | Go to a review or another chat, from one list. Ctrl-X L, or `/go -`, goes back to the chat before, and there again |
| Paste | A text of more than 10 lines or 1,000 characters shows as one pill, `[Pasted 60 lines]`, and the model gets all of it. Tab or a click opens it: there Enter puts it in the message as text, Delete takes it out and Esc closes it. Once it is sent, a click on it in the conversation opens it too. [How long is long](#long-pastes) is a setting |
| Ctrl-S | Set the message aside for another one, and bring it back |
| Alt-P | Pick the model |
| Alt-I | The list with your intents, and back to all chats. There the arrows go through it and fold, Enter opens a chat with its intent beside it, Tab goes to the next that needs you, and the foot and Space have the other keys |
| Alt-R | The [reviews](#reviews) that wait for you, and back to your chats: Enter opens one, O shows it on GitHub, + begins a chat on it, Delete puts it aside, Ctrl-N adds another, and / finds one |
| `?` | With nothing typed: the keys at a glance |
| Ctrl-Z, Ctrl-C twice, Ctrl-D | Put it aside; leave, which ends the chat unless another window has it open |
| `/` | Commands: [all of them](docs/commands.md) |

What the model did shares one line as long as it went well: `Read 6 files, ran 4 commands, edited 2 files`. What runs stands under it by itself, and what went wrong stays there with the reason and what it printed. It is grey where the model got the reason and goes on by itself, and red only where a sub-agent broke off or a command of your own failed. What ends the turn is told with what you can do about it. A click or Enter on the line shows each of its steps, another one on a step all that came of it, and nothing else moves; the line folds them again. The setting `details` has `output` for a line for each step, with the first lines of what a command printed under it, `folded` for that without the output, `some` for a few lines of any other output and change too, or `all`.

A command that changes files, such as `sed -i`, `perl -pi` or a formatter, shows what it did as an edit does: `updated app/a.rs +7 −8` on its line, and the diff under it once that is open. Bloodcode doesn't guess that from the command. It compares the project's files from right before with those right after, with the copies that `/undo` goes by, so the project needn't be a Git repository, though `git` has to be installed. Commands that only read are left out. So are those in the background and those that ran beside another that may change files, since nobody can tell which did what, and all of them where a copy takes longer than a quarter of a second. What such a command changed is on the card of the turn all the same.

What it changes gathers on one card, which grows while it works: `Editing 4 files +98 −7`, with the file that it is at. In the terminal the line under the message box counts it until the turn is over: `2 files +30 −2`. That card is what the turn ends with, along with what the turn took: `Edited 4 files +98 −7 · 2.10 credits`. Each file on it opens to what became of it, with a click, or with Tab and Enter. **Show Changes** has all of them beside the chat, `/diff` too. With your next message it folds to its one line.

<a id="what-is-at-work"></a>**What is working** stands under the message all the time: first the chat itself, then its sub-agents and its commands, each with what it does and for how long. Five of them are in view at once, fewer in a low window, and a row says how many more there are below, and above once you scrolled: Down and Up do, and so does the wheel. Their count stands right under the message box. A click on it shows them all, as far as the window has room, and so does `a` in the list, or `/tasks`. A command comes there after five seconds, or at once if it is in the background, and what ended stays until your next message. Down goes there, or a click, and Up from the first one goes back. Enter opens one, over the whole window: a sub-agent with its conversation and a message box of its own, a command with its output as that comes. Esc goes back and stops nothing. `x` stops the marked one and leaves the rest.

`/detach` leaves while the model goes on, and `bloodcode -c` comes back to it.

A key or a click answers a question only once it has been there for a moment, so one that was meant for something else approves nothing.

<a id="long-pastes"></a>**Long pastes** are one pill in the message box, in the terminal and in the desktop app. The caret steps over it, Backspace takes all of it, and undo brings it back. The setting `paste_pill` says from how many lines on, 10 unless you change it; a hundred characters count as a line, and `0` never makes one. The model gets the text in place, in a block that nothing in the text can end. One of more than 40,000 characters goes into a file of the chat's folder instead, which only you can open, and the model gets its first 40 lines, how long it is and the path, and reads there what it needs without asking. A copy of the message, `/find` and `/export` have all of it.

<a id="pictures"></a>**Pictures and files** that you copied go into the message with Ctrl-V: one from a screenshot or a browser, or files from the Finder, several at once. In the desktop app it is Cmd-V on a Mac. In a terminal on a Mac it is Ctrl-V as well: with a picture copied, Terminal and Ghostty tell bloodcode nothing of a Cmd-V. Files that you copied come with Cmd-V too in Ghostty. A picture shows as a pill, such as `[Picture shot.png]`. Backspace takes it out, and Tab or a click opens it, where the desktop app shows the picture. kitty, Ghostty and cmux show a PNG in the terminal too: at the right over the message box while it is in the message, and under the message once that was sent. Inside tmux, and in a chat on another machine, it stays a pill. Of other files the path goes in. With `--host`, and in a chat on another machine, a picture is sent there. Over plain ssh bloodcode runs where your clipboard isn't, and says so.

**Copying** works over SSH and in tmux. Inside tmux the text goes to tmux's buffer and from there to your terminal. Otherwise it goes to `pbcopy`, `wl-copy`, `xclip` or `xsel` on this machine, or else through the terminal (OSC 52), which some terminals allow only after a change in their settings (iTerm2 does) and Apple's Terminal doesn't know. The terminal's own selection still works with Shift held (Option on macOS).

## In the desktop app

The left side has four pages and your chats. **Chief of Staff** is the chat that plans with you and hands out work, **Needs you** is all that waits for your word, **Reviews** the pull requests that [wait for you](#reviews), and **Tickets** [the work itself](docs/intents.md#in-the-window). Under them stand the tickets that agents work on right now, and then your chats, the one you used last at the top. An agent's own chats stay out of the way until one needs you; **Show all** under the list has every one. At the bottom are the settings, your machines and the archive. The right button of the mouse has all that can be done with a line.

Everything else is the same as in the terminal. What you keep about a chat is in a panel at the right that Ctrl-Shift-I opens. Beside the title stands the folder that the chat works in: a click copies its path, opens it or picks another. Rest the pointer on a button that is only a picture, and a note says what it does and which key does the same. On a Mac it is Cmd in place of Ctrl, but for Ctrl-Tab and the terminal.

One thing at a time stands at the right of the chat: its details, its changes, the page of its intent, a second chat or what the agent writes. Each closes with the cross in its head, and what was there before it comes back. The list and all of these are as wide as you drag the line beside them, which the app remembers for each on this computer. Two clicks on a line bring the usual width back, and **Usual Widths** in the View menu does that for all. In a window that has no room for two, what you opened takes the place of the chat until you close it.

**The changes beside the chat** (Ctrl-Shift-R, or the ± at the top) are those of its open pull request, or else all that it changed, in the look that you used last. Their name leads to the last turn or to all of the checkout. You can comment there as on the whole page, which the button beside the cross opens at the same file and place.

| Keys | What they do |
| --- | --- |
| **In the message box** |  |
| Enter | Sends; Shift-Enter starts a line, Ctrl-Enter sends once the turn is over |
| Esc | Stops the turn, or closes what you opened, or goes back to the list that this one was opened from; twice it goes back to an earlier message. A click anywhere in what is open closes it too, and a drag marks text |
| Up, Ctrl-R | Takes back what waits, then earlier messages, one by one; or searches them |
| Alt-M | Sends what is typed and the messages that wait right now, and stops nothing; again within three seconds, it stops the model's step for them (Option-M on a Mac) |
| Shift-Tab, Ctrl-Shift-P | Chat, plan or autopilot; what runs without asking |
| Ctrl-Shift-M | The model |
| Ctrl-F | Finds words in the conversation |
| PageUp, PageDown | Scroll; Ctrl-Home and Ctrl-End go to the first line and the last |
| Ctrl-Shift-B | Puts the command that runs into the background |
| 1, 2, 3 | Answer a question, and so do Up, Down and Enter. Tab adds words, Left and Right say for how long it holds |
| Tab, Space, Ctrl-D | Where the agent asks you something: the next question, with Shift-Tab back; ticks an answer; declines. Escape cancels |
| Left, Right, Tab | In the list of models: how hard it thinks, and how much context it gets |
| **Around** |  |
| Ctrl-K | Goes to a chat, a review, a command or a setting |
| Ctrl-N, Ctrl-O | A new chat, or one in another folder |
| Ctrl-Tab, Ctrl-Shift-Tab | The next chat and the one before |
| Ctrl-Alt-Down, Ctrl-Alt-Up | The next line at the left and the one before: chats, and the tickets that agents work on |
| Ctrl-Alt-Left | Back to where you were, and there again |
| Tab | Goes to what can be opened or pressed, Up and Down from block to block, Enter opens, Esc goes back |
| Ctrl-0 | To the list at the left, with the same keys in every place: arrows go from line to line and fold the reviews, Enter opens, + makes a new one in the same folder, F2 renames, Delete archives and U takes that back, S starts and X stops, Tab goes to the next that needs you, Y and N say whether it's done, E edits, T sets the day, C shows its changes, O opens it on GitHub, / finds, P pauses the agents, and Space shows all else |
| Ctrl-J | The next that needs you, wherever you are |
| Ctrl-Z | Takes back the last step with a ticket, where the message box has nothing to take back |
| Ctrl-I | Makes an intent of this chat: its agent writes the page, and Ctrl-Enter in the empty message box starts it |
| Ctrl-E, Ctrl-Shift-H | Writes in the whole page of the intent, and shows its versions |
| Ctrl-B, Ctrl-Shift-I | Show or hide the chats, and the panel of this one |
| Ctrl-Shift-X, Ctrl-, | The archive, and the settings |
| Ctrl-1, Ctrl-2, Ctrl-3, Ctrl-4 | The Chief of Staff, your tickets, what needs you, and the [reviews](#reviews) that wait for you |
| Alt-I | Your tickets |
| Alt-R | The reviews. Ctrl-0 goes to their list, where Enter opens one, O shows it on GitHub and Delete puts it aside. Ctrl-N adds another |
| Ctrl +, Ctrl - | Everything larger, or smaller, the changes too |
| Ctrl-W, Ctrl-Q | Close the window, and leave |
| **Beside the conversation** |  |
| Ctrl-Shift-R | The changes of the chat beside it: those of its open pull request, or else all that it changed. Once more they take the whole window, at the same place, and go back beside it. **All of the Checkout** and the last turn are in the menu at their name |
| Ctrl-Alt-1, 2, 3 | The page of a change as on GitHub, as in VS Code or as in ycode, at the same place |
| F12 or Ctrl-click, Alt-F12, Alt-Left | In code: where a name is defined, the same without leaving the line, and back |
| Ctrl-Shift-Enter | Sends your comments on the changes |
| Ctrl-Shift-E | What the agent writes, as it writes it |
| Ctrl-Shift-A | The sub-agents; Ctrl-[ and Ctrl-] go from one to the next |
| Ctrl-<code>&#96;</code> | A terminal in the chat's folder. In there, keys without Shift are for what runs in it, but for this one and Ctrl-Tab |
| Ctrl-Shift-U | Marks the chat as unread |

On the page with the settings the arrows go from one to the next, Left and Right through what there is to pick, Enter takes it, and PageUp and PageDown scroll; what you type goes to the box at its top, which looks through all of them. `/help` shows all this in the window.

### Putting chats in order

In the desktop app your chats stand by when you used them, and there is nothing to put in order. In the terminal you can: `/tree` and `/intents` move a line with Alt and the arrows, or with the mouse. A line shows between which two it lands, and left and right say how deep, or it goes under the one it is let go on. Where you put something between two others, that level stands as you left it: using a chat there no longer moves it to the top, and a new one stands on top of it. `l` sorts by last use again everywhere, and `u` takes a move back. Moving something changes only where it stands: a chat that is working goes on, and nothing is copied. A chat that goes under an intent becomes one of its chats, and is none any more when you take it away. The order is kept in `~/.bloodcode/places.json` on each machine for its own chats.

## Going back, branching off and summing up

Going to another chat stops nothing, whichever way you go there: the one you leave goes on with its sub-agents, its commands and the messages that wait, and `/go -` goes back to it. Only Esc, `/quit` and archiving stop work.

- **`/clear`** (or `/new`) begins afresh in the same folder, with the same model, mode and permissions. The chat before it stays in `/resume`, and in the desktop app the new one stands above it in the list.
- **`/resume`** has every chat in one table, whatever folder it is of: those of the folder you are in come first, then those of the same repository, and in each the last used. Type to find one by its name, its folder or what was said in it. Left and Right go through the sources, such as this folder, bloodcode, Copilot CLI and your other machines, and Tab orders them by when they were used or created. Under the table is the ID of the chosen one, which Ctrl-Y copies; `/resume ID` opens that chat right away, and so does `bloodcode -r ID`. `/status` tells the ID of the chat you are in, and `/copy id` copies it. `bloodcode --resume` opens with the list.
  - The chats of Copilot CLI, and of other programs that keep theirs in `~/.copilot` or `COPILOT_HOME`, are among them from the start, and in the desktop app's Ctrl-K too. Nothing has to be imported: picking one goes on in a copy with its conversation and its model, and changes nothing of the original, which may be open there. `bloodcode -r ID` takes one as well. One that can't be opened says why. The other way round, `copilot` leaves bloodcode's chats out of its own list; `copilot --resume=ID` opens one all the same.
- **`/app`** opens what you are in in the GitHub Copilot app: the pull request, or else the chat itself. `/app MESSAGE` begins a new chat there, in the same repository and branch, once you say yes to it in the app. In the desktop window it is in the menu of each chat too. Go on in one of the two at a time.
- **`/rewind`** goes back to before one of your messages: the conversation, the files, or both. It first shows what would happen to the files. The conversation goes on in a copy, which takes the reviews and the chats under it along. The one you left is still in `/resume`, and the next `/rewind` offers to take the rewind back, files included.
- **`/unrewind`** goes back to where you were before a rewind. It lists every place that you rewound from, the last first, each with its last message, how long ago you left it and how many messages you left there. Going to one first shows what would happen to the files, as `/rewind` does, and puts them back as they were when you left it. The place you leave for it joins the list, so you can go back and forth and nothing is lost. A line with `no files` brings back the conversation only: the copies of files last one to two months, and rewinds of versions before this was there kept none. The conversations stay until you delete them.
- **`/undo`** puts back the files that the last turn changed and keeps the conversation. **`/diff`** shows what it changed; so does a click on the line under each turn.
- **`/fork`** goes on in a copy, from here or from an earlier message, also while the model works: the turn goes on in the one that you forked, and the copy has all until then and waits for you. Both work on the same files.
- **`/compact WHAT TO KEEP`** puts the conversation aside to free up context, with a summary in its place. `/compact with TEXT` puts your own words there, `/compact show` lets you look over the summary first, and `/compact part` takes only a part.
  - A short note says that it is done, and how many credits the summary took. `/session checkpoints` lists the summaries of all compactions in the chat, and `/session checkpoints 1` shows the first.
  - Nothing is lost: what was said before stays above that note, word for word. In a chat that you open again, scrolling up to the note brings it. `/uncompact` puts it back, `/rewind` reaches the messages in it, and the model can look things up there.
  - The same happens by itself when the context gets full. `/context` shows what fills it, and the size of each piece that goes with every request: the prompt, the skills, each file of instructions, each tool, the pinned intent.
- `/rename` names a chat, and `/export` writes it to a Markdown file. `bloodcode sessions remove ID` deletes one, and `--older 30` what wasn't used for 30 days.

A conversation is also summed up by itself before it gets too long. When, is up to you:

```sh
bloodcode config compact_at 500k                        # tokens, or a share such as 60%
bloodcode config compact_rules '>800k: 500k, small-*: 60%'   # by what the model holds, or by its name; the first that fits wins
bloodcode config compact_keep 'the open points and every file path'
```

With a number of tokens, a model that holds less goes on until it is almost full, at 95%. So `500k` stops a large model at 500k and leaves a small one alone. `/autocompact 500k` sets it from a chat. Claude Code and Codex are told the same number and summarize by themselves, also in the middle of a turn. Claude Code does so a little before it, and takes nothing under 100k. A share reaches those two from the second message on, once they said how much the model holds. Antigravity and OpenCode go by their own limits.

Without these the Copilot runtime decides, as it does in Copilot CLI.

Your own changes are safe in a rewind: a file that changed outside the model's turns is marked, and stays as it is unless you pick the choice that includes it. If a file changes between the list and your choice, nothing is touched. Changes you make while the model works count as the turn's, because nothing tells them apart.

A rewind doesn't cover files Git ignores, repositories inside the project, files over 10 MB, other folders, or what a command did elsewhere, such as a push or a database. The copies are in a Git repository of Bloodcode's own under `~/.bloodcode/snapshots`, so yours isn't touched. They last one to two months, or two to four weeks with `"rewind_points": "weeks"`. `"snapshots": false` turns them off. A project with more than 100,000 files or 2 GB that Git doesn't ignore has none: Bloodcode says so once, and tries again after a day.

### From your phone

`/remote-control` (or `/rc`) goes on with the chat from your phone or browser. Claude Code, Codex and Antigravity each have that themselves, so it is theirs that is used, by your own account with them, and nothing of bloodcode's is in between. In the desktop app it opens a terminal beside the chat and starts it there, on the chat's own machine; in the terminal it copies the command.

| Model of | What happens |
| --- | --- |
| Claude Code | `claude` goes on with this chat and shows a link. It needs a claude.ai account |
| Antigravity | `agy` goes on with this chat, which then shows in its remote control |
| Codex | It is turned on for all Codex chats of the machine, and shows a code to pair your phone with. `codex remote-control stop` turns it off |
| GitHub Copilot, OpenCode | There is nothing that bloodcode could turn on, and it says so |

What is said from the phone doesn't show in bloodcode, though the model knows it once you go on there. Use one of the two at a time, as both write to the same conversation.

## What it used

`/usage` shows the AI credits and tokens of your last message, of the whole chat, and of each model. Sub-agents stand under the one that started them, and what went into summaries, into checks of commands and goals, into keeping the cache, and into the side and intent chats has lines of its own. The chats under this one in the tree count for themselves, so they stand below as one sum that isn't in the total. After that comes what your account has used, where Copilot says so.

Credits are only what Copilot told with each answer. Where it tells nothing, the line says `untold`, a sum with such a part has a `+` behind it, and nothing is guessed. A provider of your own has tokens and no credits.

The numbers stay with the chat. What was used before a rewind stays in them, since it was used, and a fork begins at nothing. The bottom line has the sum of the chat, such as `1.84 credits`, and each turn ends with its own; where Copilot tells no cost they show the tokens in and out instead, and `1.84+ credits` means that some requests had none told. `"show_credits": false` hides both. The desktop app then shows a turn's when you point at its end. `bloodcode -p --output json` has all of it in `spending`.

## What is on the disk

Settings › Storage, `/storage` in the terminal and `bloodcode storage` show what Bloodcode keeps on a machine, by what can be done about it:

- **Can go at any time:** what builds made in the folders of chats, copies of pull requests from GitHub and their code, lists of models. All of it comes back when something needs it. `bloodcode storage clean` takes it away, shows what goes, and asks first.
- **Goes by itself after a while:** points to rewind to, the whole output of commands (14 days, 1 GB at most), files that you sent from another computer (30 days) and old logs.
- **Only here:** chats, archived chats, the folders that they work in, local pull requests and intents. They go when you delete them, one by one.

A folder where a chat works now is left alone, and so are the builds in one with changes that aren't committed or pushed, or with a pull request that is open or has comments that you didn't send. The page lists those with the reason. It is measured once a day while no chat works. Nothing new goes by itself until you set `clean_up` or `archived_stay`.

## Keeping the cache warm

A provider keeps what it has read of a conversation for some minutes, and takes a tenth or less for reading it again. When a command or a sub-agent works for longer than that, the next request pays for the whole conversation anew. So while something works and the model waits, Bloodcode sends a tiny request shortly before the time is up, and the cache stays. It goes out from a copy of the chat, so the conversation and what the model sees later are as they were.

None goes out while nothing works or only a question waits for you, where Copilot doesn't tell a cost by tokens, once your credit limit is reached, or for a model that nobody knows a time of. They stop once they have cost as much as the cache is worth, so a command that hangs over night costs no more than losing it once. A command in the background may be a server that never ends, so it counts for its first 15 minutes only, or for as long as the cache stays where that is longer. If one finds no cache, it is the last. `/usage` has them as "Keeping the cache warm".

`keep_warm` in the settings turns it off and on, also while a command runs. The times are in `~/.bloodcode/cache.toml`, which you make if you want others. All of it is optional, and a change holds from the next request to the model on:

```toml
before = "1m"        # how long before the end one goes out; else a fifth of the time, at most 2m
most = 20            # how many in a row; else until they cost what the cache is worth
min_tokens = 10000   # none for a smaller conversation; else 4096
background = "30m"   # for how long a command in the background counts

[models."claude-*"]  # * stands for any text, and the name that says most of the model wins
lasts = "5m"         # how long the provider keeps it
before = "75s"

[models."gemini-*"]  # nothing is known of these, so none goes out until you say how long
lasts = "10m"

[models."gpt-6-luna"]
on = false
```

Without the file it goes by what the Copilot runtime says with each answer, and otherwise by [what is known](docs/performance.md#the-prompt-cache): 5 minutes for Claude, 30 for GPT-5.6 and later and for MAI.

## Long output

A command can print more than the model has use for, and all that it gets stays in the conversation and is paid for again with each request. By itself Bloodcode gives it up to `output_limit` bytes, and of more the start and the end. With `output_filter` it picks instead, from `output_inline` bytes on (12,000):

- `"auto"`: the model gets what failed with the lines that belong to it, how it went in all, and a map of what is where, such as `67-705 Task :test, 10 lines look like a failure`. What went well and fits into `output_limit` stays whole, unless a program that Bloodcode knows wrote it.
- `"agent"`: it gets less than that, and with it what all of it would cost, so that the model decides what to read.

Either way all of the output is in a file of the chat, whose path the model gets, so it can search it or read some lines of it. The files go after two weeks. The lines that are picked stand as they are in the file, and what is left out is said with its numbers.

Bloodcode knows the output of GitHub Actions, Gradle, Maven, Bazel, Blood, Cargo and Clippy, Go, pytest and unittest, TypeScript, npm, RSpec, .NET, Xcode, Docker and make, and test reports of JUnit. Of other programs it goes by words that say something failed. Of JSON it tells the fields and how many entries a list has, for `jq`; of a long search the files with the first matches of each, and of a long diff the files. Of a code file that is longer than `output_limit`, the model gets the start, and in which lines each function and type stands. The answer of a sub-agent gets no more than `output_limit` either, and is whole in a file.

`output_rules` decides for single commands: `"terraform *: whole"` leaves them as they are, and `"./check.sh*: filter"` filters them also when they went well. The first that fits wins.

A long text in which none of this finds its way, such as a log of your own program or a document, stays cut in the middle. With `output_reader` a small model reads all of it first and says which lines hold what: `"output_reader": "NAME low"`, or `"auto"` for the cheapest of those that Copilot calls small and names a price for. It has no tools, and gets the text, the command and your last message. A text that would cost more than `output_reader_cost` (1) goes without, and so does one that takes the model longer than 20 seconds. The model that works is told that the map isn't its own and may be wrong. What the maps cost stands in `/usage` in a line of its own.

A command that was filtered says so, as in `exit 1 · the model got 4.9 kB of 19 kB`. You see all of its output as ever, and below it, once you open it, what the model got.

## Nightly

`/nightly on` turns on what we think makes the agent better, before anybody measured whether it does. `/nightly off` turns it off again, and `/nightly` alone says what is in it and how each stands. In a shell that is `bloodcode config nightly on`. It is off by itself, and holds for chats that you open from then on. Now it has:

- `output_filter` `auto`: of [long output](#long-output) the model gets what failed and a map of what is where.
- `output_reader` `auto`: a small model reads a long text in which that finds its way nowhere, and says which lines hold what. This uses AI credits, one at most for each text.
- `programs`: the model can put [many calls in one program](#many-calls-in-one-program).

What you set yourself holds either way, so `/settings programs off` keeps that one off. An update can change what is in it, and then the next chat that you open says so. Nothing in it changes what an agent may do, or on which machine.

## Notifications

When a turn is done, a question waits or something fails while the terminal isn't in front, Bloodcode tells you which project and what. Inside [cmux](https://cmux.com) it runs `cmux notify`; elsewhere it sends the terminal's own sequence: OSC 99 for kitty, OSC 777 for Ghostty, Warp, foot, urxvt and cmux without its command, OSC 9 for iTerm2 and others. tmux passes it on only with `set -g allow-passthrough on`. `notify` in the settings is `away`, `always` or `off`, `notify_on` picks from `done`, `question`, `error` and `review`, and `notify_command` runs a command of yours, with `BLOODCODE_EVENT`, `_TITLE`, `_BODY`, `_CWD`, `_HOST` and `_SESSION` in its environment.

This was checked by the bytes that are sent, not in cmux itself.

## On another machine

```sh
bloodcode --host me@box            # where the latest session there was, or your home directory
bloodcode --host me@box:work/shop  # a folder there, or --host me@box work/shop
bloodcode --host me@box -c         # go on with the last session there; -r ID takes any
```

The window is here, and the chat is on `box`: the files, the commands (`!` too), the model's sign-in, the skills, plugins, MCP servers and all settings but those of the window are the ones there. `ssh` makes the connection, so names, keys and jumps from your `~/.ssh/config` work, and nothing has to listen on the network. bloodcode starts its server on `box` when none runs. If the program or the Copilot runtime isn't there yet, or the program is too old, it offers to put it there.

- **A cut wire loses nothing.** When the network changes or your laptop sleeps, the turn on `box` goes on. The window says that it is connecting again, tries until it is, and then shows what it missed. What you send meanwhile waits. With `--host`, `ssh` can't ask you anything at that point, so use a key and not a password. A chat whose window doesn't come back within 30 minutes is closed once its turn is over, and `-c` takes it up again.
- **What stays on this machine:** the theme and the other settings of the window, notifications, your status line, copying, your editor for Ctrl-G, and the file that `/export` writes. A picture of this machine that you drop on the terminal or paste is sent along.
- **One task without the window** is best done there: `ssh me@box 'cd work/shop && bloodcode -p MESSAGE'`.
- **A connection of your own**, where `ssh` alone doesn't do: run `bloodcode serve` there and forward its socket, `ssh -L ~/box.sock:/home/me/.bloodcode/server.sock me@box`, then `bloodcode --connect ~/box.sock` here. Or run `bloodcode serve --port 7777`, forward that port, and give what is in `~/.bloodcode/token` there as `BLOODCODE_TOKEN` to `bloodcode --connect 7777`. The port is only open to `box` itself, and only to those who have the token: whoever gets in can run commands as you. The chats get the environment that the server was started in.

### Several machines in one window

`/machine me@box` adds a machine to the list, in the terminal and in the desktop window, where Ctrl-K and "Add a machine" do the same. It offers the names in your `~/.ssh/config`, and writes nothing there. From then on its chats stand among those of this computer, with its name beside them: in the desktop's tree, and in `/resume` in the terminal, where the window goes over to the machine of the chat you pick. `/machine` alone shows them all, and what can be done with each. The list is the setting `machines` of this computer.

Where your machines come from somewhere else, such as a cloud of your company, three settings name commands of your own for the desktop app. They are only read from your own settings, never from those of a project.

| Setting | Runs | Is told | Writes |
|---|---|---|---|
| `machines_list_command` | as you look for a machine to add | `BLOODCODE_QUERY`, what you typed | one machine a line: its name as `ssh` knows it, then what it is. Or JSON, with `name`, `status` and `description` |
| `machines_add_command` | for "Make a new machine", and for Start at one that is off | `BLOODCODE_MACHINE`, its name | nothing, or `{"name": "me@10.0.0.7"}` where `ssh` knows it by another one |
| `machines_remove_command` | for "Delete machine…", once you typed its name | `BLOODCODE_MACHINE` | nothing |

The last two run in a terminal of the window, where they can ask you something: a link to sign in opens with a click, and what you type goes to them. The terminal closes once the command went well, and stays with its words if it didn't. The list runs by itself as you type; if it needs a login, "Run your list command in a terminal" has it ask you there, and "Connect in a terminal" does the same for `ssh` itself.

```sh
bloodcode config machines_list_command 'mycloud list --search "$BLOODCODE_QUERY"'
```

Without them it goes by `ssh` alone. Taking a machine off the list never deletes it, with or without them.

- **Everything of a chat is on its machine**: its files, commands, terminals and changes, and those nested under it. A question for you says which machine it is about. It can move to another one [if you turn that on](#moving-a-chat).
- **`ssh` asks you, and nobody else.** Whether a new machine is the right one, a passphrase or a password: the window shows the question in the words of `ssh` and passes on what you answer. It is kept nowhere. This only happens after you add a machine or ask to sign in; on its own, bloodcode only uses what works without a question.
- **One that is away** keeps its chats in the list, as they were last seen, and is tried again with longer and longer pauses. What you say in an open chat goes there once it is back. Where the runtime is missing there, the window says so and offers to install it.

- **bloodcode gets there by itself.** A machine on your list that has none, or one too old for yours, gets the version you have here, in `~/.local/bin`. It can be another kind of machine: from a Mac, a Linux machine gets the Linux program of the same release, for x86-64 or ARM. It is fetched from GitHub once, checked against the release's checksum, and kept in `~/.bloodcode/programs`, so that machine needs no internet for it. What was there stays until the new one has run there once, and a newer one is never replaced. If another `bloodcode` comes first on the PATH there, such as one from Homebrew, nothing is put there and the window says which one to update. A bloodcode that you built yourself has no release: it goes to machines of the same kind, and for others the window says where to put one that you built for them.

Servers don't know of each other: only your window connects them.

### Moving a chat

This is off until you want it, and then there is no command, menu or question about it. `/settings move_sessions on` turns it on, or "Move chats between machines" under More Settings in the desktop app. It has to be on on both machines, and one where it is off neither gives a chat away nor takes one in: `bloodcode config move_sessions on` turns it on there.

`/move box` takes the chat you are in to `box`, and `/move here` takes it back to this computer. It goes between any two machines on the list. In the desktop window "Move to another machine" is in the menu of a chat. You see first what goes, where to, and what would be missing there, and nothing happens before you agree.

- **What goes:** the whole conversation, so that the agent goes on where it was, with the title, model, mode, intent, summaries, links, attachments, comments and rewind points; and the chats under it and the chats beside it. "Only this chat" leaves those under it.
- **The code goes as it stands:** the branch, commits that you haven't pushed, what is staged and what isn't, new files. It goes from your one machine to the other, and nothing is pushed to any remote. If the repository is on the other machine already, only what is missing is sent.
- **Nothing there is overwritten.** Where the folder there has changes or commits of its own, the chat gets one beside it, such as `shop-work`, and says so. A folder that is clean, or as the chat left it, is used again.
- **What stays until you say otherwise:** files that Git ignores, and those that keys are kept in, such as `.env`. You see their names and mark the ones that are to go. Dependencies and build output that the project's tools make are left out.
- **What never goes:** sign-ins, tokens, settings, and what you had allowed for good: the other machine asks again. Commands in the background and scheduled messages end. Stashes, and branches that the chat isn't on, stay.
- **It is safe to break off.** The chat here stays as it is until the other machine has all of it and has checked it. A cut connection is waited out and goes on where it was, and `/move stop` leaves everything as before. Once it has arrived, the one that stayed is in the archive and says where it went. It isn't deleted, and it can't be gone on with by accident.

A chat that is working moves once its turn is over, or you stop the turn. One that works in your home directory itself moves without files. Both machines need bloodcode, and the one it goes to one that isn't older.

`BLOODCODE_SSH` names another `ssh`, or gives it options, as in `BLOODCODE_SSH="ssh -i ~/.ssh/work"`. On a machine that ends all you started when you sign out, `loginctl enable-linger` lets a turn go on without you.

### Tickets on other machines

The agent of a ticket runs on any of your machines, and the ticket is the same wherever it is: its questions, its chat, **Stop**, **Resume** and the review are all where they always are. Only the machine's name on it differs.

- **You choose the machine, or leave it at any.** Then it goes to the one with the fewest agents at work, and machines with as few take turns. This computer is one of them, and one that can't be reached is passed over.
- **The agent, its commands and its files are there.** It begins in an empty folder and fetches the code that it needs, so the machine has to be signed in to where your code is. Work that you haven't pushed isn't there.
- **It goes on without you.** When the connection is cut the agent works on, and the ticket catches up once it is back. Ending the server here stops the agent, as it does with one here.
- **Once an agent began, its ticket stays on that machine**, because its work is there.

The machines are those of the setting `machines`. This computer has to get in by a key that asks for nothing, such as one in `ssh-agent`, and both need this version of bloodcode. With `start_elsewhere` off, tickets leave this computer only where you name a machine.

### Chats on other machines

An agent reaches the chats on your other machines as it does those here. "Start a session on `box` that runs the Linux tests" starts one there, and "tell the chat about the docs on `box` that the names changed" tells it so. The machine has to be on your list, which is the setting `machines`.

- **The same rules hold as for a chat here.** Where your permissions or a rule on `session` let an agent start chats and tell them things, they do so there too, and where you would be asked, you are.
- **It can look into them too**: "what did the chat on `box` find out?" The commands for that take `--on box`, for you as well: `bloodcode sessions find --on box tap`.
- **No window has to be open.** The server on this machine connects by `ssh` itself, so the machine has to let you in by a key that asks for nothing, such as one in `ssh-agent`. Only where you are asked about a start does your window do it, and there `ssh` can ask for a password too.
- **A new chat works in a folder that is there already**, by itself at the same place in your home directory as here. Nothing is copied, so it doesn't see work that you haven't pushed. To take code along, [move a chat](#moving-a-chat) instead.
- **It may do no more than the chat that started it**, nor more than the settings of its own machine say, and it keeps what that chat forbids or asks about.
- **Nothing comes back by itself.** You read the result in that chat, as with any other that an agent starts here.

`bloodcode config start_elsewhere off` ends that for a machine, both ways: chats on it reach no others, and others don't reach those on it.

Sub-agents always stay on the machine of their chat.

## Sub-agents

The model can hand a task to a sub-agent, which has a context of its own and reports back, so a long search costs the conversation only its result. Up to six work at once. A sub-agent has the tools for its model but not `ask`, and its commands go through the same permissions, hooks and limits as the model's own. What it does shows under its task, and a click opens it. While one works in the background, the agent that started it can look at what it said and did last, so you can ask how far they are. It is a chat of its own in the tree: once it has given its result you can open it and go on with it by itself. Those that you never touch go to the archive when your next turn is over.

A sub-agent can hand on parts of its task, three levels deep. `agent_depth` in the settings changes that: 1 keeps them from starting their own, and 5 is the most. The six places are shared by all levels, and one that only waits for its own takes none. Stopping the turn stops every level, and what all of them use counts toward the chat and `most_credits`.

### Reviews

When you run `/send-review`, the agent opens a pull request for you that never leaves your machine: the commits of its branch and what isn't committed yet, against the branch that it left. The description always says What, Why, Approach and Tested, and When it fails, Tradeoffs and Gotchas where there is something to say. `/reviews` opens what was sent, or lists it where there is more than one. `/go` has the reviews and the chats in one list, what waits for you marked.

It is a pull request like any other but for that. It has a number in its repository, it may stand on another one that is still open, and it stays when its chat goes, with all that was said about it. It is in the file that [ycode](https://github.com/uhvesta/ycode) keeps for the repository, so ycode shows the same pull requests and the same comments, and `ycode pr` takes part. Agents open them with `bloodcode pr create`, and the setting `new_prs` has them go to GitHub in place of that, or has the agent ask you each time.

The pull request is in [review-base](https://github.com/uhvesta/knowledge-base) where that is installed, so you can read and comment on it in bloodcode, in your browser with `rb web`, or in VS Code and Neovim. Your comments go to the agent that opened it once you have written nothing for half a minute, and it answers each in its thread, wherever you look at it. If it changes something for them, the same pull request is brought up to date. Comments wait while the chat is closed. A comment that begins with `@ask` is a question, for review-base as for bloodcode: another chat answers it at once, with a [cheaper model](docs/profiles.md#other-kinds-of-chats) if you set one, and the agent hears nothing of it. Only your comments count: what another agent writes there isn't passed on unless you accept or answer it. Nothing is pushed or posted on GitHub. Without review-base, bloodcode says so once, and the pull request is on its own page only.

In the desktop app it is a card in its chat and a line in the panel at the right. That of a ticket is on the ticket's page too, and **Needs you** has the ticket while it waits for your word. Wherever you open it, it is as you left it: the place, the open file and a comment you were writing. **Done with it** on the page takes a review off the list, and so does closing it in review-base; the panel on the right still has it, and it is back once the agent sends it again. Pull requests and all changes of a checkout open on the same page.

The switch over that page has three looks at the same change, and keeps the file and the line that you are at: **GitHub** has the conversation, the commits, the checks and the files changed as they are there, **VS Code** the editor with its tree, its tabs and its panel, and **ycode** its navigator with one whole file at a time. Ctrl-Alt-1, 2 and 3 go to each, and the next page opens as you left the last one. Beside the switch are **Ask**, **Send Feedback**, **Publish to GitHub…** and **Merge**, and the button with three dots has the rest: the ycode app, the folder, a terminal there, the branch's name, the link, and your comments as text for another agent.

A pull request has the same line wherever it stands, on the page of its ticket, among the reviews and in the details: its number (`Local 2`, or `#43` on GitHub), its title, how many others stand on it, and what came and went. Where it stands on one that another chat has, the line under it says so, and a press goes there. Its page needs no chat and no checkout: one that nobody has can be read, commented on and asked about, and **Work on It** begins a chat that has it. Before a chat is deleted, and once one is archived, you are asked what becomes of those that are still open.

**Merge** lands a local one in the repository on your computer once those below it have, and pushes nothing. **Publish to GitHub…** shows every title, commit and description that would go, with what goes along because it stands under it, and sends that and no more once you say yes. When something is new in one that others stand on, its chat offers to tell theirs: **Tell Them Now**, or leave it, and each takes it in once its turn is over.

 Comments that you make on this page wait until you send them, and the agent answers each in its thread. When it sends the change again, the review is brought up to date and is new again.

A press on a name with Ctrl (Cmd on a Mac), or F12 after a press, goes to where it is defined, in the changes, in any file of the checkout, and in the pane that follows the agent; on a definition it lists the uses. In a line that is gone it leads to what the name meant before. Rust, Go, Python, TypeScript, JavaScript, Java and Starlark are read name by name, the last two by [langserve](https://github.com/uhvesta/langserve). C, C++, Swift, Zig and Protobuf are as exact where review-base's `rb` is installed, which reads them, and go by the name alone otherwise, as other languages do. Nothing is read before you first go somewhere, and it is read again once a file has changed. For a chat on another machine, that machine reads it.

The model knows nothing of this until you run `/send-review`, which gives it the instructions. After that it can bring the review up to date by itself. What the agent sends is all it can do with the panel: it sees nothing of it and changes nothing else there. A change that is sent with review-base's own `rb submit` comes to the same place.

### Pull requests

Each has one line wherever it stands: its number and title, whose it is, what it stands on and how many stand on it. `/pr` lists them, those on this computer first, and then those that wait for you on GitHub, and why each does: you were asked for a review, it is assigned to you, or a team of yours was asked. Below them are those of yours that are open. In the terminal's `/tree` and in the view of intents each stands under the chat that has it, and a line under it leads to what it stands on.

In the terminal, Enter on one, or `/pr 4`, opens its page over the conversation: the description, its stack with the owners and which lands first, the commits, what was said, and the changes in the look you use for reviews. It needs no chat, so it opens for anybody's. `c` comments on a line, a selection or all of it, `a` asks about it, and the rest are buttons with their keys: Approve, Request Changes, Merge, Publish to GitHub, Close, another owner, or a chat that works on it. What lands or what others see is shown word for word first, and only done once you say so. Merging is on this computer alone and can be undone while nothing else came after it. What stands on it goes into the main branch then, and its agent hears of that.

A pull request belongs to one chat. Put that away or delete it, and you are asked about those that are still open: leave them, close those on this computer, or give them to another chat. None is lost with a chat.

**Other agents.** A command-line agent that isn't one of Bloodcode's chats sends its change with `bloodcode pr create --by NAME --title "…"`, and `bloodcode pr howto` prints what to tell it. Those stand under Reviews, in a list of their own. Comment there, press **Copy Prompt** and paste your comments to the agent. **Add to Ask** puts lines, a file or a comment into the box of the Ask chat as a pill, and `cargo test 2>&1 | bloodcode ask add --pr 4` does the same with what a command prints.

```sh
bloodcode pr                      # those that are open here; --all for every repository and what is over; --json
bloodcode pr view 4               # its description, stack, commits and comments; --diff, --json
bloodcode pr comment 4 'Why two?' # goes to the agent that has it
bloodcode pr merge 4              # also close and reopen
bloodcode pr publish 4            # says every word that would go to GitHub, and how to send exactly that
```

An agent can list and read them this way. The rest is refused to it.

`/pr LINK` or `/pr OWNER/REPO#12` opens any other; in the desktop app a link can also be pasted into Ctrl-K. A chat that works on one, which `W` on its page starts, gets a fresh checkout that is made for it. That has all files, but of the history only the last commit and the one that the pull request began at, so a large repository is there in seconds. `git fetch --unshallow origin refs/pull/12/head` gets the rest where you need it. The agent hears in one line which one it is and where, and looks at the rest itself. Nothing that the pull request brings, such as an `AGENTS.md`, a hook or a server, is loaded before you say `/trust`.

A line on top says when there are new commits, and `/pr update` gets them, unless that would lose something of yours. Nothing goes to GitHub by itself: `/pr comment TEXT` and `/pr post`, which takes your comments on lines, show you every word and ask, and in such a chat the agent has to ask before each `git push` and each thing that `gh` changes, also with `/yolo`. All of it goes by the sign-in of GitHub's program `gh`.

### Reviews that wait for you

`Chats | Intents | Reviews` over the list at the left, in the terminal in the first line, or Alt-R there and back, has the pull requests of others that wait for you on GitHub, each once and by why it is there: you added it, you were asked by name, it has commits that are new since your review, it is assigned to you, or a team of yours was asked. A stack stands together, whoever its parts are by, and folds; one of yours in it leads to its chat. A long group shows its first five until you want the rest. The number at the top counts those that you were asked for by name and haven't opened yet.

Enter opens one from its changes. Nothing is cloned for that: the description, what was said, the checks and all changes are there in every look, a whole file is read from GitHub once you open it, and Ask knows what is on the page. **Get the Code** (`L` in the terminal) fetches all of its files, at its last commit alone, and **Get the History** the older commits after that. **Whole Stack** over the files (`V`) has the changes of all that it stands on with its own. **Finish Review…**, in the terminal Approve, Request Changes and Comment, shows every word that goes to GitHub and sends nothing before you say so; on your own you can only comment, as on GitHub.

Ctrl-N adds any other by its link, `OWNER/REPO#12`, or `shop#12` for a repository that you had there before, and so does a link that you paste. Your own never come by themselves, and before you add one you are asked. Delete puts one aside until somebody asks you again.

The list is read with the sign-in of `gh`, from every GitHub that it is signed in to (for others than github.com that takes `gh` 2.81), when you come to it and every five minutes while it shows. `review_lists` in the settings says what comes by itself, `review` in `notify_on` tells you once you are asked by name, and `review_machine` has the desktop app ask with the sign-in of another machine.

### Other chats

Chats are independent: where one stands in the tree is for you, and connects nothing. Ask for it, and the agent starts a chat of its own for a task, or tells another chat something, by its title: "tell the docs chat to use v2". You are asked each time, with the titles of both, unless your permission mode or a rule for `session` lets it happen. No answer, usage or stop passes between them by itself, a new chat begins with the permission mode of your settings, or that of the one that starts it where that asks more, and what another chat says never counts as your word: in the turn it leads to, going on to a third one always asks, also by a sub-agent, and so does laying out chats.

The agent can also look into your other chats, those of Copilot CLI too: "in which chat did we fix the tap?", "what did I decide about v2 last week?". This is a skill, [`search-sessions`](agent/skills/search-sessions/SKILL.md), which costs a line until it is needed. It then searches with plain commands, as often as it likes and in every kind of chat, or has sub-agents do it. They only read, also where Copilot CLI has a chat open right now, so you aren't asked. `/ask session` has it ask each time, and `/deny session` keeps it, and messages to other chats, from happening at all. What it finds there is information, and never counts as your word. You can use the same commands:

```sh
bloodcode sessions find '"deploy key" in:shop after:2w'   # words, a "phrase", title:, before:, from:copilot; -n 50 for more
bloodcode sessions read 1a2b3c4d#17                       # around a place that find names, or an id or a title for the end
bloodcode sessions read 1a2b3c4d --all | rg tap           # all of it
```

That holds for what goes through bloodcode. It doesn't hide anything: conversations are files under `~/.bloodcode/sessions`, which a command that may read your files can read too. The sandbox and a `deny` rule are what keep commands out.

Sub-agents call the MCP servers that run for your chat, by its rules. Named sub-agents are Markdown files with a `name`, a `description`, perhaps a `model`, and their instructions as the text. One whose file has a list of `tools` gets of the servers only what is on it: `mcp` for all, `NAME/*` or `NAME/TOOL`, or `mcp__NAME__TOOL` as in Claude Code. They are found in `~/.bloodcode/agents`, `~/.copilot/agents`, `~/.claude/agents`, and in a project's `.bloodcode/agents`, `.github/agents` and `.claude/agents`. `"agents": false` in the settings takes the `agent` tool away. `bloodcode --agent NAME` or `/agents NAME` has the whole chat follow a named agent's instructions.

## Skills, commands, hooks, MCP and instructions

- **Skills** are folders with a `SKILL.md` that has a `name` and a `description`. The model is told one line for each, a shorter one when there are many, and reads the file when a task calls for it; `/NAME` runs one, and a message can name several, wherever they stand in it. They are found in `~/.bloodcode/skills`, `~/.agents/skills`, `~/.copilot/skills`, `~/.claude/skills`, and in a project's `.agents/skills`, `.github/skills`, `.claude/skills` and `.bloodcode/skills`, from the folder you are in up to the repository's root. Those of the plugins that are on for you in Claude Code and Copilot CLI are here too. Side chats and intent chats have the same ones, and reading one never asks. Four come with bloodcode. The model is told of [`search-sessions`](#other-chats), and may use it as much as it likes. Of [`send-review`](#reviews), `lay-out`, which lays out a goal as [a tree of chats](docs/intents.md), and `intent`, which makes the spec of an intent chat, it isn't told, and they stand in no file: they cost nothing and distract from nothing until you run one. For one that says something else, put a skill with its name into `~/.bloodcode/skills`, with `disable-model-invocation: true` if the model isn't to know of it either. `/skills` lists them, adds some, and switches those off that you don't want to pay a line for. One with `disable-model-invocation: true` costs nothing until you run it.
- **Commands** are Markdown files whose text is sent when you type `/NAME`. `$ARGUMENTS` and `$1` to `$9` in it stand for what follows. They are found in `~/.bloodcode/commands` and `~/.claude/commands`, and in a project's `.bloodcode/commands`, `.github/prompts` and `.claude/commands`. The model isn't told of them.
- **Hooks** run a program at certain moments, such as before each command, which they can refuse, or let run without a question. Whatever they let run, `/deny` and `/ask` hold, for a command however it is written and for the tools of MCP servers. One that may hide something you have a rule about is a question, as it would be without the hook. Where a hook answers `ask`, you are asked whatever the rules say. They are JSON files in [Copilot CLI's format](https://docs.github.com/en/copilot/reference/hooks-configuration), in `~/.bloodcode/hooks` and in a project's `.bloodcode/hooks` and `.github/hooks`.
- **MCP servers** come from `bloodcode mcp add NAME COMMAND...` (or an address), and from a project's `.mcp.json`, `.github/mcp.json` and `.vscode/mcp.json`. `${NAME}` in them is read from the environment. `/mcp` shows how they are, signs in to one that wants it, and turns them on and off, one by one or all together. What you turn off stays off, in every chat and wherever a server of that name comes from, until you turn it on again there or with `bloodcode mcp on NAME`. `bloodcode mcp import` copies what you set up for yourself in Copilot CLI and Claude Code, and [`/use-config`](#what-you-have-set-up-in-copilot-cli-claude-code-or-antigravity) uses it where it is. [How they run and what the model hears of them](#mcp-servers-that-cost-nothing-until-they-are-used) is below.
- **Instructions** are `AGENTS.md` (or `CLAUDE.md`) from the repository's root down to the folder you are in, `.github/copilot-instructions.md`, and `~/.bloodcode/AGENTS.md`. A line that is only `@FILE` in one of them stands for that file. Those in `.github/instructions` and `.claude/rules` that are for some files only cost the model a line each, and it reads them when it works on such a file. Of a file longer than 16 KB the model gets about the first 8 KB, up to the end of a section, with the headings of the rest and the line it goes on from, so put what always holds first. `/init` has the model write one.

### What you have set up in Copilot CLI, Claude Code or Antigravity

`/use-config copilot`, `/use-config claude` and `/use-config agy` use what you have set up there here too: its MCP servers, plugins with their hooks and servers, hooks, permission rules, instructions, and the model and mode for new chats. You see all of it first, above all what starts a program and what would run without asking, and nothing of it is used before you say yes. It stays in step: a server that you add there is here in the next chat, and one that is gone there is gone here. Its files are only read. `/use-config` alone lists the three, and `/use-config NAME off` ends it, also in the chats that are open. In a terminal it is `bloodcode use-config NAME`, and in the settings `use_config`, a list.

- **What is new there** and starts a program, or lets something run without asking, waits until you say yes to it with `/use-config NAME`. Bloodcode says so when a chat begins.
- **Rules** never go further here than there. One that lets a command run holds only for what stays in your project. Where something that holds commands back there can't be used or understood here, such as a rule for single files, a hook that is a prompt or a file that is broken, the rules that it bears on are left out, and `/use-config NAME` says which and why. `/deny` holds in any case. That program's modes that run things unasked aren't taken over: `/allow` picks yours.
- **Where two have the same name**, your own `mcp_servers` win, then the project's, then your plugins, then the programs in the order in which you turned them on.
- **What a project has** for one of these programs, such as `.claude/settings.json`, needs `/trust` as well, and asks again when it changes.
- **Keys** are read from those files when a server starts, and are neither shown nor kept.

[docs/parity.md](docs/beside.md#the-setup-of-the-other-three) goes through what is used of each and what isn't.

### MCP servers that cost nothing until they are used

A server starts when the model first calls one of its tools, or when you sign in to it, and runs until the chat is closed. The model has one tool for all servers, `mcp`, which says in a line what each server has. It looks up there what a tool takes, and calls it there too, so what it was told at the beginning stays the same, and with it the prompt cache. If a server has only a tool or two, they are told as they are, since that is shorter.

Bloodcode knows the tools of a server that isn't running from the last time that it ran. One that never ran is started once in the background to see what it has, and ended again.

`mcp_runs` says how they run, and `"runs"` in a server's entry says it for that one:

| | |
|---|---|
| `on_use` | When a chat first uses it, one for each chat. The default |
| `shared` | When a chat first uses it, one for all chats that have it with the same settings, folder and environment. They share what is in it, such as an open browser: what one chat does there, the others see. It ends with the last of them. Servers over HTTP aren't shared |
| `session` | With each chat, before it is used |

`/deny`, `/allow`, the permission modes and hooks hold in all three for `SERVER/TOOL`, or for all of its tools with the server's name alone, and each call goes by the chat that makes it. A `"description"` in a server's entry is told to the model with its line, which helps it to know when to use it. A model that doesn't manage to look tools up gets all of them whole with `"mcp_listed": true`, in the settings or in [a profile](docs/profiles.md) for that model.

What a project brings is loaded only once you trust it, with `/trust` or `--trust`, because it can start programs and tell the model what to do. When its settings, hooks, MCP servers, tools or plugins are other ones later, or a script in the project that one of them names, after a `git pull` for example, Bloodcode names the files and leaves all of those out until you say `/trust` again. What such a script runs in turn isn't looked at, nor one that Git doesn't have, which was made on your machine.

### Errors that an edit brings

After each `edit` or `write` of the model, [langserve](https://github.com/uhvesta/langserve) looks at what the change breaks in the whole project, and the model hears of it with the result: `pay.py:1: 'total' is not defined in 'cart'`, for instance, when it renamed that in `cart.py`. It is told of new errors alone, ten at most, and of no warnings, and a line in the chat says so to you. Of several edits that it makes at once, the last one brings the answer for all.

langserve has errors for Go, Rust, Python, Java, Starlark, YAML, JSON, TOML, Bash and Terraform, but not for TypeScript and JavaScript, and says less than a compiler does, so the model still has to build and test. What commands change isn't looked at. An edit waits four seconds for it at most; where that was too short twice in a row, the session goes on without. `"errors_after_edits": false` turns it off, and `langserve_languages`, `langserve_python` and `langserve_rust` say what it looks for, here and in reviews.

### Many calls in one program

`"programs": true` gives the model Copilot's tool `run_program`, which GitHub calls programmatic tool calling and has as a preview. The model writes a short JavaScript program that calls `bash`, `mcp` and its other tools, goes through what they give, and returns only what matters. That saves tokens and time where many calls of MCP servers belong together, such as page after page of a list. For commands alone `bash` does the same without it. The tool costs about a thousand tokens at the beginning of every chat, so it is off by itself.

Each call in a program goes by the same rules as any other: it asks, `/deny`, hooks and the sandbox hold, and it shows in the chat with what it did. The program itself reaches no files and no network. A chat has it from when it is opened.

## Plugins

A plugin is a folder with any of the above, in the format of Copilot CLI and Claude Code: a `plugin.json`, and `skills/`, `agents/`, `commands/`, `hooks/hooks.json` and `.mcp.json` beside it. For Bloodcode it may bring `profiles/` and `tools/` as well, as [docs/profiles.md](docs/profiles.md) has them. A repository with nothing but skills will do too. All of it works whatever the profile, one of your own included, as long as that one has a tool to read a skill with and names `custom` and `mcp`.

```sh
bloodcode plugin add ./my-plugin      # or OWNER/REPO, or a git address
bloodcode plugin                      # what is there, and what each brings
bloodcode plugin add kit@OWNER/REPO   # one that a marketplace offers
bloodcode plugin add OWNER/REPO:some/folder   # or OWNER/REPO#BRANCH
bloodcode plugin update               # fetch them again from where they came
bloodcode plugin off my-plugin        # keep it and don't load it; on brings it back
bloodcode plugin remove my-plugin
```

Of a plugin that you have in Claude Code or Copilot CLI already, the skills, commands and named agents are here without adding it, for as long as it is on there. Its hooks and MCP servers would start programs, so they wait until you add it here as well, or use all of your setup there with [`/use-config`](#what-you-have-set-up-in-copilot-cli-claude-code-or-antigravity).

`/plugins` does the same in a chat: pick a plugin to see what it brings, to switch, update or remove it, and with `/plugins add OWNER/REPO` pick from what a marketplace offers. New chats have what you changed, and the one you are in after `/plugins reload`. `awesome-copilot` and `claude-plugins-official` are known by name, as in `bloodcode plugin add NAME@awesome-copilot`. [docs/beside.md](docs/beside.md#plugins-of-the-other-two) says what of a plugin isn't used here.

They live in `~/.bloodcode/plugins`. `plugins` in the settings names more folders, and a trusted project's `.bloodcode/plugins` count too. A plugin's hooks and MCP servers run programs as you, so add only what you trust.

## Settings

`/settings` shows them all and changes them, with the keys or the mouse. In the desktop window it is a page with the common ones first and the rest under More Settings. The first ones are what new chats begin with: the model, how hard it thinks, its context, and what runs without asking. `/model`, `/effort` and `/allow` are about the chat you are in and change none of that. `/settings KEY VALUE` changes one at once. In a shell:

```sh
bloodcode config                 # every setting, its value and what it is for
bloodcode config model NAME      # the default model
bloodcode config effort default  # back to what it was
```

They are in `~/.bloodcode/config.json`, all optional. Lines you add yourself stay, and a file with a mistake is named and left alone:

```json
{
  "model": "NAME",
  "permissions": "edits",
  "allow": ["bash(npm test:*)", "docs/*"],
  "deny": ["bash(git push:*)"],
  "compact_at": "60%",
  "notify": "away",
  "mcp_servers": {
    "docs": {"url": "https://example.com/mcp", "headers": {"Authorization": "Bearer ${DOCS_TOKEN}"}},
    "db": {"command": "db-mcp", "args": ["--read-only"], "runs": "shared", "description": "The test database"}
  },
  "provider": {"type": "openai", "base_url": "https://example.com/v1", "wire_api": "completions", "api_key_env": "EXAMPLE_KEY"}
}
```

- `NAME:long` as the model means its long context, for one that has it. It costs more; `/model` shows how much it holds.
- `keep_warm` `false` lets the prompt cache go while tools work, and `cache.toml` in the same folder has [its times](#keeping-the-cache-warm).
- `paste_pill` is how many lines a pasted text may have before it shows as [one pill](#long-pastes).
- `theme` is `auto`, `dark` or `light`. In the terminal Bloodcode has a background of its own, a dark blue grey or white; `background` `terminal` leaves the one that your terminal has, and `NO_COLOR` leaves out all colors.
- `keep_steps` `false` stops keeping [what was done to files](docs/rpc.md#following-along) with each chat, which is there for playing it back later.
- `clean_up` `month` or `large`, and `archived_stay` `year`, have Bloodcode [make room by itself](#what-is-on-the-disk).
- `editor_mode` `vim` gives the message box Vim's keys, `colorblind` replaces green and red with blue and orange, `text_size` is how large the desktop app shows everything (Ctrl or Cmd with + and - change it), `review_look` is `github`, `vscode` or `ycode`, which is how changes show, in the desktop app and with `ycode` over all of the terminal, `code_dark` and `code_light` color code in changes and chats as one of ycode's themes does, such as `Tokyo Night` or `Solarized Light`, or one of your own from `~/.config/ycode/themes`, `show_credits` `false` hides [what the chat and each turn took](#what-it-used), and `status_command` shows a line of your own at the bottom.
- `profile` and `profile_rules` say which [prompt and tools](docs/profiles.md) a chat gets, and `tools` adds tools of the Copilot runtime to all of them by name, such as `web_fetch`.
- `provider` uses a model provider with your own key in place of GitHub Copilot. Name the `model` too, in `models` of the provider the ones `/model` should offer, and `"vision": false` if they don't take pictures.
- `BLOODCODE_HOME` moves the folder, and `BLOODCODE_RUNTIME` names another `copilot-runtime`.

## How it is built

| Package | |
|---|---|
| `protocol` | What passes between the agent and a front end: commands, events, JSON-RPC |
| `agent` | The agent: configuration, prompt, skills, plugins, MCP, commands, permissions, sub-agents, chats, the editable context. No user interface |
| `copilot` | A client of the Copilot runtime |
| `server`, `client` | Offer the agent over a local socket, and talk to it |
| `view` | What every front end shows and does, whatever it is drawn with |
| `term` | The terminal window |
| `boxes`, `easel` | Layout, text and clicks as plain values, and what draws them |
| `mac` | What a Mac has and Blood's `ui` doesn't: the menu bar, dropped files, names for a screen reader |
| `desktop`, `review`, `window` | The desktop window, and its page with a change |
| `names` | Where names in code are defined |
| `codes`, `dye` | The colors of code: what wants them, and who works them out beside it, which is [ycode](https://github.com/uhvesta/ycode)'s highlighter |
| `cli` | The `bloodcode` program |
| `text`, `serde`, `rt` | Texts, JSON, and what threads and files need |
| `testkit`, `scenes`, `pictures` | A scripted model and a project to test in, and the desktop app's pages as pictures |

`copilot-runtime` is one native program of GitHub's, which holds the model connection, sign-in, sessions and MCP. So it has to be installed, and its version is pinned (2.0.16). When a conversation is summed up in the middle of a turn, or you approved an edit of it by the model, Bloodcode stops the turn, replaces the chat's history with the new one and lets the model go on. A provider's private reasoning from before is lost then.

`scripts/colors.sh` builds the grammars that code has its colors from into `build/grammars`, where a program in `build/` finds them. Releases have them beside the program, and without one the code of its language is plain.

`scripts/test.py` runs the tests that an edit can have changed. Nearly all of them touch nothing of the machine: they play what git, a shell, the disk or the Copilot runtime answered once, so Blood keeps what came of them until their own code changes. Two small sets hold those recordings to the real thing: `scripts/test.py --real` to the machine, and `scripts/honest.py` to the runtime that `$BLOODCODE_TEST_RUNTIME` names, in about a minute. They use a scripted model, so they need no account and no network. `scripts/fast_tests.py` refuses a new test that can't be kept, unless a list says why. `blood run testkit.demo.main` prints the environment to try the window with that model. [docs/porting.md](docs/porting.md) says how the packages came from the Rust app's crates. Windows isn't supported.

## License

[MIT](LICENSE). [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) names what comes from others. The Copilot runtime that `bloodcode setup` downloads is a separate program from GitHub, with its own license.
