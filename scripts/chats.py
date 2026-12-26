#!/usr/bin/env python3
"""Makes up whole conversations (turns with tools and questions, lists that are picked from, slash
commands, pastes, a line that breaks) and has both apps go through them, as `views.py` does, whose
head says how the two programs are built.

    scripts/chats.py build/views-rust build/views [SEED [SCRIPTS]]
"""

import random

import views

R = random.Random()

# The slash commands: those that take nothing, and the others with what is put after them.
ALONE = """
agent allow-all allowed-tools approvals autocompact background bashes bg branch checkpoint child commands compress config continue cost credits cwd
diagnose env exit footer history instructions jobs keybindings keys kind loop machines memory models name nope notifications output-style plugin
pr-comments profiles prompt pull q reasoning remote reset reset-allowed-tools sandbox schedule search sessions share shortcuts signin stats statusline
subagents theme title todo todos tokens unarchive version
""".split()
WITH = {
    "add-dir": ["", "/nowhere", "/x", "cart"],
    "after": ["", "cart"],
    "agents": ["", "bug", "cart", "no"],
    "allow": ["", "all", "cart", "npm test"],
    "app": ["", "Fix it & go", "cart"],
    "archive": ["", "cart"],
    "archived": ["", "cart"],
    "ask": ["", "bash(", "cart"],
    "autopilot": ["", "cart", "do it"],
    "btw": ["", "cart", "what is this?", "why?"],
    "cd": ["", "..", "cart", "~/x"],
    "clear": ["", "and then", "say it anew"],
    "compact": ["", "cart", "show", "the numbers", "with They counted to two.", "with it"],
    "context": ["", "cart"],
    "copy": ["", "2", "cart", "code", "command", "output", "that"],
    "delete": ["", "cart"],
    "deny": ["", "cart"],
    "detach": ["", "cart"],
    "diff": ["", "cart"],
    "doctor": ["", "cart"],
    "effort": ["", "cart", "high", "none"],
    "every": ["", "10m look", "cart", "look"],
    "export": ["", "cart", "x.md"],
    "find": ["", "cart", "numbers", "zebra"],
    "fork": ["", "cart"],
    "go": ["", "-", "cart", "zebra"],
    "goal": ["", "all green", "cart", "intent", "off", "resume"],
    "help": ["", "cart"],
    "inbox": ["", "cart"],
    "init": ["", "cart"],
    "intent": ["", "and brief", "cart", "pin", "pin What: a", "pin What: a shop"],
    "intents": ["", "Take coupon codes", "cart"],
    "kinds": ["", "add ask of side", "ask", "cart", "nobody", "side effort", "side effort default", "side effort low", "side tools"],
    "kit:tidy": ["x"],
    "links": ["", "cart"],
    "login": ["", "cart"],
    "machine": ["", "cart", "me@box"],
    "mcp": ["", "cart", "frobnicate it", "off"],
    "mode": ["", "cart", "chat", "plan", "x"],
    "model": ["", "a b c", "cart", "other high", "scripted default"],
    "move": ["", "box", "cart", "stop"],
    "new": ["", "cart", "fix it"],
    "own": ["it"],
    "pair": ["", "cart"],
    "permissions": ["", "ask", "cart", "edits", "x"],
    "plan": ["", "cart", "do it", "look at it"],
    "plugins": ["", "add", "add /nowhere", "cart", "disable kit", "frobnicate it", "kit", "marketplace add ../market", "on", "on kit", "remove extra", "update"],
    "pr": ["", "cart", "nonsense", "update"],
    "profile": ["", "cart", "none", "terse"],
    "queue": ["", "cart"],
    "quit": ["", "cart"],
    "rename": ["", "A name", "Cart", "cart"],
    "resume": ["", "cart", "second", "zebra"],
    "retry": ["", "cart"],
    "review": ["", "cart", "the cart", "the last commit"],
    "reviews": ["", "cart"],
    "rewind": ["", "cart"],
    "schedules": ["", "cart"],
    "session": ["", "cart", "checkpoints", "coupon"],
    "settings": ["", "cart", "compact_at 60%", "compact_at much", "nothing 1", "sandbox", "theme"],
    "ship": ["it"],
    "side": ["", "cart", "new hm", "what"],
    "skills": ["", "cart", "off nothing", "on tidy", "tidy"],
    "status": ["", "cart"],
    "sub": ["", "cart", "go", "second"],
    "tasks": ["", "cart"],
    "tidy": ["", "the shelf", "up"],
    "trust": ["", "cart"],
    "uncompact": ["", "cart"],
    "undo": ["", "cart"],
    "unread": ["", "cart"],
    "usage": ["", "cart"],
    "usr/bin": ["is"],
    "vim": ["", "plain"],
    "yolo": ["", "cart", "off"],
}
COMMANDS = ["/" + a for a in ALONE] + [f"/{a} {b}".strip() for a, all in WITH.items() for b in all]

WORDS = [
    "cart",
    "fix",
    "the shop",
    "look at `cart.rs`",
    "é ünd 日本",
    "make it\nquick",
    "**bold** words",
    "</pasted>",
    "a/b.rs",
    "why?",
    "[Pasted 3 lines]",
    "tidy up",
    "\t tab",
    "x" * 130,
    "@side hm",
    "1",
    "yes",
    "no",
    "#3",
    "one\n\ntwo\n```rust\nfn a() {}\n```\nend",
    "~/shop",
    "\x1b[31mred",
]


def word():
    return R.choice(WORDS)


def text():
    return " ".join(word() for _ in range(R.choice([1, 1, 1, 2, 3])))


IDS = ["c1", "c2", "c3", "c4", "c5"]
QS = ["q1", "q2", "q3", "q4"]
TOOLS = ["bash", "bash", "read", "read", "read", "edit", "write", "agent", "agent", "ask", "!", "grep", "glob", "progress", "mcp__db__ask", "db/query", "session"]


