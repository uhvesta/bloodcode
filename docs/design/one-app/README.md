# One desktop app: implementation spec

The design was approved by the user on 2027-01-01 (UTC). This file says what to build. The 38 renders in [renders/dark](renders/dark) and [renders/light](renders/light) (1440 × 900) say how it looks.

**How to read it.** Text without a mark comes from the user's own requests. **(P)** marks a proposal by the designer that the user has seen in the design or brief but did not ask for in words: build it, and say so if you change it. **Open** marks a question nobody has answered; take the default given and list it in your report.

**Where the renders and this file differ, this file wins.** The renders are draw-only mock code with made-up data, not a working app.

## 1. Brief

One Mac app for Bloodcode. A chief of staff knows what is running and what is left. The ticket is the only kind of work: its text is the spec, and its files, agent chat, comments and history live on it. Agents take tickets in loops and hand back files in a pull request: code, a design or a plan. The user reviews.

Rules of the look:

- One name for each thing and one place for each. No second list of the same work.
- A list's headings say the state, so its rows don't. One blue action where there is a decision. No badge soup.
- Linear's layout: flat sidebar, one rounded panel, grouped rows, properties at the right. Dark and light.
- The terminal, diff and comment-thread views are Bloodcode's own components.
- Desktop only. No mobile.

## 2. Rules for the implementer

- Bloodcode is the project. Never work on cheaphand. The old `.cheaphand` compatibility paths stay as they are and get nothing new.
- Never rewrite or duplicate what Bloodcode or Blood's standard library already does well enough. Extend it. Section 10 lists what exists.
- Every rule about what may start, move or finish lives in `protocol`, so the server and every front end go by the same ones (as `protocol/intents.blood` does today).
- Parse, don't validate: one type for a ticket, and states that cannot be combined wrongly.

## 3. Getting around

Sidebar, top to bottom:

1. Header: **Bloodcode**, search, new (**+**).
2. **Chief of Staff**, **Needs you** (with a count of Blocked, Agent stopped and In review), **Tickets**.
3. **Working** (titled **Paused** when all are paused): one row for each agent at work, with its harness and machine.
4. **Your chats**: chats the user started, and named chats made from a review.

Every screen has the number of agents working and **Pause all** (**Resume all**) at the top right.

An open ticket keeps the ticket list beside it; a button at the top left hides it. There is no back button: **Chief of Staff** in the sidebar is the way back, and a link moves the normal navigation (it selects the chat in the sidebar, or goes to Tickets and opens the ticket).

## 4. The ticket

The ticket is `protocol.Intent` grown, not a new type beside it. It holds: id (`BC-n`), title, page (the spec, Markdown, with "Done when"), state, priority, due date, "comes after", required harness, required model, optional time cap and spend cap, sub-tickets, attachments, pull requests, the agent's chat, comments, history, and where it came from (chat and time).

### States

Draft, Todo, Ready, In progress, Blocked, Agent stopped, In review, Merged, Deployed, Done, Reopened, Canceled.

- **Blocked** means an agent has a question or needs a permission. The user answers it.
- **Agent stopped** means no agent is running and there is nothing to answer. The checkout and the chat are kept. The user resumes it.

| From | To | Who or what | |
|---|---|---|---|
| (new) | Draft | user, chief of staff, or an agent proposing a sub-ticket | |
| Draft | Todo | user (or the chief on their word) | |
| Todo | Draft | user | |
| Todo | Ready | **only the user**, or the chief of staff when the user tells it | |
| Ready | In progress | a free agent takes it | |
| In progress | Blocked | the agent asks a question or a permission | |
| Blocked | In progress | the user answers | |
| In progress, Blocked | Agent stopped | the agent's process died, or a restart can't take its chat up again; history says so and which machine had it | |
| In progress | Agent stopped | it failed, the user pressed **Stop**, or it hit a cap | (P) |
| Agent stopped | In progress | **only the user** presses **Resume**, or tells the chief of staff to | |
| Agent stopped | Ready | **only the user**, to let another agent take it | (P) |
| In progress | In review | the agent submits files in a pull request | |
| In review | In progress | the user presses **Send feedback** | (P) |
| In review | In progress | the change no longer merges with main; it goes back to its agent | (P) |
| In review | Merged | the user approves, and the pull requests land | |
| Merged | Deployed | a release contains it | |
| Merged | Done | **only the user**; for designs and plans, which skip Deployed | (P) for skipping |
| Deployed | Done | **only the user**, or the chief when told | |
| Merged, Deployed, Done | Reopened | user | |
| Reopened | In progress | queued and taken like Ready | (P) |
| any open state | Canceled | user | |

