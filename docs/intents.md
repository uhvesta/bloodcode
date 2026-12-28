# Intents and the inbox

Your sessions are a tree: any session can have others under it. Each can have an **intent**: an outcome that somebody notices, and never the code that brings it about. "You can refund from the order page" is one, "Land the refund PR" isn't. Agents work until it is there, and come to you when they need you.

There are two ways to look at all this, and Alt-I, or `Chats | Intents` at the top, goes from one to the other:

- **Chats** are your sessions as they always were, with the inbox. Nothing there needs an intent.
- **Intents** are what you want to notice, as a tree, with what each needs from you.

Nothing starts, stops or moves when you go over, and bloodcode opens with the one you left it in. The setting `intents` turned off leaves only the chats: no view, no commands, and nothing that an agent is told of. What you had is kept until you turn it on again.

## From a chat to an intent

- You talk as in any chat. When it lands on something larger that you would notice, the agent offers once to make it an intent, with what falls under it.
- `/intent` has it written down at any time, with words of yours behind it if you like. In the terminal Ctrl-X I does too.
- Either way it stands on a card over the message box, a draft that nothing starts with: its page, what stands under it, and **Start**, **Keep as Draft**, **Edit**, the day it is due, where it goes and **Close**. In the terminal Left and Right go along them and Enter presses, or a click does. What you type goes to the agent, which writes it anew. `/intent start` and `/intent draft` do the same in words, and a closed card comes back with `/intent`.
- An empty page is asked about once.
- The chat itself becomes the intent, with all that was said there. Starting it is your word for what the card showed you, so agents begin. Ctrl-X U, or `/intent undo`, makes it the chat again that it was.
- `/intent due next friday` sets the day, `/intent out` makes it an ordinary chat again.
- A text in `intent.md` in bloodcode's folder, or in `.bloodcode` of a project that you trust, is the template for yours.

## The view of intents

It has the tree, and beside it what is chosen, with what there is to do about that.

| | What it asks | What you say |
|---|---|---|
| **sign off** | An agent proposes this. Is it right? | `y` signs it off, `n` sends it back with a word of yours |
| **review** | Is this what you wanted? | `y` it's done, `n` not yet, and what is missing |
| **question** | An agent asks | `1` to `9`, or your own words |
| **permission** | An agent wants to do what has to be asked about | `1` yes, `2` no, with the command in full |