def args(t):
    return {
        "bash": R.choice(["make", "ls -la", "git status", "cat a.rs | head\nls", "touch x"]),
        "read": R.choice(["/home/me/shop/a.rs", "/home/me/shop/b.rs, lines 3-9", "/etc/x"]),
        "edit": "/home/me/shop/a.rs",
        "write": "/home/me/shop/new.rs",
        "agent": R.choice(["look into the cart", "find\nbugs"]),
        "ask": "Which?",
    }.get(t, text())


def output(t):
    if t == "agent" and R.random() < 0.5:
        return R.choice(
            [
                "at work as agent-1; you are told when it is done",
                "[at work as agent-2]",
                "agent done, 0 commands",
                "Found it.\n[2 commands; 1k tokens]",
                'Started the session "Cart" (s9). It works on it.',
                'Told the session "Cart" (s9). It hears.',
            ]
        )
    if t in ("edit", "write"):
        return R.choice(["@@ -1,2 +1,2 @@\n-a\n+b\n c", "ok"])
    if t == "ask":
        return R.choice(["The user answered: red", "The user doesn't want to say", "The user cancelled it"])
    return R.choice(["one\ntwo\nexit 0", "exit 0", "exit 1", "", "boom\nexit 2 · 0.3s", "diff --git a/x b/x\n@@ -1 +1 @@\n-a\n+b\nexit 0"])


MODELS = [
    {"id": "m1", "name": "", "efforts": []},
    {"id": "m2", "name": "Two", "efforts": ["low", "medium", "high"], "context": 200000, "long": 1000000, "long_in": "2x", "long_out": "1.5x", "cost": "1x"},
    {"id": "m3", "name": "Three", "off": True},
    {"id": "claude-x", "name": "Claude X", "efforts": ["low", "high"], "effort": "high", "context": 128000},
]


def model(m):
    b = {"id": "", "name": "", "context": 0, "efforts": [], "effort": "", "cost": "", "off": False, "long": 0, "long_in": "", "long_out": ""}
    b.update(m)
    return b


def mode():
    return R.choice(["chat", "plan", "autopilot"])


def perm():
    return R.choice(["ask", "ask", "edits", "auto", "all", "never"])


def tally():
    r = R.choice([0, 1, 3])
    return {"requests": r, "input": r * 1234, "output": r * 77, "nano": r * R.choice([0, 5, 123456789]), "untold": R.choice([0, 0, min(r, 1)])}


def files():
    return [
        {"path": R.choice(["a.rs", "b/c.rs", "é.md"]), "kind": R.choice(["changed", "added", "removed"]), "add": R.randint(0, 9), "del": R.randint(0, 9), "mine": R.random() < 0.3}
        for _ in range(R.randint(0, 3))
    ]


def queued():
    out = []
    for i in range(R.randint(0, 3)):
        k = R.choice(["message", "step", "command", "model"])
        if k == "model":
            m = R.choice(["m1", "m2"])
            e = R.choice(["", "high"])
            what = {"is": "model", "model": m, "effort": e}
            t = f"/model {m} {e}".strip()
        else:
            what = {"is": k}
            t = R.choice(["/clear", "/rewind", "/undo", "/compact it", "/retry"]) if k == "command" else text()
        out.append({"id": R.randint(1, 6), "text": t, "what": what, "comes": R.random() < 0.15})
    return out


def field():
    k = R.choice(["text", "text", "several", "yes_no", "number", "whole"])
    f = {"key": R.choice("abcde"), "title": R.choice(["Colour", "Size", "How many"]), "kind": k, "own": R.random() < 0.5, "must": R.random() < 0.3}
    if k in ("text", "several", "yes_no") and R.random() < 0.8:
        f["choices"] = [
            {"label": l, "about": R.choice(["", "well"]), **({"value": l.lower() + "!"} if R.random() < 0.2 else {})}
            for l in R.sample(["Red", "Blue", "1", "2", "Green"], R.randint(1, 4))
        ]
    if R.random() < 0.4:
        f["preset"] = R.sample(["Red", "Blue", "4", "own words", "1"], R.randint(1, 2))
    if k in ("number", "whole") and R.random() < 0.7:
        if R.random() < 0.8:
            f["least"] = R.choice([1, 0, -3, 0.5])
        if R.random() < 0.8:
            f["most"] = R.choice([5, 10, 2.5, 1000000])
    if k == "text" and R.random() < 0.3:
        f["format"] = R.choice(["email", "uri", "date", "date-time"])
    return f


def question():
    q = {"id": R.choice(QS), "text": R.choice(["Which colour?", "", text()]), "choices": []}
    if R.random() < 0.5:
        q["choices"] = [{"label": l, "about": R.choice(["", "fine"])} for l in R.sample(["Red", "Blue", "3", "No"], R.randint(0, 3))]
    else:
        q["fields"] = [field() for _ in range(R.randint(1, 3))]
    if R.random() < 0.2:
        q["server"] = "db"
    return {"event": "question", **q}


def permission():
    t = R.choice(["bash", "bash", "edit", "write", "read", "sign-in", "db/query", "web(x)"])
    ed = R.random() < 0.3
    return {
        "event": "permission",
        "id": R.choice(QS),
        "call": R.choice(IDS),
        "tool": t,
        "detail": R.choice(["make", "", "rm x"]),
        "why": R.choice(["", "it writes"]),
        "suggest": R.choice([[], ["bash(make:*)"], ["bash(make:*)", "bash(cp a b)"], ["edits"], ["db/query"], ["edit(src/**)"]]),
        "edits": ed,
    }


