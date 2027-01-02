# Checklist

Everything that the Rust app has at `f7f10f1`, one thing on each line, so that nothing is forgotten. It was gathered from the code of that commit (`args.rs`, `commands.rs`, `slash.rs`, `settings.rs`, `keys.rs`, `tree.rs`, `shell.rs`, `desk.rs`, `aside.rs`, `hub.rs`, the types of `protocol`) and from its README and docs.

Each line has three marks:

- **P**, ported: all the code that does it is here, from what asks for it to what it does. A thing whose words, types or drawing are here while the session, the server or the window behind it isn't has only a part.
- **T**, tested: a ported test, or one of our own, fails when it breaks.
- **C**, compared: both apps were run on the same input and did the same. [parity.md](parity.md) says how.

`x` is yes, `~` is a part of it, and nothing is no. Whoever finishes something sets its marks in the same commit. A mark says what is true on `main`, and not what is meant to be.

`scripts/checklist.py` holds this list against the code, and CI runs it: it fails when our code has a command, a setting, a method, an event, an option, a variable or a key that isn't here. With the sources of the Rust app, `scripts/checklist.py rust DIR` does the same for those, and `scripts/checklist.py tests DIR` names each test of the Rust app that has no test with the same title here.

## Command line: options

`bloodcode [OPTIONS] [FOLDER]`; without a command it opens the window in the terminal.

| Option | P | T | C |
|---|---|---|---|
| `FOLDER` · work there, the same as with `-C` | x | x | x |
| `-i`, `--interactive MESSAGE` · the first message | x | x | x |
| `-p`, `--print MESSAGE` · one task, the answer on standard output; what is piped in goes along, or is the message with `-` | x | x | x |
| `--output text` · the answer alone | x | x | x |
| `--output json` · one object at the end: the answer, whether it went well, what it used | x | x | x |
| `--output stream` · every event as a JSON line while it happens | x | x | x |
| `--json` · hidden: the same as `--output stream` | x | x | x |
| `-c`, `--continue` · the last session here | x | x | x |
| `-r`, `--resume ID` · a session by the start of its id, one of Copilot CLI too | x | x | x |
| `--resume` · without an id: the list of all | x | x | x |
| `-m`, `--model NAME` · the model | x | x | x |
| `--effort LEVEL` · how hard it thinks | x | x | x |
| `--mode MODE` · chat, plan or autopilot | x | x | x |
| `--plan` | x | x | x |
| `--autopilot` | x | x | x |
| `--goal GOAL` · work until it is met | x | x | x |
| `--agent NAME` · follow a named agent's instructions | x | x | x |
| `--profile NAME` · its prompt and tools | x | x | x |
| `-w`, `--worktree BRANCH` · a folder of its own beside the repository, with `.worktreeinclude` | x | x | x |
| `--max-turns N` · of autopilot or a goal | x | x | x |
| `--max-credits N` · for each message or goal | x | x | x |
| `--permissions MODE` · ask, edits, auto, all, never | x | x | x |
| `--yolo` · the same as `--permissions all` | x | x | x |
| `--allow RULE` | x | x | x |
| `--ask RULE` | x | x | x |
| `--deny RULE` | x | x | x |
| `--add-dir DIR` · another folder of the work | x | x | x |
| `--host HOST` · `user@box` or `user@box:FOLDER`, over ssh | x | x | x |
| `--conductor SPEC` · ours alone: choose the `driver:model` powering the Conductor / Chief of Staff | x | x |  |
| `--connect PORT\|PATH` · through a port or socket that was forwarded by hand | x | x | x |
| `--trust` · trust the folder from now on | x | x | x |
| `-C`, `--cd DIR` · work there | x | x | x |
| `--help`, `-h` · in the words of clap, also for each command | x | x | x |
| `--version`, `-V` | x | x | x |
| Options that exclude each other · the refusals of clap: `--plan --autopilot`, `-c -r`, `--goal` with a message, a folder with `-C`, and so on, with exit code 2 | x | x | x |
| A plain word that is no folder · says so, names `-i` and `-p`, and sends nothing | x | x | x |
| What is piped in · read to its end, with a word after 3 seconds of silence | x | x | x |
| Exit codes of `-p` · 0, and others for a failure, a refusal, a limit and a break | x | x | x |
| The first start · offers to fetch the runtime, asks to trust the folder where it brings something | x | x | x |

## Command line: commands

| Command | P | T | C |
|---|---|---|---|
| `serve` · the local server alone | x | x | x |
| `serve --leave` · ends once nobody needs it | x | x | x |
| `serve --port N` · listens there too, with the token | x | x | x |
| `bridge` · hidden: joins input and output to the server, for another machine | x | x | x |
| `names` · hidden: where names in code are defined, for the server | x | x | x |
| `stop` · ends the server, every chat and every terminal | x | x | x |
| `hold` · ours alone, and not for a person: keeps one terminal, so that it goes on without the server | x | x |  |
| `login` · signs in to Copilot by a code; both with a script in place of the runtime, as there is no account to test with | x | x | x |
| `setup` · installs the runtime from npm, or with curl; both with scripts in place of `npm`, `curl` and the runtime | x | x | x |
| `doctor` · what is missing, every copy of the program with its version, what a bug report needs | x | x | x |
| `sessions` · this folder's | x | x | x |
| `sessions --all` · every folder's | x | x | x |
| `sessions find WORDS` · `"a phrase"`, `in:`, `title:`, `after:`, `before:`, `from:copilot`, `from:bloodcode`, `-n COUNT`; ours alone: `--on MACHINE`, which `read` takes too | x | x | x |
| `sessions read SESSION [WORDS]` · `ID#N`, `--all`, `-n COUNT` | x | x | x |
| `sessions remove ID` · with `--older DAYS` those not used for so long | x | x | x |
| `sessions archive SESSION` · for an agent: what it handed off and no longer needs | x | x | x |
| `skills` · also `skill`; `list`, `on NAME`, `off NAME`, `add SOURCE`, `update [NAME]`, `remove NAME` | x | x | x |
| `plugin` · also `plugins`; `list`, `add SOURCE` (`install`), `update [NAME]`, `remove NAME` (`uninstall`), `on NAME` (`enable`), `off NAME` (`disable`) | x | x | x |
| `mcp` · the servers that a chat here starts | x | x | x |
| `mcp list` · the same | x | x | x |
| `mcp add NAME COMMAND...` · or an address; `-e`, `--env NAME=VALUE`, `-H`, `--header` | x | x | x |
| `mcp remove NAME` | x | x | x |
| `mcp on NAME` · also `enable`; `all` | x | x | x |
| `mcp off NAME` · also `disable`; `all` | x | x | x |
| `mcp import` · those of Copilot CLI and Claude Code | x | x | x |
| `use-config [NAME] [on\|off\|show]` · also `use NAME`; `-y`, `--yes`: the setup of Copilot CLI, Claude Code or Antigravity; ours, from the `use-config` branch of the Rust app, which was never released, so there is nothing to compare | x | x |  |
| `config` · all settings, `config KEY` one, `config KEY VALUE` changes it, `default` takes it back | x | x | x |
| `intents` · also `todo`: the tree, with how far each is; `--json` | x | x | x |
| `intents lay -` · for an agent: lays out a goal as drafts | x | x | x |
| `models` · those that the account can use | x | x | x |
| `prompt` · the system prompt of a chat here; `--profile NAME` | x | x | x |
| `profiles` · also `profile`; `profiles NAME` prints the whole file | x | x | x |
| `review` · for an agent: sends the change here; `--title TEXT`, `--body TEXT`, `--base BRANCH` | x | x | x |
| `pr`, `create` · ours alone, `bloodcode pr create` is what `review` is called now: opens a local pull request; also `--draft`, `--to here` or `--to github` | x | x |  |
| `pr`, `list`, `view` · ours alone: the pull requests that are known here, and one of them; `--all`, `--json`, `--diff` | x | x |  |
| `pr` with `comment`, `merge`, `close`, `reopen`, `publish` · ours alone, and not for an agent: what a user does with a local one; `--anyway`, `--mark MARK` | x | x |  |
| `pr`, `howto` and `create --by NAME` · ours alone: what an agent elsewhere is told, and it sends its change under its own name | x | x |  |
| `ask` with `add`, `--pr WHICH`, `--name NAME` · ours alone: pipes a piece of context into the box of the Ask chat | x | x |  |
| `storage` · ours alone: what is on this disk, by what can be done about it; `--json` | x | x |  |
| `storage`, `clean` · ours alone, and not for an agent: takes away what comes back when it is needed, after it showed what goes and asked; `-y`, `--yes` | x | x |  |
| `completions SHELL` · bash, zsh, fish, elvish, powershell | x | x | x |
| `conductor` · ours alone: multi-workstream Conductor / Chief of Staff commands | x | x |  |

## Environment and files

| What | P | T | C |
|---|---|---|---|
| `BLOODCODE_HOME` · another folder than `~/.bloodcode` | x | x | x |
| `BLOODCODE_RUNTIME` · another `copilot-runtime` | x | x | x |
| `BLOODCODE_TOKEN` · for `--connect` to a port | x | x | x |
| `BLOODCODE_SSH` · another `ssh`, or options for it | x | x | x |
| `BLOODCODE_SESSION` · in the commands of a chat: which one it is | x | x | x |
| `BLOODCODE_CONTEXT` · in the commands of a model that may ask to edit its context (`context: edited`): the file with it | x | x | x |
| `BLOODCODE_TOOLS` · in a tool of one's own: the folder of its file | x | x | x |
| `BLOODCODE_HOOK`, `BLOODCODE_HOOKS_ALL` · between a chat and the hooks of another program that it runs; ours, from the `use-config` branch of the Rust app, which was never released, so there is nothing to compare | x | x |  |
| `BLOODCODE_QUERY`, `BLOODCODE_MACHINE` · ours alone: for `machines_list_command`, `machines_add_command` and `machines_remove_command` |  | x |  |
| `BLOODCODE_EVENT`, `BLOODCODE_TITLE`, `BLOODCODE_BODY`, `BLOODCODE_CWD`, `BLOODCODE_HOST` · for `notify_command` | x | x | x |
| `BLOODCODE_ASKS`, `BLOODCODE_SENDS` · between ssh and the window that asks for it, and between a chat and its commands | x | x | x |
| `BLOODCODE_NEW_PRS` · ours alone: where the user wants new pull requests, for the commands of an agent | x | x |  |
| `BLOODCODE_RESTS_AFTER` · for tests: when a chat lets go of its runtime | x | x | x |
| `BLOODCODE_NEIGHBOUR` · ours alone: another folder of the Rust app than `~/.cheaphand`, or `-` for none; the Rust app has no such thing, so there is nothing to compare | x | x |  |
| `CHEAPHAND`, `CHEAPHAND_TOOLS`, `CHEAPHAND_EVENT` and the others for `notify_command` · the same as those that begin with `BLOODCODE`, for commands from before the program had this name | x | x | x |
| `BLOODCODE_YCODE` · ours alone: path to the `ycode` binary (or `ycode` on `PATH`) used for IDE editing and viewing remote files | x | x |  |
| `BLOODCODE_BIN` · ours alone: path to the `bloodcode` binary when invoking sub-processes | x | x |  |
| `BLOODCODE_EXTERNAL_MODELS` · ours alone: extra external harness models exposed alongside built-in providers | x | x |  |
| `BLOODCODE_TEST_RUNTIME`, `BLOODCODE_TEST_RB`, `BLOODCODE_TEST_PROGRAMS` · for tests; nothing of the program itself reads them, so there is nothing to compare | x | x |  |
| `COPILOT_GITHUB_TOKEN`, `GH_TOKEN`, `GITHUB_TOKEN` · a sign-in, in this order, then the CLI's and that of `gh` | x | x | x |
| `COPILOT_HOME`, `CLAUDE_CONFIG_DIR` · where the other two keep theirs | x | x | x |
| `NO_COLOR`, `COLORTERM`, `TERM` · what colors there are | x | x | x |
| `VISUAL`, `EDITOR` · for Ctrl-G | x | x | x |
| `HTTPS_PROXY`, `ALL_PROXY` · for what the runtime and curl fetch; both get them as they are, and Git what the user's says of a proxy | x | x | x |
| `config.json` · settings | x | x | x |
| `cache/models.json` · which models each account has, with whose list it is and when it was asked for | x | x |  |
| `cache.toml` · times for keeping the cache warm; what the Rust app's TOML library says of a broken file is said in its words for 16 common faults, and otherwise in those of ours | x | x | ~ |
| `token`, `server.sock`, `server.lock` · how the server is reached | x | x | x |
| `logs/` · `server.log`, `runtime.log` | x | x | x |
| `sessions/ID/session.json`, `about.json`, `usage.json`, `notes.md`, `turns.json`, `conversation.md` | x | x | x |
| `sessions/` · the conversations of the runtime, with their events; the runtime writes them, so only which there are is compared, not what is in them | x | x | ~ |
| `trust.json` · what was trusted, file by file | x | x | x |
| `intents.json` · with `todo.json` taken over | x | x | x |
| `nightly.json` · ours alone: what was in nightly when its user was told last, so that an update can say what is new | x | x |  |
| `places.json` · ours alone: the order that chats were given by hand, by what they stand under | x | x |  |
| `intents.json.before-pages` · ours alone: the file as an earlier version kept it, before its intents became pages | x | x |  |
| `prs/NAME.json`, `prs/NAME.sent`, `sessions/ID/prs.json` · ours alone: who has a pull request and what was said about it, the change as it was sent last, and those that go to another machine with their chat | x | x |  |
| `$XDG_STATE_HOME/ycode/pulls/NAME/pulls.json` · ours alone: the local pull requests of a repository, which ycode has in the same file | x | x |  |
| `sessions/ID/folds/*.md` · ours alone: what was folded away on the page of an intent | x | x |  |
| `sessions/ID/versions.json` · ours alone: the versions of the page of an intent | x | x |  |
| `sessions/ID/started.md` · ours alone: the page as its user stands behind it, for the model that judges a piece | x | x |  |
| `sessions/ID/steps.jsonl` · ours alone: what was done to files in a chat, a line for each step, for playing it back | x | x |  |
| `snapshots/` · copies of a project's files, in Git | x | x | x |
| `moves/` · chats under way to another machine | x | x | x |
| `spaces/` · folders that were made for chats | x | x | x |
| `pulls/`, `received/` · checkouts of pull requests, files of another machine | x | x | x |
| `profiles/`, `tools/`, `skills/`, `agents/`, `commands/`, `hooks/`, `plugins/`, `AGENTS.md` · one's own | x | x | x |
| `bin/`, `runtime/` · what a chat finds in its `PATH`, the installed runtime | x | x | x |