- Nothing resumes an Agent stopped ticket, or returns it to Ready, by itself. The queue never takes it.
- **Resume** goes on in the same checkout and chat. If the chat can't be taken up, a new run starts in that checkout with the old chat's history. It counts against `at_once` and waits for a free slot. **Resume all** only ends a pause; it resumes no stopped agent. (P)
- **Open:** today the server takes running work up again in the same chat when it restarts. Default: keep that, since the ticket stays In progress and never moves to Ready; if it can't be taken up, it is Agent stopped.
- **Open:** how Bloodcode learns that a release contains a merged ticket. Default: a release on `main` whose commits include the ticket's merge commit marks it Deployed; a repository with no releases skips the state.

Only the user (or the chief on their word) makes a ticket Ready or Done. An agent can never do either. Enforce this in the server, not in the front end.

### Mapping from today's intent

| Ticket state | Today (`protocol/intents.blood`) |
|---|---|
| Draft | `draft: true` |
| Todo | not a draft, `stage: Open`, not `signed` |
| Ready | `signed: true`, `stage: Open` |
| In progress | `stage: Working` |
| Blocked | `stage: NeedsYou` with `Question` or `Permission` |
| Agent stopped | `stage: NeedsYou` with `Stopped` or `Failed` |
| In review | `stage: NeedsYou` with `SaysDone`, `AllDone` or `Review` |
| Merged, Deployed | new |
| Done | `stage: Done` |
| Reopened | new (`Reopen` goes back to `Open` today) |
| Canceled | new (closest today: `archived`) |

Replace this with one state type that stored data migrates into, keeping what `server/intents/old.blood` does for older files. **Open:** what becomes of "Todo taken by **Run**". Default: agents take only Ready and Reopened, because only the user makes work Ready; remove **Run** as a second way in.

### Pull requests are tickets

- A pull request from outside (GitHub) that the user adds arrives as a ticket **In review**. (P)
- A local one, submitted by another harness, attaches to its ticket, or gets a ticket of its own In review. (P)
- A change that an agent sends for review from a plain chat does the same. (P)

## 5. Agents and the queue

- Ready tickets are taken by **priority**, then **due date**, then list order. Priority is new (`next_of` orders by due date today).
- A ticket that waits on another (`after`) is skipped until that one is merged. (P)
- A ticket may **require** a harness or a model. Only such an agent takes it. Otherwise the default harness and model do. Settings > Agents has the defaults and which harnesses are on.
- Harnesses: Bloodcode (Copilot), Claude Code, Codex, Antigravity, OpenCode.
- The number that work at once is limited (`at_once`, exists).
- Each agent works in its own checkout.
- **No time or spend cap by default.** Each is optional, per ticket or as a default in Settings. A run that hits its cap is Agent stopped. The user sees how long each has run and can **Stop** it.
- **Pause all** starts nothing new; each agent finishes its current step, keeps its checkout and waits. **Resume all** goes on. Today's pause lets working agents finish their whole work, so stopping at a step is new. (P) for "at a step".
- Agents write on tickets: comments, attachments, and proposed sub-tickets, which arrive as Draft.
- **Open:** today an agent may start a part of a signed intent by itself after a second model checks it ("By agent"). That is against "only I can move it to Ready". Default: remove it; every proposed sub-ticket is a Draft.

## 6. Comments, questions and `@`

One set of names works everywhere an `@` works: ticket comments, review threads and lines, the whole-review box, and agent chats.