def events_past():
    return [
        {"event": "user", "text": text()},
        {"event": "answer", "text": text()},
        {"event": "tool_start", "id": "p1", "tool": "read", "args": "a.rs"},
        {"event": "tool_end", "id": "p1", "ok": True, "output": "x", "ms": 3},
    ][: R.randint(0, 4)]


NOTES = [
    "[Comments on the changes: 1]\nDo what each one asks for. Then answer each by itself, beginning with its number:\n[#3] what you did or found\n\n\n#3 /home/me/shop/a.rs:4\n> let x = `1`;\n\nWhy so?\n",
    "[Comments on the changes: 2]\n\n#3 /home/me/shop/a.rs:4 (removed)\n> let x = 1;\n\nWhy?\n> quoted\n\n#4 the whole change\n> \n\nBetter\n",
]


def session():
    return R.choice(
        [
            {"id": "s2", "title": "Cart", "cwd": "/home/me/shop", "ago": 5000},
            {"id": "s3", "title": "", "cwd": "/home/me/other", "ago": 90000000, "how": "handed", "from": "s1"},
            {"id": "abcdef1234567", "title": "Pay é", "cwd": "/x", "ago": 7200000, "kept_by": "Copilot CLI", "used": 1700000000000, "created": 1600000000000},
            {"id": "s4", "title": "On box", "cwd": "/w", "host": "me@box", "ago": 60000, "working": True, "near": 1},
            {"id": "s5", "title": "Side", "how": "side", "model": "m2", "ago": 9},
            {"id": "s6", "title": "Two", "how": "side", "model": "m1", "ago": 99, "working": True},
            {"id": "s7", "title": "I", "how": "intent", "ago": 9},
            {"id": "s8", "title": "R", "how": "rewind", "at": "go on", "ago": 9, "about": {"unread": 2}},
            {"id": "s1", "title": "me", "how": "side"},
            {"id": "s10", "title": "Gone", "cant": "Its program is missing.", "ago": 5},
        ]
    )


def sessions():
    seen = []
    out = []
    for _ in range(R.randint(0, 7)):
        s = session()
        if s["id"] not in seen:
            seen.append(s["id"])
            out.append(s)
    return {"sessions": out}


def folder():
    return R.choice(
        [
            {"trusted": True},
            {
                "trusted": True,
                "cwd": "/home/me/shop",
                "root": "/home/me/shop",
                "skills": [
                    {"name": "tidy", "description": "Tidies up the shop", "path": "/s/tidy/SKILL.md"},
                    {"name": "intent", "path": "/s/i", "description": "x"},
                    {"name": "own", "description": "Of cheaphand"},
                ],
                "commands": [{"name": "ship", "description": "Ship it"}, {"name": "notifications"}],
                "agents": [{"name": "bug", "description": "Finds bugs"}],
                "profiles": [{"name": "terse", "description": "Says little", "path": "/home/me/p.md"}],
            },
            {"trusted": False, "has_files": True},
            {"trusted": True, "space": True, "kinds": [{"name": "side", "description": "s"}, {"name": "ask", "description": "Asks"}]},
        ]
    )


def setting(k, v):
    return {"key": k, "kind": "text", "value": v, "default": "", "set": v != "", "choices": [], "about": "about " + k}


def settings():
    return {
        "path": "/home/me/.cheaphand/config.json",
        "settings": [
            setting("model", R.choice(["", "m2"])),
            setting("details", R.choice(["", "", "some", "all"])),
            setting("notify", R.choice(["away", "always", "off"])),
            setting("notify_on", R.choice(["done, question, error", "error"])),
            setting("show_credits", R.choice(["", "false"])),
            setting("paste_pill", R.choice(["", "2", "0"])),
            setting("permissions", R.choice(["ask", "auto"])),
            setting("side_model", R.choice(["", "m2 high"])),
            setting("theme", "dark"),
            setting("move_sessions", R.choice(["", "on"])),
        ],
    }


def answer_for(m):
    if m == "session.open":
        return R.choice(
            [
                {
                    "session": R.choice(["s1", "s1", "s2"]),
                    "past": R.choice([0, 0, 3]),
                    "turns": R.choice([0, 1]),
                    "works": R.choice([0, 5000]),
                    "joined": True,
                    "intent": R.random() < 0.15,
                }
            ]
            * 6
            + ["No runtime.", 5]
        )
    if m == "session.list":
        return sessions()
    if m == "folder.info":
        return folder()
    if m == "folder.files":
        return {"files": ["src/cart.rs", "README.md", "a b.txt", "src/é.rs"]}
    if m in ("settings.get", "settings.set"):
        return R.choice([settings()] * 5 + ["No such setting."])
    if m == "folder.trust":
        return folder()
    if m == "folder.github":
        return R.choice([{"repo": "acme/shop", "branch": "fix/a#b"}, {"repo": "acme/shop"}, {}])
    if m == "session.find":
        return {"sessions": [{"id": "s2", "text": "said cart"}, {"id": "s4", "text": "x"}]}
    if m == "session.archive":
        return {"sessions": ["s1"], "busy": R.choice([[], ["Cart"]])}
    if m == "session.losses":
        return {"folders": R.choice([[], ["/home/me/x"]]), "losses": R.choice([[], ["2 files"]])}
    if m == "session.export":
        return {"path": "/home/me/shop/x.md"}
    if m == "move.back":
        return {}
    if m.startswith("session."):
        return R.choice([{}] * 6 + ["The session isn't open."])
    if m == "pull.list":
        return {"mine": [{"name": "acme/shop#3", "title": "Fix", "by": "me", "ago": 5}], "reviews": []}
    if m == "plugin.list":
        return {"plugins": [{"name": "kit", "description": "A kit", "version": "1", "root": "/k", "on": True, "brings": "1 skill"}]}
    if m == "skill.list":
        return {"skills": [{"name": "tidy", "description": "Tidies", "path": "/s", "on": True}]}
    if m == "kinds.get":
        return {"dir": "/home/me/.cheaphand/profiles", "kinds": [{"name": "side", "kind": "side", "given": True, "description": "s"}], "tools": [{"name": "bash", "about": "runs"}]}
    return R.choice([{}, "No.", 7])


