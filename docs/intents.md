# Chats and intents

Your chats are a tree: any chat can have others under it. Each can have an **intent**: an outcome that somebody notices, and never the code that brings it about. "You can refund from the order page" is one, "Land the refund PR" isn't. Agents work until it is there, and come to you when they need you.

All of this is one list, with the same lines, signs and keys wherever it stands. `Chats | Intents` over it, or Alt-I, says how much of it shows:

- **Chats** has all of them, those with an intent among them. Nothing there needs an intent.
- **Intents** has only what you want to notice.

Nothing starts, stops or moves when you go over, and bloodcode opens with the one you left it in. The setting `intents` turned off leaves only the chats: no view, no commands, and nothing that an agent is told of. What you had is kept until you turn it on again.

## From a chat to an intent

- You talk as in any chat. When it lands on something larger that you would notice, the agent offers once to make it an intent, with what falls under it.
- `/intent` has it written down at any time, with words of yours behind it if you like. In the terminal Ctrl-X I does too.
- Either way it stands on a card over the message box, a draft that nothing starts with: its page, what stands under it, and **Start**, **Keep as Draft**, **Edit**, the day it is due, where it goes and **Close**. In the terminal Left and Right go along them and Enter presses, or a click does. What you type goes to the agent, which writes it anew. `/intent start` and `/intent draft` do the same in words, and a closed card comes back with `/intent`.
- An empty page is asked about once.
- The chat itself becomes the intent, with all that was said there. Starting it is your word for what the card showed you, so agents begin. Ctrl-X U, or `/intent undo`, makes it the chat again that it was.
- `/intent due next friday` sets the day, `/intent out` makes it an ordinary chat again.
- A text in `intent.md` in bloodcode's folder, or in `.bloodcode` of a project that you trust, is the template for yours.

## The list

What needs you stands on top, permissions first and then by the day it is due, and below it the tree. A click or Enter opens a line: its chat, with the intent beside it.

| | What it asks | What you say |
|---|---|---|
| **Proposal** | An agent proposes this. Is it right? | `s` starts it, `n` sends it back with a word of yours |
| **Review** | Is this what you wanted? | `y` it's done, `n` not yet, and what is missing |
| **Question** | An agent asks | `1` to `9`, or your own words |
| **Permission** | An agent wants to do what has to be asked about | `y` yes, `n` no, with the command in full |
| **Stopped** | It didn't get there | `s` goes on, `n` says how, `y` it's done all the same |

In the window all of it stands on one card over the message box, also when one of its sub-agents asks. In the terminal it stands beside the list, or below it.