| Address | Goes to |
|---|---|
| `@main` | the agent that did the work on this ticket |
| `@cos` | the chief of staff |
| `@new <name> @model <model>` | a new named chat with that model |
| `@<name>` | that named chat again |

Every question to a model is **read-only**, is answered live in place, shows the model's thinking, and has **Stop**. Typing `@` opens a picker of these (render 26).

What a message **without** `@` does depends on where it is:

| Place | Plain text is | A model is woken |
|---|---|---|
| Ticket comment | context for whoever works the ticket | no |
| Review thread or line | feedback, held until **Send feedback** | not until sent |
| Agent chat | a message to that agent | yes, that agent |
| Chief of Staff | a message to the chief | yes |

- On a ticket, asking is opt-in: the user mostly comments for context. Before posting, the box says which it will do: "No model is asked" with **Comment**, or "Question to @x" with **Ask** (renders 14 to 16).
- In a thread the mode can change at each reply: `@name` asks, a plain reply is feedback (review) or context (ticket).
- In an agent chat an `@cos` question and its answer are shown to the user only; the agent does not get them. (P) (render 21)
- The user can edit and delete their own comments, with attachments. Deleted words are gone; history notes that a comment was deleted. (P) for what history keeps.

## 7. Review

A ticket has tabs **Ticket**, **Files**, **Agent chat**. Files has three views of the same change, switched at the top right: **GitHub**, **VS Code**, **ycode**; and **Open in ycode**, which opens ycode itself. The user prefers ycode's look and navigation.

- Comment on a line, on several lines (drag down the line numbers, or Shift-click), or on the whole review.
- A plain comment is marked "not sent yet". **Send feedback** sends all at once to the agent. The bar says how many wait.
- **Approve** lands the change.
- Comments and questions are the same threads in all three views.

## 8. Chief of Staff

The main chat. It knows every ticket, chat and agent. From it the user can:

- ask what is going on and what is left;
- describe a problem; it opens a chat to work it out, and files tickets from it (shown with **Undo**);
- make a ticket Ready or Done by saying so;
- tell a working agent something, and see that it got it, with **Take it back** and **Open chat**;
- be walked through blocked tickets one at a time: each card has its choices as keys `1` `2` `3`, **S** skips, `⌘↵` opens the chat, `Esc` stops. The right side lists the queue of the walk (renders 3 to 5).

At its right: **Needs you** (blocked, stopped and in review), then **Updates**. A click adds an item to the message as context; several can be added.

### The pane also shows things

The same right pane shows what the chief puts there: a pull request's diff, a rendered Markdown file, an image, or another file. It is read beside the chat, which gets narrower (renders 35 and 36).

- **One pane, in tabs.** (P: tabs, not a stack.) The first tab, **Now**, is Needs you and Updates with the count of what needs you. It can't be closed, and it is the way back.
- With nothing else open there is no tab strip; the pane is as in render 1.
- What the user asks to see opens and is selected. What the chief adds on its own becomes a tab with a dot and does not take the focus. (P)
- A tab closes with its ×. **Pin** keeps it until **Unpin**, also across restarts; unpinned tabs may be dropped oldest first when there is no room. (P)
- Under the tabs: what it is and where it came from, then **Pin** and **Open ticket** or **Open in Files**.
- The pane is 640 wide with something open and 300 with **Now** (P). A narrow window follows `desktop/shell/room.blood`, which already decides what makes way.
- Reuse what draws these in a chat: Markdown by `prose_of` and `draw_prose` (`desktop/prose.blood`), diffs by `Sight.diff` (`desktop/shell/entries.blood`), images by whatever the chat and the ticket's attachments use. Other file kinds are handed to the system, as attachments are today. Write no second renderer.
- The chief needs a tool to put something in the pane (what, title, pin). It only reads: showing a file changes nothing, and it may only show what the user could open. A web address is a link, not a page inside the pane. (P)

Updates are collected **without a model** from events: new proposed tickets, finished steps, deployments.