METHODS = [
    "session.open",
    "session.list",
    "folder.info",
    "folder.files",
    "settings.get",
    "settings.set",
    "folder.trust",
    "folder.github",
    "session.find",
    "session.archive",
    "session.losses",
    "session.export",
    "session.prompt",
    "session.stir",
    "session.model",
    "session.permissions",
    "session.mode",
    "session.close",
    "session.look",
    "session.pair",
    "session.delete",
    "session.run",
    "session.shell",
    "session.reply",
    "session.answer",
    "session.take_back",
    "session.later",
    "plugin.list",
    "skill.list",
    "kinds.get",
    "pull.list",
]
DRAFTINTENT = "Here:\n```intent\nWhat: a cart\n```\nOk?"


def event(sub=False):
    t = R.choice(TOOLS)
    i = R.choice(IDS)
    E = [
        (6, lambda: {"event": "user", "text": text()}),
        (6, lambda: {"event": "delta", "text": R.choice(["He", "llo ", "One.", text(), "```intent\nWhat: x"])}),
        (3, lambda: {"event": "thinking", "text": R.choice(["hm", "let me see"])}),
        (6, lambda: {"event": "answer", "text": R.choice(["Hello One.", "One.\n\nTwo.", text(), DRAFTINTENT, "[#3] done it\nand more\n[#4] no"])}),
        (9, lambda: {"event": "tool_start", "id": i, "tool": t, "args": args(t)}),
        (3, lambda: {"event": "tool_output", "id": i, "text": "line\n"}),
        (9, lambda: {"event": "tool_end", "id": i, "ok": R.random() < 0.8, "output": output(t), "ms": R.choice([0, 5, 2500])}),
        (5, permission),
        (4, question),
        (2, lambda: {"event": "settled", "id": R.choice(QS), "allowed": R.random() < 0.5}),
        (2, lambda: {"event": "answered", "id": R.choice(QS), "text": "x"}),
        (6, lambda: {"event": "busy"}),
        (5, lambda: {"event": "idle", "aborted": R.random() < 0.3}),
        (4, lambda: {"event": "queue", "list": queued(), "held": R.random() < 0.2}),
        (2, lambda: {"event": "taken_back", "to": 1, "id": 1, "text": R.choice(["", text(), "/model m2"])}),
        (2, lambda: {"event": "unsaid", "text": word()}),
        (3, lambda: {"event": "due", "to": 1, "id": R.randint(1, 6), "line": R.choice(["/clear", "/rewind", "/undo", "/new go on"])}),
        (1, lambda: {"event": "title", "text": text()}),
        (2, lambda: {"event": "models", "list": [model(m) for m in R.sample(MODELS, R.randint(0, 4))], "failed": R.choice(["", "", "No way."])}),
        (2, lambda: {"event": "model_changed", "id": R.choice(["m1", "m2", "m2:long"]), "effort": R.choice(["", "high"]), "waited": R.random() < 0.4}),
        (2, lambda: {"event": "mode", "mode": mode(), "permissions": perm()}),
        (
            2,
            lambda: {
                "event": "rules",
                "list": [
                    {"verdict": R.choice(["allow", "ask", "deny"]), "rule": R.choice(["bash(git push:*)", "edit", "db/query"]), "keep": R.choice(["session", "project", "user"])}
                    for _ in range(R.randint(0, 2))
                ],
            },
        ),
        (
            2,
            lambda: {
                "event": "goal",
                "text": R.choice(["pass", "win"]),
                "state": R.choice(["on", "paused", "met", "impossible", "off"]),
                "turns": R.randint(0, 3),
                "why": R.choice(["", "Two fail."]),
            },
        ),
        (2, lambda: {"event": "intent", "text": R.choice(["", "What: a\nb"]), "state": R.choice(["none", "pinned", "held", "cleared"]), "draft": R.choice(["", "What: d"])}),
        (1, lambda: {"event": "landed", "how": R.choice(["done", "blocked", "limit", "credits", "failed"]), "why": R.choice(["", "So."])}),
        (1, lambda: {"event": "aside", "question": "q?", "answer": "a"}),
        (1, lambda: {"event": "schedules", "list": [{"id": 1, "text": "look", "seconds": 600, "once": False, "due": 99999}]}),
        (
            3,
            lambda: {
                "event": "tasks",
                "list": [
                    {"id": R.choice(["1", "agent-1"]), "call": R.choice(["", "c1", "c2"]), "command": "make", "status": "running", "log": "/l"} for _ in range(R.randint(0, 2))
                ],
            },
        ),
        (
            2,
            lambda: {
                "event": "mcp",
                "list": [
                    {"name": "db", "status": R.choice(["connected", "failed", "needs-auth"]), "error": "", "tools": ["query"]},
                    {"name": "kb", "status": "disabled", "off": True},
                    {"name": "wiki", "status": "unused", "tools": ["look"]},
                ][: R.randint(0, 3)],
                "off": R.random() < 0.2,
            },
        ),
        (1, lambda: {"event": "context_edited", "before": 12345, "after": 99}),
        (2, lambda: {"event": "compacting"}),
        (1, lambda: {"event": "uncompacted"}),
        (
            2,
            lambda: {
                "event": "compacted",
                "before": 9000,
                "after": 10,
                "summary": R.choice(["", "<title>Cart</title><overview>\nSo.\n</overview>", "plain"]),
                "n": R.randint(0, 2),
                "used": {"requests": 1, "nano": R.choice([0, 1_230_000_000]), "input": R.choice([0, 12])},
            },
        ),
        (
            3,
            lambda: {
                "event": "pill",
                "id": R.choice(["p1", "p2"]),
                "label": "asked é",
                "before": 9000,
                "after": 10,
                "text": R.choice(["", "<overview>So</overview>"]),
                "n": R.randint(0, 2),
                "used": {"requests": 1, "nano": R.choice([0, 1_230_000_000]), "input": R.choice([0, 12])},
                **({"place": [R.randint(0, 3), R.randint(0, 3)]} if R.random() < 0.7 else {}),
            },
        ),
        (1, lambda: {"event": "draft", "text": text()}),
        (2, lambda: {"event": "pill_read", "id": R.choice(["p1", "p2"]), "events": events_past()}),
        (2, lambda: {"event": "pill_gone", "id": R.choice(["p1", "p2"])}),
        (1, lambda: {"event": "context", "parts": [{"name": "System", "tokens": 1200}], "loaded": [], "limit": 128000, "compact_at": 100000, "profile": "x"}),
        (2, lambda: {"event": "changed", "turn": R.choice(["t1", "t2"]), "files": files()}),
        (2, lambda: {"event": "diff", "turn": R.choice(["t1", "t2"]), "since": R.random() < 0.3, "text": "diff --git a/a b/a\n+x"}),
        (
            1,
            lambda: {
                "event": "points",
                "list": [{"id": "p" + str(k), "text": text(), "files": files()} for k in range(R.randint(0, 3))],
                "back": R.choice(["", "s0"]),
                "why": R.choice(["", "No git here."]),
            },
        ),
        (1, lambda: {"event": "plan", "at": R.choice(["p1", "p2"]), "files": files(), "left": R.choice([[], ["big.bin"]]), "why": ""}),
        (1, lambda: {"event": "moved", "to": "s2", "how": R.choice(["fork", "rewind"]), "text": R.choice(["", "one"])}),
        (1, lambda: {"event": "device", "url": "https://x", "code": R.choice(["", "AB"])}),
        (1, lambda: {"event": "signed_in", "login": "me"}),
        (3, lambda: {"event": "note", "text": R.choice(["n", "Laid out 2 sessions.", "é"])}),
        (3, lambda: {"event": "error", "text": R.choice(["No credits", "It\x1b[31m broke"]), "way": R.choice(["none", "retry", "login", "model", "compact"])}),
        (1, lambda: {"event": "sent", "at": 1234}),
        (2, lambda: {"event": "waits"}),
        (2, lambda: {"event": "heard"}),
        (1, lambda: {"event": "again"}),
        (1, lambda: {"event": "child", "call": i, "child": R.choice(["s8", "s9"]), "title": "Cart", "handed": R.random() < 0.5}),
        (3, lambda: {"event": "agent", "call": i, "title": R.choice(["", "Look"]), "name": R.choice(["", "bug"]), "model": R.choice(["", "m2"]), "used": tally()}),
        (1, lambda: {"event": "told", "from": "s9", "title": 'Ca"rt', "text": "hey"}),
        (1, lambda: {"event": "notes", "threads": []}),
        (2, lambda: {"event": "user", "text": R.choice(NOTES)}),
        (2, lambda: {"event": "stopped"}),
        (1, lambda: {"event": "unheard", "commands": [{"method": "prompt", "text": "late"}, {"method": "retry"}]}),
        (
            2,
            lambda: {
                "event": "usage",
                "context": 5000,
                "limit": 128000,
                "compact_at": 0,
                "input": R.choice([0, 12345]),
                "output": 67,
                "cached": 1,
                "millicredits": R.choice([0, 1234]),
                "requests": R.choice([0, 2]),
                "untold": R.choice([0, 1]),
            },
        ),
        (3, lambda: {"event": "spent", "turn": R.choice(["t1", "t2"]), "used": tally()}),
        (1, lambda: {"event": "spending", "spending": {"turn": {"talk": tally()}, "session": {"talk": tally(), "agents": tally()}, "models": []}}),
        (1, lambda: {"event": "quota", "list": [{"name": "requests", "used": 3, "limit": R.choice([0, 300]), "left": 99, "resets": R.choice(["", "1 Jan"])}]}),
        (1, lambda: {"event": "checkpoints", "list": [{"n": k + 1, "label": "l", "text": "<overview>x</overview>", "before": 9000} for k in range(R.randint(0, 2))]}),
        (1, lambda: {"event": "pull", "pull": {"name": "acme/shop#3", "title": "Fix", "base": "main", "state": "open", "head": "abc", "latest": "abd", "newer": R.randint(0, 2)}}),
        (
            3,
            lambda: {
                "event": "ready",
                "model": R.choice(["m1", "m2"]),
                "effort": "",
                "cwd": R.choice(["/home/me/shop", "/home/me/shop", "/home/me/other"]),
                "resumed": R.random() < 0.5,
                "mode": mode(),
                "permissions": perm(),
            },
        ),
    ]
    if sub:
        E = [e for e in E if e[0] >= 3]
    return R.choices([e[1] for e in E], [e[0] for e in E])[0]()