- **Ctrl-J** (Cmd-J on a Mac, Ctrl-X J or `/inbox` in the terminal) goes to the next that needs you, and so does `Tab` in the list. Chats and Intents each say how many wait, and the Dock says it once for all.
- An answer goes out after five seconds, and until then `u` takes it back. A key answers only what has been in view for a moment.
- The keys are the same everywhere: **`+`** a new one under it, **`e`** edits its text, **`t`** the day it is due, **F2** its title, **`s`** starts it, **`x`** stops it, **Delete** archives, **`c`** its changes, **`o`** GitHub, **`g`** the chat that has a pull request, **`/`** finds, and **Space** shows all else that can be done, such as adding another chat to an intent or leaving only what needs you. A key that did something else before says so the first time. Only the archive deletes for good.
- **`@`** asks about it, in [the chat that goes along with you](commands.md#ask).
- **Pull requests** stand under their intent or chat, the first to land furthest in. One that two others need stands once, and the other chain points to it. Those that are merged fold away, and the menu of the list shows all.
- The line over the list has what goes for all of it: how many work, `p` to pause agents or go on, how many work at once, and in its menu only this machine, all pull requests and the order by last use.
- In the terminal a wide list has a column for the day and one for how it stands, with the lines that join them. An amber line leads to what waits for your answer, and that says what it waits for.

**Due dates** are optional, and only you set them. The day shows amber from two days before, and red once it has passed. If the intent waits for you the day before, you get one notice.

**What an agent may begin by itself** is a part of an intent that you started: something that its page can't be there without, that touches nothing the page leaves out, and that you would notice nothing else of. A second model looks at that, and goes by the page as you started it, never by what an agent added since. So no agent can make its own job larger. It shows as **By agent**. Anything else that it comes across waits for you as a **Proposal**.

**A review** has the outcome first: how it was and how it is, then what the agent shows, as many files, links and texts as it takes. `1` to `9` opens one: a file with what your system has for it, a link in your browser. Files are copies, kept with the intent. Then comes what another agent tried, that used the thing and never saw the code (the setting `check_intents` turns that off), with what it saw: point by point where the page has a checklist or a "Done when", and otherwise what it chose to try after it read all of the page. Then come the pull requests and the places in the code that are worth a look. Your yes lands the pull requests that it names, one after the other, and then it is looked at once more. If something is in the way, it comes back to you.

## Intents

An intent is a page: a title of its own, and any Markdown. Headings, tables, checklists, code. Nothing has to be there, and nothing is refused.

- What you put under `Done when`, or in a checklist, is tried point by point. Without either, all of the page counts.
- Until you give it a title, it is called by its first heading or line.
- A new one is a **draft**. Your start is enough for an agent to begin. Only an empty page is asked about, and only once. Nothing starts in a draft, however deep.
- What is still open on the page holds nothing back. The agent asks when it needs to know.
- One that has others with intents under it is done by doing those.
- They can be moved at any time, and `Draft` takes one back, which stops its agent and those of all under it.

**In the terminal** the page stands beside its chat, and at the right of the list: under its title how it is, the day it is due and its pull requests, then the Markdown as it is meant to look.

- **`e`** opens the whole page in your editor, the one that `VISUAL` or `EDITOR` names, with the title as `# ` in the first line. Without an editor there is a box. If somebody changed the page meanwhile, the newer one shows and yours is kept: `e` opens yours again, for you to bring both together.
- **`v`** goes into it, from one thing to the next, and Space ticks a point of a checklist. So does a click on the box.
- What an agent would change shows over the page, what came underlined and what went struck out. **`T`** takes it, **`L`** leaves it.
- **`h`** or `/intent history` opens the versions. Up and Down go from one to the next with what changed in each, word by word, and Enter brings one back.
- **`s`** starts a draft. **`u`**, Ctrl-X U or `/intent undo` takes the last step back, whichever it was. What was called Ready before is Start now: `r` and `/intents ready` do the same.

**Finding out.** A chat with an intent is a chat like any other. You find out there with its agent what there is to know: it reads, tries and talks things through. Once you know enough, `/intent` has it write the intent. The same agent then does the work, in the same chat, so it knows all that was said.

**A tree, step by step.** `/lay-out` in a chat makes a tree of what it is for. It goes with you from the top down, and never lays out all of it at once:

1. **The goal.** The agent settles with you what the chat is for. Once you agree, that is the intent of this chat.
2. **One level.** It says what the goal falls into, a line for each, and makes drafts of those once you agree.
3. **Each of them in turn.** The tree says which one is next. You settle it there or in its own chat, where `/lay-out` does the same.
4. What is too large for one agent falls into pieces only once its own intent holds. All of a level come first.

bloodcode holds to that: an agent can't lay out anything under an intent whose page is still empty. Tell it to go on by itself, for a level or for all, and it may. What you add by hand goes anywhere at any time. Nothing starts by itself, `/intents undo` takes back what was laid out last, and what you have changed since stays.

**Instructions for one chat alone.** The agent of a chat can give one under it instructions of its own, when you ask for that: how that agent is to work. They go behind bloodcode's prompt, or in place of it where the agent says so, and hold for that chat and none under it. You see them beside its intent, where you can change them or take them out. Then they are yours, and no agent writes over them. A change counts from the next message. They loosen nothing: what you set yourself, `AGENTS.md` and your prompts go on holding, and the same is asked about. What stands in place of bloodcode's prompt does so from when the chat is opened next.

A chat that was never opened costs nothing: it has no process and asks no model.

## In the window

- **Make Intent**, at the top right of a chat that has none, does what `/intent` does; so do Cmd-I (Ctrl-I), the menu Chat and the menu of the chat. Its agent writes the page, and that stands on a card over the message box with **Start**, **Keep as Draft**, **Edit**, a due day and its place in the tree. Say what to change, or press Cmd-Return in the empty box to start. Closing the card changes nothing, and Make Intent shows it again.
- Then the page stands beside the chat, and in the terminal beside the list. Its state and what there is to do about that, such as **Stop**, stand at the top right.
- **Click a passage** to write in that one, while the rest stays as it reads. A click elsewhere or Cmd-Return keeps it, and Esc puts back what was there. A box of a checklist is ticked with a click. Cmd-E has all of the page as Markdown.
- If somebody else changed the same place meanwhile, the page shows theirs, with yours above it: **Use Mine**, **Copy Mine** or **Keep Theirs**.
- What the agent suggests stands in its place on the page, with **Take It** and **Leave It**, and a line in the chat leads there.
- Mark some words with the mouse, and a small bar over them has **Comment**, **Compact**, **Link** and **Ask**. The menu of the right button has the same.
- **History** (Cmd-Shift-H) has the versions, each with its changes or **As It Was**, and **Bring This Back**.
- The last step is taken back by Cmd-Z, by Undo in the menu Edit, or for a few seconds by a button over the message box.

## What becomes of a page

**Every edit is a version:** when it was, whether you, an agent or bloodcode made it, and what changed, word by word. Starting, stopping, finishing and opening again stand in the same list. What the same hand writes within a minute is one version. An earlier one can be brought back as the newest, and nothing in between is lost. The latest 200 are kept, and the first and the one that you started always stay.

**Two at one page.** Who saves a page that somebody else changed meanwhile writes over nothing: they get the newer one, and decide.

**What an agent may change** once you have started it:

| It wants to | What happens |
|---|---|
| tick a point that it saw hold, or add what it found | It does, and that is a version |
| change or take out words that were there at your start, or that you wrote since | It waits as a suggestion, which you take or leave. What you changed meanwhile stays |

An agent that is working hears of what you change at its next step.

**Each step can be taken back.** Out of an intent that was just made from a chat comes the chat as it was: its title, its place, and without the pieces that came with it, of which those with something said in them go to the archive. What was started is stopped, what is done is open again, and a day, a place or a text goes back to the one before.

## Pointers, folds and comments

These are the marks of a knowledge base, and read the same there: they are part of the page's text, so they come along when a page is copied to one or from one.

**A page points to other things.** Type `[[` and some words, and choose a chat, an intent, a pull request on GitHub or on this computer, a file with its line (`pay.rs:12`) or a web address. The page keeps what it is and not how it stands: `[[chat:ID|its name]]`, `[[pr:owner/repo#52|...]]`, `[[file:src/pay.rs:12|...]]`, `[[https://...|...]]`. What you see is its name as it is now, with the sign of how it stands, and a word where something about it matters. A click goes there, and it says more of itself while the pointer rests on it. If a chat was renamed the page has the new name, if it goes on in another one the pointer goes along, and one that isn't there any more says so.

A pointer changes nothing in the tree. An agent gets the pointer alone, and reads what is behind it with its tool `read` when it needs that. It can write them too. In the message box `@` finds the same things, and a chat or a pull request that you drag onto the box is named in your message. The description of a pull request may have them as well: on GitHub each is a link, or its name where there is nothing to link to.

**A text is folded away.** Mark it and press **Compact** (Ctrl-Alt-C). One line stays, whose name is made from its first words until you write a better one. A click opens it in its place, and **Put It Back in the Text** undoes it at any time, word for word. Folds can stand in folds. The text itself is kept with the files of the chat, for every version that has the line. Agents get the page with its lines alone, and open one with `read`. An agent can only propose one, which waits like any suggestion.

## Unified tickets (One App)

In the One App desktop shell, an intent **is** a ticket (`BC-n`), with no second list of work:

- **12 states**: `Draft`, `Todo`, `Ready`, `InProgress`, `Blocked`, `Agent Stopped`, `InReview`, `Reopened`, `Merged`, `Deployed`, `Done`, and `Canceled`.
- **Blocked vs Agent Stopped**: `Blocked` means an agent has a question or permission request for you. `Agent Stopped` means an agent process stopped or crashed without asking a question — its checkout and chat are kept, it appears in **Needs you**, and it offers **Resume**, which only **you** can press (distinct from **Pause all**, which pauses intentionally and resumes together on **Resume all**).
- **Who may move what** (enforced in `protocol` and `server`): only **you**, or the **Chief of Staff acting on your message**, may set `Ready` or `Done`. An agent's attempt to set `Ready` or `Done` is refused by the server. Every agent-proposed sub-ticket arrives as `Draft` and is never auto-started.
- **Queue order**: agents pick only `Ready` and `Reopened` tickets — highest **priority** (`Urgent`, `High`, `Medium`, `Low`, `None`), then earliest **due date**, then list order. A ticket waiting on an unmerged `after` dependency or requiring a disabled harness is skipped.
- **Caps & pause**: optional per-ticket time and spend caps stop an agent and move the ticket to `Blocked` with the reason; with no cap set, nothing stops for time or spend. **Pause all** holds new work and stops active agents after their current step while preserving their checkouts; **Resume all** continues in the same checkout. **Stop all agents** waits for nothing: every agent on every connected machine stops in the middle of what it does, those of other chats too, tickets go to `Agent Stopped`, and none begins until **Resume all**.
- **While you write** in a `Ready` ticket no agent takes it. **Undone** puts one that was in no review back to `Todo`, so nothing starts by it.
- **Another program or model**: press **Harness** or **Model** on the ticket's page while no agent is at work there. Its chat and checkout stay, and a model of the program before is let go of.
- **Migration**: existing `intents.json` files are migrated once into the unified ticket states and `BC-n` numbers, keeping a backup at `intents.json.before-tickets`.
- **Comments & `@` routing**: a plain ticket comment stores context with zero model requests. Starting a comment with `@main`, `@cos`, `@new <name> @model <model>`, or `@<name>` asks a read-only chat (no edit tools, permission mode `ask`) with live answer and **Stop**. A plain reply in a review is held until **Send feedback** sends all pending replies together. An `@cos` question in an agent chat streams user-only and never reaches the agent.
- **Multi-line review ranges**: dragging down line numbers selects a range `from..=line` preserved across GitHub, VS Code, and ycode views and passed to the agent in `place_of`.
- **Chief of Staff pane**: links (`ticket:`, `comment:`, `chat:`, `pr:`, `file:line`, `https://`) navigate directly with hover preview; **Go through N blocked tickets** over the box begins a walkthrough, which visits each blocked ticket once (`1`/`2`/`3`, `S` skip, `Esc` end); **Updates** appear with zero model requests; Markdown files, diffs, and images open in tabs beside **Now** using the existing chat renderers, pinned tabs survive restart in `drafts`, and unasked tabs show a dot without taking focus.

**Words are spoken about.** Mark them and press **Comment** (Ctrl-Alt-M), and write. The box is that of reviews: **Comment** waits until you press **Send Feedback**, which gives the agent all that you wrote in one message, and **Ask** goes to a chat of its own at once. Answers come into the thread. You resolve a thread or open it again, and the agent resolves it once it has done what you asked for. A thread stays with its words when the text around them changes. If they are gone, it stands under the page and says what they were.

All of it goes where the page goes: into its versions, into a fork of the chat or one that goes on for it, to another machine and into the archive.

| | In the window | In the page in the terminal |
|---|---|---|
| comment on marked words | Ctrl-Alt-M | `c` |
| ask about them | Ctrl-Alt-A | `a` |
| fold them away | Ctrl-Alt-C | `z` |
| point from there to something | Ctrl-Alt-L, or `[[` while you write | `[`, or `[[` in your editor |
| the next comment, the one before | Ctrl-Alt-N, Ctrl-Alt-P | `n`, `p` |
| answer, resolve | in the thread, Ctrl-Alt-R | `r`, `x` |
| put a fold back | under it | `b` |
| send the comments | Send Feedback | `S` |

On a Mac Ctrl is Cmd.

## The tree in the terminal

`/tree` opens the list with all your chats, Alt-I with your intents and Alt-R with the [reviews](../README.md#reviews). `·` is a draft, `○` queued, `◐` working, `?`, `±`, `+` and `!` need you and `✓` is done. `●` stands before an ordinary chat that is working. What a chat handed off and got back is one line, which Enter unfolds.

- The arrows go through it and fold. Enter opens a chat. One with an intent shows its chat with the intent beside it, and Esc goes back. What an agent handed off shows as a chat too, where you can talk to it. Any other chat takes the place of the conversation, and the one before it goes on.
- The two lines at the foot have the keys for what is chosen, and each can be clicked. Those that find no room there stand behind Space, with its instructions, and how many intents agents work on at the same time.
- Alt or Shift with an arrow moves a line: up, down, under the one above it, or out from under its own. `u` right after that, or after Delete, takes it back, and else what was laid out last.
- **`v`** goes into the page: Up, Down and Tab go from one thing to the next, a point, a pointer, a fold or a comment, and Enter opens or ticks it. **`v`** again marks words: the arrows or `h` `j` `k` `l` move, and `v` or Space holds the place where they begin. The line at the foot has the keys for what is chosen, and each can be clicked.
- In the chat of an intent, Ctrl-X O goes to the intent and back. `/intents ready`, `draft`, `start`, `stop`, `done`, `edit`, `instructions` and `archive` do there what the keys do.

## Agents

Agents take up what you started without another word of yours, what is due first before the rest. With **Run**, they also take what is queued without that, from the top. **Pause** starts nothing new, and each agent at work rests once the step that it is in is done. `/intents stop all` stops every agent at once.

- How many intents agents work on at the same time stands over the list, and you change it there or with `/intents 3`. If more are working than you allow, those finish first.
- Each intent has a folder of its own under `~/.bloodcode/spaces`, and its agent fetches what it needs there.
- The agent is told the intent and those above it. It keeps a list of steps, attaches what it makes, and notes work it comes across as a draft behind its own.
- With a credit limit in the settings, what all agents use after **Run** counts together. Once it is reached, those that are working say where things stand and stop, nothing new begins, and Run gives them as many again. Without one there is no limit.
- If a sign-in or credits are missing, or the model's provider is in trouble twice in a row, it pauses by itself and says why.
- When the server ends, what was running is taken up again in the same chat. One that it was killed with three times waits for you instead.
- What you stop goes on only when you say so. Its commands in the background end with it, unless you have its chat open.

Only you say that an intent is done, or that it isn't yet and what is missing. When all under one is done, you are asked about that one.

## What needs you

All of it stands on top of the list, from every chat:

- questions, and commands that need your permission
- changes that an agent sent you for review
- chats whose agents say that their intent is done, that stopped or that failed
- what a goal or autopilot came to while you were elsewhere

It leaves once you answered, or said **Done with It**.

## Where it is kept

In `~/.bloodcode/intents.json`, and the versions of each page in `versions.json` with the files of its chat, so they go wherever that goes. What was folded away lies in `folds` beside it, one Markdown file each, and the comments in `notes.json`. If that file can't be read, it is kept under another name, the server says so, and nothing is written over it. The items of the todo tree that there was before become chats with intents by themselves, and their file stays as `todo.json.old`. Intents of an earlier version, with lines such as `Done when:`, become pages with headings by themselves. The text as it was is their first version, word for word, and the file as it was stays as `intents.json.before-pages`. `bloodcode intents` prints the tree, and with `--json` all that is known of it. [rpc.md](rpc.md) has what a front end asks for.
