# The local server

`bloodcode serve` is the agent without a front end. The terminal UI is a client of it, and a desktop app or an editor can be one too: everything the UI does goes through the methods below.

- **Address:** the Unix socket `~/.bloodcode/server.sock` (or `$BLOODCODE_HOME/server.sock`). Only the user who started it can open it (mode `0600`), which matters, because whoever can open it can run commands as you. With `bloodcode serve --port N` it listens on that port of the machine's own address (`127.0.0.1`) as well, for a port that you forward yourself. That is off unless you ask for it, wants the [token](#from-another-machine), and is never on another address.
- **Format:** [JSON-RPC 2.0](https://www.jsonrpc.org/specification), one UTF-8 JSON object per line in both directions, with no batches.
- **Lifetime:** the UI starts a server by itself when none runs, with `bloodcode serve --leave`, which exits five seconds after the last client and session are gone. `bloodcode serve` stays until Ctrl-C or `bloodcode stop`. One folder has one server.
- **Protocol:** version 2, in `server.info`. New events, fields and methods can appear within a version, so ignore what you don't know.

## A session in five lines

```sh
bloodcode serve &
nc -U ~/.bloodcode/server.sock
{"jsonrpc":"2.0","id":1,"method":"session.open","params":{"cwd":"/home/me/project"}}
{"jsonrpc":"2.0","id":2,"method":"session.prompt","params":{"session":"THE ID FROM THE ANSWER","text":"What is in this project?"}}
```

The answer to `session.open` names the session. After it, events come as they happen:

```json
{"jsonrpc":"2.0","id":1,"result":{"session":"3a4088d6-…","joined":false}}
{"jsonrpc":"2.0","method":"event","params":{"session":"3a4088d6-…","event":"ready","model":"…","effort":"","mode":"chat","permissions":"ask","cwd":"/home/me/project","resumed":false}}
```

A command such as `session.prompt` is answered with `{}` as soon as it is taken. What comes of it arrives as events, and the first of them can come before that answer.

## Server and folders

| Method | Parameters | Result |
|---|---|---|
| `server.info` | | `version`, `build`, `protocol`, `pid`, `sessions` (how many are open) |
| `server.stop` | `force` | `stopped`: without `force` it is `false`, and the server stays, while a session is at work |
| `file.put` | `name`, `data` in Base64 | `path`: where the file was put, `received/NAME` in bloodcode's folder. For a picture of another machine, to name it in a message. It stays for 30 days |
| `folder.github` | `cwd` | `repo`, as `OWNER/REPO`, and `branch`, the one that is checked out if GitHub has it. Both are empty for a folder that is of no repository there |
| `folder.info` | `cwd` | `root`, `trusted`, `has_files` (whether trust would load anything), `skills`, `agents`, `profiles`, `kinds` (the profiles that are kinds of chats to open beside a session) and `commands` (each with `name`, `description`, `path`, which is empty for a profile that is built in), `plugins` (as in `plugin.list`), `mcp_servers` (names), `notes` (what could not be loaded) |
| `folder.files` | `cwd` | `files`: the paths in it that Git doesn't ignore, those that it has before new ones, 100,000 at most |
| `settings.get` | | `path`, and `settings`: for each its `key`, `kind` (`text`, `flag`, `number`, `list`, `object`), `value` as text, `default`, whether it is `set` in the file, `choices` to offer, `about`, and only where that is another one `nightly`: its value by itself while the setting `nightly` is on. Keys of a provider aren't in it |
| `settings.set` | `key`, `value` as text | the same, after the change. An empty value or `default` takes the setting out of the file. Open sessions keep what they began with |
| `kinds.get` | `cwd` | `dir` (where your own files are), `tools` to pick from (`name`, `about`) and `kinds`: the [kinds of chats](profiles.md#other-kinds-of-chats) and what they go by with some models. Each has `name`, `kind` (its own name, or that of the kind it is for), `description`, `models`, `offered`, `model`, `effort`, `tools`, `prompt` (the text with its placeholders), `without`, `sent` (all that the model is told), `sizes` (about how many tokens each part of that is), `given` (there is something under your own file), `path`, `own` (what your own file says) and `wrong` (why it can't be used) |
| `kinds.set` | `cwd`, `name`, `key` (one of the front matter, or `prompt`), `value` as text, a list with commas | the same, after the change. Without a value it is taken back. It is an error, and nothing changes, if the kind couldn't be used then. Chats that are open keep what they began with |
| `kinds.add` | `cwd`, `name`, `of` (the kind to start from), `models` (optional: what that goes by with these) | the same, with the new one |
| `kinds.remove` | `cwd`, `name` | the same. Your own file goes, so one that is `given` is as it was |
| `folder.worktree` | `cwd`, `name` | `cwd`: the folder of a Git worktree on the branch `name`, beside the repository, and `known`: whether it was there already |
| `folder.trust` | `cwd` | the same, after trusting the folder. Sessions opened from then on load its instructions, skills and MCP servers |
| `runtime.install` | | Fetches the Copilot runtime, about 250 MB, from npm's registry into bloodcode's own folder, and checks that it is the one bloodcode is made for. With one there already nothing is done. The error of `session.open` begins with "The Copilot runtime isn't installed." where this helps |

## Storage

What bloodcode has on the disk of the machine that the server runs on. It is measured once a day while no chat works, on a thread that everything else goes before, and written down in `storage.json`, with the totals of 62 days in `storage-days.json`.

| Method | Parameters | Result |
|---|---|---|
| `storage.get` | `again` (optional) | The numbers as they were measured last: `at` (when that was, 0 for never), `kinds` (each with `kind`, `bytes`, `count`, `loose`, which is what could go now, `held`, how many of them something speaks against, for chats `beside` and `agents`, and `days` and `most` of those that go by themselves), `days` (`day`, counted from 1970, and `bytes`), `free` on that disk, and `leaving` and `leaves`: how many archived chats go by themselves, and when. With `again` it is measured now; `measures` is how many kinds are done by then, and the event `storage` comes after each |
| `storage.things` | `kinds` | `now`, by the clock of that machine, and `things`, the largest first: each with a `mark`, its `kind`, `name`, `path`, `bytes`, `used` (when it was used last), `part` (which it is of the things that a line sums up), `ripe` if it is proposed to go, `session` or `pull` if it belongs to one, and what holds it: `hold` with `why` in words |
| `storage.clean` | `marks`, `alone` (optional) | Takes these things away and gives `freed`, `gone` and `stayed`, each of those with its `why`. With `alone`, for one mark at a time, a thing goes that is held as `unsaved`: its user was asked about it by its name |

The kinds are `builds`, `copies` and `mirrors`, which come back when something needs them; `rewinds`, `outputs` and `sent`, which go by themselves after a while; `chats`, `archived`, `folders` and `local`, which are nowhere else; and `runtime` and `rest`, which bloodcode works with. `hold` is `none`, `unsaved` (work in the same folder isn't committed or pushed, a pull request of it is open or has comments that weren't sent, or no chat works in a folder any more), `fast` (something uses it now, or it isn't bloodcode's) or `chat` (it goes when that is deleted). Nothing makes a thing go that is held as `fast` or `chat`.

`storage.clean` takes no paths. The server knows by a mark what it measured, and looks at it once more right before it goes: whether it still lies in the folder where its kind does, without a link on the way, is the same folder or file as then, and has nobody at work in it. It is moved into `going/` in one step and deleted there, so that nothing is left half gone where it was; what a crash leaves in `going/` goes when the server starts again. Links in it are deleted, and never what they lead to.

## Following along

For an editor, or anything else that shows what the agents of a session do to files while they do it. One request, and the server tells each step as one event, with the path, the lines, the change and the reason. Nobody has to put together half-written calls or compare files. The desktop app's pane is a client of the same.

| Method | Parameters | Result |
|---|---|---|
| `session.follow` | `session`, `on`, `last` (optional) | With `on`, this client gets the events `step` and `typing` of the session from here on, and `stopped` when it closes. The answer has what was done before, as `session.steps` gives it, so that nothing is missed in between. It needs no `session.open` of its own, but the session has to be open |
| `session.steps` | `session`, `last` (200 unless said, 1000 at most), `before` (the `id` of a step) | `cwd`, `steps`, the oldest first, and `more` if there are some before them. For a chat that was just opened again it is answered once all of it is read. Each is the same object as the `params` of a `step` event, but for `session`. This is what a replay plays |

`step` is something that an agent does. The same `id` comes again as more is known, and the latest holds:

| Field | |
|---|---|
| `id`, `agent` | `agent` is the call that started the sub-agent whose step it is, and is missing for the session's own agent |
| `does` | `read`, `edit`, `write`, `run` (a command), or, for a file that a command changed, `change` or `delete` |
| `state` | `writing` (the model still writes the call), `running`, `done` or `failed` |
| `path` | The whole path. A `run` has none |
| `from`, `to` | The lines that are read, from 1. Without them it is the whole file, and with only `from` it goes to the end |
| `why` | What the agent said right before, or else thought, 600 bytes at most. Missing if it said nothing |
| `command` | The command, where one did it |
| `diff` | What it changed: the hunks of a unified diff, from the first `@@` on. `@@ @@` without numbers begins one of which only the text is known, not the lines. Missing where nothing of it was kept, see below |
| `by` | `user` for what isn't the agent's doing: a file that a client wrote with `file.write`, or a command that the user ran, and what it changed |
| `at`, `ms` | When it was told, in milliseconds of Unix time, and how long it took. Steps of which only the conversation is left have neither |

`typing` is an edit as it is written, some letters at a time: `id` of the step, `path`, `edit` (which of its replacements), `text` (what is added now), `whole` once that was the last of it, and the first time `old`, the text that it takes the place of. Without `old` it is the whole file. The file on disk changes when the step is `done`.

Commands such as `cat` and `sed -n 10,40p` count as reads of their files. Of any other command nobody can tell what it reads, so it is a `run`. What commands change is found by comparing the files after each of them, while somebody follows or steps are kept; two commands that end at nearly the same time can be told as one, and the `diff` of a command that comes right after an edit of the same file can have that edit in it. Files that Git ignores aren't looked at.

Steps are kept, whether or not anybody follows: each is written to `sessions/ID/steps.jsonl` as it ends, so a chat that is over can be played back later. `session.open` with `resume` opens it, and `session.steps` has all of it, page by page with `before`. How it was typed isn't kept. A diff over 128 KB is left out, and so is any of a file whose name says that it holds keys or passwords. Once the file has 4 MB its older half goes. For what isn't in it, such as chats from before there was one, the conversation still tells the reads, edits, commands and reasons, and for an edit the old and the new text; not what commands changed, and not what `write` wrote. A chat that goes on from another, by a fork or a rewind, has the steps up to there. The setting `keep_steps` `false` keeps none, in chats that are opened from then on.

To share the work, an editor saves with `file.write` and the `stamp` it read. If the agent changed the file meanwhile, nothing is lost: the answer is `changed`, with what is there now. The other way around the agent is refused, and told to read the file again. Everybody who follows a session that works in that folder gets a `step` with `by`. `session.prompt` tells the agent something, `session.abort` stops it.

A listener, whole:

```python
import json, os, socket, sys

s = socket.socket(socket.AF_UNIX)
s.connect(os.path.expanduser("~/.bloodcode/server.sock"))
s.sendall(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "session.follow",
                      "params": {"session": sys.argv[1], "on": True}}).encode() + b"\n")
for line in s.makefile(encoding="utf-8"):
    m = json.loads(line)
    if "error" in m:
        sys.exit(m["error"]["message"])
    steps = m["result"]["steps"] if m.get("id") == 1 else [m["params"]] if m.get("method") == "event" else []
    for e in steps:
        if e["event"] == "step":
            print(e["state"], e["does"], e.get("path") or e.get("command"), e.get("from", ""), "-", e.get("why", ""))
            print(e.get("diff", ""), end="\n" if "diff" in e else "")
```

`session.list` has the ids of the sessions, with the folder of each and whether it is `open`.

## Beside a session

| Method | Parameters | Result |
|---|---|---|
| `session.pair` | `session`, `on` | This client gets the events `writing` and `wrote` of the session, or no longer. Nothing is sent or worked out for them while nobody asks |
| `file.read` | `cwd`, `path` | `path`, `text`, `stamp` (what it held, in short) and `gone` for one that isn't there. Only text, of 8 MB at most |
| `file.end` | `cwd`, `path`, `size` in bytes, 256 KB at most | `text`: its last whole lines, `more` if there is more before them, and `gone` for one that isn't there. For a file that is still written to, such as the `log` of a command in the background |
| `file.write` | `cwd`, `path`, `text`, `stamp` as it was read, or empty for a new file | the same after writing. If the file holds something else than `stamp` stands for, it stays as it is: `changed` is `true`, with what it holds now |
| `shell.open` | `cwd` or `session`, `cols`, `rows`, and optionally `run` (a command line that runs there in place of a shell), `what` (a word of the client's own for it, which `shell.list` gives back) and `vars` (more environment variables) | `id`: a shell of the user's own on a terminal of its own. No session and no model hears of it. A process of its own keeps it, so it goes on without any client and without the server, also while that is replaced by a new one, which has it again |
| `shell.list` | `session` (optional) | `shells`: `id`, `session`, `cwd`, `runs`, the program in front if it isn't the shell, and `what` it was opened with |
| `shell.watch` | `shell` | Gets what it wrote so far (1 MB at most) and what it writes |
| `shell.write` | `shell`, `data` in Base64 | |
| `shell.size` | `shell`, `cols`, `rows` | |
| `shell.got` | `shell`, `at` | Says how much of it was taken in. A program that writes faster waits for it, for two seconds at most |
| `shell.close` | `shell` | Ends it with all that runs in it. Only this, `server.stop` with `shells`, or deleting its session does |

The events, which come like those of a session:

- `writing`: `call`, `tool`, `piece`, the next part of the JSON that the model writes as a call's arguments, before the call is made. `wrote`: `root`, `files` and `diff`, what a command changed. Both are what [following](#following-along) is made of; a new client is better off with that.
- `shell_output`: `shell`, `data` in Base64, `at` (all that was written up to here), and `anew` if it doesn't go on from the last piece. `shell_ended`: `shell`.

## Plugins and skills

What these change holds for the sessions that are opened from then on. An open one keeps what it began with, until it is closed and resumed.

| Method | Parameters | Result |
|---|---|---|
| `plugin.list` | `cwd` | `plugins`, those that are switched off too: `name`, `description`, `version`, `root`, `project` (it comes with the project, which is trusted), `on`, `own` (it is in Bloodcode's folder and can be removed), `theirs` (the program that it is set up in, for one that is here by `use.set`), `source` (where it came from, if that is known; only then can it be updated), what it `brings` in words, the names of its `skills`, `agents`, `commands`, `profiles`, `tools` and `mcp_servers`, how many files of `hooks` it has, and what of it is `unused` here |
| `plugin.add` | `source`: a folder, `OWNER/REPO` on GitHub with `:PATH` or `#BRANCH` after it, a Git address, or `NAME@` and any of these for one that a marketplace offers. `cwd` (optional) is where a folder is looked for | `plugin`, as in the list, and `notes`: what its user should know, such as that it runs programs. If `source` is a marketplace, nothing is added, and `offers` has the `name` and `description` of each plugin to pick from |
| `plugin.update` | `name`, or nothing for all | the names of those that were `updated` and of those that are the `same`, and `failed`: why the others are as they were |
| `plugin.remove` | `name` | |
| `plugin.switch` | `name`, `on` | |
| `skill.list` | `cwd` | `skills`, those that are switched off too: `name`, `description`, `path`, `on`, `told` (the model is told of it), `named` (the user can run it by name), `from` (`user`, `project`, `plugin`, `bloodcode`, or the program that the user has its plugin in, such as `Claude Code`) and the name of that `plugin` |
| `skill.switch` | `name`, `on` | |

| `use.list` | | `programs`: Copilot CLI, Claude Code and Antigravity, whose setup can be used here. Each has a `name` (`copilot`, `claude`, `agy`), a `title`, `at` (its folder, or empty where it isn't set up), `on`, and its `parts`: `kind` (`runs` starts a program, `allows` lets something run without asking, `holds` asks or forbids, `words`, and `left`, which isn't used here), `name`, `about` with keys covered, and `new` where the user hasn't said yes to it yet. `waits` is how many are new, and `seen` stands for all that needs a yes as it is now |
| `use.set` | `name`, `on`, and to turn it on `seen`, as it was given with what the user was shown | as `use.list`. If the setup was changed since, nothing is turned on. Sessions that are open stop using what is turned off, and say so in a `note` |

Skills are added with `plugin.add`, for a folder with skills and nothing else is a plugin, and removed with their plugin.

## Intents

What the user wants done, by the sessions it is found out and worked on in, and what waits for them. [intents.md](intents.md) says how it works. A client that asked for it gets the event `intents` whenever it is different, and asks again.

| Method | Parameters | Result |
|---|---|---|
| `intents.get` | | `intents`, `run` (whether agents take what is next), `at_once` (how many may work at the same time), `paused` (why it was paused, if not by the user) and `inbox`. An intent has `id` (of its session), `title`, `text` (its page: any Markdown, or empty), `open` (what has to be found out, of one without `text`), `version` (the number of the newest version of the page), `started` (the version that its user started, or 0), `suggested` (what its agent would change of the user's own words, which waits for `take` or `leave`: `title`, the whole page as `text`, `was`, the version that it was made from, and `at`), `draft`, `laid` (the agent of the session above laid it out, and the user has changed nothing of it), `plain` (an ordinary session that has some under it), `archived`, `parent` (the session it stands under, whose others stand in the order of the list), `stage` (`open`, `working`, `needs_you`, `done`), `why` (`kind`, `text`, `at`, and of a question its `id` and `choices`), `steps`, `from` (the session whose agent noted it), `made` and `ended`. It also has `due` (a day, as `2027-01-16`), `after` (the one beside it that it comes after), `signed` (its user signed it off, so an agent begins without `run`), `part` (its agent began it by itself), `chats` (the sessions that belong to it beside its own), `shown` (what there is to see of it, each with `id`, `kind`, which is `file`, `link` or `text`, `name`, `target`, `size` and `by`), `noticed` (`before`, `now`), `look` (places in the code), `tried` (what the agent tried and saw that used it: `text`, `seen`, `why`), `check` (that agent's session while it is at it), `pulls` (`name` as `owner/repo#142`, `title`, `head`, `base`, `state`, `add`, `del`, `checks`) and `agreed` (what the user's yes covers is on its way). `kind` of a `why` is also `sign_off`. `held` says that the user paused all of them, and with `off` intents are switched off in the settings, so only the `inbox` is there. An entry of `inbox` has `title`, `why`, `session`, `chat` (that session's title), and `review` where it is one. The latest is first |
| `intents.add` | `title`, `text`, `open`, `parent`, `before` (the one it is to stand before), `due`, all optional | `session`. It is a draft, and nothing starts for it before it is opened or taken up |
| `intents.make` | `session`, and the same as `intents.add` | Makes an ordinary session one with an intent, with all that was said there. `text` may begin with `# ` and the title, and have a heading `Falls into` with a point for each that is to stand under it. It is signed off with that. Without any text it is the error `4`, unless `anyway` is true. With `draft` it isn't signed off, and waits for that |
| `intents.chat` | `session` | A new session that belongs to this intent: its `session` |
| `intents.fold` | `session`, `id` | `text`: what was folded away as `{{compacted:ID\|label}}` in the page of this session. It never changes. It is there for a session that has no intent any more, too |
| `pointers.look` | `cwd`, `keys` | What only the server knows of what pages point to. `keys` are pointers without their brackets and names, such as `chat:ID`, `pr:owner/repo#52` or `file:src/pay.rs:12`, and `all` has for each its `key`, `name`, `now` (where it leads by now, if that is elsewhere) and `gone`. A file is looked for in `cwd` |
| `intents.look` | | Reads anew how the pull requests of all intents are |
| `intents.change` | `session`, `change`: `{"do": ...}` with `title` (`text`), `text` (`text`, which may begin with `# ` and a title, and `was`: the version that it was made from), `fold` (`from` and `to`: what stands between these bytes of version `was` is folded away, and `label` stands there for it, or its first words), `unfold` (`id`: it is in the text again), `back` (`to`: an earlier version is there again as the newest), `take` or `leave` (what its agent suggested), `ready` (`under`: with all under it that have a page; `anyway`: also an empty one), `draft`, `move` (`parent`, `before`), `agree` (it is done), `not_yet` (`text`: what is missing, for the agent, which goes on), `reopen`, `undone` (the yes to it is taken back, and it waits as before: for a review if it was in one, and else at `Todo`, so that no agent begins by that), `sign_off` (`under`, `anyway`), `send_back` (`text`: what isn't right yet of one that an agent proposed), `land` (yes, and its pull requests land, the first one first), `due` (`day`, or empty), `after` (`of`), `chat` (`session`, `on`: whether that session belongs to it), `unshow` (`id`) or `out` (an ordinary session again; with `undo` it is called what it was before `intents.make`, stands where it stood, and what came under it with that goes) | `version`, the newest one then |
| `intents.history` | `session` | `versions` of its page, the oldest first: `n`, `at`, `by` (`you`, `agent`, `bloodcode`), `did` (`written`, `started`, `stopped`, `done`, `reopened`, `back`, `taken`, `carried`: made from what an earlier version of bloodcode kept), `to` (of `back`), `title`, `says` (the first line that is new or gone), and how many words came and went, `add` and `del`. And `started`, the one that its user started, or 0 |
| `intents.version` | `session`, `n` | `version`: the same with its `text`. And `change`, all of the text in pieces with what is different to the one before: each has `kind` (`same`, `came`, `went`) and `text` |
| `intents.run` | `on`, `at_once`, `env`, all optional | Has agents take what is next, or no more of it. Turned off, each one at work ends the step that it is in and rests then, with its checkout and its chat, until it is turned on. With a lower `at_once` those at work finish. Turning it on also tries again what failed or was stopped |
| `intents.start` | `session`, `env` | Has an agent begin this one, or go on with it, whether the others run or not |
| `intents.stop` | `session` | Stops its agent, and what that has in the background unless somebody watches the session. What was said and done stays |
| `intents.stop_all` | | Stops every agent at once, whatever it is in the middle of, those of other chats too, and has none begin. Tickets are at `Agent Stopped` then, which only their user resumes. Gives `stopped`, how many there were |
| `intents.editing` | `session`, or empty | The page that this front end writes in. No agent takes that ticket by itself until it says another one or is gone |
| `intents.laid` | `session`, `name` | Lays out what the command `bloodcode intents lay` of its agent left for it by this name, and gives `told`, which says to the agent what stands there now |
| `intents.undo` | `session` | Takes back what the agent of this session laid out last, and gives `said`, which says what that came to |

A step that a front end offers to undo has its opposite here: `intents.make` and `out` with `undo`, `ready` or `sign_off` and `draft`, `agree` and `undone`, `reopen` and `agree`, `due` and `move` with what was there before, `chat` with the other `on`, and any text and `back`.

Two errors of `intents.change` and `intents.make` are for a front end to ask about. `4`: the page is empty, and the same with `anyway` starts it all the same. `5`: somebody changed the page after the version `was`, and nothing was written; its `data` has the page as it is now, `title`, `text`, `version` and `by`. Without `was`, or with 0, a text goes in as it always did.

A question in the inbox is answered with `session.answer` or `session.reply`, whether or not the client watches that session.

## From another machine

`bloodcode --host me@box` runs `bloodcode bridge` there through `ssh`. It starts the server if none runs, writes one line with the method `bridge` (its `params` have an `error` if there is no server to be had), and from then on joins its input and output to the server's socket, so the protocol is the same. It gives a `session.open` without `env` the variables that signing in there sets. Skip whatever comes before that line, which may be from the user's profile.

A wire between machines can be cut at any time, so a connection can be made to outlive it. The client's first line on each wire is then:

```json
{"jsonrpc":"2.0","method":"link.begin","params":{"link":"A NAME NOBODY ELSE HAS","got":0,"token":"…"}}
```

| Line | From | Fields | |
|---|---|---|---|
| `link.begin` | client | `link`, `got`, `token` | The connection's name, the same on each wire, how many lines came so far, and the token if this is the port |
| `link.made` | server | `got`, `known`, `version`, `protocol`, `host`, `home`, `folder`, `runtime` | How many lines the server has. `known` is `false` for a name that is new to it. The rest is the server's version, the machine's name, the user's home directory, bloodcode's folder, and whether the Copilot runtime is there |
| `link.ping`, `link.pong` | client, server | `got` | Asked every few seconds. What the other end has needn't be kept any more, and silence means that the wire is dead |
| `link.end` | client | | It leaves for good |

- Both ends count all lines but those of this table, and keep what they sent until the other end has it. After a cut, the client makes a new wire, says `link.begin` with the same name, and each end sends on from the line that the other wants next. Nothing is lost or comes twice.
- The server keeps a client that is away for 30 minutes, with its sessions. If it answers a name that it should know with `known: false`, it has ended or given the client up: begin anew, and open the session with `resume`.
- **The token** is in `~/.bloodcode/token` (mode `0600`), made by the first `serve --port`. Whoever comes by the port has 10 seconds to say `link.begin` with it, and is let go for saying anything else first. The socket wants none.

## Moving sessions

A client that is connected to two servers moves a session from one, *A*, to the other, *B*. The servers never talk to each other. The client asks and carries, and every step can be asked again when its answer was lost.

A server whose setting `move_sessions` is off, as it is at first, answers `move.look`, `move.room`, `move.pack` and `move.begin` with the error `3`. What was begun before that comes to its end.

| Method | At | Parameters | Result |
|---|---|---|---|
| `move.look` | A | `session`, `alone` (without the sessions under it), `bare` (without files) | What goes: `sessions`, `roots` (folders, with the state of each repository in them), `asks` (files that only go if they are named), `stays`, `ends`, `needs`, and `busy`: the ids of those at work, which have to be done first. `pulls` are the pull requests that go along, and `above` those of other chats that stand on them |
| `move.room` | B | `going`: that answer | How it would stand there: `no` (why it can't go there, or empty), `roots` (each with its `path` and `how`: `new`, `there`, `beside` or `bare`, and `why`) and `misses`: what isn't on that machine |
| `move.pack` | A | `take` (`session`, `alone`, `bare`, and `files`: those of `asks` that go), `room`, `sessions` (the ids of all that go, without chats beside them) | The parcel: its `id`, `bytes` and `sum`. The sessions are closed for it, and can't be opened before the move is over or dropped. One that is still right is given again |
| `move.begin` | B | `parcel` | `at`: how many bytes of it are there from an earlier time |
| `move.read`, `move.write` | A, B | `id`, `at`, `most` or `data` in Base64 | `data`, or up to where it is there now |
| `move.place` | B | `id`, `room` | Checks the parcel and lays it out: `cwd`, and `notes` for the user. The sessions aren't in the list yet |
| `move.leave` | A | `id`, `session`, `to`: what the other machine is called | Lets go of them: they are archived, and `about` has `went`. It fails if something has changed since they were packed. From here on the move is to be carried through |
| `move.settle` | B | `id`, `session` | The sessions are in the list, and can be opened |
| `move.drop` | both | `id` or `session` | Forgets the move. At B everything is as it was before it. After `move.settle` it only clears up at A |
| `move.back` | A | `session` | Goes on with one that went, as it was then. The other one stays where it is |

## Sessions

Any number of sessions can be open. Up to 16 share a process of the Copilot runtime, and a session in which nothing happens for a minute lets go of it: from then on it takes a file on the disk and some kilobytes of memory. Whatever it is asked next brings it back, which nobody is told of. A client may have several, and several clients may watch one.

| Method | Parameters | Result |
|---|---|---|
| `session.list` | `cwd` (optional), or `beside` (a session's id: the chats beside that one, which no other list has, and all `ask` chats, which go along from one session to the next). With `elsewhere` true it has the sessions of Copilot CLI and other programs too. With `near`, a folder, each says how near it is to that | `sessions`, latest first: `id`, `cwd`, `title`, `model`, `used` and `created` (milliseconds of Unix time; `created` is 0 where nobody wrote it down), `ago` (milliseconds), `open`, `working`, and for one made from another `from` (its id), `how` (`fork`, `rewind`, `agent` or `handed`) and `at` (the message it stops before). For one that was `handed` off, `call` is the call that did. `left` marks one that a rewind left. One of another program has `kept_by`, the name of that, and a copy of one has `how` `copilot`. `cant` says why one can't be opened. `near` is 2 for one of the folder asked from and 1 for one of its repository. `place` is its place, from 1, in the order that the user gave by hand to what stands beside it; one without it is newer than that order, or there is none |
| `session.find` | `text` | `sessions` in which that was said, at most 50, the last used first: `id`, and `text`, the place in one line |
| `session.delete` | `sessions`, a list of ids and optionally `force` | Deletes them with all that was said in them, and with the folder that was made for them once nobody else works there. Without `force` it says no, and what would be lost, if something in that folder is nowhere else. One that is at work or that somebody else has open can't be |
| `session.losses` | `sessions` | `folders`: those that would go with them, and `losses`: what is in them and nowhere else. `pulls` are the pull requests that are open and that one of the sessions has: they stay, and nobody has them then |
| `session.archive` | `session`, `on` (default true), `force` | `sessions`: all that were put away with it, or came back. Nothing is done, and `busy` has their titles, if some are at work or wait for an answer and there is no `force`. With it they are stopped. `pulls` are the pull requests that are open and that one of them has. They stay with it, unless its user closes them or gives them to another chat |
| `session.promote` | `session` | Makes a full chat of a side chat, which nobody else may have open, and closes it. `cwd` is its own folder: a worktree on the new `branch`, or an empty folder outside of a repository |
| `session.demote` | `session` | Puts it back beside the chat that it came from, and deletes that folder. Fails once something was said in it or done there. Gives `main`, that chat, and its `cwd` |
| `about.change` | `session`, `change`: `{"do": ...}` with `stand` (`standing`: `open`, `shelved`, `done`), `pin` (`on`), `unread` (`on`), `tag` (`tag`, `on`), `move` (`parent`: an id, or `-` for the top), `link` (`session`, `label`), `unlink` (`session`), `attach` (`target`: a link or a full path), `detach` (`id`), `prompt` (`text`, `alone`: instructions for its agent alone, behind bloodcode's prompt or in place of it; without a text there are none any more), `looked` (`id`: a review that was looked at) or `dealt` (`id`, `on`: its user is through with that review, or with `false` isn't after all; it is open again too once it is sent again. The inbox has those that nobody is through with) | What is kept about the session now, which `session.list` has as `about`. It is for people: the model gets none of it but `prompt` |
| `session.place` | `sessions`, `parent` (an id, or `-` for the top), `before` (the one there that they are to stand before, or empty for the end), optional | Puts them there in the order they are given in, all of them or none, and gives `undo`. Nothing is stopped, copied or begun again for it. A level that something was put into with `before` has an order by hand from then on: what is new stands on top of it, and using one moves nothing. Without `before` they go to the top of such a level, and where there is no order they stand by when they were used. Without `before` an ordinary session that goes under an intent becomes one of its chats, and one that leaves it is none any more. It says no to one that isn't there or would stand under one of its own |
| `session.unplace` | `undo` | Takes back that move, or that `session.unsort`. The last 20 can be, until the server ends |
| `session.unsort` | | Forgets every order by hand, and gives `undo`. All sessions of this machine stand by when they were used again, each under what it was under |
| `session.look` | `session`, `on` | Says that the user has the end of this session before their eyes, or no more. That makes it a read one. A turn that ends while no client has said so makes it unread: `about` has `unread`, since when, and `turns`, how many are over since |
| `pull.read` | `url`, `again` | A pull request on GitHub, read with the sign-in that `gh` has: `about`, `title`, `head`, `diff`, the description as `body`, `by`, the branches `branch` and `base`, and `commits` (each with `sha`, `by`, `at` and `subject`). What was read before is kept unless `again` |
| `pull.list` | | The user's own pull requests that are open, `mine`, and those that wait for their review, `reviews`: each with `name` (`owner/repo#142`, and at another host than github.com `git.acme.com/owner/repo#142`), `title`, `by`, `draft`, how long `ago` it changed, in milliseconds, and `why` it waits: `asked` by name, `assigned`, or `team`, where one of theirs was asked. None is there twice |
| `pull.waiting` | `again` | The pull requests of others that wait for the user, `all`: each with its `pull` (`name`, `title`, the branches `head` and `base`, `state`, `add`, `del`, `checks`, `by`), `why` it is there (`added`, `asked`, `changed` since they reviewed it, `assigned`, `team`, `mentioned`), how long `ago` it changed, the commit it is `at`, how many `newer` ones it has since their review, and whether it is `reviewed`, `opened` or their `own`, which is only there for what stands on it. `just` says that they were asked by name since the last look, and only whoever had GitHub asked gets that. Every host that `gh` is signed in to is asked, for what the setting `review_lists` names. It is what was kept from the last look, at `read`; with `again` GitHub is asked first, and if that can't be, `trouble` says why |
| `pull.mark` | `pull`, `how` | Writes down what the user did with one: `opened`, put `aside` until somebody asks anew, taken `back`, or `added` by themselves. The answer is as that of `pull.waiting` |
| `pull.talk` | `pull` | What others said about one on GitHub: `remarks` on the whole, the oldest first, with the `verdict` of a review (`approved`, `changes`) and whether it was `dismissed`; `threads` on lines, with whether each is `resolved` or `outdated`; the `checks` of its last commit; `me`, who the user is there; and `own` if they wrote it |
| `pull.file` | `pull`, `path`, `at` | The `text` of one file of its repository as it is at a commit, without a checkout |
| `pull.code` | `pull`, `anyway`, `history` | Fetches all files of one on GitHub, at its last commit and the one that it began at: `root` is the folder. Where they are very much it is empty, with how many `files` and `bytes` they are, and `anyway` fetches them all the same. With `history` the older commits come to a folder that is there. The folder goes again once nobody has opened the page for three days and nothing in it is only there |
| `pull.look` | `session` | `pull`: the pull request that the session was opened for, as it is on GitHub now. `newer` is how many commits its checkout lacks, and `from` the commit that it began at, which Git there knows as `pull-base/BASE`; a checkout without `from` has all of the branch `base`. The server looks by itself when the session opens and every five minutes while somebody watches it, and says so with the event `pull` |
| `pull.update` | `session` | The same, once the checkout has all that is new. It fails where that would lose something: changes that aren't committed, or commits of its own where the author wrote theirs anew |
| `pull.post` | `session` or `pull`, `text`, `notes` (each the `id` of a comment and its `text`), and with `pull` a `verdict` (`approved` or `changes`) and `at`, the commit that its user saw | Puts a comment on the whole on GitHub, a review with comments on lines, or both, and gives its `url`. A `verdict` approves it there or asks for changes. Nothing is posted if there are newer commits than `at`, and comments go to where their lines are now. Nothing else here writes to GitHub: a front end shows the user every word first |
| `pull.all` | `cwd` (optional) | `pulls`: all pull requests that are known here, on GitHub and on this computer alone, those that changed last first. Each has `name` (`owner/repo#142`, or `local:shop-815#4` for a local one, where `shop-815` is the shelf of its repository), `title`, `head`, `base`, `state` (`open`, `draft`, `merged`, `closed`), `add`, `del`, `checks`, `repo` (the one on GitHub that a local one belongs to), `by` (who opened it on GitHub), `owner` (the chat that has it) with what that is called as `chat`, `agent` (the agent under it that opened it, if one did), `to` (the session that comments go to), `works` (other chats that work on it), `root` (a checkout), `at` (when it changed last), `talks` (how many comments are open), `behind` (what it stands on has changed, and it takes that in once the turn of its agent is over), `verdict` (`approved` or `changes`, since it changed last) and `stuck` (files that keep it from following what it stands on). One stands on another if it goes into the branch of that. With `cwd`, `here` and `repo` are the shelf and the repository on GitHub that this folder belongs to. From then on the client gets the event `pulls` |
| `pull.page` | `pull`, `again`, `whole` | All that the page of one shows, without a chat and without a checkout: `pull` as above, `body`, `commits`, `diff`, `since` (how Git at `root` calls what its files are compared with), `kept` (it is as it was when it was sent last), `threads` as in `notes.list`, and `stack`: all that it stands on and that stands on it, the last to land first, each with its `pull`, `this`, `first` and `deep`. With `whole`, `diff` is that of one on GitHub with all that it stands on, and so says `whole` in the answer. `shallow` is there while its folder lacks the older commits. One on GitHub is read there, with `talk` as in `pull.talk`, the commit that it was read `at` and when as `read`. What was read before is there at once unless `again`, and where that is older than a minute it is read anew behind it, which the event `pulls` tells |
| `pull.change` | `pull`, `change`: `{"do": ...}` with `describe` (`title`, `body`), `judge` (`verdict`: `approved` or `changes`, `text`), `stand` (`state`: `open`, `draft` or `closed`) or `own` (`session`, or empty for nobody) | Nothing of it goes to GitHub, where only `judge` and `own` can be done with one. A verdict is a comment on the whole and stands with it; `changes` waits to be sent like any comment. With `own` the comments go along to the other chat |
| `pull.merge` | `pull`, `anyway` | Lands a local one on the branch that it goes into, as the repository does it: by a merge where that branch grew by merges, and else in a line with it, as one commit if need be. `into` is the branch, and `above` are those that stood on it, which go into the same branch now and follow it once the turns of their agents are over. With `conflicts`, the files that were changed on both sides, nothing landed, and `told` says that its agent has them. It fails while its agent works or files of it aren't committed, unless `anyway`. What isn't committed is never touched |
| `pull.unmerge` | `pull` | Takes that back while nothing else is on the branch |
| `pull.tell` | `pull` | Tells the agents of those that stand on it now to take in what is new in it, in place of once their turn is over, and gives the names of those whose agents heard it as `told`. A chat that isn't open hears nothing |
| `pull.send` | `sent` (`root`, `branch`, `base`, `title`, `body`, `files`, `add`, `del`, `draft`, `by`) | Takes in the change of an agent that is no chat of this program: a local pull request that no chat has, or the one of that branch brought up to date. Gives its `name`, and whether it is `new` |
| `pull.context` | `pull`, `name`, `text` | Tells the windows to put a piece of context into the box of the chat that goes along, as the event `context` |
| `pull.publish` | `pull`, `mark`, `drafts` | Without `mark` nothing is sent, and the answer is all that would be: `repo`, `pulls` (this one and those that it stands on, the lowest first, each with `name`, `title`, `body`, `head`, `base`, `draft`, `tip`, `commits`, `files`, `add` and `del`) and `mark`. With that `mark`, once its user has seen all of it and said yes, the branches are pushed and the pull requests opened. If anything is different by then, it fails. With `drafts` all of them go as drafts, which is another `mark`. The answer is the `name` on GitHub, where the chat and the comments go on with it |
| `review.list` | `cwd` | `checkouts`: the Git checkout that the folder is in, or those up to three folders below it |
| `code.names` | `root`, `get`, `over` | Where names in the code of a checkout are defined. `get` is `names`, for the names in the files `paths` with their places; `uses`, for the lines that use the definition at `path`, `line` and `col`; or `symbols`, for all definitions by name, with those that review-base's `rb` knows if `langserve` is true, and with why it told nothing if the file `about` is in one of its languages. `over` holds files that are to be taken as other than on the disk, by path: their text, or null for one that isn't there. The code is read on the first question, in a process of its own that ends 5 minutes after the last. A tab counts as four spaces |
| `review.diff` | `root` | `diff`: all that a checkout changed since its branch left the main one, with what isn't committed and new files; the names `branch` and `base`, with `since` how Git there calls what it is compared with, and `commits` as in `pull.read`. Comments move to where their lines are now |
| `review.read` | `session`, `id` | The same for a change that the session's agent sent for review, which is an attachment in `about`, of the `kind` `review`. `kept` is there when its checkout or branch is gone, and it is shown as it was sent. In `about`, `rb` has the `number` and the `link` of the pull request that it is in review-base, if it is there. `pull` there is the name of the local pull request that the change is, for `pull.page` |
| `notes.list` | `session`, or `pull` | `threads`: the comments on lines of the changes, each where its line is now. A thread has `id`, `root` (its checkout, or empty for that of the session), `at` (`file`, `side`, `line`; or `page` for words on the page of the intent, which begin in that `line` of it), `code` (of a page the words, with what stood `before` and `after` them, by which they are found again), `gone`, `said` (each with `agent`, `text`, for an answer where the agent `changed` something, and `by`: the [kind of chat](profiles.md#other-kinds-of-chats) that said it or was asked, where that isn't the session's own agent) and `stands`: `unsent`, `sent`, `answered`, `open` (the turn ended without an answer) or `resolved`. `rb` is there where review-base has the thread too, and marks what was `said` there: that is sent by itself. `with` is there while another kind of chat has it, `chat` is that chat, and `waits` says that something else in it still waits to be sent A comment on a pull request is kept with that: `pull` is its name and `to` the session whose agent it goes to. With `pull` in place of `session` it is those that are on that one, whoever has it. `verdict` is there where somebody approved or asked for changes with it |
| `notes.change` | `session` or `pull`, `change`: `{"do": ...}` with `add` (`root`, `at`, `code`, `text`, and for words of a page `before` and `after`), `reply` (`id`, `text`), `resolve` (`id`, `on`) or `remove` (`id`, of one that wasn't sent) | The same. They are kept with the pull request that the checkout belongs to, or else with the session, and nobody but its clients sees them until they are sent. A text that begins with `@KIND`, such as `@ask why?`, goes to a chat of that kind at once, and its answer comes into the thread. With `@! KIND` it is an error where there is no such kind |
| `notes.send` | `session` or `pull`, `only` (an id, optional) | The same. The agent gets one message with all that wasn't sent yet, at its next step if it works. What it answers comes into the threads. A session that isn't open takes none, and they stay unsent, but the chat that has a `pull` is opened for them. Those on a local pull request that no chat has stand on its shelf from then on, for whoever works on it |
| `session.export` | `session`, `path` or `inline` (both optional) | `path`: the Markdown file that was written. A file that is there already is never replaced. With `inline` no file is written, and the answer has its `text` and a `name` for it |
| `session.open` | `cwd`, or `resume` with a session's id. With neither, a new session works where its `parent` does, or in an empty folder that is made for it. Optional: `pull` (a pull request on GitHub, by its link or as `owner/repo#142`, or a local one by its name, that is checked out for the session, which works in the checkout; the answer comes once it is there), `parent` (the session it stands under), `model`, `effort`, `mode`, `permissions`, `allow`, `ask` and `deny` (lists of rules for this session), `dirs` (more folders that belong to the work), `agent` (a named agent whose instructions the session follows), `profile` (the [profile](profiles.md) to go by, in place of the settings or of the one it had), `most_turns` (how often autopilot or a goal may go on), `most_credits` (how many AI credits it may use for that), `unattended` (nobody is there for the model's questions), `beside` (the session that it is a chat beside: such a one is in no list, reads what is said there from a file, and is not heard of there; the one there is opens again), `side` (the kind of chat: `side` for questions, `intent` to work out the intent, or another), `like_model` and `like_effort` (what it begins with where neither the kind nor anybody else says), `anew` (another such chat in place of the one there is), `env`. | `session`, `joined`, and `intent` for one that has an [intent](#intents) |
| `session.leave` | `session` | Stops this client's events. A session nobody watches finishes its turn and is then closed |
| `session.close` | `session` | Stops its work and closes it. While another client watches it, that is the same as `session.leave` |

- `resume` takes up a saved session, with its earlier messages as events before `ready`. A message that the model hadn't read when the session was closed is among them, and goes along with the next one. For a session of Copilot CLI it makes a copy and opens that; `session` in the answer is the id of the copy, and nothing is changed in the original. If it is open already the client joins it (`joined` is `true`) and gets everything that happened there so far, a question that waits included; `past` says how many events that is. `turns` says how many turns are over that nobody has seen, and `works` for how many milliseconds the one that runs has gone on.
- `env` is an object of environment variables for the session: its commands get it, and the sign-in is looked for in it (a token, or `gh` on its `PATH`). Without it the server's own is used, which is seldom what a user expects.
- Closing the connection leaves every session it watched.

Commands all take `session`:

| Method | Parameters | What it does |
|---|---|---|
| `session.ask` | `text`, `queue`, `at` | The same as `session.prompt` in a chat of the kind `ask`, with what its user looks at: `session`, and optionally `folder` (another checkout), `path`, `from`, `to` (lines), `old` (they are those before the change), `quote`, `pull` (`owner/repo#142`), `intent` (it is about the intent of the session) and `label` (what to say over the question instead). `@NAME` in the text has the agent read the `ask` chat of that name |
| `session.prompt` | `text`, `queue` | Sends a message. While the model works, it reaches the model at its next step, or with `queue` once the turn is over. Until then it waits, and another one joins it. A picture named as `@PATH` in it (`@"PATH"` with spaces) is sent along. A long text that was pasted stands in `text`, here and in every event with it, as `<pasted lines="60">`, a line end, the text, a line end and `</pasted>`, where `lines` counts the line ends in the text and one more, so that its end is found by counting. The model gets it like that, or of one with more than 40,000 characters its beginning and the path of a file with all of it |
| `session.unqueue` | `id` | Takes away something that waits |
| `session.take_back` | `id` (optional) | The same, and `taken_back` brings its text to the client that asked. Without `id` it is what the user said last |
| `session.later` | `line`, `then` (commands, each with its `method` without `session.`, optional) | Does something once all that was said before it is done: the commands in `then`, or without any, `due` tells the client that asked to do it. `line` is what the list shows |
| `session.done` | `id` | Says that what was due is done. Nothing after it goes on before that |
| `session.force` | | The messages that wait go to the model at its next step, before any command that waits, and nothing is stopped for them: the commands and sub-agents that the turn waits for go on in the background. A summary or a question comes first. This, `take_back` and `unqueue` also work in a session that an agent handed off, while it works for that one |
| `session.force_stop` | | The same, and the step that the model is in is given up, so that it reads them now. Nothing else is stopped, and nothing at all unless it is in such a step and a message still waits. A goal goes on. Also works in a session that an agent handed off, while it works for that one |
| `session.run` | `name`, `args` | Sends the message that a command of `folder.info` stands for. `intent` in a chat of that kind starts the skill of that name: its answer has the spec, which becomes the `draft` of the session's intent. In a session that has an [intent](#intents) it becomes that |
| `session.answer` | `id`, `decision` (`once`, `always`, `deny`), `feedback`, `rule`, `keep` | Answers a `permission` event. `feedback` goes to the model with a refusal. With `always`, `rule` is what runs without asking from now on, one rule on each line, and `keep` says for how long: `session`, `project` or `user` |
| `session.started` | `id`, and `child`, `title`, `cwd`, or `why` | Answers a `permission` event that has `start`: the session that the client started on the other machine, or why there is none. [How that goes](#on-another-machine) |
| `session.reply` | `id`, and `text`, or `filled` where the question has `fields`: by the `key` of each its answers, as a list of texts. `how` is `decline` or `cancel` where there is no answer; the agent hears which | Answers a `question` event |
| `session.abort` | | Stops the turn and every command it runs, but those in the background |
| `session.wrap_up` | | Has the agent say where things stand and stop, as when its credits are used up |
| `session.shell` | `command`, `share` | Runs a command for the user. With `share` the model gets it and its output with the next message |
| `session.background` | `call` | Moves the command of this tool call into the background |
| `session.kill` | `id` | Ends one command, in the background or not: `id` is that of the `tasks`, or of its `tool_start`. The turn goes on, and the model hears that its user did that |
| `session.mode` | `mode` (`chat`, `plan`, `autopilot`) | How it goes about a message |
| `session.permissions` | `mode` (`ask`, `edits`, `auto`, `all`, `never`) | What runs without asking |
| `session.yolo` | `on` | The same with `all` or `ask`, for a front end that knows no more than that |
| `session.rule` | `verdict` (`allow`, `ask`, `deny`), `rule`, `keep`, `remove` | Adds a rule, or takes one away |
| `session.rules` | | Asks for a `rules` event |
| `session.goal` | `text` | Works toward it until a check finds it met. Without `text`, gives the goal up |
| `session.intent` | `to` (`pin`, `unpin`, `clear`, `back`, `draft`, `offer`), `text` | What the user wants of the session. `pin`: the agent hears it once, has it put back word for word after a summary, and gives it to sub-agents; without `text` the draft is pinned. `unpin`: it stays where it stands, and nothing more is done with it. `clear`: the agent hears that it no longer holds. `back` takes the last change back. `draft` keeps `text` to be pinned later. `offer` has it wait for its user to make an intent of the session, as if the agent had just written it down |
| `session.resume` | | Goes on with a goal that is paused |
| `session.retry` | | Goes on from where the model failed. A message that never reached the model is sent again, and nothing that was done is done twice |
| `session.btw` | `text` | Asks on the side: the model sees the conversation, and the conversation not the question. An `aside` event has the answer |
| `session.schedule` | `text`, `seconds`, `once` | Sends `text` every so many seconds, or once after them |
| `session.unschedule` | `id` | |
| `session.models` | | Asks for a `models` event |
| `session.remote_control` | | Asks for a `remote_control` event: how the harness of this session goes on with it from a phone or a browser. Its program lets go of the conversation here first. An `error` says why there is no such way, or that the agent is still working |
| `session.quota` | | Asks for a `quota` event: what the account has used |
| `session.usage` | | Asks for a `spending` event: what this session used, part by part |
| `session.model` | `id`, `effort` (optional) | Changes the model. `:long` behind the `id` means its long context |
| `session.profile` | `name` | Goes on with this profile from the next message on: its prompt, its tools, and the model that it names. What was said stays |
| `session.compact` | `focus`, `with`, `label`, `from`, `to`, `show` (all optional) | Puts the conversation aside, with a summary that keeps what `focus` says, or with the text `with`, in its place. `from` and `to` are messages of `points`: the part begins with the one and ends before the other. With `show` the summary is only written, and comes as `draft` |
| `session.read_pill` | `id` | What a pill holds, answered by `pill_read` |
| `session.checkpoints` | | Asks for a `checkpoints` event: the summary of each compaction |
| `session.uncompact` | `id` (optional) | Puts back what a pill holds, or the last one |
| `session.context` | | Asks for a `context` event: what fills the context |
| `session.rename` | `title` | |
| `session.points` | | Asks for a `points` event: the messages to go back to |
| `session.places` | | Asks for a `places` event: the conversations that were left with a rewind, to go back to |
| `session.stir` | | The user is about to say something. A session that let go of its runtime gets it back now, so the message doesn't wait for that |
| `session.fork` | `at` (optional) | Copies the conversation, all of it or up to before the message `at`. A `moved` event names the copy |
| `session.side_fork` | | The same, all of it, for a chat beside this one. Nobody leaves this one: the `moved` event has `how` `side` |
| `session.plan` | `at` | Asks for a `plan` event: what going back would do to the files. `at` is a message, `back` for the last rewind, or the `session` of a place |
| `session.rewind` | `at`, `talk`, `files`, `mine` | Goes back to before the message `at`, or to a place that was left. With `files`, the files become what the last plan for `at` said, but not those marked `mine` unless `mine` is true. With `talk`, the conversation goes on in a copy that a `moved` event names |
| `session.diff` | `turn`, `since` | Asks for a `diff` event. With `since` it has what came after the turn too, and with no `turn` then all that the session changed |
| `session.add_dir` | `path` | Another folder that belongs to the work |
| `session.mcp` | | Asks for an `mcp` event: the MCP servers and how they are |
| `session.mcp_login` | `name` | Signs in to a server that wants it: a `device` event has the address |
| `session.mcp_switch` | `name`, `on` | Turns a server on or off for good, in every session, or with an empty `name` all of them. The settings `mcp_off` and `mcp` keep it |
| `session.login` | | Signs in to GitHub Copilot: a `device` event, then `signed_in` |

## Events

Each is a notification `event`, whose `params` have `session` and `event`, the name, besides these fields:

| Event | Fields | |
|---|---|---|
| `ready` | `model`, `effort`, `mode`, `permissions`, `cwd`, `resumed`, `lent` | The session takes messages. `lent` names those of `model` and `mode` that are so because another program's settings say it, and is left out where none is |
| `user` | `text` | A message was sent, by any client |
| `sent` | `at` | When that was, in milliseconds of Unix time |
| `busy`, `idle` | `aborted` (of `idle`) | The model's turn begins and ends |
| `delta`, `thinking` | `text` | Pieces of the answer and of the model's reasoning |
| `answer` | `text` | The whole message that the `delta`s before it made |
| `again` | | The model broke off and is asked again: the `delta`s since the last `answer` are void |
| `tool_start` | `id`, `tool`, `args` | A tool call; for `bash`, `args` is the command. The tool `!` is the user's own command |
| `tool_output` | `id`, `text` | A piece of its output |
| `tool_end` | `id`, `ok`, `output`, `ms` | Its result, whole, in place of the pieces |
| `altered` | `id`, `root`, `files`, `more`, `diff`, `cut` | What the command `id` did to the project's files, after its end and only if it changed some. `files` are as in `changed`, by their paths from `root`, 100 at most, and `more` says how many there are besides. `diff` has 32 KB at most, and `cut` says that this isn't all |
| `permission` | `id`, `call`, `tool`, `detail`, `why`, `suggest`, `edits` | The turn waits for `session.answer` with this `id`. `call` is the tool call's id, `why` says why this is asked where it isn't plain, and `suggest` are rules that together would let it through. `edits` is true when it only changes files of the project, which the mode `edits` lets run. With the tool `own context` it is the model's edit of its own context: show it to a person, since no rule or mode answers it, and `always` counts as `once`. With the tool `another machine` it has `start`, and `session.started` is what lets it go on: [see below](#on-another-machine) |
| `settled` | `id`, `allowed` | That question is answered, perhaps by another client |
| `question` | `id`, `text`, `choices` (each a `label` and `about`, and a `value` where that is what to answer with). Several at once, or one that takes more than words or one choice, has `fields` in place of `choices`, each with `key`, `title`, `about`, `kind` (`text`, `several`, `yes_no`, `number` or `whole`), `choices`, `own` (something else can be written too), `must`, `preset`, `least`, `most` and `format`. `server` is the MCP server that asks, if it isn't the model | The model or a server asks the user something, and the turn waits for `session.reply` |
| `answered` | `id`, `text` | That question is answered |
| `usage` | `context`, `limit`, `compact_at`, `input`, `output`, `cached`, `millicredits`, `requests`, `untold` | Tokens in the context now, the most it can hold, where it is summarized, and this session's totals. `millicredits` are thousandths of an AI credit, as far as Copilot told them: of so many `requests`, `untold` had no cost told |
| `spent` | `turn`, `used` (a tally) | What was used since the message `turn` of the user's, without what summaries took. It comes again when more is used, by work in the background too |
| `spending` | `spending`: `turn` and `session` (each with `talk`, `agents`, `compacting`, `checks` and `warming`, a tally each), `beside` (`session`, `title`, `how`: the kind of chat), `models` (`model`), `agents` (`call`, `above`: the call of the sub-agent that started it, `task`, `model`), `under` and `below` (how many sessions are under this one in the tree, and the tally of them all), `own_provider`, `partly` | The answer to `session.usage`. `session` is without `beside`, and `partly` says that the session is older than this count |
| `remote_control` | `command`, `about` | The answer to `session.remote_control`: the command that turns it on, for a shell in the session's folder, and what the user should know of it |
| `quota` | `list` of `name`, `used`, `limit` (0 for none), `left` (percent), `resets` (a date) | |
| `queue` | `list` of `id`, `text`, `what` (`is`: `step`, a message for the next step, `message`, one for when the turn is over, `command`, or `model` with `model` and `effort`), `comes` (it came by itself, as from a schedule); `held` | All that waits, in its order, whenever that changes. `held` says that it stays after a stop or a failure until the user says something. `user` comes once the model has a message, not before |
| `taken_back` | `to`, `id`, `text` | What that client took back. Without `text` it was too late, and the model has it. Only the client that asked gets it |
| `due` | `to`, `id`, `line` | It is this command's turn. Only the client that asked gets it |
| `unsaid` | `text` | This message of the user's was taken back just as it went in, and the conversation is as if it hadn't been said |
| `title` | `text` | |
| `models` | `list` of `id`, `name`, `context` (what it holds by itself), `long` (what it holds with long context, or 0), `long_in` and `long_out` (how much dearer that is, such as `2x`), `efforts`, `effort` (its own), `cost` (such as `0.33x`), `off` (turned off for the account), or `failed`: why they can't be had | |
| `changed` | `turn`, `files` | Files that a turn changed, each with `path`, `kind` (`added`, `deleted`, `changed`), `add` and `del` (lines) |
| `diff` | `turn`, `since`, `text` | Those changes as Git writes them |
| `storage` | `says`, if there is something to tell the user | A kind of what is on the disk was measured again, or something of it is gone. The same clients get it. `says` is that archived chats go in a week, where the setting `archived_stay` wants that |
| `reminds` | `session`, `title`, `due` | An intent waits for its user and is due tomorrow, or was already. The same clients get it, once for each day that it is given |
| `pulls` | `changed` | Something about pull requests is different. `changed` names those whose pages are. The clients that asked for `pull.all` or `pull.page` get it, and ask again |
| `intents` | | Something in the tree of intents or the inbox is different. It belongs to no session, and only clients that asked for it with `intents.get` get it |
| `notes` | `threads` | The comments on lines of the changes, all of them, whenever one is different, and when a session that has some is opened |
| `points` | `list` of `id`, `text`, `files`, `ago`; `back` | The user's messages, oldest first. `ago` is how many milliseconds ago each was sent, where that is known. `back` says what of the last rewind can be taken back: `talk`, `files`, `both` or nothing |
| `places` | `list` of `session`, `text`, `ago`, `messages`, `why` | The conversations that were left with a rewind, or for another one of them, the last one at the end: the last message there, how many milliseconds ago it was left, and how many messages it has that the one it was left for hadn't. `why` says why the files from then can't come back, if they can't |
| `plan` | `at`, `files`, `left`, `why` | What would happen to the files; `mine` marks one that also changed outside the turns. `left` can't be put back. `why` says why there are no copies |
| `moved` | `to`, `how` (`fork`, `rewind`, `back`, `side`), `text` | The copy is the session `to`, for the front end that asked to open with `resume`. The old one stays as it is. `text` is the message a rewind went back to, and with `back` the last one of what was left for it, if anything was said there |
| `model_changed` | `id`, `effort`, `waited` | With `waited` it was asked for a while ago |
| `mode` | `mode`, `permissions` | Either has changed |
| `rules` | `list` of `verdict`, `rule`, `keep`, and `from` for one that is another program's | The rules in force |
| `pull` | `pull` (`name`, `title`, `base`, `state`, `head`: the commit that the checkout has, `latest`: the one on GitHub, `newer`, `rewritten`) | The pull request that the session was opened for, when it is opened and whenever something is new |
| `intent` | `text`, `state` (`none`, `pinned`, `held`, `cleared`), `draft` | |
| `goal` | `text`, `state` (`on`, `paused`, `met`, `impossible`, `off`), `turns`, `why` | |
| `landed` | `how` (`done`, `blocked`, `limit`, `failed`, `credits`), `why` | Autopilot stopped going on by itself. With `credits` the limit in the settings was reached, whatever way it works in |
| `aside` | `question`, `answer` | |
| `schedules` | `list` of `id`, `text`, `seconds`, `once`, `due` (milliseconds from now) | |
| `agent` | `call`, and as far as it is known `title` (a few words on what it is for), `name` (the named agent that it works as), `model` and `used` (a tally, as in `spent`) | More on the sub-agent that this `tool_start` began. It comes again with every request that it makes, and the latest one holds |
| `tasks` | `list` of `id`, `call` (the `tool_start` that began it), `command`, `status`, `ms`, `log` (the file its output goes to; empty for a sub-agent). `ended`: one that ended just now, with how it did as its `status`, or nothing | The commands and sub-agents in the background |
| `mcp` | `list` of `name`, `status` (`unused`: it starts when a tool of it is called, `connected`, `failed`, `needs-auth`, `pending`, `disabled`), `error`, `tools`, `off` (the user turned this one off by itself); and `off`, with which all are off | Also comes unasked, when the user turned some on or off elsewhere and the session has them running |
| `context` | `parts` (each a `name` and `tokens`), `loaded` (the same, for each piece that goes with every request, estimated), `limit`, `compact_at`, `profile` | The profile is the one that the session keeps |
| `context_edited` | `before`, `after` | The model edited its own context, after the user's yes; tokens, estimated |
| `compacting` | | The conversation is being summarized |
| `uncompacted` | | It is not any more, and stays as it is |
| `pill` | `id`, `label`, `before`, `after`, `text`, `n`, `used`, `place` | A part of the conversation was put aside. `text` stands for it; `n` is the number of its checkpoint, and `used` a tally of what the summary took; `before` and `after` are tokens. `place`, when it happens now, says after how many messages and pills it stands, and before how many |
| `pill_read` | `id`, `events` | What it holds, as it happened |
| `checkpoints` | `list` of `n`, `label`, `text`, `before` | The summary of each compaction as the model has it, the oldest first. Its parts may stand between tags such as `<next_steps>`, and its title in `<checkpoint_title>` |
| `pill_gone` | `id` | What it held is back in its place |
| `draft` | `text` | A summary to look over |
| `compacted` | `before`, `after`, `summary`, `n`, `used` | The runtime summarized by itself, because a single step ran far past the limit |
| `device` | `url`, `code` | Where to sign in, and the code to enter there |
| `signed_in` | `login` | |
| `note` | `text` | For the user to read |
| `error` | `text`, `way` | The same. `way` is what the user can do about it: `retry`, `login`, `model` or `compact`. After each of them `session.retry` goes on |
| `stopped` | | The session is closed |
| `unheard` | `commands`, each with its `method` and fields | After `stopped`, to the client that gave them: messages and the like that came while the session was ending. They are for the session once it is opened again |

**What was used.** A tally has `requests`, `untold` (how many of them had no cost told), the tokens `input`, `output` and `cached` (of the input), and `nano`, billionths of an AI credit. What isn't there is 0. Where all requests are untold there is no cost to show, and it isn't 0. In a list its fields stand beside the others.

<a id="on-another-machine"></a>**A session on another machine.** An agent reaches those of the machines in the setting `machines`, unless `start_elsewhere` is off. What its rules let run its server does by itself: it connects to the one there by `ssh` and calls

- `session.start` with `{key, start}` for a new one, or
- `session.tell` with `{key, session, start}` for the one with this id or title, which gets the `task` of `start` as a message.

`session.past` with `text` looks for that in the chats there, or with `session` too in that one (`all` for the whole of it, and `most` as `-n` of the command), and answers with `text`, as `bloodcode sessions find` and `read` say it.

The first two answer with `session`, `title` and `cwd`. The same `key` does it only once, however often it is sent. Where `start_elsewhere` is off there the error is `3`. What `start` says of permissions can only make less happen than the settings there.

Where the user is to be asked about a start, a client that is connected to both does it:

1. The first server sends a `permission` event with the tool `another machine` and with `start`: the `machine` as the user named it, the `folder` there, the `task`, the session it comes `from` and its `title`, `permissions`, `plan`, the rules `ask` and `deny`, and the `model`, `effort` and `agent` to go by.
2. The client puts it to a person each time, in words of its own from `start`. A refusal is `session.answer` with `deny`. A yes in `session.answer` starts nothing, and the event comes again.
3. After a yes it calls `session.start` on the other server.
4. `session.started` tells the first server what came of it, and the turn goes on. A `child` event with `on`, the machine, names the new session.

**Sub-agents.** An event with a field `agent` is a sub-agent's: `tool_start`, `permission` and the rest mean the same, one level down. `agent` is the `id` of the `tool_start` with the tool `agent` that began it, so a front end can show its work there. That `tool_start` may itself have an `agent`: a sub-agent that `agent_depth` lets start others, to any level, and each ends before the one that began it. It is also a session of its own ([below](#sub-agents-and-other-chats)). Its questions are answered with `session.answer` like any other. The output of its commands isn't replayed to a client that joins later.

## Errors

`code` is JSON-RPC's: `-32700` for a line that isn't JSON, `-32601` for an unknown method, `-32602` for bad parameters, `3` for something that is turned off there, and `1` for anything else, with a `message` a user can read.

In Blood, the package `client` is a client, `protocol` has every method and event as a type, and `view` keeps what a front end shows of a session.

## Sub-agents and other sessions

The model's tool `agent` hands something off to a sub-agent. That is a session of its own, which
stands under the one that handed it off (`how` is `handed`), and works on that one's engine until it
has given its result. `child {call, child, title, handed: true}` says which session a call began.

All it does comes to the session that handed it off with `agent`, the id of the call:

- `session.say {agent, text}`: to a sub-agent. While it works it hears it at its next step;
  afterwards it goes on with its conversation, and whoever started it isn't told.
- `session.report {agent}`: tells whoever started it what the sub-agent said last. With the
  sub-agent's own id as `session`, no `agent` is needed.
- `session.within {agent, command}`: does something with what waits for it while it works: `command` is `take_back`, `unqueue` or `force`, with its `method` and fields.
- `session.halt {agent}`: stops it, and those under it. Whoever started it goes on, and hears that
  its user did that.

It can also be opened by its own id, and then the same comes without `agent`. While it works,
`session.prompt` there is a message at its next step, `session.take_back`, `session.unqueue` and
`session.force` do with it what they always do, `session.abort` stops it, and
`session.answer` answers what it asks. Anything else is refused until it is done. One that has given
its result goes on by itself, as any session does, once somebody opens it or writes in it: a client
that watched it work gets `stopped` and `unheard`, and opens it again.

One that nobody but agents ever used goes to the archive once the next turn that its parent's user
began is over, and is deleted with its parent. `about.wrote` says that the user wrote in one, and that
keeps it. An agent can put away what it handed off or started with `bloodcode sessions archive`,
which says why if that isn't possible.

Other sessions are independent of each other, and their place in the tree (`about.parent`) connects
nothing. `session.open` with `parent` makes an empty one under that session, and without `cwd` it
works in the same folder. When its user asks for it, the agent can also start a session, tell one
something or read one, with `session` in the tool `agent`. Each time that is a `permission` with
the tool `session`, unless the permission mode or a rule lets it happen. `child {call, child,
title}` says which session a call started. In the session that is told something it shows as
`told {from, title, text}`; that is no message of the user's, and in the turn it leads to, going on
to a further session always asks. Nothing comes back by itself: no answer, no usage, no stop.

Whoever asked for `session.list` gets the event `sessions`, with an empty `session`, whenever that list says something else. The same people get `settings` when a setting was changed.

## Conductor, 3-Layer Nested Duet, Conveyor Belt & Memory

All Conductor methods execute off the Hub thread and persist atomically under `$BLOODCODE_HOME/conductor/` (`manifest.json` + append-only `events.jsonl`) and `$BLOODCODE_HOME/memory.jsonl`.

| Method | Parameters | Result |
|---|---|---|
| `manifest.list` | — | Bounded `TwoTierManifest` (`hot` capped at `hot_cap`, `warm_count`, `total_count`, `conductor` config) |
| `manifest.search` | `query`, `limit` (default 10) | Weighted token-scored `Vec<ManifestSearchHit>` across hot, warm, and archived workstreams |
| `inbox.list` | — | Flat 3-tier priority Conveyor Belt (`UnblockNow` from any layer, `ReadyForReview` from Layer 1 only with `GateStatus`, `DoneDigest`) |
| `inbox.next` | — | Top priority `InboxItem` or `null` |
| `conductor.spawn` | `SpawnRequest` | Creates a Layer 1 lead workstream (canonical ID `"1".."N"`) |
| `conductor.sub` | `SpawnRequest` (`parent_id` required) | Creates a Layer 2/3 sub-worker (`"4.1"`, `"4.2.1"`); hard-rejects depth > 3 |
| `conductor.state` | `id`, `state`, `reason`, `handoff` | Transitions state (`idle`/`working`/`needs_human`/`ready_for_review`/`done`/`failed`/`stopped`) and auto-captures 1-line `handoff` memory |
| `conductor.peek` | `id` | Compact inline `PeekCard` snapshot without waking the worker |
| `conductor.config` | `spec` (`driver:model`), `effort`, `max_depth`, `allowed_drivers` | Gets or updates Layer 0 Conductor backend/model, tunable `max_depth` (`0` = unlimited or `1..12`), and `allowed_drivers` allowlist (bidirectionally synced with `settings.json`) |
| `conductor.drivers` | — | Reports installation (`available`), allowlist (`allowed`), and native structured `protocol` (`native-rpc`, `acp`, `claude-agent-sdk`, `codex-app-server`) of all 5 runtime drivers |
| `conductor.probe` | `driver`, `cwd` | Runs a live structured protocol `initialize` handshake (`agy`/`opencode` ACP, `codex app-server --stdio`, `claude` Agent SDK `stream-json`, or `copilot` native RPC) |
| `conductor.send` | `id`, `message`, `sync` | Dispatches a real structured turn to a worker backend (`bloodcode`, `claude` Agent SDK, `opencode` ACP, `agy` ACP, `codex app-server`), capturing `session_id`, `last_reply`, handoff, and lifecycle state |
| `conductor.stop` | `id` | Terminates an in-flight worker process (`pid`), cancels any live permission waiter, and marks the workstream `stopped` |
| `conductor.open_cmd` | `id` | Returns the interactive human step-in launch command line (`claude --resume ...`, `codex resume ...`, `agy --conversation ...`, `bloodcode --resume ...`) and structured protocol name |
| `conductor.answer` | `id`, `choice`, `text` | Answers a propagated `NeedsHuman` permission/question prompt — delivers directly into a live paused `codex app-server` / Claude Agent SDK / ACP turn via `PendingBridge` (zero restart), or resumes if detached |
| `conductor.gate` | `id` | Runs the silent `langserve diff` pre-review gate on a Layer 1 workstream (auto-bounces up to 3 times before escalating to `needs_human`) |
| `conductor.link` | `id`, `deliverable`, `pr_name`, `pr_url`, `pr_state`, `intent_id`, `session_id`, `branch`, `steps_done`, `steps_total` | Links deliverable/outcome, PR, intent, session, branch, and checklist progress metadata to a workstream |
| `conductor.board` | — | Returns a unified `BoardSnapshot` auto-joining `manifest`, `inbox`, `sessions`, `outcomes` (Intents + Layer 1 deliverables), and `pulls` (local + GitHub PRs) |
| `router.send` | `message`, `dry_run` | Runs 0 ms fast-path (`@4.2`, `/peek`, `/conductor`, `/undo`, `/spawn`, `/sub`, `/inbox`, `/next`, `/remember`) or stateless LLM routing over the two-tier manifest + memory, returning an undoable `RouteReceipt` |
| `router.undo` | — | Records an undo receipt for the most recent undoable routing decision |
| `memory.append` | `kind` (`lesson`/`decision`/`handoff`/`dont`), `text`, `repo`, `anchor_path`, `anchor_symbol`, `cwd`, `tags`, `global` | Appends or reinforces one git-anchored entry in `~/.bloodcode/memory.jsonl` (auto-promotes corrective lessons into `dont` guardrails) |
| `memory.guardrails` | `repo`, `paths`, `task`, `limit` | Returns the adaptive "Do not do" guardrail list + Markdown bullets ranked by hits, tags, and drift decay |
| `conductor.intent_context` | `topic`, `repo`, `cwd`, `paths` | Returns a declarative outcome-first Intent Spec briefing (live pulse, related workstreams, prior decisions, and adaptive `dont` guardrails) |
| `memory.list` | — | All persisted memory entries |
| `memory.recall` | `repo`, `cwd`, `paths`, `symbol`, `goal`, `budget_chars` | Returns drift-decayed top entries within `budget_chars` (~400 tokens) plus formatted `<memory>` injection block |
| `memory.sync` | `entries` | Deduplicated Fleet merge of remote `memory.jsonl` entries |
| `chief.show` | `kind` (`markdown`/`diff`/`image`/`file`), `target`, `title`, `ticket_id`, `pin`, `asked` | Opens a tab beside `Now` in the Chief of Staff's right pane via `pane_show` (refuses web URLs and path traversal/symlink escapes) |
| `notes.stop` | `session`, `id` | Stops a live read-only answer on comment thread `id` |

### Unified ticket & review additions

- `intents.change` accepts `priority`, `harness` (`harness`, `model`, each empty for the default; refused while its agent is at work, and its chat goes on with the other program), `machine` (`machine`: `local`, a machine of the setting `machines`, or empty for the one with the fewest agents at work; it is refused once an agent began elsewhere), `caps`, `labels`, `cancel`, `merge`, `deploy`, and `state` (12 states including `agent_stopped`, plus optional `"by"` actor checked server-side so agents cannot set `Ready` or `Done` and only the user can resume from `Agent Stopped`).
- `intents.add` accepts optional `after`, `priority`, `required_harness`, `required_model`, `time_cap_mins`, and `spend_cap_millicredits` when creating a new `Draft` ticket.
- `notes.change` accepts `edit` (`id`, `index`, `text`) and `delete_comment` (`id`, `index`), and `Spot` includes optional `from` for inclusive multi-line ranges (`from..=line`).
- New events: `pane_show` (`kind`, `target`, `title`, `ticket_id`, `pin`, `asked`) and `cos_answer` (`id`, `question`, `text`, `thinking`, `done` — user-only `@cos` streaming).
- New settings under **Agents**: `agent_harness`, `agent_model`, `agent_time_cap`, `agent_spend_cap`, `harnesses_enabled`, `harness_models`.
- `harnesses_enabled` holds for everything that begins on that server: chats, tickets, the models that `session.models` lists, and `conductor.*`. Only `copilot` is on by itself, and at least one stays on. What needs one that is off is refused with words that say so, and a turn that is at work ends first. A machine that got bloodcode from another one is sent that one's list with each connection and each change.