READY = {"event": "ready", "model": "m1", "effort": "", "cwd": "/home/me/shop", "resumed": False, "mode": "chat", "permissions": "ask"}


def step():
    """Anything at all."""
    r = R.random()
    if r < 0.42:
        s = R.choice(["s1"] * 30 + ["s2", "s9"])
        return ["event", s, None, event()]
    if r < 0.50:
        return ["event", "s1", R.choice(IDS + ["@side", "@ask"]), event(True)]
    if r < 0.60:
        m = R.choice(METHODS[:6] * 3 + METHODS)
        return ["answer", m, answer_for(m)]
    if r < 0.67:
        return ["say", R.choice(COMMANDS), R.random() < 0.1]
    if r < 0.70:
        return ["say", R.choice([text(), "!" + word(), "!!ls", "@side " + word(), "@bug hm"]), R.random() < 0.3]
    if r < 0.76:
        t = R.choice(["/" + R.choice(COMMANDS)[1 : R.randint(1, 8)], text(), "see @ca", "@s", "@", "y", "2", "", "/", "sev", text() + " @src/"])
        b = len(t.encode())
        c = b if R.random() < 0.8 else len(t[: R.randint(0, len(t))].encode())
        return ["type", t, c]
    if r < 0.80:
        return ["tick", R.choice([10, 200, 800, 3000, 40000])]
    O = [
        ["choose"],
        ["choose"],
        ["choose"],
        ["complete"],
        ["menu", "step", R.random() < 0.3],
        ["menu", "step", False],
        ["menu", "seek", R.choice(["c", "s", "", "e"])],
        ["menu", "turn", False],
        ["menu", "size"],
        ["menu", "source", False],
        ["menu", "sort"],
        ["menu", "leap", 3, False],
        ["escape"],
        ["escape"],
        ["escape"],
        ["interrupt"],
        ["key", R.choice("1234")],
        ["key", "1"],
        ["give", R.randint(0, 4)],
        ["step answer", R.random() < 0.4],
        ["step answer", False],
        ["turn answer", R.random() < 0.3],
        ["tick answer"],
        ["amend"],
        ["decline"],
        ["page", R.random() < 0.4],
        ["edits"],
        ["stop"],
        ["unread"],
        ["recall", True],
        ["recall", False],
        ["force"],
        ["waiting"],
        ["fold", R.randint(0, 12), R.random() < 0.2],
        ["fold", R.randint(0, 12), False],
        ["thoughts"],
        ["unfold"],
        ["scrolls", R.randint(0, 3), R.randint(1, 30)],
        ["since", R.randint(0, 9)],
        ["background"],
        ["mode"],
        ["permissions"],
        ["focus", R.random() < 0.5],
        ["look", R.random() < 0.5],
        ["sees", R.random() < 0.7],
        ["lost"],
        ["reconnect"],
        ["history"],
        ["set", "theme", "dark"],
        ["copy", R.choice(["", "code", "output", "command", "id", "2", "0", "x"])],
        ["copy id"],
        ["pasted", R.choice(["a\n" * 14, "x" * 1200, "/tmp/pic.png", "short", "a\r\nb\r"])],
        ["pasted", "l\n" * 20],
        ["open agent", R.randint(0, 9)],
        ["handed", R.choice(IDS)],
        ["found"],
        ["open paste", 0, R.randint(0, 3)],
        ["paste here"],
        ["put in"],
        ["take out"],
        ["edited", "l\n", "ll\n"],
        ["fill", text()],
        ["page to", R.randint(0, 3)],
        ["scope", R.randint(0, 3), R.randint(0, 2)],
        ["shows", R.random() < 0.6],
        ["mark unread"],
        ["no words"],
        ["calm"],
        ["find", R.choice(["cart", "", "zebra", "one"])],
        ["back unsent"],
        ["drafts apart", R.random() < 0.6],
        ["beside", R.choice(["side", "intent", "ask"]), R.random() < 0.3],
        ["of session", "s2"],
        ["conversation", R.choice(IDS)],
        ["new chat", R.choice([{"model": "big", "dirs": ["/lib"]}, {"beside": "s0", "side": "side"}, {"resume": "s1"}]), "/home/me/shop", R.choice(["", "s1"])],
        ["take away", R.randint(0, 2)],
        ["unsent", R.choice(["session.prompt", "session.open"])],
        ["answer to", R.choice("123")],
        ["command", R.choice(COMMANDS)[1:]],
    ] + [["seen", R.randint(0, 4), R.randint(4, 30), R.randint(0, 30), R.choice(IDS), R.choice(["!ls", " !!x", "hm", "z\n" * 12])]] * 4
    return R.choice(O)