## Settings

Each can be read and changed by `bloodcode config`, `/settings`, the page of the desktop app and `settings.set`. A line is ported once what it governs goes by it.

| Setting | P | T | C |
|---|---|---|---|
| `model` · text. The model new chats use. Empty leaves it to Copilot. With :long behind it, for a model that has it, it … | x | x | x |
| `effort` · text. How hard the model thinks in new chats, for models that offer it. | x | x | x |
| `profile` · text, by itself `auto`. The prompt and tools of new chats: auto (lean for small models, full for the rest, or a profile of your … | x | x | x |
| `profile_rules` · list. Profiles by model, the first that fits wins: 'MODEL*: lean'. The rest go by profile. | x | x | x |
| `permissions` · text, by itself `ask`. What runs without asking in new chats: ask (only commands that read), edits (also changes to files in the … | x | x | x |
| `mode` · text, by itself `chat`. How new chats begin: chat, plan (look around and write a plan first) or autopilot (go on until the task is … | x | x | x |
| `allow` · list. Rules for what runs without asking, such as bash(npm test:*) or server/tool. | x | x | x |
| `ask` · list. Rules for what is always asked about. | x | x | x |
| `deny` · list. Rules for what never runs, in every mode. | x | x | x |
| `compact` · flag, by itself `true`. Summarize a conversation that gets long, so that it can go on. | x | x | x |
| `compact_at` · text. How much context before that: tokens such as 500k, or a share such as 60%. A model that holds less than … | x | x | x |
| `compact_rules` · list. Limits by model, the first that fits wins: '>800k: 500k' for a model that holds over 800k tokens, or 'MODEL* … | x | x | x |
| `compact_keep` · text. What every summary has to keep, in your words. | x | x | x |
| `autopilot_turns` · number, by itself `5`. How often autopilot goes on by itself before it stops for you. 0 is no limit. | x | x | x |
| `goal_turns` · number, by itself `0`. How many turns a goal may take before it pauses. 0 is no limit. | x | x | x |
| `most_credits` · number, by itself `0`. How many AI credits may be used after your last word, with all sub-agents: a message, a goal, or Run for all … | x | x | x |
| `keep_warm` · flag, by itself `true`. Send a tiny request now and then while tools, commands or sub-agents work, so that the model's prompt cache … | x | x | x |
| `plan_model` · text. The model for plan mode; the chat's own takes over again to carry the plan out. Empty plans with the … | x | x | x |
| `side_model` · text. The model that a new side chat begins with, alone or with how hard it thinks, such as NAME high. Empty takes … | x | x | x |
| `judge_model` · text. The model that checks commands under auto. Empty takes the chat's. | x | x | x |
| `notify` · text, by itself `away`. When to tell you through the terminal: while it isn't in front, always, or never. | x | x | x |
| `notify_on` · list, by itself `done, question, error`. What to tell you of: done, question and error; `review` is ours alone. | x | x | x |
| `notify_command` · text. A shell command to run as well for each notification. It gets BLOODCODE_EVENT, BLOODCODE_TITLE … | x | x | x |
| `theme` · text, by itself `auto`. The colors. auto goes by the terminal's background. | x | x | x |
| `text_size` · text, by itself `100`. How large the desktop app shows everything, in percent.; how that is drawn is under the pages | x | x | x |
| `background` · text, by itself `bloodcode`. What is behind the text in the terminal: bloodcode (a dark blue grey, or white), or what your terminal has … | x | x | x |
| `review_look` · text, by itself `github`. How changes show: github, vscode, or ycode.; how that is drawn is under the pages |  | x | x |
| `code_dark` · text. The colors of code while the window is dark, in changes and in chats: a theme of ycode's, such as Tokyo Night, or one of yours from ~/.config/ycode/themes. Empty has those of how changes show, and in chats those of the window. |  | x | x |
| `code_light` · text. The same while the window is light, such as Solarized Light. |  | x | x |
| `langserve_problems` · text, by itself `new`. Problems that langserve finds in a change: new (those that the change brings; one click shows the others), all, or off. |  | x | x |
| `langserve_errors` · text, by itself `functions`. Errors that a function can end with and doesn't say, in the review: functions (beside each function), calls (beside each call too), or off. |  | x | x |
| `langserve_types` · flag, by itself `false`. Show types that aren't written out among the code of a review. |  | x | x |
| `langserve_parameters` · flag, by itself `false`. Show the names of parameters before what a call in a review gives them. |  | x | x |
| `langserve_python` · text, by itself `certain`. What langserve says of Python: certain (what is surely wrong), or all that a type checker says. |  | x | x |
| `langserve_rust` · flag, by itself `true`. Whether langserve looks for problems in Rust. |  | x | x |
| `langserve_speed` · text, by itself `balanced`. What langserve may take for a review: efficient (less memory), balanced, or instant (all it can get, and answers sooner). |  | x | x |
| `langserve_languages` · list. The languages that langserve looks at. Empty is all. |  | x | x |
| `colorblind` · flag, by itself `false`. Blue and orange in place of green and red. | x | x | x |
| `details` · text, by itself `gathered`, which is ours alone. How much shows of what a tool did: gathered (what went well shares one line, and a click opens it), output, folded, some or all. | x | x | x |
| `editor_mode` · text, by itself `plain`. The keys of the message box: plain, or vim with its insert and normal mode. | x | x | x |
| `paste_pill` · number, by itself `10`. How many lines a pasted text may have before it shows as one pill that opens on a click; a hundred characters … | x | x | x |
| `show_credits` · flag, by itself `true`. Show what the chat and each turn took, in AI credits, or in tokens where Copilot tells no credits. /usage … | x | x | x |
| `pair` · flag, by itself `false`. Show what the agent writes beside the conversation, as it writes it. /pair opens and closes that for now. | x | x | x |
| `keep_steps` · ours alone: flag, by itself `true`. Keep with each chat what was done to files in it, also by its commands, with the changes | x | x |  |
| `status_command` · text. A shell command whose first line shows at the bottom left while nothing goes on. It gets the state of the … | x | x | x |
| `nightly` · ours alone: flag, by itself `false`. Turn on what we think makes the agent better, before anybody measured it | x | x |  |
| `sandbox` · flag, by itself `false`. Keep the model's commands from writing outside the project and the temporary folder. Needs bubblewrap on …; there is no bubblewrap here, so only the refusal without it is compared | x | x | ~ |
| `sandbox_network` · flag, by itself `true`. Let commands in the sandbox use the network; compared as far as `sandbox` is | x | x | ~ |
| `questions` · flag, by itself `true`. Let the model put a question with choices to you. | x | x | x |
| `snapshots` · flag, by itself `true`. Remember the project's files before each message, so that /rewind can bring them back. | x | x | x |
| `agents` · flag, by itself `true`. Let the model hand tasks to sub-agents. | x | x | x |
| `agent_depth` · number, by itself `3`. How many levels of agents a chat may start, up to 5: 1 keeps those from starting their own. However deep … | x | x | x |
| `bash_timeout` · number, by itself `120`. Seconds a command may run when the model names no limit. | x | x | x |
| `output_limit` · number, by itself `30000`. Most bytes of a command's output the model is given. | x | x | x |
| `output_filter` · ours alone: `off`, `auto` or `agent`, by itself `off`. What the model gets of long output: what failed, how it went and a map of what is where, or less with what all of it would cost. All of it is kept in a file. | x | x |  |
| `output_inline` · ours alone: number, by itself `12000`. With `output_filter`: output of up to so many bytes is given as it is. | x | x |  |
| `output_rules` · ours alone: list. With `output_filter`: `COMMAND*: whole` or `COMMAND*: filter`. | x | x |  |
| `output_reader` · ours alone: text. With `output_filter`: a small model that says what is where in long texts in which nothing else finds its way. | x | x |  |
| `output_reader_cost` · ours alone: number, by itself `1`. Most AI credits that one such map may cost. | x | x |  |
| `tools` · list. Tools of the Copilot runtime to offer with every profile, such as web_fetch. | x | x | x |
| `errors_after_edits` · ours alone: flag, by itself `true`. Tell the model at once of errors that its change to a file brings anywhere in the project. | x | x |  |
| `programs` · ours alone: flag, by itself `false`. Let the model call its tools from a short program, and get only what that returns. | x | x |  |
| `skill_dirs` · list. Folders that hold skills, besides the skills folder beside this file and the project's own. | x | x | x |
| `plugins` · list. Paths of plugins, or of folders that hold some, besides those that /plugins has put in. | x | x | x |
| `plugins_off` · list. Plugins that are switched off, by name. /plugins does the same. | x | x | x |
| `skills_off` · list. Skills that are switched off, by name. /skills does the same. | x | x | x |
| `use_config` · list. The programs whose setup is used here too: copilot, claude, agy. /use-config does the same; ours, from the `use-config` branch of the Rust app, which was never released, so there is nothing to compare | x | x |  |
| `intents` · ours alone: flag, by itself `true`. Off leaves only the chats | x | x |  |
| `check_intents` · ours alone: flag, by itself `true`. Another agent tries what was made before it comes to its user | x | x |  |
| `machines` · list. Other machines whose chats show beside those here, as ssh knows them: a name of ~/.ssh/config or user@box. | x | x | x |
| `machines_list_command` · ours alone: text. A shell command that lists machines to add, beside those of `~/.ssh/config`; it gets `BLOODCODE_QUERY` |  | x |  |
| `machines_add_command` · ours alone: text. A shell command that makes a new machine or starts one that is off, in a terminal of the window; it gets `BLOODCODE_MACHINE` |  | x |  |
| `machines_remove_command` · ours alone: text. A shell command that deletes a machine for good, once its name was typed, in a terminal of the window; it gets `BLOODCODE_MACHINE` |  | x |  |
| `move_sessions` · flag, by itself `false`. Let chats move between this machine and others over ssh, with their code: /move. It has to be on on both … | x | x | x |
| `start_elsewhere` · ours alone: flag, by itself `true`. Let chats here start others on other machines and tell them things, by the rules for chats here, and those there do so here. | x | x |  |
| `trusted` · list. Folders whose instructions, skills, plugins and servers may be loaded. | x | x | x |
| `prompt_file` · text. A file whose text replaces the prompt of every profile for chats. To change tools as well, write a profile. | x | x | x |
| `runtime` · text. The path of the copilot-runtime program. Empty takes the one that bloodcode setup has put in. | x | x | x |
| `provider` · object. A model provider with your own key, in place of GitHub Copilot. | x | x | x |
| `mcp` · flag, by itself `true`. Use MCP servers. While this is off none starts, whatever brings it, also those that are added later. /mcp … | x | x | x |
| `mcp_off` · list. MCP servers that are switched off, by name, wherever they come from. /mcp does the same. | x | x | x |
| `mcp_runs` · text, by itself `on_use`. When an MCP server runs: on_use (from the first call of one of its tools on, for that chat), shared … | x | x | x |
| `mcp_listed` · flag, by itself `false`. Give the model all there is to know of every MCP tool with each request, in place of a line for each … | x | x | x |
| `mcp_servers` · object. Programs that give the model more tools: a name for each, and what starts it. bloodcode mcp add writes one. | x | x | x |
| `new_prs` · ours alone. Text, by itself `here`. Where agents open pull requests: here, github, or ask. | x | x |  |
| `review_lists` · ours alone. List, by itself `asked, changed, assigned, team`. Which pull requests come into Reviews by themselves | x | x |  |
| `review_machine` · ours alone. Text. The machine whose sign-in to GitHub the desktop app reads them with | x | x |  |
| `clean_up` · ours alone: never, or what comes back when it is needed goes by itself after 30 days or over 5 GB | x | x |  |
| `rewind_points` · ours alone: how long points to rewind to stay | x | x |  |
| `archived_stay` · ours alone: whether archived chats go after a year, with a word a week before | x | x |  |
| `copilot_list` · flag, by itself `false`. List Copilot CLI chats alongside Bloodcode chats and offer `/copilot` handoff. | x | x | x |
| `conductor_max_depth` · ours alone: maximum workstream nesting depth for Conductor | x | x |  |
| `conductor_drivers` · ours alone: enabled Conductor / external harness drivers | x | x |  |
| `agent_harness` · ours alone: default harness taking Ready tickets that require nothing | x | x |  |
| `agent_model` · ours alone: default model for the ticket harness | x | x |  |
| `agent_time_cap` · ours alone: default time cap (minutes) per ticket run (0 means none) | x | x |  |
| `agent_spend_cap` · ours alone: default spend cap (credits) per ticket run (0 means none) | x | x |  |
| `harnesses_enabled` · ours alone: harnesses that chats, tickets and the Chief of Staff may use; only Copilot is on by itself | x | x |  |
| `harness_models` · ours alone: per-harness default model overrides | x | x |  |
| `context` · no setting by itself: long or normal, a part of `model` on the page; only models of an account have a long one, so the page is compared and no chat | x | x | ~ |
| Notes on the file · a setting that isn't one, a value of the wrong kind, a file that isn't JSON | x | x | x |
| A project's own `.bloodcode/config.json`, or `.cheaphand/config.json` · adds to the user's, but may not loosen anything | x | x | x |

## Pages of the settings

The pages are the desktop app's; the terminal has the same settings in one list, which was compared whole. What each page says was compared too, by `scripts/views.py`. How it looks was held against pictures of the Rust app, which leaves a part.

| Page | P | T | C |
|---|---|---|---|
| New chats | x | x | ~ |
| Look | x | x | ~ |
| langserve on changes |  | x | x |
| Notifications | x | x | ~ |
| Long conversations | x | x | ~ |
| Safety | x | x | ~ |
| Agent | x | x | ~ |
| Prompt and context | x | x | ~ |
| Skills, plugins and servers | x | x | ~ |
| This computer | x | x | ~ |
| In the terminal | x | x | ~ |
| Storage · ours alone: `clean_up`, `rewind_points` and `archived_stay`, with the page of what is on the disk | x | x |  |
| Views · ours alone: `intents`, `review_lists`, on the first page | x | x |  |
| Intents · ours alone: `check_intents` | x | x |  |
| Agents · ours alone: default ticket harness, model, time/spend caps, and enabled harnesses (`agent_harness`, `agent_model`, `agent_time_cap`, `agent_spend_cap`, `harnesses_enabled`, `harness_models`) | x | x |  |
| Kinds of chats · the list of kinds: main, small, side, intent, ask and one's own | x | x | ~ |
| A kind · its model, effort, prompt, tools, `offered`, what is really sent and its tokens | x | x | ~ |
| A kind for some models only | x | x | ~ |
| A kind of one's own · add from another, remove, go back to the default | x | x | ~ |
| Search in the settings · by name, key and what is said of them | x | x | ~ |
| More Settings, Fewer Settings | x | x | ~ |
| Colors, background and other looks stay with the window · `theme`, `background`, `colorblind`, `text_size` | x | x | ~ |

## Slash commands

| Command | P | T | C |
|---|---|---|---|
| `/help` · keys and commands | x | x | x |
| `/model [NAME [EFFORT] [long]\|refresh]` · pick or name a model for this chat; refresh asks which there are now | x | x | ~ |
| `/effort [LEVEL]` · how hard the model thinks | x | x | x |
| `/mode [chat\|plan\|autopilot]` · how it works; Shift-Tab goes through them | x | x | x |
| `/plan [TASK]` · look around and write a plan first | x | x | x |
| `/autopilot [TASK]` · go on until the task is done | x | x | x |
| `/intent [WORDS\|start\|draft\|due DAY\|history\|undo\|add\|out\|pin [TEXT]\|unpin\|clear]` · makes the chat an intent, or a draft of one, sets its day, shows its versions, takes the last step back, has it belong to one, or makes it an ordinary chat again; `pin` and what follows it are as in the Rust app | x | x | ~ |
| `/intents [TITLE\|run\|pause\|stop all\|N\|history\|undo]` · the list with the intents alone, which agents work through; with a title, a new one | x | x | ~ |
| `/tree` · the tree of all chats, which `/intents` opens in the Rust app | x | x | ~ |
| `/inbox` · what waits for you, from every chat; in ours it goes to the next of those, which stand on top of the list | x | x | ~ |
| `/goal [GOAL\|intent\|resume\|off]` · work until a check finds this met | x | x | x |
| `/permissions [ask\|edits\|auto\|all\|never]` · what runs without asking, and the exceptions | x | x | x |
| `/allow [all\|auto\|edits\|ask\|COMMAND]` · let all of it run, some of it, or one command | x | x | x |
| `/ask COMMAND` · always ask about this command | x | x | x |
| `/deny COMMAND` · never run this command | x | x | x |
| `/yolo [off]` · run everything without asking | x | x | x |
| `/nightly [on\|off]` · ours alone: what is in it and how each stands, and turning it on and off | x | x |  |
| `/settings [KEY VALUE]` · see and change the settings | x | x | x |
| `/new [MESSAGE]` · start afresh in this folder, as /clear does; /resume has this chat | x | x | x |
| `/sub [MESSAGE]` · start a new chat under this one, which goes on with what it does | x | x | x |
| `/cd [FOLDER]` · start a new chat in another folder | x | x | x |
| `/resume [WORDS]` · go on with an earlier chat | x | x | x |
| `/go [WORDS\|-]` · go to a review or a chat, or with - back to the one before | x | x | x |
| `/machine [USER@BOX]` · chats on other computers, over ssh | x | x | x |
| `/move [MACHINE\|stop]` · move this chat to another machine, with its conversation and its code | x | x | x |
| `/rewind` · go back to an earlier message, with or without the files | x | x | x |
| `/unrewind` · go back to where you were before a rewind; lists all that you rewound from. Only here | x | x | |
| `/retry` · go on from where the model failed | x | x | x |
| `/undo` · put back the files the last turn changed | x | x | x |
| `/fork` · go on in a copy, from here or an earlier message | x | x | x |
| `/diff [turn]` · all changes in this folder; with turn, only those of the last turn | x | x | ~ |
| `/pr [LINK\|diff\|look\|update\|comment TEXT\|post]` · pull requests: list them, open one, get what is new, comment on it | x | x | x |
| `/pr N`, `/pr list` · ours alone: one by its number here, and those on this computer with those on GitHub | x | x |  |
| `/pair` · see what the agent writes beside the conversation, as it writes it | x | x | x |
| `/app [copilot] [MESSAGE]` · open this chat in the desktop app, or with a message a new one; `/app copilot` is the GitHub Copilot app | x | x | ~ |
| `/remote-control` · go on with this chat from your phone or browser, by Claude Code, Codex or Antigravity | x | x |  |
| `/review [WHAT]` · look for bugs in the changes here | x | x | x |
| `/reviews` · the pull requests of this chat, to review them; /send-review asks the agent for one | x | x | x |
| `/init` · write an AGENTS.md for this project | x | x | x |
| `/side [QUESTION]` · a new chat beside this one, which can read it and which it doesn't see; alone it shows those there are | x | x | x |
| `/side-fork [QUESTION]` · the same, and it begins with a copy of all that was said here | x | x | x |
| `/btw QUESTION` · ask something in the side chat that is open | x | x | x |
| `/promote` · make a side chat a full chat, with a folder of its own | x | x | x |
| `/demote` · put it back beside the chat it came from, while nothing was done in it since | x | x | x |
| `/compact [WHAT TO KEEP\|with TEXT\|show\|part]` · put the conversation aside, with a summary or your own words in its place | x | x | x |
| `/session checkpoints [NUMBER]` · the checkpoints of this chat: read what an earlier /compact made of it | x | x | x |
| `/uncompact` · put back what the last /compact put aside | x | x | x |
| `/context` · what fills the context | x | x | x |
| `/usage` · the AI credits and tokens used: by this turn, the chat and each model | x | x | x |
| `/status` · the version, the chat and how it is set up | x | x | x |
| `/doctor` · check that everything it needs is there | x | x | x |
| `/copy [code\|output\|command\|id\|NUMBER]` · copy an answer, part of it, or this chat's ID | x | x | x |
| `/find WORDS` · look for words in the conversation, the last first | x | x | x |
| `/links` · what you keep about this chat: status, tags, links, pull requests | x | x | x |
| `/unread` · mark this chat as unread, until you come back to it | x | x | x |
| `/archive` · put this chat away, with those under it | x | x | x |
| `/archived [WORDS]` · the chats you put away, to bring one back | x | x | x |
| `/delete` · delete this chat for good | x | x | x |
| `/rename NAME` · name this chat | x | x | x |
| `/export [FILE]` · write the conversation to a Markdown file | x | x | x |
| `/tasks` · what is working, each with its kind, what it does and for how long; x stops one and takes out one that has ended, Enter opens the agent, or the command with its output. In the terminal it shows all of the list under the message | x | x | x |
| `/every TIME MESSAGE` · send a message again and again, such as /every 10m | x | x | x |
| `/after TIME MESSAGE` · send a message once, later | x | x | x |
| `/schedules` · messages that are sent later | x | x | x |
| `/queue` · messages that wait for the turn to end | x | x | x |
| `/add-dir FOLDER` · another folder that belongs to the work | x | x | x |
| `/skills [add SOURCE\|on NAME\|off NAME]` · the skills: run, add, switch, update, remove (/NAME runs one) | x | x | x |
| `/agents [NAME]` · list the named agents, or start a new chat as one | x | x | x |
| `/profile [[new] NAME]` · list the profiles, or go on with another one, here or in a new chat | x | x | x |
| `/kinds [NAME [KEY VALUE]\|add NAME of KIND]` · the model, tools and prompt of each kind of chat: chats, side and intent chats, @ask and your own | x | x | x |
| `/plugins [add SOURCE\|remove NAME\|on NAME\|off NAME]` · the plugins: see, add, update, switch, remove | x | x | x |
| `/use-config [copilot\|claude\|agy [off]]` · what is set up in another program: see it, use it, stop using it; ours, from the `use-config` branch of the Rust app, which was never released, so there is nothing to compare | x | x |  |
| `/mcp [on NAME\|off NAME]` · the MCP servers: sign in, turn on and off for good, one or all | x | x | x |
| `/trust` · load this project's instructions, skills and servers | x | x | x |
| `/login` · sign in to GitHub Copilot. What it asks the server for is tested and compared, but not the code that GitHub gives | x | ~ | ~ |
| `/detach` · leave while the model goes on | x | x | x |
| `/quit` · leave, and end the chat unless another window has it open | x | x | x |
| `/storage` · ours alone: what is on the disk, and what can go | x | x |  |
| `/fleet` · ours alone: all machines in one list, with what runs on each; begins chats there, connects, adds and takes off | x | x |  |
| `/ycode [FILE[:LINE]\|diff]` · ours alone: open the project or a local/remote file (at optional line) in `ycode`, or all changes or the pull request in its review | x | x |  |
| `/files [QUERY]` · ours alone: browse local or remote project files and open the selection in `ycode` | x | x |  |
| `/backend [DRIVER[:MODEL]]` · ours alone: switch the chat backend harness and model on the fly | x | x |  |

## Slash commands: other names

Each does what the one behind it does, and is offered once it is typed.

| Name | P | T | C |
|---|---|---|---|
| `/exit`, `/q` · for `/quit` | x | x | x |
| `/clear`, `/reset` · for `/new` | x | x | x |
| `/continue`, `/sessions`, `/history` · for `/resume` | x | x | x |
| `/branch` · for `/fork` | x | x | x |
| `/unarchive` · for `/archived` | x | x | x |
| `/child` · for `/sub` | x | x | x |
| `/config` · for `/settings` | x | x | x |
| `/models` · for `/model` | x | x | x |
| `/allow-all` · for `/yolo` | x | x | x |
| `/cost`, `/stats`, `/credits`, `/tokens` · for `/usage` | x | x | x |
| `/rc` · ours alone, for `/remote-control` | x | x |  |
| `/loop` · for `/every` | x | x | x |
| `/search` · for `/find` | x | x | x |
| `/bashes`, `/jobs` · for `/tasks` | x | x | x |
| `/agent`, `/subagents` · for `/agents` | x | x | x |
| `/profiles` · for `/profile` | x | x | x |
| `/kind`, `/prompt`, `/output-style` · for `/kinds` | x | x | x |
| `/signin` · for `/login` | x | x | x |
| `/checkpoint` · for `/rewind` | x | x | x |
| `/cwd` · for `/cd` | x | x | x |
| `/machines`, `/remote` · for `/machine` | x | x | x |
| `/disk` · ours alone: for `/storage` | x | x |  |
| `/hosts` · ours alone: for `/fleet` | x | x |  |
| `/edit`, `/ide` · ours alone: for `/ycode` | x | x |  |
| `/share` · for `/export` | x | x | x |
| `/plugin` · for `/plugins` | x | x | x |
| `/use`, `/inherit` · for `/use-config`; ours, from the `use-config` branch of the Rust app, which was never released, so there is nothing to compare | x | x |  |
| `/schedule` · for `/schedules` | x | x | x |
| `/background`, `/bg` · for `/detach` | x | x | x |
| `/diagnose` · for `/doctor` | x | x | x |
| `/version`, `/env` · for `/status` | x | x | x |
| `/pull`, `/pr-comments` · for `/pr` | x | x | x |
| `/todo`, `/todos` · for `/intents` | x | x | x |
| `/reasoning` · for `/effort` | x | x | x |
| `/approvals`, `/allowed-tools`, `/reset-allowed-tools` · for `/permissions` | x | x | x |
| `/compress` · for `/compact` | x | x | x |
| `/memory`, `/instructions` · for `/context` | x | x | x |
| `/name`, `/title` · for `/rename` | x | x | x |
| `/keys`, `/shortcuts`, `/keybindings`, `/commands` · for `/help` | x | x | x |
| `/theme` · the setting `theme` | x | x | x |
| `/sandbox` · the setting `sandbox` | x | x | x |
| `/autocompact` · the setting `compact_at` | x | x | x |
| `/statusline` · the setting `status_command` | x | x | x |
| `/footer` · the setting `status_command` | x | x | x |
| `/notifications` · the setting `notify` | x | x | x |
| `/vim` · the setting `editor_mode` | x | x | x |

## Slash commands: what is typed behind them, and the rest

| What | P | T | C |
|---|---|---|---|
| `/NAME` · a skill, a command of one's own with `$ARGUMENTS` and `$1` to `$9`, `/PLUGIN:NAME` | x | x | x |
| `/send-review`, `/intent`, `/lay-out`, `/search-sessions` · the skills that come along. `/search-sessions` is only compared as it stands in the prompt | x | x | ~ |
| `/reload-plugins`, `/reload-skills` | x | x | x |
| What fits while one types · commands, their other names, skills, values of `/mode`, `/permissions`, `/effort`, `/session` | x | x | x |
| `/allow COMMAND` · with `project` or `everywhere` before it, `tool NAME`, and Exceptions, the list to take one away | x | x | x |
| `/copy` · `code` with a list where there are several, `output`, `command`, `id`, a number for an earlier answer | x | x | x |
| `/compact with TEXT`, `/compact show`, `/compact part` · one's own words, looking over the draft, only a part | x | x | x |
| `/intents ready`, `draft`, `start`, `stop`, `done`, `edit`, `instructions`, `archive`, `run`, `pause`, `N`, `undo` · what the keys of the tree do | x | x | x |
| `/kinds NAME KEY VALUE`, `/kinds add NAME of KIND` | x | x | x |
| `/plugins`, `/skills`: add, on, off, update, remove · with the list and what each brings | x | x | x |
| `/mcp` · sign in, on, off, its tools. No scene of the whole window has a server that wants a sign-in | x | x | ~ |
| `/pr LINK`, `/pr OWNER/REPO#12`, `diff`, `look`, `update`, `comment TEXT`, `post` · every word is shown before it goes to GitHub | x | x | x |
| `/move MACHINE`, `/move here`, `/move stop` | x | x | x |
| `/every 10m TEXT`, `/after 1h TEXT` · `s`, `m`, `h`, `d` | x | x | x |
| A command that has to wait · is done when its turn comes (`session.later`, `due`, `session.done`) | x | x | x |
| In a chat beside a chat · `/model`, `/clear`, `/compact`, `/rewind`, `/fork`, `/delete`, `/resume` are about that chat; others say so | x | x | x |
| `!COMMAND`, `!!COMMAND` · run by the user, shown to the model or not | x | x | x |
| `@FILE`, `@"A FILE"` · with a picture it is sent along | x | x | x |
| `@KIND QUESTION` · opens a chat of that kind beside the chat | x | x | x |
| `@ask`, `@KIND` in a comment · with `/clear`, `/compact`, `/rewind`, `/model`, `/SKILL` behind it. Compared are a question, `/clear` and a command that isn't there | x | x | ~ |

## Keys in the terminal: the conversation

| Key | P | T | C |
|---|---|---|---|
| `Enter` · sends; while the model works it waits for its next step, and another one joins it | x | x | x |
| `Shift-Enter`, `Ctrl-J` · starts a new line | x | x | x |
| `Ctrl-Q` · sends once the turn is over | x | x | x |
| `Alt-M`, `Ctrl-X Ctrl-S` · sends what is typed and the messages that wait right now, and stops nothing; so does Ctrl-Enter where the terminal tells it from Enter | x | x | x |
| `@` · names a file; a picture named that way is sent | x | x | x |
| `!` · runs a command that the model sees, and !! one that it doesn't | x | x | x |
| `Up`, `Ctrl-R` · takes back what still waits, to change it; then earlier messages, one by one or to search | x | x | x |
| `Ctrl-S` · sets the message aside, and brings it back | x | x | x |
| `Ctrl-G` · writes in your editor | x | x | x |
| `Ctrl-V` · puts in the picture or files that you copied, as does dropping them here. Most terminals tell nothing of a Command-V with a picture | x | x | x |
| `Ctrl-U`, `Ctrl-K`, `Ctrl-W` · cut, and Ctrl-Y puts it back | x | x | x |
| `Tab` · opens a long text that you pasted, which is one pill; Backspace takes it out | x | x | x |
| `Esc` · closes what you opened, or goes back from a task, which works on; twice it stops the model, or with nothing working goes back to an earlier message | x | x |  |
| `Down` · from the end of the message goes to what is working: Enter opens one, x stops it and takes out one that has ended, Esc goes back | x | x |  |
| `Shift-Tab` · chat, plan or autopilot; at a question about an edit, allows them all | x | x | x |
| `Ctrl-P` · what runs without asking | x | x | x |
| `Alt-P` · picks the model | x | x | x |
| `Alt-I` · ours alone: the list with the intents alone, and back | x | x |  |
| `Alt-R` · ours alone: the reviews that wait, and back, with the keys at their foot | x | x |  |
| `1`, `2`, `3` · answer a question, and so do Up, Down and Enter; Left and Right say for how long, Tab adds words | x | x | x |
| `Ctrl-B` · puts the command that runs into the background | x | x | x |
| `Ctrl-O` · opens everything, or folds it | x | x | x |
| `Ctrl-T` · opens the thoughts | x | x | x |
| `Tab` · goes from block to block: Enter opens one, Ctrl-Y copies it | x | x | x |
| `Click` · opens a block, and closes it from anywhere in it | x | x | x |
| `Ctrl-Y` · copies the last answer | x | x | x |
| `Drag` · copies what you mark; two clicks take a word, three a line | x | x | x |
| `Ctrl-F` · finds words | x | x | x |
| `PgUp`, `PgDn`, `End` · scroll, and go to the bottom | x | x | x |
| `Ctrl-X G`, `Ctrl-X L` · go to a review or a chat, and back to the one before | x | x | x |
| `Ctrl-X O`, `Ctrl-X S` · go to the side chat and back, and put its last answer into your message; Esc closes it | x | x | x |
| `Ctrl-X J` · ours alone: the next that needs you | x | x |  |
| `Ctrl-X I`, `Ctrl-X U` · ours alone: makes an intent of this chat, on a card with what to press, and takes that back | x | x |  |
| `Left`, `Right`, `Tab`, `Enter`, `Esc` · ours alone: on that card, from button to button, presses, closes; `Up`, `Down` scroll a long page | x | x |  |
| `Ctrl-X P`, `Ctrl-X F` · show what the agent writes, and go along with it again after scrolling | x | x | x |
| `Alt-Comma`, `Alt-Period` · with two panes: more room for the right one, or for the left one. The line between them can be dragged too, and two clicks on it put it back. The next window has it where you left it | x | x | x |
| `?` · the keys at a glance, while nothing is typed | x | x | x |
| `Ctrl-Z` · puts bloodcode aside | x | x | x |
| `Ctrl-C twice`, `Ctrl-D` · leave | x | x | x |
| `Ctrl-L` · draws all anew | x | x | x |
| `Alt-Up`, `Alt-Down` · with nothing typed: from one of the user's messages to the next | x | x | x |
| `Ctrl-Home`, `Ctrl-End` · to the top and the end | x | x | x |
| `Option-M`, `Option-P` · where a Mac sends `µ` and `π` | x | x | x |
| `Ctrl-X E`, `Ctrl-X B` · the editor, the background | x | x | x |
| `Ctrl-A`, `Ctrl-E`, `Alt-Left`, `Alt-Right`, `Ctrl-Left`, `Ctrl-Right`, `Alt-Backspace` · in the message | x | x | x |
| `Ctrl-C` · stops, empties the box, leaves the second time | x | x | x |
| `Ctrl-D` · declines a form, or leaves | x | x | x |
| `Ctrl-Y` · puts back what was cut, or copies the block, the id in a list, the last answer | x | x | x |
| Wheel, click, double click, triple click, drag past the edge | x | x | x |
| Paste, dropped files · one pill where it is long, a picture by its path | x | x | x |
| An open paste · `Up`, `Down`, `PgUp`, `PgDn`, `Home`, `End`, `Enter` puts it in, `Delete` takes it out, `Esc` | x | x | x |
| A list · letters look for something, `Up`, `Down`, `PgUp`, `PgDn`, `Home`, `End`, `Enter`, `Esc`, `Tab` completes | x | x | x |
| The list of models · `Left`, `Right` how hard it thinks, `Tab` how much it holds | x | x | x |
| The table of chats · `Left`, `Right` the source, `Tab` the order, `Ctrl-Y` the id | x | x | x |
| The list of what is working, always under the message, five at once, with its count over it, where `Enter` or a click shows all · `Up`, `Down` and the wheel scroll it, `Enter`, `x` stops one, `Esc`, a click; no other key does anything | x | x |  |
| A question · `1` to `9`, `Up`, `Down`, `Enter`, `Left`, `Right`, `Tab`, words with a no, yes and ok by themselves | x | x | x |
| Several questions, a form · `Tab`, `Shift-Tab`, `Space`, `Ctrl-D`, `Esc` | x | x | x |
| Vim · `i a I A o O x X D C s S p P u r G gg j k h l w b e 0 ^ $`, `d`, `c` and `y` with a motion or doubled, counts, and Esc for its normal mode (`editor_mode`) | x | x | x |

## Keys in the terminal: the list

One for all chats and for the intents alone, and the desktop app has the same keys. The Rust app has a tree and an inbox, with some other keys: what those were is said once in ours.

| Key | P | T | C |
|---|---|---|---|
| `Up`, `Down`, `PgUp`, `PgDn`, `Home`, `End` · from line to line | x | x | x |
| `Left`, `Right` · fold, open, to the one above | x | x | x |
| `Enter` · opens the chat, or what was folded | x | x | x |
| `Tab` · the next that needs you; beside a chat, from the intent to that | x | x | ~ |
| `Esc`, `Ctrl-C` · back, or closes the list | x | x | x |
| `/` · finds a chat, and Enter goes to it | x | x | x |
| `+`, `a` · a new one under it | x | x | ~ |
| `e` · edits the intent; ours opens the whole page in the user's editor, and a box only without one | x | x | x |
| `F2` · its title | x | x | ~ |
| `t` · ours alone: the day it is due | x | x |  |
| `s` · start now, go on | x | x | x |
| `x` · stops what it is at | x | x | ~ |
| `Delete` · archives, and `u` brings it back; asks first where others stand under it or work | x | x | ~ |
| `y`, `n` · done, or not yet, with words; yes and no to a command, once all of it was seen | x | x | x |
| `1` to `9` · answers what waits, or opens what is shown | x | x | x |
| `u` · takes back an answer, a move, what was put away, a step to an intent, or what was laid out last | x | x | x |
| `c`, `o` · its changes, and its pull request on GitHub | x | x | ~ |
| `g` on a pull request · ours alone: the chat that has it | x | x |  |
| `@` · ours alone: the chat that goes along; `Ctrl-X S` puts its answer into yours | x | x |  |
| `p` · agents pause or go on | x | x | x |
| `Space`, `?` · all that can be done: its instructions, back to a draft, a chat more, how many at once, only what needs you, all pull requests, by last use | x | x | ~ |
| `T`, `L` · ours alone: takes what an agent suggests, or leaves it | x | x |  |
| `h` · ours alone: the versions of the page; `Up`, `Down`, `Enter` brings one back | x | x |  |
| `v` · ours alone: goes from point to point, `Space` ticks one, and so does a click | x | x |  |
| `S` · ours alone: sends the comments on the page | x | x |  |
| `Alt-arrows` · ours alone: a chat or an intent goes up, down, under the one above it, or out from under its own | x | x |  |
| `Shift-arrows` · `Shift-Up`, `Shift-Down`, `Shift-Left`, `Shift-Right` move an intent | x | x | x |
| Drag · ours alone: a line goes between two others, or onto a title and under that one | x | x |  |
| `c`, `o` right after a chat was put away · ours alone: closes the pull requests that it left open, or opens one | x | x |  |
| `Ctrl-X O` · from the chat to the intent and back | x | x | x |
| `Ctrl-L`, `Ctrl-Z` · as in the conversation | x | x | x |
| A line that is written · the keys of the message box, `Enter` keeps it, `Shift-Enter` or `Ctrl-J` a new line, `Esc` leaves it | x | x | x |
| Click · on a line, a sign, a key at the foot, `Chats`, `Intents` or `Reviews` at the top, a point, a version, a button of a suggestion | x | x | x |

## Keys in the terminal: the page of a pull request

Ours alone. Beside those of any review, and each is a button too.

| Key | P | T | C |
|---|---|---|---|
| `A`, `R` · approve, request changes, with what you say to it | x | x |  |
| `S` · sends the comments to the agent that has it | x | x |  |
| `M`, `P` · merge a local one, and publish it or the comments; `d` as drafts | x | x |  |
| `D`, `C`, `U` · ready for review, close or open again, undo the merge | x | x |  |
| `W`, `O`, `T` · a chat that works on it, another owner, tell those that stand on it | x | x |  |
| `g`, `G`, `<`, `>` · its chat, and through the stack | x | x |  |
| What is asked · `Enter` reads on and then does it, `Esc` leaves it | x | x |  |

## Keys in the terminal: at a glance and for a machine

| Key | P | T | C |
|---|---|---|---|
| `?` · the 25 of the glance: `/` commands, `@` name a file, `!` run a command, `Shift-Tab` chat, plan, autopilot, `Ctrl-P` what runs unasked, `Alt-P` pick a model, `Esc Esc` stop, or go back, `Down` to what is working, `Ctrl-C twice` leave, `Shift-Enter` new line, or Ctrl-J, `Ctrl-Q` send after this turn, `Alt-M` send it now, `Ctrl-S` set the message aside, `Up`, `Ctrl-R` take back, or earlier, `Ctrl-G` write in your editor, `Ctrl-V` paste a picture, `Ctrl-O` open or fold all, `Ctrl-T` open or fold thoughts, `Ctrl-F` look for words, `Tab` the block before, `Ctrl-Y` copy the last answer, `Ctrl-B` to the background, `PgUp`, `PgDn` scroll, `Ctrl-L` draw anew, `Ctrl-Z` put bloodcode aside | x | x | x |
| The page of `/storage` · ours alone: `Up`, `Down`, `Enter` what is in a line, `c` cleans up after a question, with `Space` at each part of it, `Tab` another machine, `s` the setting, `r` measures again, `Esc` | x | x |  |
| The things of a line there · ours alone: `Enter` its chat or pull request, `x` cleans it up, `a` archives, `d` deletes after a question, `o` another order, `Esc` back | x | x |  |
| Click there · ours alone: on a machine, a line, a tick, an answer, a key at the foot; the wheel | x | x |  |
| A question of `ssh` · words, a passphrase that isn't shown, `yes` and `no`, `Ctrl-U`, `Enter`, `Esc` | x | x | x |

## Keys in the desktop app

The third mark has `~` where a scene of the Rust app's tests presses the key, and ours comes to the same values and the same picture. The two programs weren't given keys side by side.

| Key | P | T | C |
|---|---|---|---|
| `Enter` · sends; Shift-Enter starts a line, Ctrl-Enter sends once the turn is over | x | x | ~ |
| `Esc` · stops the turn, or closes what you opened; twice it goes back to an earlier message | x | x | ~ |
| `Up`, `Ctrl-R` · takes back what waits, then earlier messages, one by one; or searches them | x | x | ~ |
| `Alt-M` · sends what is typed and the messages that wait right now, and stops nothing | x | x | ~ |
| `Shift-Tab`, `Ctrl-Shift-P` · chat, plan or autopilot; what runs without asking | x | x | ~ |
| `Ctrl-Shift-M` · the model | x | x | ~ |
| `Ctrl-F` · finds words in the conversation | x | x | ~ |
| `Ctrl-Shift-B` · puts the command that runs into the background | x | x |  |
| `1`, `2`, `3` · answer a question, and so do Up, Down and Enter; Tab adds words, Left and Right say for how long | x | x | ~ |
| `Tab`, `Space`, `Ctrl-D` · where the agent asks you something: the next question, ticks an answer, and declines; Escape cancels | x | x | ~ |
| `Left`, `Right`, `Tab` · in the list of models: how hard it thinks, and how much context it gets | x | x | ~ |
| `Ctrl-K` · goes to a chat, a review, a command or a setting | x | x | ~ |
| `Ctrl-N`, `Ctrl-O` · a new chat, or one in another folder | x | x |  |
| `Ctrl-Tab`, `Ctrl-Shift-Tab` · the next chat and the one before | x | x |  |
| `Ctrl-Alt-1`, `Ctrl-Alt-2`, `Ctrl-Alt-3` · ours alone: the page of a change as on GitHub, as in VS Code or as in ycode, at the same place | x | x |  |
| `Ctrl-Alt-M`, `Ctrl-Alt-A`, `Ctrl-Alt-C`, `Ctrl-Alt-L` · ours alone: marked words of a page are commented on, asked about, folded away, or lead somewhere | x | x |  |
| `Ctrl-Alt-N`, `Ctrl-Alt-P`, `Ctrl-Alt-R` · ours alone: the next comment on the page, the one before, and that one resolved or opened again | x | x |  |
| `Ctrl-Alt-Down`, `Ctrl-Alt-Up` · the next line at the left and the one before: chats, and the reviews, sub-agents and chats under them | x | x | ~ |
| `Ctrl-Alt-Left` · back to where you were, and there again | x | x | ~ |
| `Tab` · goes to what can be opened or pressed, Up and Down from block to block, Enter opens, Esc goes back | x | x | ~ |
| `Ctrl-0` · to the list: arrows go through it, Enter opens, + makes one in the same folder, F2 renames, Delete archives, Space shows all that can be done, and the other keys are those of the list in the terminal | x | x | ~ |
| `Ctrl-J` · ours alone: the next that needs you | x | x |  |
| `Ctrl-1`, `Ctrl-2`, `Ctrl-3`, `Ctrl-4` · ours alone: Chief of Staff, tickets, what needs you, reviews |  | x | x |
| `Alt-R` · ours alone: the reviews that wait; Ctrl-N there adds one | x | x |  |
| `Ctrl-B`, `Ctrl-Shift-I` · show or hide the chats, and the panel of this one | x | x | ~ |
| `Ctrl-I` · ours alone: makes an intent of this chat, and `Ctrl-Enter` in the empty message box starts it | x | x |  |
| `Ctrl-E`, `Ctrl-Shift-H` · ours alone: writes in the whole page of an intent, and shows its versions | x | x |  |
| `Enter`, `Ctrl-Enter`, `Esc` in a passage of a page · ours alone: goes on with a list, keeps it, puts it back | x | x |  |
| `Ctrl-Shift-X`, `Ctrl-,` · the archive, and the settings | x | x | ~ |
| `Ctrl-W`, `Ctrl-Q` · close the window, and leave | x | x |  |
| `Ctrl-Shift-R` · the changes of the chat beside it, and in the whole window | x | x |  |
| `Ctrl-Shift-Enter` · sends your comments on the changes | x | x |  |
| `F12`, `Alt-F12`, `Alt-Left` · in code: where the name that you pressed is defined, the same without leaving, and back; so does a press with Ctrl | x | x | ~ |
| `Ctrl-Shift-E` · what the agent writes, as it writes it | x | x | ~ |
| `Ctrl-Shift-A` · the sub-agents; Ctrl-[ and Ctrl-] go from one to the next | x | x | ~ |
| `` Ctrl-` `` · a terminal in the chat's folder; in there, keys without Shift are for what runs in it | x | x | ~ |
| `Ctrl-Shift-U` · marks the chat as unread | x | x |  |
| `PageUp`, `PageDown` · scroll the conversation, with Ctrl-Home and Ctrl-End to its ends | x | x | ~ |
| `Ctrl +`, `Ctrl -` · everything larger, or smaller | x | x | ~ |
| `Ctrl-A`, `Ctrl-C`, `Ctrl-V`, `Ctrl-X`, `Ctrl-Z` · in a box, and `Ctrl-A` for all of the conversation | x | x | ~ |
| `Alt-Enter` · a new line | x | x |  |
| `Alt-P` · the model | x | x |  |
| `Ctrl--` · back from a definition | x | x |  |
| `X` · stops one in the list of what is working | x | x | ~ |
| `Shift-F10` and the right button · a small menu at the pointer, for chats, intents, pull requests, machines, files, what the panel keeps, texts and boxes | x | x | ~ |
| Arrows, `PgUp`, `PgDn`, `Home`, `End` on the page with the settings | x | x | ~ |
| Arrows and `Enter` in the box over the window | x | x | ~ |
| `Enter`, `Shift-Enter` in an answer in one's own words, on the card over the message box | x | x |  |
| Ctrl-click · a name in code: where it is defined | x | x |  |
| `Ctrl-Shift-C`, `Ctrl-Shift-V` in the terminal below · with all other keys for what runs in it | x | x |  |
| Cmd in place of Ctrl on a Mac · but for `Ctrl-Tab` and `` Ctrl-` `` | x | x |  |
| The menu of the app on a Mac | x | x |  |

## The server: methods

The third mark has `~` where the types that go over the wire are read and written as the Rust app does, and the answers of the two servers weren't held against each other. The others are in the scenes of `scripts/wire.py`.

| Method | P | T | C |
|---|---|---|---|
| `server.info` · `version`, `build`, `protocol`, `pid`, `sessions` (how many are open) | x | x | x |
| `server.stop` · `stopped`: without `force` it is `false`, and the server stays, while a session is at work | x | x | x |
| `file.put` · `path`: where the file was put, `received/NAME` in bloodcode's folder. For a picture of another machine, to name it in … | x | x | x |
| `file.read` · `path`, `text`, `stamp` (what it held, in short) and `gone` for one that isn't there. Only text, of 8 MB at most | x | x | x |
| `file.end` · ours alone: the last whole lines of a file, and whether there is more before them. For the output of a command in the background | x | x |  |
| `file.write` · the same after writing. If the file holds something else than `stamp` stands for, it stays as it is: `changed` is … | x | x | x |
| `folder.files` · `files`: the paths in it that Git doesn't ignore, those that it has before new ones, 100,000 at most | x | x | x |
| `folder.github` · `repo`, as `OWNER/REPO`, and `branch`, the one that is checked out if GitHub has it. Both are empty for a folder that … | x | x | x |
| `folder.info` · `root`, `trusted`, `has_files` (whether trust would load anything), `skills`, `agents`, `profiles`, `kinds` (the … | x | x | x |
| `folder.trust` · the same, after trusting the folder. Sessions opened from then on load its instructions, skills and MCP servers | x | x | x |
| `folder.worktree` · `cwd`: the folder of a Git worktree on the branch `name`, beside the repository, and `known`: whether it was there … | x | x | x |
| `settings.get` · `path`, and `settings`: for each its `key`, `kind` (`text`, `flag`, `number`, `list`, `object`), `value` as text … | x | x | x |
| `settings.set` · the same, after the change. An empty value or `default` takes the setting out of the file. Open sessions keep what they … | x | x | x |
| `kinds.add` · the same, with the new one | x | x | x |
| `kinds.get` · `dir` (where your own files are), `tools` to pick from (`name`, `about`) and `kinds`: the kinds of chats and what they … | x | x | x |
| `kinds.remove` · the same. Your own file goes, so one that is `given` is as it was | x | x | x |
| `kinds.set` · the same, after the change. Without a value it is taken back. It is an error, and nothing changes, if the kind couldn't … | x | x | x |
| `plugin.add` · `plugin`, as in the list, and `notes`: what its user should know, such as that it runs programs. If `source` is a … | x | x | x |
| `plugin.list` · `plugins`, those that are switched off too: `name`, `description`, `version`, `root`, `project` (it comes with the … | x | x | x |
| `plugin.remove` · `name` | x | x | x |
| `plugin.switch` · `name`, `on` | x | x | x |
| `use.list`, `use.set` · `name`, `on`, `seen`: the setup of another program; ours, from the `use-config` branch of the Rust app, which was never released, so there is nothing to compare | x | x |  |
| `plugin.update` · the names of those that were `updated` and of those that are the `same`, and `failed`: why the others are as they were | x | x | x |
| `skill.list` · `skills`, those that are switched off too: `name`, `description`, `path`, `on`, `told` (the model is told of it) … | x | x | x |
| `skill.switch` · `name`, `on` | x | x | x |
| `intents.add` · `session`. It is a draft, and nothing starts for it before it is opened or taken up | x | x | x |
| `intents.make` · ours alone: makes an ordinary session one with an intent, signed off | x | x |  |
| `intents.chat` · ours alone: a new session that belongs to an intent | x | x |  |
| `intents.fold` · ours alone: what was folded away on a page | x | x |  |
| `pointers.look` · ours alone: how what pages point to stands | x | x |  |
| `intents.history` · ours alone: the versions of a page, without their texts | x | x |  |
| `intents.version` · ours alone: one of them, and what is different to the one before, word by word | x | x |  |
| `intents.look` · ours alone: how the pull requests of all intents are now | x | x |  |
| `intents.change` · `session`, `change`: `{"do": ...}` with `title` (`text`), `text` (`text`), `ready` (`under`: with all under it that say … | x | x | x |
| `intents.get` · `intents`, `run` (whether agents take what is next), `at_once` (how many may work at the same time), `paused` (why it … | x | x | x |
| `intents.laid` · Lays out what the command `bloodcode intents lay` of its agent left for it by this name, and gives `told`, which says … | x | x | x |
| `intents.run` · Has agents take what is next, or no more of it. Those at work finish, also when `at_once` is less than there are. … | x | x | x |
| `intents.start` · Has an agent begin this one, or go on with it, whether the others run or not | x | x | x |
| `intents.stop_all` · ours alone: every agent stops at once, in tickets and in other chats, and none begins | x | x |  |
| `intents.editing` · ours alone: the page that a window writes in, which no agent takes meanwhile | x |  |  |
| `intents.stop` · Stops its agent, and what that has in the background unless somebody watches the session. What was said and done stays | x | x | x |
| `intents.undo` · Takes back what the agent of this session laid out last, and gives `said`, which says what that came to | x | x | x |
| `link.begin` · The connection's name, the same on each wire, how many lines came so far, and the token if this is the port | x | x | x |
| `link.end` · It leaves for good | x | x | x |
| `link.made` · How many lines the server has. `known` is `false` for a name that is new to it. The rest is the server's version, the … | x | x | x |
| `link.ping` · Asked every few seconds. What the other end has needn't be kept any more, and silence means that the wire is dead | x | x | x |
| `link.pong` · Asked every few seconds. What the other end has needn't be kept any more, and silence means that the wire is dead | x | x | x |
| `move.back` · Goes on with one that went, as it was then. The other one stays where it is | x | x | x |
| `move.begin` · `at`: how many bytes of it are there from an earlier time | x | x | x |
| `move.drop` · Forgets the move. At B everything is as it was before it. After `move.settle` it only clears up at A | x | x | x |
| `move.leave` · Lets go of them: they are archived, and `about` has `went`. It fails if something has changed since they were packed. … | x | x | x |
| `move.look` · What goes: `sessions`, `roots` (folders, with the state of each repository in them), `asks` (files that only go if they … | x | x | x |
| `move.pack` · The parcel: its `id`, `bytes` and `sum`. The sessions are closed for it, and can't be opened before the move is over or … | x | x | x |
| `move.place` · Checks the parcel and lays it out: `cwd`, and `notes` for the user. The sessions aren't in the list yet | x | x | x |
| `move.read` · `data`, or up to where it is there now | x | x | x |
| `move.room` · How it would stand there: `no` (why it can't go there, or empty), `roots` (each with its `path` and `how`: `new` … | x | x | x |
| `move.settle` · The sessions are in the list, and can be opened | x | x | x |
| `move.write` · `data`, or up to where it is there now | x | x | x |
| `session.abort` · Stops the turn and every command it runs, but those in the background | x | x | x |
| `session.add_dir` · Another folder that belongs to the work | x | x | x |
| `session.answer` · Answers a `permission` event. `feedback` goes to the model with a refusal. With `always`, `rule` is what runs without … | x | x | x |
| `session.ask` · ours alone: a question in the chat that goes along, with what its user looks at | x | x |  |
| `session.archive` · `sessions`: all that were put away with it, or came back. Nothing is done, and `busy` has their titles, if some are at … | x | x | x |
| `session.promote` · makes a full chat of a side chat, in a worktree or an empty folder of its own | x | x | x |
| `session.demote` · puts it back beside the chat that it came from, while nothing was done since | x | x | x |
| `session.place` · ours alone: puts sessions under another or beside one, in the order they are given in, and gives `undo` | x | x |  |
| `session.unplace` · ours alone: takes back that move | x | x |  |
| `session.unsort` · ours alone: forgets every order by hand | x | x |  |
| `storage.get` · ours alone: what bloodcode has on the disk by kind, how it grew, and with `again` measured anew | x | x |  |
| `storage.things` · ours alone: every thing of some kinds, with its size, when it was used, and what holds it | x | x |  |
| `storage.clean` · ours alone: takes things away by their marks, and says what stayed and why | x | x |  |
| `session.background` · Moves the command of this tool call into the background | x | x | x |
| `session.btw` · Asks on the side: the model sees the conversation, and the conversation not the question. An `aside` event has the … | x | x | x |
| `session.checkpoints` · Asks for a `checkpoints` event: the summary of each compaction | x | x | x |
| `session.close` · Stops its work and closes it. While another client watches it, that is the same as `session.leave` | x | x | x |
| `session.compact` · Puts the conversation aside, with a summary that keeps what `focus` says, or with the text `with`, in its place. `from` … | x | x | x |
| `session.context` · Asks for a `context` event: what fills the context | x | x | x |
| `session.delete` · Deletes them with all that was said in them, and with the folder that was made for them once nobody else works there. … | x | x | x |
| `session.diff` · Asks for a `diff` event. With `since` it has what came after the turn too, and with no `turn` then all that the session … | x | x | x |
| `session.earlier` · A page of what was said before the `before`th thing: `events` and `before` | ~ | x |  |
| `session.done` · Says that what was due is done. Nothing after it goes on before that | x | x | x |
| `session.export` · `path`: the Markdown file that was written. A file that is there already is never replaced. With `inline` no file is … | x | x | x |
| `session.find` · `sessions` in which that was said, at most 50, the last used first: `id`, and `text`, the place in one line | x | x | x |
| `session.force` · The messages that wait go to the model at its next step, before any command that waits, and nothing is stopped for them: the commands … | x | x | x |
| `session.force_stop` · The same, and the model's step is given up for them: only that step, and only while a message still waits | x | x | x |
| `session.fork` · Copies the conversation, all of it or up to before the message `at`. A `moved` event names the copy | x | x | x |
| `session.side_fork` · copies the conversation for a chat beside this one; the `moved` event has `how` `side` | x | x | x |
| `session.goal` · Works toward it until a check finds it met. Without `text`, gives the goal up | x | x | x |
| `session.gone` · The front end `to` is gone, and does nothing any more. Only the server says so. | x | x | x |
| `session.halt` · Stops a sub-agent, and those under it. | x | x | x |
| `session.intent` · What the user wants of the session. `pin`: the agent hears it once, has it put back word for word after a summary, and … | x | x | x |
| `session.kill` · Ends one command, in the background or not: `id` is that of the `tasks`, or of its `tool_start`. The turn goes on, and … | x | x | x |
| `session.later` · Does something once all that was said before it is done: the commands in `then`, or without any, `due` tells the client … | x | x | x |
| `session.leave` · Stops this client's events. A session nobody watches finishes its turn and is then closed | x | x | x |
| `session.list` · `sessions`, latest first: `id`, `cwd`, `title`, `model`, `used` and `created` (milliseconds of Unix time; `created` is … | x | x | x |
| `session.login` · Signs in to GitHub Copilot: a `device` event, then `signed_in` | x | x | x |
| `session.look` · Says that the user has the end of this session before their eyes, or no more. That makes it a read one. A turn that … | x | x | x |
| `session.losses` · `folders`: those that would go with them, and `losses`: what is in them and nowhere else | x | x | x |
| `session.mcp` · Asks for an `mcp` event: the MCP servers and how they are | x | x | x |
| `session.mcp_login` · Signs in to a server that wants it: a `device` event has the address | x | x | x |
| `session.mcp_switch` · Turns a server on or off for good, in every session, or with an empty `name` all of them. The settings `mcp_off` and … | x | x | x |
| `session.mode` · How it goes about a message | x | x | x |
| `session.model` · Changes the model. `:long` behind the `id` means its long context | x | x | x |
| `session.profile` · Goes on with this profile from the next message on: its prompt, its tools, and the model that it names. What was said stays | x | x | x |
| `session.models` · Asks for a `models` event: once as it is known, twice as it was and as it is, or only what is new | ~ | x | x |
| `session.open` · `session`, `joined`, and `intent` for one that has an intent | x | x | x |
| `session.follow` · This client gets the events `step` and `typing` of the session, or no longer. The answer has the steps so far | x | x |  |
| `session.steps` · What the agents did so far, in pages from the end, for playing it back | x | x |  |
| `session.pair` · This client gets the events `writing` and `wrote` of the session, or no longer. Nothing is sent or worked out for them … | x | x | x |
| `session.permissions` · What runs without asking | x | x | x |
| `session.plan` · Asks for a `plan` event: what going back would do to the files. `at` is a message, or `back` for the last rewind | x | x | x |
| `session.points` · Asks for a `points` event: the messages to go back to | x | x | x |
| `session.places` · Asks for a `places` event: the conversations that were left with a rewind. Only here | x | x | |
| `session.prompt` · Sends a message. While the model works, it reaches the model at its next step, or with `queue` once the turn is over. … | x | x | x |
| `session.quota` · Asks for a `quota` event: what the account has used | x | x | x |
| `session.remote_control` · ours alone: asks for a `remote_control` event, how the harness goes on with this session from a phone or a browser | x | x |  |
| `session.read_pill` · What a pill holds, answered by `pill_read` | x | x | x |
| `session.rename` · `title` | x | x | x |
| `session.reply` · Answers a `question` event | x | x | x |
| `session.report` · Gives whoever started a sub-agent what it said last. | x | x | x |
| `session.resume` · Goes on with a goal that is paused | x | x | x |
| `session.retry` · Goes on from where the model failed. A message that never reached the model is sent again, and nothing that was done is … | x | x | x |
| `session.rewind` · Goes back to before the message `at`. With `files`, the files become what the last plan for `at` said, but not those … | x | x | x |
| `session.rule` · Adds a rule, or takes one away | x | x | x |
| `session.rules` · Asks for a `rules` event | x | x | x |
| `session.run` · Sends the message that a command of `folder.info` stands for. `intent` in a chat of that kind starts the skill of that … | x | x | x |
| `session.say` · A message to the sub-agent that the call `agent` started: at its next step while it works, and otherwise it goes on … | x | x | x |
| `session.schedule` · Sends `text` every so many seconds, or once after them | x | x | x |
| `session.shell` · Runs a command for the user. With `share` the model gets it and its output with the next message | x | x | x |
| `session.stir` · The user is about to say something. A session that let go of its runtime gets it back now, so the message doesn't wait … | x | x | x |
| `session.take_back` · The same, and `taken_back` brings its text to the client that asked. Without `id` it is what the user said last | x | x | x |
| `session.uncompact` · Puts back what a pill holds, or the last one | x | x | x |
| `session.unqueue` · Takes away something that waits | x | x | x |
| `session.unschedule` · `id` | x | x | x |
| `session.usage` · Asks for a `spending` event: what this session used, part by part | x | x | x |
| `session.within` · What waits for a sub-agent that works is taken back, taken away or sent now: `command` is `Command.TakeBack` … | x | x | x |
| `session.start` · ours alone: starts a session that a chat on another machine wants here: `session`, `title` and `cwd` | x | x |  |
| `session.past` · ours alone: `text`, what was found or said in the chats here, for somebody on another machine | x | x |  |
| `session.tell` · ours alone: tells a session here what a chat on another machine wants of it: `session`, `title` and `cwd` | x | x |  |
| `session.started` · ours alone: what came of a start on another machine, which the client saw to | x | x |  |
| `session.wrap_up` · Has the agent say where things stand and stop, as when its credits are used up | x | x | x |
| `session.yolo` · The same with `all` or `ask`, for a front end that knows no more than that | x | x | x |
| `about.change` · What is kept about the session now, which `session.list` has as `about`. It is for people: the model gets none of it … | x | x | x |
| `pull.list` · The user's own pull requests that are open, `mine`, and those that wait for their review, `reviews`: each with `name` … | x | x | x |
| `pull.all`, `pull.page`, `pull.change`, `pull.merge`, `pull.unmerge`, `pull.publish`, `pull.tell` · ours alone: all pull requests with who has them, the page of one, and what is done with a local one | x | x |  |
| `pull.send`, `pull.context` · ours alone: a change from an agent elsewhere, and context piped into the box of the Ask chat | x | x |  |
| `pull.waiting` · ours alone: the pull requests of others that wait for the user, and why each does | x | x |  |
| `pull.mark` · ours alone: one of those was opened, put aside, taken back or added | x | x |  |
| `pull.talk` · ours alone: what others said about a pull request on GitHub, and its checks | x | x |  |
| `pull.file` · ours alone: one file of a repository at a commit, without a checkout | x | x |  |
| `pull.code` · ours alone: all files of one on GitHub, once somebody wants them | x | x |  |
| `pull.look` · `pull`: the pull request that the session was opened for, as it is on GitHub now. `newer` is how many commits its … | x | x | x |
| `pull.post` · Puts a comment on the whole on GitHub, a review with comments on lines, or both, and gives its `url`. Nothing else here … | x | x | x |
| `pull.read` · A pull request on GitHub, read with the sign-in that `gh` has: `about`, `title`, `head`, `diff`, the description as … | x | x | x |
| `pull.update` · The same, once the checkout has all that is new. It fails where that would lose something: changes that aren't … | x | x | x |
| `review.diff` · `diff`: all that a checkout changed since its branch left the main one, with what isn't committed and new files; the … | x | x | x |
| `review.list` · `checkouts`: the Git checkout that the folder is in, or those up to three folders below it | x | x | x |
| `review.read` · The same for a change that the session's agent sent for review, which is an attachment in `about`, of the `kind` … | x | x | x |
| `code.names` · Where names in the code of a checkout are defined. `get` is `names`, for the names in the files `paths` with their … | x | x | x |
| `notes.change` · The same. They are kept with the session, and nobody but its clients sees them until they are sent. A text that begins … | x | x | x |
| `notes.list` · `threads`: the comments on lines of the changes, each where its line is now. A thread has `id`, `root` (its checkout … | x | x | x |
| `notes.send` · The same. The agent gets one message with all that wasn't sent yet, at its next step if it works. What it answers comes … | x | x | x |
| `notes.stop` · ours alone: stops a live read-only answer on a comment thread | x | x |  |
| `shell.close` · Ends it with all that runs in it. Without that it goes on, with no client and through a new server; in the Rust app it ends once no client has it open | x | x | x |
| `shell.got` · Says how much of it was taken in. A program that writes faster waits for it, for two seconds at most | x | x | x |
| `shell.list` · `shells`: `id`, `session`, `cwd`, `runs`, the program in front if it isn't the shell, and, ours alone, `what` | x | x | x |
| `shell.open` · `id`: a shell of the user's own on a terminal of its own. No session and no model hears of it. Ours alone: `run`, `what` and `vars`, for a command in place of a shell | x | x | x |
| `shell.size` · `shell`, `cols`, `rows` | x | x | x |
| `shell.watch` · Gets what it wrote so far (1 MB at most) and what it writes | x | x | x |
| `shell.write` · `shell`, `data` in Base64 | x | x | x |
| A wrong method, bad parameters, a line that isn't JSON · the errors in the words of the Rust app | x | x | x |
| The version and the build · a front end that is newer than the server has it replaced | x | x | x |

## The server: events

| Event | P | T | C |
|---|---|---|---|
| `piped` · ours alone: context for the box of the Ask chat | x |  |  |
| `pane_show` · ours alone: asks the desktop app to show a Markdown file, diff, image, or file in a tab beside `Now` in the Chief of Staff pane | x |  |  |
| `cos_answer` · ours alone: streams a user-only `@cos` answer without entering the agent's session history | x |  |  |
| `ready` · A session is open. `resumed` says its earlier messages come before this. | x | x | x |
| `user` · A message was sent, by any client | x | x | x |
| `delta` · A piece of the answer being written, and of the model's reasoning. | x | x | x |
| `thinking` · Pieces of the answer and of the model's reasoning | x | x | x |
| `answer` · The whole message the pieces made. | x | x | x |
| `tool_start` · A tool call; for `bash`, `args` is the command. The tool `!` is the user's own command | x | x | x |
| `tool_output` · A piece of its output | x | x | x |
| `tool_end` · Its result, whole, in place of the pieces | x | x | x |
| `given` · ours alone: `id` `text`. What the model got of a long output in place of all of it | x | x |  |
| `altered` · ours alone: `id` `root` `files` `more` `diff` `cut`. What a command did to the project's files, after its end | x | x |  |
| `permission` · The turn waits for a `Command.Answer` with this id. `call` is the tool call it is about, `why` says why it is asked … | x | x | x |
| `settled` · That question is answered, perhaps by another client | x | x | x |
| `question` · The model asks the user something, or an MCP server does, and the turn waits for a `Command.Reply`. | x | x | x |
| `answered` · That question is answered | x | x | x |
| `usage` · `context` of `limit` tokens are in use, and at `compact_at` the conversation is summarized. The rest are totals of this … | x | x | x |
| `spent` · What was used since the message `turn` of the user's, until the next one. It may come again, since work in the … | x | x | x |
| `spending` · An answer to `Command.Usage`. | x | x | x |
| `quota` · An answer to `Command.Quota`. | x | x | x |
| `remote_control` · ours alone: an answer to `Command.RemoteControl`. | x | x |  |
| `busy` · The model's turn begins and ends | x | x | x |
| `idle` · The turn is over. | x | x | x |
| `queue` · All that waits, in the order in which it is done. `held`: after a stop or a failure it stays until the user says … | x | x | x |
| `taken_back` · What `to` took back, for its message box. Without a text it was too late: the model has it. | x | x | x |
| `unsaid` · The model never answered this message, which was taken back just as it went in: the conversation is as if it hadn't … | x | x | x |
| `due` · All that was said before this slash command of `to` is done, so it does it now, and says so with `Command.Done`. | x | x | x |
| `title` · `text` | x | x | x |
| `models` · Those that the account has, or why they can't be had. With `more` it is what was known before | x | x | x |
| `model_changed` · With `waited` it was asked for a while ago. | x | x | x |
| `mode` · Either has changed | x | x | x |
| `rules` · The rules in force | x | x | x |
| `goal` · The goal, how many turns it took so far, and what the last check found. | x | x | x |
| `intent` · What the user wants of the session, in their words, and one that isn't pinned yet. | x | x | x |
| `landed` · Why it goes on no further: autopilot is `done`, `blocked`, at its `limit` or `failed`, or the `credits` are used up … | x | x | x |
| `aside` · An answer to `Command.Btw`. | x | x | x |
| `schedules` · `list` of `id`, `text`, `seconds`, `once`, `due` (milliseconds from now) | x | x | x |
| `tasks` · The commands and sub-agents in the background | x | x | x |
| `mcp` · Also comes unasked, when the user turned some on or off elsewhere and the session has them running | x | x | x |
| `context_edited` · The model edited its own context. | x | x | x |
| `compacting` · The conversation is being summarized | x | x | x |
| `compacted` · The runtime summarized by itself, because a single step ran far past the limit | x | x | x |
| `pill` · A part of the conversation was put aside: `text` stands for it, after a line that says where it is. What was there is … | x | x | x |
| `draft` · A summary to look over before it stands for anything. | x | x | x |
| `pill_read` · What a pill holds, as it happened. | x | x | x |
| `pill_gone` · What a pill held is back in its place. | x | x | x |
| `checkpoints` · The summaries of all that was compacted, the oldest first. | x | x | x |
| `context` · The profile is the one that the session keeps | x | x | x |
| `pull` · The pull request that the session is about, and what is new there. | x | x | x |
| `step` · What an agent does to a file, or the command that it runs, with the reason and the change. Only to who follows | x | x |  |
| `typing` · An edit as it is written, some letters at a time. Only to who follows | x | x |  |
| `writing` · The model writes the arguments of a call that isn't made yet: the next `piece` of their JSON. Like `Event.Wrote` it … | x | x | x |
| `wrote` · Files that a command changed, by their paths from `root`. | x | x | x |
| `shell_output` · What a shell of the user's own wrote, in Base64, up to the byte `at` of all it ever wrote. With `anew` it doesn't go on … | x | x | x |
| `shell_ended` · The shell is over. | x | x | x |
| `past` · All that was said in a session before it was opened, as the server gets it. Clients get the last of it, each by itself. | ~ | x |  |
| `earlier` · To a client that asks for pages: what it has of the past goes, and what follows takes its place, with `before` things before that. | ~ | x |  |
| `changed` · Files that a turn changed. | x | x | x |
| `diff` · Those changes as Git writes them | x | x | x |
| `points` · The user's messages, oldest first. `back` says what of the last rewind can be taken back: `talk`, `files`, `both` or … | x | x | x |
| `places` · The conversations that were left with a rewind, or for another one of them, the last one at the end. Only here | x | x | |
| `plan` · What a rewind would do to the files. `left` can't be put back; `why` says why there is nothing. | x | x | x |
| `moved` · The conversation goes on in the session `to`. `how` is `fork`, `rewind`, `back` or `side`, and `text` the message a rewind went … | x | x | x |
| `device` · Sign in by entering `code` at `url`. Without a code, opening `url` is enough. | x | x | x |
| `signed_in` · `login` | x | x | x |
| `note` · For the user to read | x | x | x |
| `error` · `way` is what helps, once the turn is over. | x | x | x |
| `sent` · The message before this was sent then, in milliseconds of Unix time. | x | x | x |
| `waits` · Only an older server on another machine says it: the message before this is for the sub-agent's turn at work, and the …; so no server of ours says it, and none of the Rust app's that is at hand | x | x | ~ |
| `heard` · The model reads the first of those messages now. Only an older server says it too | x | x | ~ |
| `uncompacted` · No summary is being written any more, and the conversation is as it was. | x | x | x |
| `again` · The model broke off and is asked again: what it had written of its answer is void. | x | x | x |
| `child` · The call `call` of the `agent` tool started the session `child`, which goes its own way. With `handed` it works for … | x | x | x |
| `agent` · More about the sub-agent that the call `call` of the `agent` tool started: a few words on what it is for, the named … | x | x | x |
| `told` · A message that the agent of another session sent, because its user asked for it. | x | x | x |
| `notes` · The comments on lines of the changes, all of them, whenever one of them is different. | x | x | x |
| `stopped` · The session is closed; nothing more comes. | x | x | x |
| `unheard` · These came too late for the session, which was ending. They go to whoever gave them, after `Event.Stopped`, and are for … | x | x | x |
| `sessions` · Something in the list of sessions is different now, of whichever session: one came or went, began or ended to work or … | x | x | x |
| `intents` · An intent or the inbox is different now. It comes to everybody who asked for them, with no session. | x | x | x |
| `pulls` · ours alone: something about pull requests is different | x | x |  |
| `reminds` · ours alone: an intent that waits for its user is due tomorrow, or was already | x | x |  |
| `storage` · ours alone: what is on the disk was measured again, or some of it is gone | x | x |  |
| `settings` · A setting was changed, here or in another window. It comes to the same people. | x | x | x |

## The server: what a change can be

| Change | P | T | C |
|---|---|---|---|
| `about.change: stand` | x | x | x |
| `about.change: pin` | x | x | x |
| `about.change: unread` · Marks it as unread, or as read. | x | x | x |
| `about.change: looked` · The review with this id was opened. | x | x | x |
| `about.change: dealt` · Its user is through with the review with this id, or isn't after all. | x | x | x |
| `about.change: tag` | x | x | x |
| `about.change: move` | x | x | x |
| `about.change: link` | x | x | x |
| `about.change: unlink` | x | x | x |
| `about.change: attach` | x | x | x |
| `about.change: detach` | x | x | x |
| `about.change: prompt` · Instructions for its agent alone, or none any more without a text. | x | x | x |
| `intents.change: title` | x | x | x |
| `intents.change: text` · Without any text it is a draft again. | x | x | x |
| `intents.change: ready` · An agent may begin. With `under`, all under it that have a page are ready as well. Ours asks only about an empty one, and takes `anyway`. | x | x | x |
| `intents.change: draft` | x | x | x |
| `intents.change: move` · Under another session, or to the top without `parent`; before another one there, or to the end. | x | x | x |
| `intents.change: agree` · Yes, it is done. | x | x | x |
| `intents.change: not_yet` · No, and what is missing. The agent goes on. | x | x | x |
| `intents.change: reopen` · One that was done is open again. | x | x | x |
| `intents.change: sign_off` · ours alone: its user signs off what it says, so an agent begins | x | x |  |
| `intents.change: undone` · ours alone: the yes to it is taken back | x | x |  |
| `intents.change: back` · ours alone: an earlier version of its page is the newest again | x | x |  |
| `intents.change: fold` · ours alone: a part of its page is folded away behind one line | x | x |  |
| `intents.change: unfold` · ours alone: it is in the text again | x | x |  |
| `intents.change: take` · ours alone: what its agent suggested goes into the page | x | x |  |
| `intents.change: leave` · ours alone: what its agent suggested doesn't | x | x |  |
| `intents.change: send_back` · ours alone: what an agent proposed isn't right yet, and why | x | x |  |
| `intents.change: land` · ours alone: it is done, and its pull requests land in their order | x | x |  |
| `intents.change: due` · ours alone: the day it is due, or none | x | x |  |
| `intents.change: after` · ours alone: it comes after another one beside it | x | x |  |
| `intents.change: chat` · ours alone: another session belongs to it, or no longer | x | x |  |
| `intents.change: unshow` · ours alone: takes away something that is shown | x | x |  |
| `intents.change: out` · ours alone: an ordinary session again | x | x |  |
| `intents.change: priority` · ours alone: sets ticket priority (`urgent`, `high`, `medium`, `low`, `none`) | x | x |  |
| `intents.change: harness` · ours alone: sets required harness and model for a ticket | x | x |  |
| `intents.change: machine` · ours alone: sets the machine that a ticket's agent runs on, or any | x | x |  |
| `intents.change: caps` · ours alone: sets per-ticket time and spend caps | x | x |  |
| `intents.change: labels` · ours alone: sets ticket labels | x | x |  |
| `intents.change: cancel` · ours alone: moves a ticket to `Canceled` | x | x |  |
| `intents.change: merge` · ours alone: marks a ticket `Merged` with optional merge commit | x | x |  |
| `intents.change: deploy` · ours alone: marks a ticket `Deployed` with optional release tag | x | x |  |
| `intents.change: state` · ours alone: transitions a ticket between allowed states (enforcing server-side actor rules) | x | x |  |
| `notes.change: add` | x | x | x |
| `notes.change: reply` | x | x | x |
| `notes.change: resolve` | x | x | x |
| `notes.change: remove` · Takes back what wasn't sent yet. | x | x | x |
| `notes.change: edit` · ours alone: edits one of the user's own comments in place | x | x |  |
| `notes.change: delete_comment` · ours alone: deletes one of the user's own comments | x | x |  |

## Screens in the terminal

Those that the golden files of the Rust app keep (`screens.txt`). A line is ported and tested once ours draws the same.

| Screen | P | T | C |
|---|---|---|---|
| a change to a file is asked about | x | x | x |
| a checkpoint | x | x | x |
| a compaction | x | x | x |
| a diff | x | x | x |
| a diff in a narrow window | x | x | x |
| a file that was read, opened | x | x | x |
| a form of a server, with a number that doesn't fit | x | x | x |
| a long command in a small window | x | x | x |
| a long message | x | x | x |
| a long paste in the message box | x | x | x |
| a message with a paste | x | x | x |
| a model with how hard it thinks and how much it holds | x | x | x |
| a paste that is looked at | x | x | x |
| a message that was just sent | x | x |  |
| a paste that is opened in the conversation | x | x | x |
| a permission | x | x | x |
| a permission, the second answer | x | x | x |
| a permission, with words for a no | x | x | x |
| a permission, with words for a yes | x | x | x |
| a question | x | x | x |
| a question, answered in own words | x | x | x |
| a refusal | x | x | x |
| a selection | x | x | x |
| a setting that is written | x | x | x |
| a sub-agent | x | x | x |
| a sub-agent of a sub-agent asks | x | x | x |
| a sub-agent that is done | x | x | x |
| a task | x | x | x |
| a task, gathered · ours alone | x | x |  |
| all sessions, those of this folder first | x | x | x |
| an error | x | x | x |
| autopilot with a goal | x | x | x |
| commands | x | x | x |
| context | x | x | x |
| files | x | x | x |
| files that were read and changed | x | x | x |
| found by what was said in it | x | x | x |
| messages wait for a sub-agent | x | x | x |
| messages wait for a sub-agent, narrow | x | x | x |
| messages, a command and a model wait | x | x | x |
| models | x | x | x |
| models that can't be had | x | x | x |
| new chat | x | x | x |
| no room for a question | x | x | x |
| nothing is new any more | x | x | x |
| only Copilot CLI's, by when they were used, one that can't be opened chosen | x | x | x |
| pictures in the message box | x | x | x |
| settings | x | x | x |
| settings, looked through | x | x | x |
| several questions, answered | x | x | x |
| several questions, back at the first | x | x | x |
| several questions, more than one picked | x | x | x |
| several questions, the first | x | x | x |
| the checkpoints of a session | x | x | x |
| the keys | x | x | x |
| usage | x | x | x |
| usage in a narrow window | x | x | x |
| vim's normal mode, and a status line of the user's own | x | x | x |
| what is new | x | x | x |
| what was done, folded | x | x | x |
| what was done, gathered · ours alone | x | x |  |
| a chat that needs you · the list | x | x | ~ |
| a draft · the tree | x | x | x |
| a draft that needs an intent · the tree | x | x | x |
| a new one · the tree | x | x | x |
| a new one with its chat · the tree | x | x | x |
| a permission that needs you · the list | x | x | ~ |
| a question that needs you · the list | x | x | ~ |
| a question in the tree · the tree | x | x | x |
| a tree without intents · the tree | x | x | x |
| an empty tree · the tree | x | x | x |
| an intent at work · the tree | x | x | x |
| an intent at work in a narrow window · the tree | x | x | x |
| editing an intent · the tree | x | x | x |
| long, wide and deep ones · the tree | x | x | x |
| looking for a session · the tree | x | x | x |
| says it's done · the tree | x | x | x |
| what needs you · the list | x | x | ~ |
| what needs you in a small window · the list | x | x | ~ |
| the tree · the tree | x | x | x |
| board question · ours alone, the intents alone | x | x |  |
| board review · ours alone, the intents alone | x | x |  |
| board sign off · ours alone, the intents alone | x | x |  |
| board narrow · ours alone, the intents alone | x | x |  |
| board chats · ours alone, the intents alone | x | x |  |
| page beside its chat · ours alone, the page of an intent | x | x |  |
| page in the view of intents · ours alone, the page of an intent | x | x |  |
| all that can be done · ours alone, the list | x | x |  |
| tree pulls · ours alone, the tree | x | x |  |
| tree pulls narrow · ours alone, the tree | x | x |  |
| reviews · ours alone, the reviews that wait | x | x |  |
| reviews narrow · ours alone | x | x |  |
| reviews at its narrowest · ours alone | x | x |  |
| reviews own · ours alone, the question before one's own is added | x | x |  |
| reviews none · ours alone | x | x |  |
| page suggestion · ours alone, the page of an intent | x | x |  |
| page history · ours alone, the page of an intent | x | x |  |
| page with its marks · ours alone, with what it points to, a fold and a comment | x | x |  |
| the tree in a small window · the tree | x | x | x |
| the tree with all its keys · the tree | x | x | x |
| what is known of an intent · the tree | x | x | x |
| shell mode · plain `!` shell mode chrome in the terminal | x | x | x |
| shell mode, kept from the model · plain `!!` shell mode chrome in the terminal | x | x | x |
| Beside the conversation: what the agent writes · from 110 columns on | x | x | x |
| Two sessions side by side: a chat beside the session | x | x | x |
| The status line · mode, permissions, context, credits, model, what is new; `status_command` in its place | x | x | x |
| The title of the window, notices by OSC 9, 99, 777 and `cmux notify`, tmux | x | x | x |
| Colors · of the terminal, dark, light, colorblind, 16, 256 and all, none | x | x | x |
| Pictures from the clipboard · `wl-paste`, `xclip`, `pbpaste`, over ssh. Only `wl-paste` and the way over ssh were tried, the first by a stand-in | x | ~ | ~ |
| Putting aside and coming back · Ctrl-Z, a signal, a closed terminal, another size | x | x | x |

## Pages and parts of the desktop app

| Part | P | T | C |
|---|---|---|---|
| The window · its size and place kept, the title, close and leave, one window for a second start | x | ~ |  |
| Chats at the left · the pages over them, the tickets that agents work on, the chats by last use, all of them with the agents' own, signs for new, at work and waiting | x | x | ~ |
| A machine · its chats in the list, away, waiting, a question of ssh | x | x | ~ |
| Undo of a step with an intent · in the menu Edit with its name, `Ctrl-Z` where the message box has nothing to take back, and a button over that box for a few seconds | x | x |  |
| The menu of a session · open, rename, tag, link, pin, unread, status, archive, delete, move to another machine, open in the GitHub Copilot app | x | x | ~ |
| The head of the conversation · the title, the folder with its menu, the intent's line, the pull request's line, what is new, the machine | x | x | ~ |
| The conversation · messages, answers in Markdown, code in colors, tables, tool calls folded and open, diffs, thoughts, notes, errors with what helps, pills, summaries, asides, what a turn took | x | x | ~ |
| Marking and copying · across blocks, two and three clicks, a diff as it stands, past the edge | x | x | ~ |
| The first line of what is open stays at the top | x | x | ~ |
| The message box · grows, pills, pictures, files dropped on it, the list of commands and files, the mode, the permissions, the model, send and stop | ~ | x | ~ |
| What waits · over the box: take back, take away, send now, held | x | x | ~ |
| A question about a command · the whole command, answers, for how long, words | x | x | ~ |
| A question of the agent, a form of a server · tabs, choices, words, decline, cancel | x | x | ~ |
| A new chat · the folder, the machine, the kind, `/` and what it can do | x | x | ~ |
| No runtime, no sign-in, a server that is away · what to do about it | x | x | ~ |
| The box over the window (Ctrl-K) · go to a chat, a review, a pull request, a command, a setting; what was said | x | x | ~ |
| The box for `Go` · Go to a chat, or paste the link of a pull request | x | x | ~ |
| The box for `Stand` · Status: Where this chat stands | x | x | ~ |
| The box for `Move` · Move to: Pick the chat that it goes under | x | x | ~ |
| The box for `Link` · Link to: Pick the chat to link to | x | x | ~ |
| The box for `Tag` · Tag: Pick a tag, or write a new one | x | x | ~ |
| The box for `Row` · Chat: Do something with this chat | x | x | ~ |
| The box for `Checkout` · All changes of: Pick the checkout whose changes to see | x | x | ~ |
| The box for `Rename` · Rename: Write the name it should have | x | x | ~ |
| The box for `Agents` · Sub-agents: Open one, to see what it does and talk to it | x | x | ~ |
| The box for `Add` · Add: Kept for you: the agent doesn't see it | x | x | ~ |
| The box for `Machines` · Machines: Their chats show in the tree, beside yours here | x | x | ~ |
| The box for `Machine` · Add a machine: It is reached with your own ssh | x | x | ~ |
| The box for `OfMachine` · Machine: Do something with this machine | x | x | ~ |
| The box for `Folder` · Work in: Pick the folder that this chat works in | x | x | ~ |
| The box for `Place` · Folder: Where this chat works | x | x | ~ |
| The box for `New` · New chat on: Pick where the chat runs | x | x | ~ |
| The box for `Attach` · Attach: Paste a link, like a pull request | x | x | ~ |
| The panel at the right · title, status, tags, links, attachments, pull requests, reviews, sub-agents, chats, files, usage; Add, folding its parts | x | x | ~ |
| The archive · search, only one group, bring back, delete | x | x | ~ |
| The settings · see above; Left, Right and Enter on a line, a list of models | x | x | ~ |
| A chat beside the conversation · side and intent chats, sub-agents one after the other, their model, earlier ones, giving an answer over | x | x | ~ |
| An intent · title, words, ready, draft, start, stop, steps, attachments, instructions for its agent, history | x | x | ~ |
| Make Intent · ours alone: the button, the card over the message box, its day and place, edit, keep as draft, start | x | x |  |
| The page of an intent · ours alone: beside its chat, large, and beside the tree; facts, Markdown, ticking, a passage at a time, all of it, one that somebody else changed too | x | x |  |
| What an agent suggests · ours alone: in its place on the page, take or leave, the line in the chat | x | x |  |
| The history of a page · ours alone: the list, what changed, as it was, bring back | x | x |  |
| An intent that is being worked out · split beside its chat, by hand, pin, unpin, clear | x | x | ~ |
| The tickets and Run · how many at once, paused and why | x | x | ~ |
| What needs you, on top of the list and on a card over the message box, in the Rust app an inbox · questions, permissions, reviews, done, stopped, failed; an answer there, the next one | x | x | ~ |
| What a turn changed · one or two columns, files, folding | x | x | ~ |
| All that a chat changed | x | x | ~ |
| All changes of a checkout · with the choice of one where there are several | x | x | ~ |
| A review · title, description, commits, files changed, comments in threads, `@ask`, Done with it, the editor of the whole file with its tree | x | x | ~ |
| A pull request · the same, with what is new, update, posting comments | x | x | ~ |
| The page of a pull request · ours alone: one that no chat has and that isn't checked out, on this machine or on GitHub; one bar with the way back, the switch between GitHub, VS Code and ycode, Ask, Send Feedback, Publish, Merge and a menu with the rest | x | x |  |
| A pull request in a line · ours alone, the same on the page of its intent, among the reviews and in the details, with what it stands on and what stands on it | x | x |  |
| What is asked before one is merged, published or closed · ours alone: all that goes, word for word, the files that conflict, and what becomes of those above it | x | x |  |
| Those that stand on one · ours alone, the card at its chat: Tell Them Now or Leave Them; archiving and deleting a chat ask about its open ones | x | x |  |
| Comments · write, answer, resolve, take away, unsent, send all, kept as drafts | x | x | ~ |
| Definitions · where a name is defined, its uses, the peek, back | x | x | ~ |
| What the agent writes · a file at a time, follow, code in colors | x | x | ~ |
| The terminal below · several, in tabs, their titles, colors, scrolling, copying, the size | x | x | ~ |
| The list of commands and keys (`/help`) | x | x | ~ |
| Narrow and low windows · one thing at a time from 360 points on | x | x | ~ |
| Light and dark, with the system | x | ~ | ~ |
| Notices of the system | x | ~ |  |
| Drafts · of messages, comments and intents are there the next time | x | x |  |
| Speed · a long chat, a long answer, many chats, a large diff, a huge paste, nothing drawn while nothing moves | x | ~ |  |
| The changes beside the chat · ours alone, in small and in the look used last; the whole page at the same place, and back | x | x |  |
| One thing at the right of the chat · ours alone, with one head: changes, a second chat, what the agent writes, the page of an intent, details | x | x |  |
| The lines between the parts · ours alone, dragged, kept for each kind of part on this computer; two presses bring the usual width back | x | x |  |
| Steps on one line, and the card with what a turn changed · ours alone, in both front ends | x | x |  |

## What the agent can do

| What | P | T | C |
|---|---|---|---|
| The tool `bash` · time limits, output that is cut and kept in a file, background, ending all that it started | x | x | ~ |
| The tool `agent` · a sub-agent, a named one, another model, in the background; a message to another session | x | x | ~ |
| The tool `ask` · one question or several, choices, words | x | x | ~ |
| The tool `mcp` · one for all MCP servers, with a line for each; its tools looked up when they are needed, or each listed as it is | x | x | x |
| MCP servers · each in a session of its own, started when it is used, with the session (`runs`), or shared by all in a folder; stopped, called off, turned off, started again when it died | x | x | x |
| MCP servers on the web · a sign-in, one that ran out, a key that is refused, an address where nobody answers | x | x | x |
| MCP servers of sub-agents · those of their session, by its rules; only those that an agent's file names | x | x | x |
| The tools `read`, `edit`, `write` · for every model | x | x | ~ |
| The tool `progress` · steps, a link, later, done: in a session with an intent | x | x |  |
| Tools of one's own · a JSON file with a command, `$arg_NAME`, a time limit | x | ~ | ~ |
| Built-in tools of the runtime · such as `web_fetch`, `grep` | x | ~ | ~ |
| Pictures · sent with a message, named in output as `image:PATH`, made smaller | x | x | ~ |
| The prompt · built from the profile, the folder, skills, instructions, tools; what differs from session to session last | x | x | x |
| Profiles · full, lean, side, intent, ask, by the model | x | x | x |
| Instructions · `AGENTS.md`, `CLAUDE.md`, `copilot-instructions.md`, `@FILE`, `.github/instructions`, `.claude/rules`, long ones cut | x | x | ~ |
| Skills, commands, named agents, hooks, MCP servers, plugins · from all the folders of the README, with what goes first | x | x | ~ |
| Skills after a slash anywhere in a message · each that is named is read | x | x | x |
| Plugins and skills of Claude Code and Copilot CLI | x | x |  |
| Marketplaces · `NAME@OWNER/REPO` | x | x |  |
| Trust · what a project brings waits for it, and what changed is named; a hook's script however the hook names it | x | x | x |
| Hooks and the user's rules · one that says to ask is heard whatever the rules let run, and one that lets a call run lifts no rule | x | x | x |
| The setup of Copilot CLI, Claude Code and Antigravity · servers, plugins, hooks, rules, instructions and what new sessions begin with, after a yes; ours, from the `use-config` branch of the Rust app, which was never released, so there is nothing to compare | x | x |  |
| MCP servers of Copilot CLI · none of them starts, however its files are written | ~ | x |  |
| The end of a conversation from the runtime's file · before there is a runtime | x | x | x |
| What only reads · commands, pipes, loops, Git, gh, find, sed, searches | x | x | x |
| What only changes files of the project | x | x | x |
| Keys and passwords · places, files, searches that would show them | x | x | x |
| Rules · allow, ask, deny; for a session, a project, everywhere; suggested ones | x | x | x |
| Dangerous commands · asked about whatever is allowed | x | x | x |
| Auto-approve · a second model judges | x | x | ~ |
| The sandbox · bubblewrap and `sandbox-exec` | x | x |  |
| Chat, plan, autopilot · with `plan_model`, the plan carried out in either | x | x | ~ |
| Goals · checked after each turn, paused, resumed, limits | x | x | ~ |
| Credit limit · with all sub-agents, wrapping up, stopping those that go on | x | x | ~ |
| Steering and what waits · for the next step, for the end of the turn, held, taken back, sent now | x | x | x |
| What the user stopped of an answer · kept, told to the agent with the next message, there when the session is opened again | x | x | x |
| What waited when a server ended at work · goes by itself, once | x | x | x |
| Trying again · after a failure, with the ways that help | x | x | ~ |
| Compaction · by itself, by hand, with one's words, a part, a draft, pills, checkpoints, putting back | x | x | x |
| Context that the model edits · the conversation as a file, written before commands and the tools for files, with a meter after both | x | x | x |
| Keeping the cache warm · `cache.toml`, times by model, the point where it isn't worth it any more, a command in the background only for a while, copies that a killed server left | x | x | x |
| Usage and credits · by turn, model, sub-agent, side chat; untold ones | x | x | x |
| Sessions · new, resume, continue, rename, close, detach, archive, delete with what would be lost | x | ~ |  |
| Sessions of Copilot CLI · listed, searched, gone on with in a copy; ours kept out of its list | x | x | x |
| Rewind, undo, fork, diff · the conversation, the files, both; taking a rewind back; `mine`; a fork of a session that is at work | x | ~ | ~ |
| Copies of files · before each message, shared by sessions, limits, cleaned up | x | x | ~ |
| Worktrees and spaces · `.worktreeinclude`, folders of their own, what is lost with them | x | x |  |
| Many sessions on one runtime · up to 16, worn out, hurt, resting and waking | x | x | ~ |
| A runtime that dies · is replaced, and the turn goes on | x | x | x |
| Sub-agents · six at once, three levels, `agent_depth`, talk to them, stop them, go on with them as sessions | x | x | ~ |
| Intents worked on by agents · run, at once, order, steps, later, three kills, pauses by itself | x | ~ |  |
| What needs you | x | ~ |  |
| Messages between sessions · asked about, never the user's word | x | ~ |  |
| Side chats, intent chats · what they know, what they may | x | ~ |  |
| Reviews · with `rb` and without, sections, threads, answers, drafts, what was kept | x | ~ |  |
| Pull requests · read, checked out, what is new, update, post | x | ~ |  |
| Names in code · definitions and uses in Rust, Go, Python, TypeScript, JavaScript; by `rb` or by name in others | x | x | ~ |
| What the agent writes, as it writes it | x | ~ |  |
| Shells of the user's own · on a terminal, watched, slowed down, closed | x |  |  |
| Scheduled messages | x | x | ~ |
| Searching other sessions · words, phrases, places, folders, days | x | x | x |
| Export to Markdown | x | x |  |
| Moving a session · look, room, pack, send, place, leave, settle, drop, back; a cut wire; what is asked | x | x | x |
| Another machine over ssh · starts its server there, puts the program and the runtime there, a cut wire loses nothing, questions of ssh | x | ~ |  |
| Several machines in one window | x | ~ |  |
| Sign-in · what is there already, a code, another account | x | ~ |  |
| Notifications · away, always, off; done, question, error; by a command | x | x |  |
| Installing the runtime · from npm, with curl, a check of what came | x |  |  |
| One server for all windows · started when it is needed, ended when nobody needs it, replaced by a newer one | x | ~ |  |
| Nothing is sent about the user anywhere | x |  |  |

## Around the program

| What | P | T | C |
|---|---|---|---|
| The skills `intent`, `lay-out`, `search-sessions`, `send-review` | x | x |  |
| The profiles `ask`, `full`, `intent`, `lean`, `side` | x | x |  |
| Docs · README, commands, intents, performance, profiles, rpc, parity |  |  |  |
| Releases · archives for Linux and macOS, static on Linux |  |  |  |
| Homebrew · the formula and the cask |  |  |  |
| Third-party notices | ~ |  |  |
| Measuring · `speed`, `many`, the benchmarks of the terminal and the desktop app | ~ |  |  |