Its answers carry **links**: to a chat, a pull request, a ticket, a comment on a ticket, or a file and line in ycode. Hovering shows a small preview (render 1).

**Open:** which harness and model the chief of staff runs on. Default: the Conductor's setting (`ConductorConfig.driver` and `model`).

## 9. Screens

Each has `renders/dark/<file>` and `renders/light/<file>`.

| # | File | What it shows and does |
|---|---|---|
| 1 | `01-chief-of-staff.png` | Status answer with links and a preview, a chat it opened, a ticket it filed with Undo, Needs you and Updates, chosen items as context |
| 2 | `02-telling-an-agent-something.png` | Instructing and asking agents through the chief |
| 3 to 5 | `03-…`, `04-…`, `05-blocked-walkthrough-done.png` | The walkthrough: one card at a time, the queue at the right, a summary at the end |
| 6 | `06-needs-you.png` | Blocked first, then in review, with due dates; a permission can be allowed from the row. Agent stopped stands between the two (render 38) |
| 7 | `07-all-tickets.png` | Every state as a group; done states folded; Filter, Display, New ticket; columns harness, running, due |
| 8 | `08-queue-and-pick-order.png` | In progress and Ready in the order they will be taken; Stop on a running row |
| 9 | `09-everything-paused.png` | After Pause all |
| 10 | `10-new-ticket.png` | Title, page, priority, due, after, required harness, model, time cap and spend cap (none) |
| 11 | `11-agent-defaults.png` | Settings > Agents |
| 12 | `12-ticket.png` | Page with Done when, the review card, sub-tickets, comments, properties, list at the left |
| 13 | `13-arrived-at-a-comment-by-a-link.png` | The linked comment is scrolled to and lit |
| 14 | `14-a-comment-that-is-context.png` | Writing plain context |
| 15 | `15-a-comment-that-asks-a-model.png` | Writing a question |
| 16 | `16-the-answer-on-the-ticket.png` | Live answer with thinking and Stop |
| 17 | `17-ticket-history.png` | Every move, attachment, proposal and edit, with who and when |
| 18 | `18-editing-and-deleting-a-comment.png` | Edit in place; Undo after delete |
| 19 | `19-a-running-ticket.png` | Running time, spend, checkout, Stop; sent back because it no longer merged |
| 20 | `20-talking-to-an-agent.png` | Its chat; a message is read after the current step |
| 21 | `21-asking-the-chief-of-staff-from-a-chat.png` | `@cos` inside an agent chat |
| 22 | `22-agent-chat-as-a-terminal.png` | The Terminal side of Agent chat |
| 23 to 25 | `23-files-ycode-view.png`, `24-files-github-view.png`, `25-files-vs-code-view.png` | One change, three views |
| 26 to 30 | `26-…` to `30-a-reply-that-is-feedback.png` | `@` picker, new named chat, live answer, reply that asks, reply that is feedback |
| 31 to 33 | `31-…`, `32-…`, `33-several-lines-vs-code.png` | Several lines in each view |
| 34 | `34-opened-in-ycode.png` | ycode on the agent's checkout at the line. Drawn from ycode's own screenshot; ycode itself is unchanged by this design except for the gaps in section 10 |
| 35 | `35-the-chief-of-staff-shows-a-document.png` | A Markdown file in the pane, pinned; other tabs, one new with a dot |
| 36 | `36-the-chief-of-staff-shows-a-change.png` | A pull request's diff in the pane |
| 37 | `37-a-ticket-whose-agent-stopped.png` | State mark (a ringed square), Open chat and **Resume**, history of the stop; the group in the list |
| 38 | `38-needs-you-with-a-stopped-agent.png` | The stopped ticket with **Resume** on its row |

### Keys

The renders show: `⌘↵` (ask or add feedback), Shift-click and drag (lines), and the walkthrough keys in section 8. Every other key keeps what `desktop/shell/binds.blood` and [docs/intents.md](../../intents.md) give it today (`s` start, `x` stop, `e` edit, `t` due, `y`/`n`, `1`-`9`, Ctrl/Cmd-J next that needs you, Cmd-K, comment and history keys). New keys go into the one table in `binds.blood` and into `docs/checklist.md`.