OPENED = [["answer", "session.open", {"session": "s1"}], ["event", "s1", None, READY]]


def said(e, a=None):
    return ["event", "s1", a, e]


def answered(m):
    return ["answer", m, answer_for(m)]


COUNT = [0]


def fresh(p):
    COUNT[0] += 1
    return p + str(COUNT[0])


def tool(a=None, deep=0):
    """A tool that is used, by the agent `a` or by the session itself, with its question and its own tools."""
    t = R.choice(TOOLS)
    i = fresh("k")
    out = [said({"event": "tool_start", "id": i, "tool": t, "args": args(t)}, a)]
    if R.random() < 0.25:
        out.append(said({"event": "tool_output", "id": i, "text": "line\n"}, a))
    if R.random() < 0.3:
        p = permission()
        p["call"] = i
        p["tool"] = t if R.random() < 0.8 else p["tool"]
        p["id"] = fresh("q")
        out += [said(p, a)] + answering(p["id"])
    if t == "ask" and R.random() < 0.8:
        q = question()
        q["id"] = i
        out += [said(q, a)] + answering(i)
    if t == "agent" and deep < 2:
        if R.random() < 0.6:
            out.append(said({"event": "agent", "call": i, "title": R.choice(["", "Look"]), "name": R.choice(["", "bug"]), "model": R.choice(["", "m2"]), "used": tally()}, a))
        for _ in range(R.randint(0, 3)):
            out += tool(i, deep + 1)
        if R.random() < 0.3:
            out += [["say", "/tasks", False], ["menu", "step", False], R.choice([["choose"], ["stop"], ["escape"]])]
        if R.random() < 0.2:
            out.append(said({"event": R.choice(["busy", "idle"]), **({"aborted": R.random() < 0.3})}, i))
        if R.random() < 0.2:
            out.append(said({"event": "tasks", "list": [{"id": "agent-1", "call": i, "command": "", "status": "running", "log": ""}]}))
    if R.random() < 0.9:
        out.append(said({"event": "tool_end", "id": i, "ok": R.random() < 0.85, "output": output(t), "ms": R.choice([0, 5, 2500])}, a))
    return out


