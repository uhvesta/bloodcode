# Slash commands

Typing `/` offers them, and `/help` lists them with the keys. Everything they do goes through the [local server](rpc.md), so another front end can do the same.

| | |
|---|---|
| `/help` | Keys and commands |
| `/model [NAME [EFFORT] [long]\|refresh]` | Pick or name a model for this chat. In the list Left and Right set the effort and Tab the context. It shows what is known at once, and puts it right in place if Copilot has other models by now. `/model refresh` asks first and shows it then |
| `/backend [claude\|codex\|agy\|opencode\|copilot] [MODEL] [EFFORT]` | Switch this chat's runtime backend on the fly (Claude Agent SDK in auto mode, Codex app-server, AGY ACP with auto-approve, OpenCode ACP, or GitHub Copilot) while keeping conversation context. The models it offers are those that each installed program says it has; `/model` lists them all, with Copilot's |
| `/effort [LEVEL]` | How hard the model thinks |
| `/mode [normal\|plan\|autopilot]` | How it works; Shift-Tab goes through them |
| `/plan [TASK]` | Look around and write a plan first |
| `/autopilot [TASK]` | Go on until the task is done |
| `/intent [WORDS\|start\|draft\|due DAY\|history\|undo\|add\|out\|pin [TEXT]\|unpin\|clear]` | Make this chat [an intent](intents.md), which agents work on until you notice what it says. By itself its agent writes down what you have landed on, on a card over the message box; `start` begins with it and `draft` keeps it as one. `due` sets the day, `history` shows the versions of its page, `undo` takes the last step back, `add` has the chat belong to an intent that you have, `out` makes it an ordinary chat again. `pin` only has this chat go by a text |
| `/intents [TITLE\|run\|pause\|stop all\|N\|history\|undo]` | The list with only your intents, which agents work through (Alt-I goes there and back); with a title, a new one |
| `/tree` | The list with all chats, each with those under it, and what needs you on top |
| `/inbox` | Goes to the next that needs you, from every chat |
| `/goal [GOAL\|intent\|resume\|off]` | Work until a check finds this met |
| `/permissions [ask\|edits\|auto\|all\|never]` | What runs without asking, and the exceptions to that |
| `/allow [all\|auto\|edits\|ask\|COMMAND]` | Let everything run, some of it, or commands that begin like this, such as `/allow npm test`. `/allow project COMMAND` keeps that for this project and `/allow everywhere COMMAND` for all; `/allow project edits` lets the project's files be changed. A tool goes by its name, one of a server as `SERVER/TOOL`, and one of your own as `/allow tool NAME`. `/allow off` asks again |
| `/ask COMMAND` | Always ask about commands that begin like this, written as for `/allow` |
| `/deny COMMAND` | Never run them |
| `/yolo [off]` | Run everything without asking; `off` asks again |
| `/nightly [on\|off]` | Turn on [what we think makes the agent better](../README.md#nightly), before anybody measured it. Alone it says what that is |
| `/settings [KEY VALUE]` | See and change the settings. A word, as in `/settings credit`, shows those that have it |
| `/new [MESSAGE]` | Start afresh in this folder, as `/clear` does; `/resume` has this chat |
| `/sub [MESSAGE]` | Start a new chat under this one, with an empty conversation |
| `/cd [FOLDER]` | Start a new chat in another folder |
| `/resume [WORDS]` | Every earlier chat, those of Copilot CLI too, of all folders with this one first. Type to search names, folders, IDs and what was said; `/resume ID` opens that one right away |
| `/go [WORDS\|-]` | Go to a review or a chat: one list of both, with what waits for you marked. `/go -` goes back to the chat before |
| `/machine [USER@BOX]` | Chats on other computers, over ssh: see, add, sign in, remove |
| `/move [MACHINE\|stop]` | Move this chat to another machine, with those under it, its whole conversation and its code. It says first what goes and what stays. Only there with the setting `move_sessions`. [How that works](../README.md#moving-a-chat) |
| `/rewind` | Go back to an earlier message, with or without the files |
| `/unrewind` | Go back to where you were before a rewind, with or without the files. It lists every place that you rewound from |
| `/retry` | Go on from where the model failed |
| `/undo` | Put back the files the last turn changed |
| `/fork` | Go on in a copy, from here or an earlier message |
| `/diff [turn]` | All changes in the folder, whoever made them: what isn't in the main branch yet, with what isn't committed and new files. On the main branch it is what isn't pushed. `/diff turn` shows only what the last turn changed, which is all there is outside a Git checkout |
| `/pr [N\|LINK\|list\|diff\|look\|update\|comment TEXT\|post]` | Pull requests, those on this computer first and then those on GitHub, with whose each is and what it stands on. A number or a link opens [the page of one](../README.md#pull-requests). In a chat about one, the rest gets what is new and comments on it |
| `/pair` | See what the agent writes beside the conversation, as it writes it |
| `/app [cli\|copilot] [MESSAGE]` | Open this chat in bloodcode's desktop app, or with a message a new one that begins with it. `/app cli` ends it here and goes on in Copilot CLI, in the same terminal. `/app copilot`, and in the desktop app `/app` alone too, opens the chat, or the pull request that it is about, in the GitHub Copilot app; with a message, a new chat there, in this repository and branch |
| `/remote-control` | Go on with this chat from your phone or browser, by [Claude Code, Codex or Antigravity](../README.md#from-your-phone) |
| `/review [WHAT]` | Look for bugs in the changes here |
| `/reviews` | The pull requests of this chat, to review them, or those of all others where it has none. `/send-review` asks the agent for one |
| `/init` | Write an AGENTS.md for this project |
| `/side [QUESTION]` | A new chat beside this one, which can read it and which it doesn't see. A chat can have any number of them, each goes on by itself, and a press on its tab goes to it. Alone it shows those there are. In there, `/model`, `/clear`, `/compact`, `/rewind`, `/unrewind`, `/fork` and `/delete` are about that chat alone, as in every side chat, and `/resume` has the earlier ones |
| `/side-fork [QUESTION]` | The same, but it begins with a copy of all that was said here. In a chat that another program works on, such as Claude Code, its agent hears the last of it |
| `/btw QUESTION` | Ask something in the side chat that is open |
| `/promote` | Make a side chat a full chat: a place among your chats and a folder of its own, which in a Git repository is a worktree on a new branch, from the last commit |
| `/demote` | Put it back beside the chat it came from, in the folder it had. Only while nothing was said in it and nothing was done in its folder since, which then is deleted |
| `/compact [WHAT TO KEEP\|with TEXT\|show\|part]` | Put the conversation aside, with a summary or your own words in its place |
| `/session checkpoints [NUMBER]` | The checkpoints of this chat, one for each time that it was compacted. A number shows that summary. `/session WORDS` is `/resume WORDS` |
| `/uncompact` | Put back what the last /compact put aside |
| `/context` | What fills the context |
| `/usage` | The AI credits and tokens used: by this turn, the chat and each model |
| `/status` | The version, the chat and how it is set up |
| `/doctor` | Check that everything it needs is there |
| `/copy [code\|output\|command\|id\|NUMBER]` | Copy the last answer, part of it, an earlier one, or the ID of this chat |
| `/find WORDS` | Look for words in the conversation, the last first |
| `/links` | What you keep about this chat: status, tags, links, pull requests |
| `/unread` | Mark this chat as unread, until you come back to it |
| `/archive` | Put this chat away, with those under it |
| `/archived [WORDS]` | The chats you put away, to bring one back |
| `/delete` | Delete this chat for good |
| `/rename NAME` | Name this chat. Alone it gives you the name it has, to change |
| `/export [FILE]` | Write the conversation to a Markdown file |
| `/tasks` | What is working: sub-agents, tool calls, commands in the background and what is scheduled, each with what it does and for how long. `x` stops one and leaves the rest, Enter opens it: a sub-agent as a conversation of its own, in which you can talk to it, and a command with its output as that comes. Left and Right, or Ctrl-[ and Ctrl-] in the desktop app, go to the others, and Esc goes back while it works on. In the terminal it shows all of [the list under the message](../README.md#what-is-at-work), which is there all the time with five of them at once, but not what is scheduled |
| `/every TIME MESSAGE` | Send a message again and again, such as /every 10m |
| `/after TIME MESSAGE` | Send a message once, later |
| `/schedules` | Messages that are sent later |
| `/queue` | What waits: messages, commands and another model |
| `/add-dir FOLDER` | Another folder that belongs to the work |
| `/skills [add SOURCE\|on NAME\|off NAME]` | The skills: run, add, switch, update, remove (/NAME runs one) |
| `/agents [NAME]` | List the named agents, or start a new chat as one |
| `/profile [[new] NAME]` | List the [profiles](profiles.md), or go on with another one: here, or with `new` in a new chat |
| `/kinds [NAME [KEY VALUE]\|add NAME of KIND]` | See and change the model, tools and prompt of [each kind of chat](profiles.md#other-kinds-of-chats): chats, side and intent chats, `@ask`, and your own |
| `/plugins [add SOURCE\|remove NAME\|on NAME\|off NAME]` | The plugins: see, add, update, switch, remove |
| `/use-config [copilot\|claude\|agy [off]]` | Use what you have set up in Copilot CLI, Claude Code or Antigravity here too |
| `/mcp [on NAME\|off NAME]` | The MCP servers: sign in, and turn them on and off for good, one by one or all together |
| `/trust` | Load this project's instructions, skills and servers |
| `/login` | Sign in to GitHub Copilot |
| `/detach` | Leave while the model goes on |
| `/quit` | Leave, and end the chat unless another window has it open |
| `/storage` | What Bloodcode has on the disk of each machine, what of it can go, and cleaning that up |
| `/fleet` | Open the multi-machine fleet dashboard to view, connect, create chats on, and manage all machines from one interface |
| `/ycode [FILE[:LINE]\|diff]` | Open the project or a local/remote file (at an optional line) in `ycode`. `/ycode diff` opens its review: of the pull request in a chat about one, and otherwise of all changes that `/diff` shows. **Open in the ycode App** in the menu over a review does the same there. A checkout is compared as it is now, so ycode's language servers know the code; what isn't checked out goes there as a patch |
| `/files [QUERY]` | Browse local or remote project files and open the selection in `ycode` |

Skills and the Markdown files of `commands` folders are slash commands too: `/NAME WHAT FOLLOWS`. Skills can be named further on in a message as well (`/tidy the shop and /ship it`): a `/` there offers them, and the model is told of each.

In the message box, `@NAME …` opens a chat of that kind beside the chat: `@side`, `@intent`, `@ask`, or one of [your own](profiles.md#other-kinds-of-chats). `/go` in such a chat opens it in full, and `/go -` goes back.

<a id="ask"></a>**`@ask WHY`** opens one chat that goes along with you: from chat to chat, and to an intent or a change that you look at. Over each question stands where you asked it. It has a model and a prompt of its own, can try things in a copy, and changes nothing, and the chat's agent hears nothing of it. `@ask new WHY` starts another one, `@ask resume` lists those you have, and `@ask resume NAME` goes on with one. The name of another one in a question, such as `@retry-idea`, has it read what was said there. Ctrl-X S puts its last answer into your message, for you to change. In the terminal an intent has it under `@`, and a review and an intent have a button for it in the desktop app.

In a review of the desktop app or the terminal, Ask over what you write sends it to that same chat, with the lines and their code, and the chat stands beside the review and goes along from file to file. In the desktop app “Make It My Note” under an answer, and in the terminal Ctrl-X S, puts it into a comment on those lines, for you to change before it goes to the agent. Opened in full, it says the way back to the review.

In a comment on a change, `@ask WHY` typed by hand asks about the code in the thread. Another chat with a model and a prompt of its own answers in the thread, at once and without a Send, and the chat's agent hears nothing of it. The first word of each comment decides: one without a name in front is for the agent that wrote the change, also under an answer, and then the agent gets the questions and answers above it as well. That holds in review-base too: on the pages of `rb web`, and in VS Code with its extension. A pull request that no chat has can be asked about in the same way: the chat finds its change by itself. `@! ask` is the same, and is refused where there is no such kind. What follows the name may be a command, which is about that comment's chat alone: `@ask /clear` begins anew, `@ask /compact` makes what was said a summary, `@ask /rewind` takes back the last question with its answer, `@ask /model NAME` has another model answer from then on, and `@ask /SKILL` runs a skill or a kept message of yours.

Some answer to the names they have elsewhere, which are offered once you type them. A command or skill of your own with such a name comes first: `/exit`, `/q` for `/quit`; `/clear`, `/reset` for `/new`; `/continue`, `/sessions`, `/history` for `/resume`; `/branch` for `/fork`; `/unarchive` for `/archived`; `/child` for `/sub`; `/config` for `/settings`; `/models` for `/model`; `/allow-all` for `/yolo`; `/cost`, `/stats`, `/credits`, `/tokens` for `/usage`; `/loop` for `/every`; `/search` for `/find`; `/bashes`, `/jobs` for `/tasks`; `/agent`, `/subagents` for `/agents`; `/profiles` for `/profile`; `/kind`, `/prompt`, `/output-style` for `/kinds`; `/signin` for `/login`; `/checkpoint` for `/rewind`; `/cwd` for `/cd`; `/machines`, `/remote` for `/machine`; `/hosts` for `/fleet`; `/disk` for `/storage`; `/edit`, `/ide` for `/ycode`; `/share` for `/export`; `/plugin` for `/plugins`; `/use`, `/inherit` for `/use-config`; `/schedule` for `/schedules`; `/background`, `/bg` for `/detach`; `/diagnose` for `/doctor`; `/version`, `/env` for `/status`; `/pull`, `/pr-comments` for `/pr`; `/todo`, `/todos` for `/intents`; `/reasoning` for `/effort`; `/approvals`, `/allowed-tools`, `/reset-allowed-tools` for `/permissions`; `/compress` for `/compact`; `/memory`, `/instructions` for `/context`; `/rc` for `/remote-control`; `/name`, `/title` for `/rename`; `/keys`, `/shortcuts`, `/keybindings`, `/commands` for `/help`. And some of those are a setting here: `/theme` for `theme`, `/sandbox` for `sandbox`, `/autocompact` for `compact_at`, `/statusline` for `status_command`, `/footer` for `status_command`, `/notifications` for `notify`, `/vim` for `editor_mode`.

<a id="while-it-works"></a>
## While the model works

What you send while the model works, or while it writes a summary, stands over the message box until it is its turn. All of it is done in the order in which you typed it, and only a message that you send right now with Alt-M overtakes a command.

| | |
|---|---|
| A message | Waits for the model's next step. Another one joins it, unless the model has it already or a command stands between them |
| A message with Ctrl-Q, Ctrl-Enter in the desktop app | Waits for the end of the turn, and another of these joins it |
| `/compact`, `/uncompact`, `/clear`, `/new`, `/rewind`, `/unrewind`, `/undo`, `/init`, `/review`, `/plan TASK`, `/autopilot TASK`, a skill or a message that you keep as a command, another model or effort | Waits until the turn is over, or the summary written, and what was said before it is done |
| `/goal GOAL`, `/goal intent` | Holds at once. A command that waits is done first |
| Everything else: what only shows something (`/usage`, `/context`, `/diff`, `/help`), what is allowed, the mode, `/btw`, `/side`, `/side-fork`, `/fork`, and going to another chat | Is done at once, and the turn goes on |

- **Up** in the empty box brings the last of it back to edit: a message with all that joined it, a command, or the choice of another model. When the model got it at that moment, it says so.
- **Alt-M** gets the message that is typed, and those that wait, to the model right now, and stops nothing. A command or a sub-agent that the model waits for goes on in the background, and the model hears of it once it is done. What it begins until it has read your message does so too: a command after two seconds, a sub-agent at once. The line under what waits says what goes on that way, and says nothing of Alt-M where the message can't come any sooner. There, in the middle of a step of the model's, Alt-M says that the message goes in at the end of it, and Alt-M again within three seconds stops the step and sends it:
  - A summary is written to its end, and the message goes right after it.
  - A question that waits for your yes is still yours to answer, and the message goes after that.
  - What the model writes at that moment it writes to its end. Work on a file and the tools of MCP servers can't go to the background either.

  Commands that wait, such as `/compact` or another model, still wait for the end of the turn. In the window, `Send Now` beside that line sends only what waits, and leaves alone what you are writing. In the terminal Ctrl-Enter does it too, where the terminal tells it from Enter, and so does Ctrl-X Ctrl-S. To stop something, press Esc.
- **Esc**, in the terminal pressed twice, stops the turn and sends nothing: what waits is held, and goes with your next message. Where something else ended the turn, such as a crash or `/quit`, what waits goes by itself once the chat is open again.
- **Another model** shows as `old → new, queued` at the bottom until it is there, and a line in the conversation says when it is. Picking the one that is there drops the change, and a third one takes its place.

In the desktop app `/clear` waits for nothing: it opens a new chat, and the one before works on.

## What was tried

Tests type nearly every command into a chat, in ten situations: a new chat, after two turns, while the model works, while a command waits for a yes, while a summary is written, after a fork and after a rewind, and in a side chat, an intent chat and a chat of one's own kind. [What came of each](../cli/commands.txt) is kept in the repository, the same as in the Rust app's, and [the tests](../testkit/commands_tests.blood) fail when any of it changes. They play what the real server and Copilot runtime said once, and `scripts/honest.py` has the real ones say it again. `/login` is left out there because it asks GitHub for a code, and the ones that begin a turn or leave the chat have tests of their own.

Not tried, because it takes an account: signing in with a real code, the list of models of a real account, and a turn of a real model.