- **Tab** goes to the next that needs you: permissions first, then by the day it is due. An amber line leads to what waits for your answer.
- **Enter** has the chats of an intent beside the tree. One of them is the work; `+` adds another, new or one that you have. **`e`** edits its text, **`t`** the day it is due, **`a`** begins a new one, **`x`** puts it away, **`/`** finds and **`!`** leaves only what needs you. **`P`** pauses all agents, and goes on.
- **`@`** asks about it, in [the chat that goes along with you](commands.md#ask).
- An answer goes out after five seconds, and until then `u` takes it back. A key answers only what has been in view for a moment.
- **Pull requests** stand under their intent, the first to land furthest in. One that two others need stands once, and the other chain points to it. **`p`** shows all, **`d`** the code and **`o`** GitHub.

**Due dates** are optional, and only you set them. The day shows amber from two days before, and red once it has passed. If the intent waits for you the day before, you get one notice.

**What an agent may begin by itself** is a part of an intent that you signed off: something that its page can't be there without, that touches nothing the page leaves out, and that you would notice nothing else of. A second model looks at that, and goes by the page as you started it, never by what an agent added since. So no agent can make its own job larger. It shows as **by agent**. Anything else that it comes across waits for you as **sign off**.

**A review** has the outcome first: how it was and how it is, then what the agent shows, as many files, links and texts as it takes. `1` to `9` opens one: a file with what your system has for it, a link in your browser. Files are copies, kept with the intent. Then comes what another agent tried, that used the thing and never saw the code (the setting `check_intents` turns that off), with what it saw: point by point where the page has a checklist or a "Done when", and otherwise what it chose to try after it read all of the page. Then come the pull requests and the places in the code that are worth a look. Your yes lands the pull requests that it names, one after the other, and then it is looked at once more. If something is in the way, it comes back to you.

## Intents

An intent is a page: a title of its own, and any Markdown. Headings, tables, checklists, code. Nothing has to be there, and nothing is refused.

- What you put under `Done when`, or in a checklist, is tried point by point. Without either, all of the page counts.
- Until you give it a title, it is called by its first heading or line.
- A new one is a **draft**. Your start is enough for an agent to begin. Only an empty page is asked about, and only once. Nothing starts in a draft, however deep.
- What is still open on the page holds nothing back. The agent asks when it needs to know.
- One that has others with intents under it is done by doing those.
- They can be moved at any time, and `Draft` takes one back, which stops its agent and those of all under it.

**In the terminal** the page stands beside its chat, and at the right in the view of intents: under its title how it is, the day it is due and its pull requests, then the Markdown as it is meant to look.

- **`e`** opens the whole page in your editor, the one that `VISUAL` or `EDITOR` names, with the title as `# ` in the first line. Without an editor there is a box. If somebody changed the page meanwhile, the newer one shows and yours is kept: `e` opens yours again, for you to bring both together.
- **`v`** goes from point to point of its checklists, and Space ticks one. So does a click on the box.
- What an agent would change shows over the page, what came underlined and what went struck out. **`T`** takes it, **`L`** leaves it.
- **`h`** or `/intent history` opens the versions. Up and Down go from one to the next with what changed in each, word by word, and Enter brings one back.
- **`s`** starts a draft. **`u`**, Ctrl-X U or `/intent undo` takes the last step back, whichever it was. What was called Ready before is Start now: `r` and `/intents ready` do the same.

**Finding out.** A session with an intent is a chat like any other. You find out there with its agent what there is to know: it reads, tries and talks things through. Once you know enough, `/intent` has it write the intent. The same agent then does the work, in the same session, so it knows all that was said.

**A tree, step by step.** `/lay-out` in a session makes a tree of what it is for. It goes with you from the top down, and never lays out all of it at once:

1. **The goal.** The agent settles with you what the session is for. Once you agree, that is the intent of this session.
2. **One level.** It says what the goal falls into, a line for each, and makes drafts of those once you agree.
3. **Each of them in turn.** The tree says which one is next. You settle it there or in its own chat, where `/lay-out` does the same.
4. What is too large for one agent falls into pieces only once its own intent holds. All of a level come first.

bloodcode holds to that: an agent can't lay out anything under an intent whose page is still empty. Tell it to go on by itself, for a level or for all, and it may. What you add by hand goes anywhere at any time. Nothing starts by itself, `/intents undo` takes back what was laid out last, and what you have changed since stays.

**Instructions for one session alone.** The agent of a session can give one under it instructions of its own, when you ask for that: how that agent is to work. They go behind bloodcode's prompt, or in place of it where the agent says so, and hold for that session and none under it. You see them beside its intent, where you can change them or take them out. Then they are yours, and no agent writes over them. A change counts from the next message. They loosen nothing: what you set yourself, `AGENTS.md` and your prompts go on holding, and the same is asked about. What stands in place of bloodcode's prompt does so from when the session is opened next.

A session that was never opened costs nothing: it has no process and asks no model.

## In the window

- **Make Intent**, at the top right of a chat that has none, does what `/intent` does; so do Cmd-I (Ctrl-I), the menu Chat and the menu of the session. Its agent writes the page, and that stands on a card over the message box with **Start**, **Keep as Draft**, **Edit**, a due day and its place in the tree. Say what to change, or press Cmd-Return in the empty box to start. Closing the card changes nothing, and Make Intent shows it again.
- Then the page stands beside the chat, and beside the tree in the view of intents. Its state and what there is to do about that, such as **Stop**, stand at the top right.
- **Click a passage** to write in that one, while the rest stays as it reads. A click elsewhere or Cmd-Return keeps it, and Esc puts back what was there. A box of a checklist is ticked with a click. Cmd-E has all of the page as Markdown.
- If somebody else changed the same place meanwhile, the page shows theirs, with yours above it: **Use Mine**, **Copy Mine** or **Keep Theirs**.
- What the agent suggests stands in its place on the page, with **Take It** and **Leave It**, and a line in the chat leads there.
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

An agent that is at work hears of what you change at its next step.

**Each step can be taken back.** Out of an intent that was just made from a chat comes the chat as it was: its title, its place, and without the pieces that came with it, of which those with something said in them go to the archive. What was started is stopped, what is done is open again, and a day, a place or a text goes back to the one before.

## The tree in the terminal

`/tree` opens it: all your sessions, those with an intent with a sign before them. `·` is a draft, `○` queued, `◐` at work, `?` needs you and `✓` done. `●` stands before an ordinary session that is at work. What a session handed off and got back is one line, which Enter unfolds.

- The arrows go through it and fold, and `/` finds a session by its title.
- Enter opens a session. One with an intent shows its chat with the intent beside it, and Esc goes back. What an agent handed off shows as a chat too, where you can talk to it, and `x` stops it. Any other session takes the place of the conversation, and the one before it goes on.
- The line at the foot has the keys for what is chosen, such as `s` to start, `e` to edit, `o` for its own instructions and `a` for a new one. Each can be clicked, and `?` shows the rest. `x` puts a session away, and asks first where others stand under it.
- `p` is Run or Pause, `+` and `-` say how many intents agents work on at the same time, `u` takes back what was laid out last, and Alt or Shift with an arrow moves an intent: up, down, under the one above it, or out from under its own. `u` right after a move takes that back instead.
- In the chat of an intent, Ctrl-X O goes to the intent and back. `/intents ready`, `draft`, `start`, `stop`, `done`, `edit`, `instructions` and `archive` do there what the keys do.

## Agents

Agents take up what you signed off without another word of yours, what is due first before the rest. With **Run**, they also take what is queued without that, from the top. **Pause** starts nothing new, and lets those at work finish.

- How many intents agents work on at the same time stands beside `Run`, and you change it there or with `/intents 3`. If more are at work than you allow, those finish first.
- Each intent has a folder of its own under `~/.bloodcode/spaces`, and its agent fetches what it needs there.
- The agent is told the intent and those above it. It keeps a list of steps, attaches what it makes, and notes work it comes across as a draft behind its own.
- With a credit limit in the settings, what all agents use after **Run** counts together. Once it is reached, those at work say where things stand and stop, nothing new begins, and Run gives them as many again. Without one there is no limit.
- If a sign-in or credits are missing, or the model's provider is in trouble twice in a row, it pauses by itself and says why.
- When the server ends, what was at work is taken up again in the same session. One that it was killed with three times waits for you instead.
- What you stop goes on only when you say so. Its commands in the background end with it, unless you have its chat open.

Only you say that an intent is done, or that it isn't yet and what is missing. When all under one is done, you are asked about that one.

## The inbox

All that waits for you, the latest first, from every session:

- questions, and commands that need your permission, of sessions that you aren't looking at
- changes that an agent sent you for review
- sessions whose agents say that their intent is done, that stopped or that failed
- what a goal or autopilot came to while you were elsewhere

## Where it is kept

In `~/.bloodcode/intents.json`, and the versions of each page in `versions.json` with the files of its session, so they go wherever that goes. If that file can't be read, it is kept under another name, the server says so, and nothing is written over it. The items of the todo tree that there was before become sessions with intents by themselves, and their file stays as `todo.json.old`. Intents of an earlier version, with lines such as `Done when:`, become pages with headings by themselves. The text as it was is their first version, word for word, and the file as it was stays as `intents.json.before-pages`. `bloodcode intents` prints the tree, and with `--json` all that is known of it. [rpc.md](rpc.md) has what a front end asks for.