def answering(i):
    """What someone does about a question."""
    out = [["tick", R.choice([1000, 1000, 1000, 300])]]
    for _ in range(R.randint(1, 6)):
        out.append(
            R.choice(
                [
                    ["key", R.choice("1234")],
                    ["step answer", R.random() < 0.4],
                    ["step answer", False],
                    ["turn answer", False],
                    ["tick answer"],
                    ["amend"],
                    ["page", R.random() < 0.4],
                    ["type", R.choice(["sev", "4", "y", "/he", "!x", "own é"]), R.randint(1, 4)],
                    ["say", R.choice(["yes", "no", "then test", "7", "Red", "x@y.z", "2027-01-02"]), False],
                    ["say", "", False],
                    ["give", R.randint(0, 3)],
                    ["scope", 1, R.randint(0, 2)],
                    ["escape"],
                    ["decline"],
                    ["edits"],
                    ["tick", 800],
                    ["pasted", "l\n" * 20],
                    ["shows", R.random() < 0.5],
                    ["page to", 1],
                    ["answer to", "2"],
                    ["seen", 0, 20, 3, i, "x"],
                ]
            )
        )
        if R.random() < 0.5:
            out.append(["tick", 800])
    if R.random() < 0.5:
        out.append(said(R.choice([{"event": "settled", "id": i, "allowed": R.random() < 0.5}, {"event": "answered", "id": i, "text": "x"}])))
    out.append(["shows", True])
    return out


def turn():
    """A message and what the model makes of it."""
    out = [["say", text(), False], said({"event": "user", "text": text()}), said({"event": "busy"})]
    if R.random() < 0.2:
        out = out[1:]
    for _ in range(R.randint(0, 5)):
        r = R.random()
        if r < 0.35:
            a = text()
            for k in range(0, len(a), 40):
                out.append(said({"event": "delta", "text": a[k : k + 40]}))
            if R.random() < 0.3:
                out.insert(len(out) - 1, said({"event": "thinking", "text": "hm"}))
            if R.random() < 0.8:
                out.append(said({"event": "answer", "text": a}))
        elif r < 0.75:
            out += tool()
        elif r < 0.85:
            out += [
                ["say", R.choice([text(), "/clear", "/rewind", "/plan it", "/compact", "/model m2 high", "/usage", "/goal x"]), R.random() < 0.3],
                said({"event": "queue", "list": queued(), "held": False}),
                R.choice([["recall", True], ["take away", 0], ["force"], ["waiting"], ["say", "and then", False], ["tick", 5]]),
            ]
        elif r < 0.92:
            out.append(said({"event": "user", "text": word()}))
            out.append(said({"event": "waits"}))
        else:
            out.append(step())
    if R.random() < 0.5:
        out.append(said({"event": "spent", "turn": fresh("t"), "used": tally()}))
    if R.random() < 0.4:
        out.append(said({"event": "changed", "turn": R.choice(["t1", "t2"]), "files": files()}))
    if R.random() < 0.9:
        out.append(said({"event": "idle", "aborted": R.random() < 0.15}))
    return out


def nav():
    return R.choice(
        [
            ["menu", "step", False],
            ["menu", "step", True],
            ["menu", "turn", False],
            ["menu", "turn", False],
            ["menu", "size"],
            ["menu", "seek", "c"],
            ["menu", "seek", ""],
            ["menu", "leap", 2, False],
            ["tick", 5],
        ]
    )


def list_of(cmd, *answers):
    out = [["say", cmd, False]] + list(answers) + [nav() for _ in range(R.randint(0, 3))] + [R.choice([["choose"], ["choose"], ["choose"], ["escape"]])]
    if R.random() < 0.6:
        out += [nav() for _ in range(R.randint(0, 2))] + [["choose"]]
    return out


def models():
    return said({"event": "models", "list": [model(m) for m in R.sample(MODELS, R.randint(1, 4))], "failed": ""})


def points():
    return said(
        {
            "event": "points",
            "list": [{"id": fresh("p"), "text": text(), "files": files()} for k in range(R.randint(0, 3))],
            "back": R.choice(["", "s0"]),
            "why": R.choice(["", "", "No git here."]),
        }
    )


def planned():
    return said({"event": "plan", "at": "p%d" % max(1, COUNT[0]), "files": files(), "left": R.choice([[], ["big.bin"]]), "why": ""})