## 10. What exists to reuse

Read against `main` at `05ddd28`. Check each before you build.

| Need | Already there |
|---|---|
| Ticket, its page, steps, attachments, due, after, pull requests, proposals, "needs you" | `protocol/intents.blood`, `server/intents.blood`, `server/intents/`, RPC `intents.*` ([rpc.md](../../rpc.md)), [intents.md](../../intents.md) |
| Queue, how many at once, pause, credit limit, restart after a crash | `Intents.next_to_go`, `at_once`, `run`, `held`; credit limit in `server/intents.blood` |
| Own folder per ticket; git worktrees | `~/.bloodcode/spaces` (`agent/spaces*`), worktrees in `server/prs/prs.blood` and conductor spawn |
| History of a page, with who and when; undo | `server/intents/pages.blood`, `versions.json` |
| Comment threads, "not sent yet", send all, resolve | `protocol/notes.blood` (`Spot`, `Thread`, `Stands`, `NoteChange`), `server/notes.blood` |
| `@name` in a comment asks another chat, which changes nothing | `server/questions.blood`, `protocol.addressed`, chat kinds ([profiles](../../profiles.md)), `@ask new`, `@ask /model` |
| Links to a chat, pull request, file and line, web page | `protocol/marks.blood` (`Pointer`, the `[[kind:…]]` marks) |
| Chief of staff: routing, memory, board, inbox | `server/conductor/` (`router.blood`, `rpc.blood`, `memory.blood`, `mcp_server.blood`, `store.blood`), `protocol/conductor.blood`, RPC `conductor.*`, `router.*`, `inbox.*`, `memory.*` |
| The other harnesses, with live thinking and permissions | `agent/engine/external.blood` (`/backend`), `server/conductor/{codex_app,claude_sdk,acp,agy_native,drivers,pending}.blood` |
| Local and GitHub pull requests, landing them | `server/prs/`, `server/pulls.blood`, `protocol/pulls.blood`, `cli/pulls.blood` |
| The three review views | `review/` (`code/`, `pull/`, `ycode/`), `desktop/shell/review.blood`, `reviews.blood`, `pulls.blood` |
| Open ycode on a host, folder, file and line | `client/ycode.blood` (`open_ycode`, `review_in_ycode`), `server/prs/ycode.blood` |
| Terminal | `shell.*` RPC, `desktop/shell/terminal.blood`, `boxes.Page.grid` |
| Window, drawing, state | `desktop` (`Desk`, `Action`, `reduce`, `Sight`, `Shell`), `boxes`, `window` ([desktop/README.md](../../../desktop/README.md)) |
| Conductor page in the window | `desktop/conductor.blood`, `desktop/shell/conductor.blood`. The new design replaces this page; move what it does, then remove it |
| Pictures of the window for checking | `scenes`, `desktop/scene/` |

Things to decide once, early: **a ticket's agent is a Bloodcode session**, and another harness is reached through its backend (`agent/engine/external.blood`), so that chat, permissions, thinking and `@main` work the same for all. The Conductor's `Workstream` already has `intent_id`; don't keep a second list of work beside the tickets. (P)

## 11. What is new

1. The state set, who may move what, priority, required harness and model, per-ticket caps, Canceled, Reopened, Merged, Deployed, and Agent stopped with Resume.
2. Queue order by priority then due date.
3. Pause at a step boundary.
4. Sidebar, Needs you, Tickets (All, Active, Queue), ticket page with the list beside it, properties, Settings > Agents, New ticket.
5. Chief of Staff as the main chat over the Conductor: status answers, walkthrough, instructing agents, Updates without a model.
6. Links in chat with preview; linking to a comment. The pane's tabs, pinning, and the chief's tool that puts something there.
7. `@cos`, `@main`, `@new … @model`, named chats, in ticket comments and agent chats; live answer with Stop in place.
8. Ranges of lines: `Spot` keeps one line today; it needs both ends. Dragging down line numbers is new.
9. History of a ticket's moves, attachments and comment edits (page versions exist; the rest is new). Editing and deleting a comment.
10. ycode: for a remote folder it has no copy of yet, it opens the folder only, and no column is passed.
11. The look. `scripts/looks.py` allows five text sizes, three corners and five gaps. The renders use others. Add named values to `desktop/look.blood`; don't bypass the check. **Open:** if a render's value is close to an existing one, default to the existing one.

