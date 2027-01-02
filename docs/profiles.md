# Profiles and tools of your own

Bloodcode is a harness around the Copilot runtime, and how it treats a model is a file you can replace. That file is a **profile**: the system prompt, the tools, who looks after the context, and the models it is for. A **tool** is a file too: a description, what it takes, and the command it runs.

You need neither to start. Four profiles are built in for chats, and a model brings one of the first three:

| Profile | For | Tools | Context |
|---|---|---|---|
| `guided` | every model but Claude | `bash`, `read`, `edit`, `write`, `agent`, `ask` | Kept for it, with much said about finishing the work and good code, as [opencode](https://github.com/anomalyco/opencode) tells GPT-6.2 |
| `full` | Claude, and `auto` | `bash`, `read`, `edit`, `write`, `agent`, `ask` | Kept for it, with few words |
| `lean` | small models of Claude | `read`, `bash`, `edit`, `write`, `agent` | Kept for it, with a few plain rules, in the manner of [Pi](https://github.com/badlogic/pi-mono) |
| `copilot` | no model by itself: you pick it | Those of [Copilot CLI](#as-copilot-cli), with its prompt | Kept for it, as Copilot CLI does |

A long conversation is summed up, and `/compact` and `/clear` do that when you say so. No model changes its own context without your yes.

All of them also get your own tools and those of your MCP servers: the first three use the latter by way of `mcp`, and `copilot` has each of them whole. What a first request takes is in [performance.md](performance.md).

## Which one a chat gets

The model that a chat starts with decides, and the chat keeps its profile: `/model` in the middle of a conversation changes neither the prompt nor the tools, and neither do a resume, a fork, a rewind or a summary. As long as nothing was said, another model still brings its own. A sub-agent is a new conversation, so it goes by the model it runs on. `/context` names the profile in use.

A model counts as small when Copilot lists it as lightweight, else when its price is low or below the base rate. For one that Copilot doesn't list, such as a model of your own provider, its name has to say so (`mini`, `flash`, `30b` and the like); otherwise it isn't.

You can decide instead:

```sh
bloodcode --profile lean                                # this session
bloodcode config profile lean                           # every new session; auto goes back to the above
bloodcode config profile_rules 'local-*: lean, big-mini: full'   # by the model's name, before anything else
```

`/profile` lists them. `/profile NAME` changes the chat that you are in: what was said stays, and from your next message on it has the prompt and the tools of that profile, and its `model` if it names one. The file is read again, so after a change to it the same line brings that in. The provider reads the whole conversation anew after a change, which costs more once. `/profile new NAME` starts a new chat with one. With `--profile`, a chat that is resumed changes to it.

## As Copilot CLI

With the profile `copilot`, Bloodcode takes the place of Copilot CLI: the model gets the prompt and the tools that the Copilot runtime has for it, and not Bloodcode's. Those differ by model, and change with the runtime.

```sh
bloodcode config profile copilot     # every new chat, or "Prompt and tools" in the settings
bloodcode --profile copilot          # this one
```

`/profile copilot` changes the chat that you are in, and `bloodcode config profile auto` goes back. All around it stays Bloodcode's: permission modes and rules, which hold for the runtime's tools as for ours (`edit`, `write` and `read` for its tools for files, `bash` for its shell), and hooks, resuming, rewinding, tickets and the apps. Your skills, the instructions of the project and your MCP servers go along, and of the skills those that Copilot CLI would have as well.

It is not the same to the letter:

- The prompt begins with "You are GitHub Copilot, an AI coding agent" and not with "You are the GitHub Copilot CLI", and a few lines about tone differ. The runtime that Bloodcode brings may be a version older or newer than your `copilot`.
- It has no tools for Copilot CLI's own help, schedules and pictures, nor for searching its other sessions. Of GitHub's MCP server it has what you set up in Bloodcode.
- Sub-agents are the runtime's. What they do is asked about and counted here, but they have no chats of their own, and named agents of yours aren't offered to them.
- Commands run in the runtime's own shell, which Bloodcode's sandbox doesn't reach. With `sandbox` on, such a chat doesn't start and says so.
- A first request takes about 17,000 tokens, where `full` takes under 1,000 and `guided` about 2,300.

A profile of your own adds to it with `base: copilot`; its text comes after Copilot's:

```markdown
---
base: copilot
tools: [custom, mcp]
mcp_listed: true
---
Answer in French.
```

## Other kinds of chats

A side chat and an answer to a comment are for something else, so each has a profile of its own:

| Profile | What it is for | Where |
|---|---|---|
| `side` | `/side`: questions beside a chat, which hears nothing of them | chats |
| `intent` | `@intent`: finds out with you what there is to know, before anything is built | chats |
| `ask` | `@ask`: explains the code or what came of it, and leaves it as it is; in front of a comment on a change, and as a chat that goes along with you | chats and reviews |
| `check` | Tries what the agent of an intent made, as you would, and never sees the code | nowhere: it begins by itself |

In the desktop app each has its page under Settings, and in the terminal `/kinds` lists them: the model, the tools, the prompt, what is really sent and about how many tokens that is. You can change each there, for some models only as well, add kinds of your own, and go back to the default. What you change is written into `~/.bloodcode/profiles`, and nothing else is, so the rest still gets better with updates.

The same can be done in the files. One with one of these names changes that kind, and one with another name that is for no models is a kind of chat of your own. Say only what is different. This has `@ask` answered by a cheap model:

```markdown
---
of: ask
model: gpt-5-mini
effort: low
---
```

This is one more kind. In a review `@security is this safe?` asks it, and in the message box the same line opens a chat with it beside the chat:

```markdown
---
of: ask
description: Looks for holes
offered: both
---
You look for ways to misuse the code under review. …

Tools:
{tools}
```

And this, as `side-gpt.md`, is what side chats go by with some models:

```markdown
---
of: side
models: gpt-*
tools: [read, bash]
---
```

Which one counts is decided in this order. For the model of a new chat: the one you name, else the `model` of its kind, else that of the chat. For all the rest: your own files before a project's, those before a plugin's, and the built-in ones last; in each of them a model's name before a pattern, that before `small`, and that before `*`; and then the kind itself. What a file leaves out comes from the one that it changes, also when that gets better with an update.

Whatever a profile says, the same is asked about before it runs as in the chat: a prompt can't loosen that.

## A profile

Put a Markdown file into `~/.bloodcode/profiles`, or a project's `.bloodcode/profiles`. Its name is the profile's name, and one called `full` or `lean` takes the place of that one. The easiest start is a copy:

```sh
mkdir -p ~/.bloodcode/profiles
bloodcode profiles lean > ~/.bloodcode/profiles/reviewer.md
```

```markdown
---
description: Reads and comments, and changes nothing
models: review-*
tools: [read, grep, issues/*, lint]
---
You review code. Look at what changed and say what is wrong with it, the worst first.

Tools:
{tools}
```

| Key | |
|---|---|
| `of` | The profile that this one only changes: what it leaves out, be it a key or the text, is as it is there. A file that leaves out its tools or its text changes the one with its own name. `main` stands for `full`. |
| `tools` | `bash`, `read`, `edit`, `write`, `agent` and `ask` are Bloodcode's. `custom` stands for all tools of your own and `mcp` for all of your MCP servers; to pick from them, name a tool, `SERVER/*` or `SERVER/TOOL`. Any other name is a tool of the Copilot runtime, such as `grep` or `web_fetch`. |
| `base` | `copilot` has the runtime's own prompt and tools [as in Copilot CLI](#as-copilot-cli), to which the text and the tools here are added. Such a profile may have no text. `bloodcode` is the default. |
| `models` | The models it is picked for by itself: names, patterns with `*`, or `small`. With a `!` before it, a name or pattern is left out: `["*", "!claude*"]` is for all models but Claude, and comes before `small`. Your own profiles come before a project's, and those before the built-in ones; the first that fits wins. With `of`, it is one for that kind of chat, and otherwise for chats. Without it, a profile is a kind of its own, used where you name it. |
| `model`, `effort` | What a new chat of this kind begins with. |
| `subagents` | The profiles that its agent may pick for a sub-agent, such as `[full, scout]`. The first is what one goes by when none is picked. Without this key a sub-agent goes by the profile that you named for the chat, or else by the one for its model, and the agent may pick from the profiles that you added. |
| `offered` | Where a kind of your own is there to be picked: `chat`, `review` or `both` (the default). |
| `without` | What the prompt leaves out after the text: `skills`, `instructions` or both. |
| `context` | `kept` (the default) leaves the context alone, and a long conversation is summed up. With `edited`, the conversation is written to a file before each command and each use of a tool for files, and the model may change that file. **Each change waits for your yes** before the model sees any of it: you are shown what it takes out, changes and adds, with the sizes. That holds in every permission mode and in autopilot, and no rule, setting, hook or project lifts it; "always" isn't among the answers. After a no the context is as it was, and the model goes on. Where nobody is there to ask, the answer is no: with `-p`, in a sub-agent, for a message on a schedule, and with permissions set to `never`. The prompt has to name the file, as `$BLOODCODE_CONTEXT` or `{context}`. |
| `meter` | Whether the result of each command and each tool for files ends with its time, the size of the context and the number of model calls, and not only with how it ended. It goes with `context: edited` unless you say otherwise. |
| `mcp_listed` | `true` tells the model every tool of your MCP servers whole, as `SERVER-TOOL`, for one that doesn't manage to look them up with `mcp`. |
| `description` | One line for `/profile`. |

In the text, `{tools}` becomes a line for each tool, for a model that does better with a list than with the descriptions alone, which it gets anyway. After it come the folder, the skills and the instructions of the project, whatever the profile. In a text of yours `{context}` becomes the path of the file, which is another one in each chat. Commands also find it in `$BLOODCODE_CONTEXT`, which is only set with `context: edited`. A prompt that names the variable is the same in all chats and sub-agents of a folder, which then share what the provider has cached.

The setting `prompt_file` replaces the text of every profile for chats and leaves their tools as they are.

## A profile that leads others

A chat can work in one way and its sub-agents in others. This is `~/.bloodcode/profiles/lead.md`:

```markdown
---
description: Plans, and hands the work to sub-agents
model: gemini-4-neon
tools: [agent, read, ask]
subagents: [full, scout]
---
You lead. Split the work, pick a profile for each part, and check what comes back.
```

And this `scout.md`, for sub-agents that only look:

```markdown
---
description: Finds things and changes nothing
model: claude-haiku-5.5
tools: [read, bash]
---
You find what you are asked for, and say where it is.
```

`bloodcode --profile lead` starts with it. Its agent sees what each of the two is for, and for each sub-agent it can

- pick one of them, with `profile`. It has the tools and the text of that, and its `model` if it names one.
- write instructions for that one alone, with `prompt`.
- leave it only some of the tools of its profile, with `tools`.

So it can put one together for a single task, and never one with more tools than the profile has. What it leaves a sub-agent holds for those further down too. You can ask for any of it in words: "have a scout look for it, with nothing but `read`". The same is asked about before it runs as in the chat.

Sub-agents have only the MCP servers that the chat has, so one that they need has to be among the `tools` here. One that you go on with later as a chat of its own has all tools of its profile.

## A tool

Put a JSON file into `~/.bloodcode/tools`, or a project's `.bloodcode/tools`. Its name is the tool's name. This is `deploy.json`:

```json
{
  "description": "Puts a branch on the test server and gives its address.",
  "parameters": {
    "properties": {"branch": {"type": "string"}, "fresh": {"type": "boolean", "description": "with an empty database"}},
    "required": ["branch"]
  },
  "command": "./scripts/deploy.sh \"$arg_branch\"",
  "timeout": 600
}
```

`parameters` is a JSON schema. The command runs with `bash` in the chat's folder, and finds each argument in a variable, `$arg_NAME`, and all of them as JSON on its standard input. They are data: nothing in them is run unless your command does that. `$BLOODCODE_TOOLS` is the folder of the file, for a script that lies beside it. What the command prints goes back to the model, up to `output_limit`. `timeout` is in seconds, and `bash_timeout` holds without it.

The built-in profiles offer it right away. One with the name of a built-in tool takes its place: `bash.json` whose command is `docker exec -i box bash -c "$arg_command"` has the model work in a container, and rules such as `bash(git push:*)` hold for it as before.

A tool of your own goes through the same as any other: Bloodcode asks before it runs unless a rule (`/allow tool deploy`) or the mode lets it, hooks see it, and it runs in the sandbox if that is on.

## In a plugin

A [plugin](../README.md#plugins) may have the folders `profiles/` and `tools/`, with the same files. Your own come before those of a project, those before a plugin's, and the built-in profiles come last; the first of a name wins, and so does the first profile that is for a model. `/plugins` says what each brings before a chat loads it, and switches it off. A file in there that isn't meant for Bloodcode, such as a `tools/package.json`, is passed over.

## When something is wrong

A profile that you picked and that can't be used stops the chat with the reason: a mistake in the file, a tool that isn't there, an MCP server that isn't set up. Nothing else takes its place. A mistake in a file that wasn't picked is shown when a chat starts. `bloodcode profiles` lists what there is, and `bloodcode prompt --profile NAME` shows the whole prompt that comes of it.

What a project brings is loaded only once you trust it, with `/trust` or `--trust`.