def scene():
    """What follows each other in use: a turn, a list that is opened and picked from, a message that comes back."""
    scenes = [turn] * 8 + [
        lambda: list_of("/model", models()),
        lambda: list_of("/effort", models()),
        lambda: list_of("/settings", answered("settings.get")),
        lambda: list_of("/settings " + R.choice(["model", "side_model", "details", "theme", "notify_on", "paste_pill"]), answered("settings.get"), models()),
        lambda: list_of("/rewind", points()) + [planned(), nav(), ["choose"], said({"event": "moved", "to": "s1", "how": "rewind", "text": R.choice(["", "one"])})] + OPENED,
        lambda: list_of("/undo", points()) + [planned(), ["choose"]],
        lambda: list_of("/fork", points()) + [said({"event": "moved", "to": "s1", "how": "fork", "text": ""})] + OPENED,
        lambda: list_of("/diff", points()),
        lambda: list_of("/compact part", points()),
        lambda: (
            list_of(
                R.choice(["/resume", "/resume cart", "/resume abcdef1234", "/archived", "/go", "/links", "/reviews"]),
                ["answer", "session.list", sessions()],
                ["answer", "session.find", answer_for("session.find")],
            )
            + [["unread"], ["copy id"], ["menu", "source", False], ["menu", "sort"]]
            + OPENED
        ),
        lambda: list_of(
            "/mcp",
            said(
                {
                    "event": "mcp",
                    "list": [
                        {"name": "db", "status": R.choice(["connected", "failed", "needs-auth"]), "error": R.choice(["", "No."]), "tools": ["query"]},
                        {"name": "kb", "status": "disabled", "off": True},
                    ][: R.randint(0, 2)],
                    "off": R.random() < 0.2,
                }
            ),
        ),
        lambda: list_of(R.choice(["/permissions", "/allow"]), said({"event": "rules", "list": [{"verdict": "allow", "rule": "bash(git push:*)", "keep": "session"}]})),
        lambda: list_of("/mode"),
        lambda: list_of("/help"),
        lambda: list_of("/copy code"),
        lambda: list_of("/tasks"),
        lambda: list_of("/queue"),
        lambda: list_of("/schedules"),
        lambda: list_of("/delete", answered("session.losses"), answered("session.delete")) + OPENED,
        lambda: list_of("/archive", answered("session.archive")) + OPENED,
        lambda: list_of("/kinds", answered("kinds.get"), models()),
        lambda: list_of("/plugins", answered("plugin.list")),
        lambda: list_of("/skills", answered("skill.list")),
        lambda: list_of("/pr", answered("pull.list")),
        lambda: list_of("/session checkpoints", said({"event": "checkpoints", "list": [{"n": 1, "label": "l", "text": "<overview>x</overview>", "before": 9000}]})),
        lambda: [["history"], ["history"], nav(), ["choose"]],
        lambda: [["escape"], ["tick", R.choice([10, 2000])], ["escape"]],
        lambda: [["type", "/" + R.choice(COMMANDS)[1 : R.randint(1, 9)], 99], nav(), R.choice([["choose"], ["complete"], ["escape"]]), ["choose"]],
        lambda: [["type", R.choice(["@", "@s", "see @ca", "@as"]), 99], answered("folder.files"), nav(), R.choice([["choose"], ["complete"]])],
        lambda: [["say", R.choice(COMMANDS), False]] + OPENED,
        lambda: [["say", R.choice(COMMANDS), False]],
        lambda: [["say", R.choice(COMMANDS), False]],
        lambda: [["say", R.choice(COMMANDS), False]],
        lambda: [["lost"], ["type", text(), 99], ["reconnect"], ["seen", 0, 9, 2, "c1", "!a"]] + [said(e) for e in events_past()] + OPENED,
        lambda: [["unsent", "session.prompt"], ["lost"], ["reconnect"]] + OPENED,
        lambda: [["say", text(), False], ["answer", "session.prompt", R.choice([{}, "No."])]],
        lambda: [said({"event": "stopped"}), ["say", text(), False]] + OPENED,
        lambda: [
            said(
                {
                    "event": "pill",
                    "id": fresh("p"),
                    "label": "é",
                    "before": 9000,
                    "after": 10,
                    "text": "<overview>So</overview>",
                    "n": 1,
                    "place": [R.randint(0, 2), R.randint(0, 2)],
                }
            ),
            ["fold", R.randint(0, 5), False],
            said({"event": "pill_read", "id": "p%d" % COUNT[0], "events": events_past()}),
            ["scrolls", R.randint(0, 3), R.randint(1, 30)],
            R.choice([said({"event": "pill_gone", "id": "p%d" % COUNT[0]}), ["tick", 1]]),
        ],
        lambda: [
            ["pasted", "l\n" * R.randint(9, 20)],
            R.choice([["paste here"], ["open paste", 0, 3], ["recall", True]]),
            R.choice([["put in"], ["take out"], ["escape"], ["say", "x", False]]),
            ["edited", "l\n", "ll\n"],
        ],
        lambda: [["look", False]] + turn() + [["look", True], ["sees", True], ["seen", 0, 99, 1, "c1", "x"], ["found"]],
        lambda: [["find", R.choice(["one", "cart", "e"])], ["find", ""], ["fold", 1, False], ["escape"], ["thoughts"], ["unfold"]],
        lambda: [
            said({"event": "user", "text": R.choice(NOTES)}),
            said({"event": "busy"}),
            said({"event": "delta", "text": "[#3]"}),
            said({"event": "answer", "text": R.choice(["[#3] done it\nand more\n[#4] no", "Else. \n[#3] ok"])}),
            said({"event": "idle", "aborted": False}),
        ],
        lambda: [
            ["mode"],
            said({"event": "mode", "mode": "plan", "permissions": perm()}),
            said({"event": "busy"}),
            said({"event": "answer", "text": "1. x"}),
            said({"event": "idle", "aborted": False}),
            nav(),
            ["choose"],
        ],
        lambda: [
            ["drafts apart", True],
            said({"event": "busy"}),
            said({"event": "delta", "text": "Here:\n``"}),
            said({"event": "delta", "text": "`intent\nWhat"}),
            said({"event": "thinking", "text": "h"}),
            said({"event": "delta", "text": ": x\n```\nso"}),
            said({"event": "answer", "text": DRAFTINTENT}),
        ],
        lambda: [step() for _ in range(4)],
    ]
    return R.choice(scenes)()


def script():
    COUNT[0] = 0
    out = []
    if R.random() < 0.9:
        out += [["answer", "folder.info", folder()], ["answer", "settings.get", settings()]] + OPENED
    if R.random() < 0.2:
        out += [["event", "s1", None, {"event": "user", "text": "go"}], ["beside", R.choice(["side", "intent", "ask"]), False]] + OPENED
    left = R.randint(15, 60)
    scenes = R.random() < 0.8
    while left > 0:
        x = scene() if scenes else [step()]
        if scenes and R.random() < 0.15:
            x.insert(R.randint(0, len(x)), step())
        out += x
        left -= len(x)
    return out


if __name__ == "__main__":
    views.main(R, script)