"Read-only" for a question is today an instruction to the model plus chat kinds without edit tools; a shell still works in them. **Open:** whether that is enough. Default: run questions with no edit tool and with permission mode `ask`.

## 12. Build, test, ship

Blood 0.0.25 (`workspace.blood`), Linux or macOS.

```sh
blood pkg fetch
blood build cli.main -o build/bloodcode
blood test desktop                  # no C compiler needed
scripts/test.py                     # what can have changed; --all for everything
scripts/looks.py
scripts/checklist.py                # everything a user has must stand in docs/checklist.md
BLOOD_CC=$PWD/scripts/cc blood build window --release -o build/bloodcode-desktop   # Linux: clang-19
scripts/mac-app.sh                  # Apple silicon: dist/Bloodcode.app
```

Work on a branch. **A push to `main` that passes the checks makes a release**, so don't push or merge to `main` without the user's word.

Suggested order (P): states and rules in `protocol` with tests and migration; queue, caps and pause; `@` routing and read-only asking; the tickets screens; review with ranges; Chief of Staff and links; light theme and look; docs.

## 13. Acceptance checks

Each should be a test where the code allows, and a scene picture where it is about the look.

**States**
- An agent's attempt to set Ready or Done is refused by the server. The chief of staff can, only on the user's message.
- Every row of the table in section 4 works; no other move does.
- Existing `intents.json` files load into the new states, and the file as it was is kept.

**Queue**
- With two Ready tickets, the higher priority is taken; equal priority, the earlier due date.
- A ticket that requires Codex is not taken by another harness. One that waits on an unmerged ticket is not taken.
- Kill an agent's process: its ticket is Agent stopped, shows in Needs you, and keeps its checkout and chat. No agent takes it. Only the user's Resume (or the chief on their message) starts it again, and an agent's attempt is refused.
- A question or a permission makes a ticket Blocked, never Agent stopped.
- With no cap set, nothing stops a run for time or spend. With one, the ticket goes to Agent stopped and says why.
- Pause all: no new step of new work starts; each agent stops after its step; Resume goes on in the same checkout.

**Comments and `@`**
- A plain ticket comment starts no model request (count them).
- `@main`, `@cos`, `@new x @model m`, then `@x`, each answer where asked, read-only, with Stop, on a ticket, a review line and an agent chat.
- A plain reply in a review is held, and **Send feedback** sends all of them in one message.
- An `@cos` question in an agent chat does not reach the agent.

**Review**
- A comment on lines 336 to 339 keeps both ends in all three views, and the agent is told the range.
- **Open in ycode** lands on the file and line of the agent's checkout, also over SSH.

**Chief of Staff**
- Each kind of link goes to its place with the normal navigation.
- The walkthrough visits each blocked ticket once; Skip leaves it blocked.
- Updates appear with no model request.
- A Markdown file, a diff and an image each open in the pane beside the chat, drawn by the components named in section 8. Closing returns to **Now**; a pinned tab is there after a restart; what the chief adds unasked takes no focus.

**Look**
- The window matches the renders at 1440 × 900 in dark and light: layout, order, wording, what is absent.
- A narrow window follows `desktop/shell/room.blood`.

## 14. Reference code

[reference/mock-cdddf93.patch](reference/mock-cdddf93.patch) is the code that drew the renders, against `cdddf93`. It has the exact colors, sizes and wording (`desktop/shell/linear_mock.blood`). **Do not apply it.** It picks screens by number, has fixed made-up data, and changes `feed` and `review` only to pose pictures. Read it for values, then build real views with real state.
