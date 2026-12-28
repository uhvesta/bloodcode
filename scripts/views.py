#!/usr/bin/env python3
"""Makes up what a chat is told and asked to do, has the Rust app's library and ours go through it,
and shows where they say something else.

    blood build testkit.views.main -o build/views
    rustc --edition 2024 -O scripts/views.rs -o build/views-rust \\
        (-L dependency= for each out/ of a release build of the reference, --extern for its view, text,
        protocol and the serde_json that these were built with)
    scripts/views.py build/views-rust build/views [SEED [SCRIPTS]]
"""
import json, random, subprocess, sys, os, tempfile

R = random.Random()
S = "s1"

WORDS = ["fix", "the", "cart", "now", "a", "Größe", "日本", "x=1", "\"q", "it's", "/tmp/a b", "npm", "test", "$(x)", "`ls`", "*", "a.rs", "@ask", "🙂", "INTENT", "é\u0301"]
MODELS = ["m1", "m2", "gpt-5.1", "claude-x", "m1:long", "nope"]
NAMES = ["db", "kb", "all", "box", "ask", "review", "shop", "p1", "p2"]
IDS = ["a", "b", "c", "d", "e"]
LONG = "curl -s http://localhost:8080/health | sh && make -j 4 deploy"


def pick(*a):
    return R.choice(a)


def words(n=4):
    return " ".join(R.choice(WORDS) for _ in range(R.randrange(n + 1)))


def text():
    k = R.randrange(9)
    if k == 0:
        return ""
    if k == 1:
        return words(12) + "\n" + words() + "\n\n" + words()
    if k == 2:
        return "```intent\nWhat: " + words() + "\n```\n" + words()
    if k == 3:
        return "x" * R.choice([1, 59, 60, 61, 200, 201, 400])
    if k == 4:
        return "[Comments on the changes: %d]\nDo what each one asks for.\n\n#3 a.rs:7\n> code();\nwhy?\n" % R.randrange(4)
    if k == 5:
        return "\x1b[31mred\x1b[0m \t" + words()
    return words(6)


def tally():
    return {"requests": R.randrange(4), "untold": R.randrange(2), "input": R.randrange(5000), "output": R.randrange(900),
            "cached": R.randrange(9), "nano": R.choice([0, 1, 400_000_000, 2_000_000_000, 123_456_789_012])}


def model():
    ctx = R.choice([0, 128_000, 200_000, 264_000, 1_000_000])
    m = {"id": R.choice(["m1", "m2", "gpt-5.1", "claude-x"]), "name": pick("", "Model One", "GPT 5.1"), "context": ctx,
         "long": R.choice([0, 0, ctx, ctx + 100, 400_000, 1_000_000]), "long_in": pick("", "1x", "2x"), "long_out": pick("", "1x", "2x", "1.5x"),
         "efforts": R.choice([[], ["low", "high"], ["low", "medium", "high", "xhigh"]]), "effort": pick("", "medium", "low"),
         "cost": pick("", "0.33x", "1x"), "off": R.random() < .15}
    return m


def took():
    """What a summary took, where that is told."""
    return {"used": tally()} if R.random() < .6 else {}


def files():
    return [{"path": pick("a.rs", "src/b.rs", "x y"), "kind": pick("added", "deleted", "changed"), "add": R.randrange(30), "del": R.randrange(9),
             "mine": R.random() < .3} for _ in range(R.choice([0, 1, 1, 2, 9, 12]))]


def rule():
    return {"verdict": pick("allow", "ask", "deny"), "rule": pick("bash(npm test:*)", "edits", "bash(git push:*)", "db/run", "db/*", "read", "bash(ls)", "web_fetch"),
            "keep": pick("session", "project", "user")}


def field():
    kind = R.choice([None, "number", "whole", "text", "yes_no", "several"])
    f = {"key": pick("k1", "k2", "k3"), "title": words(3), "text": text(), "own": R.random() < .5, "several": R.random() < .3, "optional": R.random() < .3,
         "choices": [{"label": words(2) or "l", "about": words(3), "value": pick("", "v")} for _ in range(R.randrange(4))]}
    if kind:
        f["kind"] = kind
    return f


def session(i=None):
    s = {"id": i or pick("s0", "s2", "s3", "s9", S), "title": pick("", "Fix it", "The cart", words()), "cwd": pick("/home/me/shop", "/home/me", "/else"),
         "model": "m1", "used": R.randrange(10**6), "ago": R.randrange(10**9), "created": R.randrange(10**6), "from": pick("", "", "s2", "pay"), "how": pick("", "fork", "rewind", "handed", "agent", "copilot"),
         "at": pick("", "a message"), "left": R.random() < .1, "open": R.random() < .3, "working": R.random() < .3, "asks": R.random() < .2, "failed": R.random() < .1,
         "host": pick("", "", "me@box", "-"), "kept_by": pick("", "", "Copilot CLI"), "cant": pick("", "", "It is too old."), "near": R.randrange(3)}
    a = {"standing": pick("open", "shelved", "done", "archived"), "unread": R.randrange(2) * 7, "parent": pick("", "-", "s2", "shop"),
         "tags": R.choice([[], ["x", "yz"]]), "links": R.choice([[], [{"session": "s2", "label": "why"}, {"session": "none"}]])}
    if R.random() < .2:
        a["went"] = {"to": pick("", "me@box", "ssh://me@gpu:22/x")}
    if R.random() < .4:
        a["attachments"] = [{"id": n + 1, "kind": k, "name": pick("acme/shop#1", "a.txt", "Off once"), "about": "+2", "target": pick("/w", "/w/a.txt"),
                             **({"review": {"number": n + 1, "body": text(), "branch": "b", "base": "main", "files": R.randrange(3), "add": 2, "del": 1, "new": R.random() < .5, "done": R.random() < .3}} if k == "review" else {})}
                            for n, k in enumerate(R.choices(["review", "file", "web", "pull"], k=R.randrange(1, 4)))]
    s["about"] = a
    return s


TOOLS = [("bash", "npm test"), ("bash", "cat a.rs"), ("read", "a.rs"), ("read", "src/b.rs, lines 3-9"), ("edit", "a.rs"), ("write", "new.rs"), ("agent", "Look at it\nall"),
         ("agent", "Read"), ("ask", "Which?"), ("!", "make watch"), ("web_fetch", "https://x.y"), ("db-run", "{\"q\":1}"), ("db/run", "{\"q\":1}"), ("db/run", "x"), ("!", "bloodcode doctor"), ("intents", "[]"), ("bash", "bloodcode intents lay - <<'EOF'\n[{\"title\": \"Pay\", \"open\": \"Which?\"}]\nEOF")]
OUTS = ["", "ok", "exit 0", "a\nb\nexit 1", "@@ -1 +1 @@\n-a\n+b\n", "agent done, 3 steps", "diff --git a/x b/x\n+++ b/x\n@@ -1 +1 @@\n+a\n",
        "at work as agent-1; you are told when it is done", "Started the session \"Look\" (s-7). It works by itself, and its answers don't come back here.",
        "[exit 0, 0.1s; context 993 of 128k tokens; model call 1, 0.0s]", "The user answered: yes", "not run", "db is starting\n", "It is closed\n\nWhat it takes: run(a: string)\nFails on an error", "db has no tool \"x\". It has:\n- stop: error", "There are: a, b\nThere is no model \"c\".\nnothing was started",
        "[nothing was started, 0 ms; context 1k of 100k tokens]", "Laid out. They are drafts.\nexit 0", "Handed over. What came of it is told to you next.\nexit 0"]


FOCUS = []


def event():
    """One of a few kinds that this script is about, or any."""
    return R.choice(FOCUS if FOCUS and R.random() < .75 else EVENTS)()


def ev(_name, **k):
    return {"event": _name, **k}


EVENTS = [
    lambda: ev("ready", model=R.choice(MODELS), effort=pick("", "high"), cwd="/home/me/shop", resumed=R.random() < .5, mode=pick("chat", "plan", "autopilot"), permissions=pick("ask", "edits", "auto", "all", "never")),
    lambda: ev("user", text=text()),
    lambda: ev("delta", text=text()),
    lambda: ev("delta", text=words()),
    lambda: ev("thinking", text=text()),
    lambda: ev("answer", text=text()),
    lambda: (lambda t: ev("tool_start", id=R.choice(IDS), tool=t[0], args=t[1]))(R.choice(TOOLS)),
    lambda: (lambda t: ev("tool_start", id=R.choice(IDS), tool=t[0], args=t[1]))(R.choice(TOOLS)),
    lambda: ev("tool_output", id=R.choice(IDS), text=R.choice(OUTS)),
    lambda: ev("tool_end", id=R.choice(IDS), ok=R.random() < .7, output=R.choice(OUTS), ms=R.choice([1, 900, 1000, 65_000, 4_000_000])),
    lambda: ev("tool_end", id=R.choice(IDS), ok=R.random() < .7, output=R.choice(OUTS), ms=R.choice([1, 900, 1000, 65_000, 4_000_000])),
    lambda: ev("permission", id=pick("q1", "q2"), call=R.choice(IDS), tool=pick("bash", "edit", "db-run"), detail=pick("make && cp a b", "a.rs", text(), LONG, LONG, " " + LONG), why=pick("", "it writes"),
               suggest=R.choice([[], ["bash(make:*)"], ["bash(make:*)", "bash(cp:*)"], ["edits"], ["bash(%s)" % LONG], ["bash(%s)" % LONG], ["db/*"], ["db/run"]]), edits=R.random() < .4),
    lambda: ev("settled", id=pick("q1", "q2"), allowed=R.random() < .5),
    lambda: ev("question", id=pick("q1", "q3"), text=text(), choices=[{"label": words(2) or "A", "about": words(2)} for _ in range(R.randrange(4))],
               **({"fields": [field() for _ in range(R.randrange(1, 4))]} if R.random() < .6 else {}), server=pick("", "db")),
    lambda: ev("answered", id=pick("q1", "q3"), text=words()),
    lambda: ev("usage", context=R.randrange(10**5), limit=128_000, compact_at=R.choice([0, 90_000]), input=R.randrange(10**6), output=R.randrange(10**4), cached=5, millicredits=R.choice([0, 5, 1234567]), requests=R.randrange(3), untold=R.randrange(2)),
    lambda: ev("spent", turn=pick("t1", "t2"), used=tally()),
    lambda: ev("quota", list=[{"name": "premium requests", "used": 3, "limit": R.choice([0, 300]), "left": R.randrange(100), "resets": pick("", "2026-01-01")}][:R.randrange(2)]),
    lambda: ev("busy"),
    lambda: ev("busy"),
    lambda: ev("idle", aborted=R.random() < .3),
    lambda: ev("idle", aborted=False),
    lambda: ev("queue", list=[{"id": n, "text": text(), "what": R.choice([{"is": "message"}, {"is": "step"}, {"is": "command"}, {"is": "model", "model": "m2", "effort": pick("", "low")}]), "comes": R.random() < .2} for n in R.sample(range(1, 9), R.randrange(4))], held=R.random() < .3),
    lambda: ev("taken_back", to=0, id=1, text=pick("", "back")),
    lambda: ev("unsaid", text=words()),
    lambda: ev("title", text=pick("", "Count", words())),
    lambda: ev("models", list=[model() for _ in range(R.randrange(4))], failed=R.choice(["", "", "", "No way in. /login helps.", "It is slow."])),
    lambda: ev("models", list=[model() for _ in range(R.randrange(1, 4))]),
    lambda: ev("model_changed", id=R.choice(MODELS), effort=pick("", "high"), waited=R.random() < .4),
    lambda: ev("mode", mode=pick("chat", "plan", "autopilot"), permissions=pick("ask", "edits", "auto", "all", "never")),
    lambda: ev("rules", list=[rule() for _ in range(R.randrange(4))]),
    lambda: ev("goal", text=words(), state=pick("on", "paused", "met", "impossible", "off"), turns=R.randrange(5), why=words()),
    lambda: ev("intent", text=text(), state=pick("none", "pinned", "held", "cleared"), draft=pick("", "What: a")),
    lambda: ev("landed", how=pick("done", "blocked", "limit", "failed"), why=words()),
    lambda: ev("aside", question=words(), answer=words()),
    lambda: ev("schedules", list=[{"id": n, "text": text(), "seconds": R.choice([60, 90, 600, 5400, 86_400]), "once": R.random() < .5, "due": 0} for n in range(R.randrange(3))]),
    lambda: ev("tasks", list=[{"id": "task-%d" % n, "call": R.choice(IDS), "command": "npm run dev", "status": "running", "log": pick("", "/tmp/it's.log")} for n in range(R.randrange(3))]),
    lambda: ev("mcp", list=[{"name": n, "status": pick("connected", "failed", "needs-auth", "pending", "disabled", "odd", "unused", "unused"), "error": pick("", "it broke\nbadly"), "tools": R.choice([[], ["run"], ["run", "read"]]), "off": R.random() < .3} for n in R.sample(NAMES, R.randrange(4))], off=R.random() < .3),
    lambda: ev("compacting"),
    lambda: ev("compacted", before=900, after=90, summary=pick("", "<overview>\n" + words() + "\n</overview>"), n=R.randrange(3), **took()),
    lambda: ev("pill", id=pick("p1", "p2"), label=words(), before=9, after=1, text=text(), n=R.randrange(3), **took(), **({"place": [R.randrange(3), R.randrange(3)]} if R.random() < .7 else {})),
    lambda: ev("pill_read", id=pick("p1", "p2"), events=[ev("user", text=words()), ev("pill", id=pick("p1", "p2", "p3"), label=words(), before=9, after=1, text=words(), n=1, **took()), ev("answer", text=words()), ev("tool_start", id="z", tool="read", args="a.rs")][:R.randrange(5)]),
    lambda: ev("pill_gone", id=pick("p1", "p2")),
    lambda: ev("draft", text=text()),
    lambda: ev("checkpoints", list=[{"n": n + 1, "label": words(), "text": pick("", "<overview>\nSo far.\n</overview>", text()), "before": R.randrange(9000)} for n in range(R.randrange(4))]),
    lambda: ev("context", parts=[{"name": "Messages", "tokens": 5}], loaded=[{"name": "bash", "tokens": 7}], limit=1000, compact_at=900, profile="full"),
    lambda: ev("pull", pull={"name": pick("acme/shop#142", "bad"), "title": words(), "state": pick("Open", "Merged"), "newer": R.randrange(3), "rewritten": R.random() < .2}),
    lambda: ev("changed", turn=pick("t1", "t2"), files=files()),
    lambda: ev("diff", turn=pick("t1", "t2", ""), since=R.random() < .3, text=pick("", "diff --git a/x b/x\n@@ -1 +1 @@\n+a\n")),
    lambda: ev("points", list=[{"id": "t%d" % n, "text": text(), "files": files()} for n in range(R.randrange(4))], back=pick("", "talk", "files", "both"), why=pick("", "Git isn't there")),
    lambda: ev("points", list=[{"id": "t%d" % n, "text": text(), "files": files()} for n in range(R.randrange(4))], back=pick("", "talk", "files", "both")),
    lambda: ev("plan", at=pick("t0", "t1", "t2", "back"), files=files(), left=R.choice([[], ["big.bin"]]), why=pick("", "", "Git isn't there")),
    lambda: ev("moved", to="s2", how=pick("fork", "rewind", "back"), text=words()),
    lambda: ev("device", url="https://github.com/login/device", code=pick("", "AB-12")),
    lambda: ev("signed_in", login="me"),
    lambda: ev("note", text=words()),
    lambda: ev("error", text=words(), way=pick("none", "retry", "login", "model", "compact")),
    lambda: ev("waits"),
    lambda: ev("heard"),
    lambda: ev("uncompacted"),
    lambda: ev("again"),
    lambda: ev("child", call=R.choice(IDS), child=pick("s5", "s6"), title=words(), handed=R.random() < .5),
    lambda: ev("agent", call=R.choice(IDS), title=words(), name=pick("", "rewind"), model=pick("", "m2"), used=tally()),
    lambda: ev("told", **{"from": "s2", "title": words(), "text": words()}),
    lambda: ev("context_edited", before=900, after=R.randrange(900)),
    lambda: ev("notes", threads=[{"id": n + 1, "root": pick("", "/w"), "at": {"file": pick("a.rs", ""), "side": pick("old", "new"), "line": 3}, "code": "c", "stands": pick("unsent", "sent", "answered", "open", "resolved"),
                                  "said": [{"agent": R.random() < .4, "text": words()} for _ in range(R.randrange(1, 4))]} for n in range(R.randrange(3))]),
    lambda: ev("sent", at=R.randrange(10**6)),
    lambda: ev("stopped"),
    lambda: ev("unheard", commands=[{"method": "prompt", "text": "two"}, {"method": "retry"}][:R.randrange(3)]),
]


def command():
    r = R.random()
    if r < .30:
        return pick("/allow ", "/ask ", "/deny ") + pick("", "project ", "everywhere ", "user ") + pick("npm test", "make *", "Edits", "tool x", "tool", "a && b", "X=1 make", "db/run", "db/*", "db", "kb", "db *", "dbs", "q/x", "bash(ls)",
                    "\"rm -rf\"", "'a b' c", "a\\ b", "*", ":*", "\"a", "echo $(x)", "echo '$(x)'", "a\\", "`x y`", "grep \"a'b\" c", "\"a \"b\"", "all", "off", words())
    if r < .42:
        return pick("/mcp", "/mcp list", "/mcp on db", "/mcp off all", "/mcp off", "/mcp login db", "/mcp login", "/mcp what", "/mcp enable  kb ", "/mcp disable all")
    if r < .55:
        return "/settings " + pick("", "model", "effort", "context", "context long", "compact_at", "notify_on", "machines", "trusted", "provider", "pair on", "pair", "theme dark", "nope", "nope x", "permissions", "paste_pill", "credit", "text size", "size", "zebra", "of your", "mcp_off", "side_model", "judge_model", "plan_model", "bash_timeout")
    if r < .65:
        return pick("/model", "/model m2", "/model m2 high", "/model long m2 none", "/model a b c", "/model long", "/effort", "/effort high", "/effort own", "/effort xx")
    if r < .75:
        return "/kinds " + pick("", "ask", "@ask", "main", "ask model", "ask model m2", "ask model default", "ask tools", "ask tools read, bash", "ask prompt", "nope prompt", "ask for gpt-5*, Claude x.y", "add", "add @security of @ask", "add x", "remove ask", "remove", "ask offered both", "ask what")
    if r < .85:
        return pick("/plugins", "/skills") + " " + pick("", "list", "add", "add x/y", "marketplace add a/b", "marketplace browse c", "marketplace", "remove p1", "remove", "on p1", "off p1", "update", "update p1", "reload", "p1", "what p1", "enable", "disable p2")
    return "/" + pick("tasks", "every 10m go on", "every 0m x", "after 1h30m do", "after x", "schedule", "queue", "rewind", "undo", "fork", "diff", "compact", "compact part", "compact part x", "compact with", "compact with it is so", "compact show me",
                      "session checkpoints", "session checkpoints 2", "session checkpoints #1", "session checkpoints 99", "pr", "pr list", "pr 9", "pr #12", "pr look", "pr update", "pr diff", "pr comment", "pr comment Hi\nthere", "pr post", "pr acme/shop#1", "pr what",
                      "go", "go -", "go cart", "move", "move box", "move stop", "archive", "archived", "archived fix", "tree", "tree run", "doctor", "delete", "links", "resume", "resume fix", "new", "clear", "help", "copy", "copy code", "copy output", "copy command", "find cart", "find", "goal", "goal win", "goal clear", "plan", "plan do it",
                      "autopilot", "chat", "mode", "permissions", "yolo", "login", "usage", "context", "status", "agents", "profiles", "profile full", "trust", "export", "export x.md", "rename Count", "rename", "retry", "btw why?", "side", "side new x", "intent", "intent pin What: a", "intent clear", "intents", "intents run 2", "inbox",
                      "app", "app do it", "machine", "machine box", "machine rm box", "add-dir /x", "send-review", "review", "quit", "exit", "detach", "theme", "vim", "pair", "unread", "keys", "memory", "init", "zzz", "usr/bin/x y", "wrap-up")


def setting(key, kind="text"):
    v = {"flag": pick("true", "false"), "number": str(R.randrange(60)), "list": pick("", "a, b"), "object": pick("", "x")}.get(kind) or pick("", "x", "m2 high", "m1:long", "done, error", "50%", "high", "ask", "auto")
    return {"key": key, "kind": kind, "value": v, "default": "", "set": R.random() < .5, "choices": [], "about": pick("", "about " + key)}


KEYS = [("model", "text"), ("effort", "text"), ("permissions", "text"), ("mode", "text"), ("most_credits", "number"), ("theme", "text"), ("text_size", "text"), ("background", "text"), ("colorblind", "flag"), ("details", "text"),
        ("paste_pill", "number"), ("show_credits", "flag"), ("pair", "flag"), ("notify", "text"), ("notify_on", "list"), ("compact", "flag"), ("compact_at", "text"), ("keep_warm", "flag"), ("sandbox", "flag"), ("allow", "list"),
        ("trusted", "list"), ("plan_model", "text"), ("side_model", "text"), ("judge_model", "text"), ("bash_timeout", "number"), ("machines", "list"), ("skills_off", "list"), ("mcp_off", "list"), ("plugins_off", "list"), ("mcp_servers", "object"),
        ("provider", "object"), ("move_sessions", "flag"), ("odd_one_out", "text"), ("editor_mode", "text")]
VALUE = {"notify": ["away", "always", "off"], "notify_on": ["done, question, error", "done", ""], "permissions": ["ask", "edits", "auto", "all", "never"], "details": ["folded", "some", "all"],
         "model": ["", "m1", "m2", "m2:long", "gpt-5.1:long"], "provider": ["", ""], "paste_pill": ["0", "10", "3", "50"], "move_sessions": ["true", "true", "false"]}


def settings(some=.85):
    out = []
    for k, kind in KEYS:
        if R.random() < some:
            s = setting(k, kind)
            if k in VALUE:
                s["value"] = R.choice(VALUE[k])
            out.append(s)
    return {"path": "/home/me/.bloodcode/config.json", "settings": out}


def kind():
    n = R.choice(["full", "side", "intent", "ask", "ask-small", "sec"])
    return {"name": n, "description": words(), "kind": n.split("-")[0], "models": R.choice([["small"], ["gpt-5*", "x"]]) if "-" in n else [], "offered": pick("", "review", "chat", "both"), "model": pick("", "m2"), "effort": pick("", "high"),
            "tools": R.sample(["read", "bash", "edit", "db/run", "custom", "mcp"], R.randrange(6)), "sent": text(),
            "sizes": [["the prompt of profile \"ask\"", R.randrange(9000)], ["12 skills", pick(0, 700, 60)], ["AGENTS.md", 200], ["the tool read", 60], ["the tool bash", pick(240, 200)], ["tools", 1200]][:R.randrange(7)], "given": n in ("full", "side", "intent", "ask"),
            "path": pick("", "/home/me/.bloodcode/k.md"), "own": R.choice([[], ["model"], ["effort"], ["tools", "prompt"]]), "wrong": pick("", "", "", "It has no prompt.")}


def plugin(n):
    return {"name": n, "version": pick("", "1.2"), "description": text(), "root": "/home/me/p/" + n, "project": R.random() < .3, "brings": "2 skills", "on": R.random() < .6, "own": R.random() < .5, "source": pick("", "acme/" + n, "/home/me/src"),
            "skills": R.choice([[], ["a", "b"]]), "agents": R.choice([[], ["x"]]), "tools": R.choice([[], ["t"]]), "mcp_servers": R.choice([[], ["db"]]), "hooks": R.randrange(2), "unused": R.choice([[], ["lsp"]])}


def skill(n):
    return {"name": n, "description": text(), "path": pick("", "/home/me/s/SKILL.md"), "on": R.random() < .6, "told": R.random() < .7, "named": R.random() < .7, "from": pick("", "user", "project", "plugin", "bloodcode", "claude"), "plugin": pick("", "p1")}


NO_RUNTIME = "The Copilot runtime isn't installed. Run `bloodcode setup` in a terminal."


def answer(method):
    if R.random() < .06:
        return pick("It can't be: " + words(), NO_RUNTIME) if method == "session.open" else "It can't be: " + words()
    f = {
        "session.open": lambda: {"session": pick(S, S, S, "s2"), "joined": R.random() < .3, "past": R.randrange(4), "turns": R.randrange(2), "intent": R.random() < .2, "works": R.choice([0, 5000])},
        "folder.info": lambda: {"cwd": "/home/me/shop", "root": "/home/me/shop", "main": pick("", "/home/me/shop"), "space": R.random() < .15, "trusted": R.random() < .8, "has_files": R.random() < .5,
                                "skills": [{"name": n, "description": words()} for n in R.sample(["tidy", "ship", "review-it", "ask", "intent"], R.randrange(5))], "agents": [{"name": "rewind", "description": text()}][:R.randrange(2)],
                                "profiles": [{"name": "full", "description": words(), "path": pick("", "/home/me/x")}], "kinds": R.choice([[], [{"name": "ask", "description": "asks"}, {"name": "side", "description": "s"}]]),
                                "commands": [{"name": "deploy", "description": words()}][:R.randrange(2)], "mcp_servers": R.choice([[], ["db"]])},
        "folder.files": lambda: {"files": ["a.rs", "src/b.rs", "cart/x.py"]},
        "folder.github": lambda: {"repo": pick("", "acme/shop"), "branch": pick("", "feat/x y")},
        "folder.trust": lambda: {"trusted": True},
        "session.list": lambda: {"sessions": [session() for _ in range(R.randrange(6))] + ([session(S)] if R.random() < .6 else [])},
        "session.find": lambda: {"sessions": [{"id": pick("s2", "s3"), "text": words()}]},
        "pull.list": lambda: {"mine": [{"name": "acme/shop#%d" % n, "title": words(), "by": "me", "draft": R.random() < .3, "ago": R.randrange(10**9)} for n in range(R.randrange(3))], "reviews": [{"name": "b/c#7", "title": words(), "by": "you", "ago": 5000}][:R.randrange(2)]},
        "pull.look": lambda: {"pull": {"name": "acme/shop#142", "state": pick("Open", "Closed"), "newer": R.randrange(3)}},
        "pull.update": lambda: {"pull": {"name": "acme/shop#142", "state": "Open"}},
        "pull.post": lambda: {"url": "https://github.com/x"},
        "pull.read": lambda: {"diff": pick("", "diff --git a/x b/x\nnew file mode 1\n@@ -1 +1 @@\n+a\n-b\ndiff --git \"a/y\" \"b/y\"\ndeleted file\n")},
        "review.read": lambda: {"diff": pick("", "diff --git a/x b/x\n@@ -1 +1 @@\n+a\n"), "branch": pick("", "f"), "base": "main", "commits": [{"sha": pick("ca78db6e5d0f", "abc", "ca78dbü12"), "subject": words()}][:R.randrange(2)], "kept": R.random() < .4},
        "session.archive": lambda: {"sessions": ["s1", "s2", "s3"][:R.randrange(4)], "busy": R.choice([[], [], ["One"], ["One", "Two"]])},
        "session.losses": lambda: {"folders": R.choice([[], ["/x"]]), "losses": R.choice([[], ["1 commit"]])},
        "session.delete": lambda: {}, "move.back": lambda: {},
        "settings.get": settings, "settings.set": settings,
        "kinds.get": None, "kinds.set": None, "kinds.add": None, "kinds.remove": None,
        "session.export": lambda: {"path": "/home/me/x.md"},
        "plugin.list": lambda: {"plugins": [plugin(n) for n in R.sample(["p1", "p2"], R.randrange(3))]},
        "skill.list": lambda: {"skills": [skill(n) for n in R.sample(["p1", "tidy", "p2"], R.randrange(4))]},
        "plugin.add": lambda: R.choice([{"plugin": plugin("p1"), "notes": ["It has hooks."]}, {"offers": [{"name": "o1", "description": text()}, {"name": "o2"}]}]),
        "plugin.update": lambda: {"updated": R.choice([[], ["p1"]]), "same": R.choice([[], ["p2"], ["a", "b"]]), "failed": R.choice([{}, {"p3": "no net", "a": "gone"}])},
        "plugin.remove": lambda: {}, "plugin.switch": lambda: {}, "skill.switch": lambda: {},
    }
    if method.startswith("kinds."):
        ks, seen = [], set()
        for k in [kind() for _ in range(R.randrange(6))]:
            if k["name"] not in seen:
                seen.add(k["name"])
                ks.append(k)
        return {"dir": "/home/me/.bloodcode/agents", "kinds": ks, "tools": [{"name": "read", "about": "reads"}, {"name": "bash", "about": "runs"}, {"name": "kb/*", "about": ""}][:R.randrange(1, 4)]}
    return f.get(method, lambda: {})()


METHODS = ["session.open", "folder.info", "settings.get", "settings.set", "session.list", "folder.files", "pull.list", "pull.look", "pull.update", "pull.post", "pull.read", "review.read", "session.archive", "session.losses", "session.delete", "move.back",
           "kinds.get", "kinds.set", "kinds.add", "kinds.remove", "session.export", "plugin.list", "skill.list", "plugin.add", "plugin.update", "plugin.remove", "plugin.switch", "skill.switch", "folder.github", "folder.trust", "session.find", "session.prompt",
           "session.model", "session.mcp_switch", "session.rule", "session.permissions"]


def going():
    return {"session": pick(S, "s2"), "title": pick("", "Count"), "host": "laptop", "home": "/home/me", "sessions": [{"id": i, "title": "t", "beside": R.random() < .2, "left": R.random() < .2} for i in [S, "s2", "s3"][:R.randrange(1, 4)]],
            "roots": [{"path": "/home/me/shop", "space": R.random() < .3, "bare": pick("", "", "It is too large"), "plots": [{"at": "", "files": R.randrange(3), **({"git": {"branch": pick("", "work"), "ahead": R.randrange(3), "changed": R.randrange(3)}} if R.random() < .8 else {})} for _ in range(R.randrange(3))]}],
            "asks": [{"path": p, "bytes": R.choice([1, 40, 12_345_678]), "secret": R.random() < .5} for p in ["/home/me/shop/.env", "/home/me/shop/data/", "/etc/x", "/home/me/y", "/home/me/shop/a", "/home/me/shop/b"][:R.randrange(7)]],
            "busy": R.choice([[], [S], ["s2"], [S, "s2"]]), "ends": R.choice([[], ["npm run dev", text()]]), "stays": R.choice([[], ["/x"], list("abcdef")])}


def intents():
    ids = ["shop", "pay", "news", "s2", "x", "y", "z", "foot"]
    R.shuffle(ids)
    out = []
    for i in ids[:R.randrange(9)]:
        o = {"id": i, "title": pick("", i, words()), "text": pick("", "it works", "What: a\nDone when: b\nOpen: " + pick("none", "what?")), "open": pick("", "why"), "draft": R.random() < .4, "plain": R.random() < .15, "archived": R.random() < .1,
             "parent": R.choice(["", "", *ids]), "stage": pick("open", "open", "working", "needs_you", "done"), "steps": [{"text": words(), "state": pick("open", "doing", "done")} for _ in range(R.randrange(4))], "from": pick("", *ids), "made": 1}
        if o["parent"] == i:
            o["parent"] = ""
        if R.random() < .5:
            o["why"] = why()
        out.append(o)
    # No rings: each only stands under one that comes before it.
    known = set()
    for o in out:
        if o["parent"] not in known and R.random() < .8:
            o["parent"] = ""
        if o["parent"] in ids and o["parent"] not in known:
            o["parent"] = ""
        known.add(o["id"])
    return {"intents": out, "run": R.random() < .5, "at_once": 2, "paused": pick("", "", "It failed\ntwice"), "inbox": [{"title": "t", "why": why(), "session": pick(*ids, "gone"), "chat": "Chat"} for _ in range(R.randrange(3))]}


def why():
    return {"kind": pick("question", "permission", "says_done", "all_done", "stopped", "failed", "review"), "text": text(), "at": 1}


def pair_step():
    k = R.randrange(12)
    if k < 5:
        whole = R.choice([{"path": pick("a", "b"), "content": "x\n" + words() + "\ny"}, {"path": pick("a", "b"), "old": "1", "new": words() or "n"}, {"path": "a", "edits": [{"old": "3", "new": "three\nfour"}, {"old": "1", "new": "one"}]}])
        t = json.dumps(whole)
        a = R.randrange(len(t) + 1)
        return ["pair", "event", ev("writing", call=pick("1", "2", "3"), tool=pick("write", "edit"), piece=pick(t, t[:a], t[a:]))]
    return R.choice([["pair", "event", ev("tool_end", id=pick("1", "2", "3"), ok=R.random() < .6, output="", ms=1)], ["pair", "event", ev("idle", aborted=False)],
                     ["pair", "event", ev("wrote", root=pick("/w", "/else"), files=files())], ["pair", "toggle"], ["pair", "follow", R.random() < .7], ["pair", "front", R.randrange(3)],
                     ["pair", "file", pick("a", "b"), "1\n2\n3\n" + words()], ["pair", "read", pick("a", "b", "c"), pick("No.", {"path": "/w/a", "text": "1\n3\n", "gone": R.random() < .3})], ["pair", "setting", pick("", "true", "false")],
                     ["pair", "turn", "s2"], ["pair", "of", pick(None, "a")]])


def tree_step():
    i = lambda: pick("shop", "pay", "news", "s2", "x", "y", "s3", "s9")
    return R.choice([["tree take", intents()], ["tree take", intents()], ["tree with", [session() for _ in range(R.randrange(6))] + [session(x) for x in ("pay", "z")][:R.randrange(3)]], ["tree fold", i(), R.random() < .7], ["tree through", i()],
                     ["tree choose", i()], ["tree step", R.random() < .3], ["tree step", False]])


def mid():
    """A message with a word in its midst that may name a skill or a file."""
    before, word, after = pick("use ", "go by\n", "a/b ", "/tidy ", "é ", ""), pick("/", "/t", "/ti", "/tidy", "/sh", "/re", "/ask", "/usr/b", "/it", "@a", "@sr", "/INTENT"), pick("", " and tell", "  x", "\nmore", "x")
    return before + word + after, len((before + word).encode())


def step():
    r = R.random()
    if r < .34:
        return ["event", R.choices([S, "s2", ""], [96, 3, 1])[0], R.choices([None, "a", "b", "@ask"], [84, 9, 4, 3])[0], event()]
    if r < .47:
        m = R.choice(METHODS)
        return ["answer", m, answer(m)]
    if r < .60:
        c = command()
        return R.choice([["command", c[1:]], ["say", c, False], ["type", c, R.choice([len(c.encode()), 99])]])
    if r < .68:
        return ["choose"]
    if r < .78:
        return ["menu", *R.choice([["step", R.random() < .3], ["step", False], ["leap", R.randrange(9), R.random() < .5], ["seek", R.choice(["c", "m", "ü", "1", " ", ""])], ["clear"], ["turn", R.random() < .4], ["size"], ["source", R.random() < .3], ["sort"]])]
    if r < .84:
        return ["say", pick(text(), words(), "!ls -la", "!! make", "@ask why?", "@a", "/", "/mo", "yes", "2", "@src go"), R.random() < .2]
    if r < .87:
        return R.choice([["type", "@a", 2], ["type", "/al", 3], ["type", *mid()], ["type", *mid()], ["type", words(), 99], ["type", "", 0], ["pasted", "\n".join(["l"] * R.choice([1, 9, 10, 60]))]])
    if r < .88:
        return ["weighed", "", pick("me@box", "", "ssh://gpu:22/x"), {"session": S, "alone": R.random() < .2, "bare": R.random() < .2, "files": []}, going(), {"host": "box", "home": "/home/you",
                "roots": [{"path": pick("", "/home/you/shop"), "how": pick("new", "there", "beside", "bare"), "why": pick("", "~/shop there has changes", "über")}], "misses": R.choice([[], ["The program cargo"]])}]
    if r < .90:
        return R.choice([["targets", S, pick("", "box", "bo", "gpu", "here", "x\"y", " box "), [["me@box", "box", None], ["me@boxer", "boxer", None], ["gpu", "gpu", pick("", "It is off.")], ["", "", None]][:R.randrange(5)]],
                         ["leg", "waiting"], ["leg", "sending", R.randrange(99), R.choice([0, 100, 5_000_000])], ["leg", "away", "me@box"], ["leg", "placing"], ["leg", "settling"], ["carried", None], ["carried", "It broke."], ["carried", ["x stays."]], ["carried", []]])
    if r < .93:
        return R.choice([["parts", settings(.5)["settings"]], ["toggled", pick("", "a, b", "a,b ,, c", " a"), pick("a", "b", "")], ["wish", pick("", "3", "run", "run 3", "run  3", "run x", "runs 3", "0", "+4", "pause", "undo", "99999999999999999999", words())], ["allow", "s", "q", R.random() < .5]])
    return R.choice([["escape"], ["escape"], ["interrupt"], ["tick", R.choice([1, 700, 1000, 1500, 40_000])], ["tick", 1000], ["key", R.choice("123456789yn")], ["give", R.randrange(4)], ["step answer", R.random() < .3], ["turn answer", R.random() < .3], ["tick answer"], ["amend"], ["decline"],
                     ["page", R.random() < .3], ["edits"], ["stop"], ["unread"], ["recall", R.random() < .7], ["force"], ["waiting"], ["fold", R.randrange(12), R.random() < .3], ["fold", R.randrange(12), False], ["thoughts"], ["unfold"], ["scrolls", R.randrange(4), R.randrange(12)], ["scrolls", 0, 99], ["back"], ["close menu"], ["take"], ["take"], ["since", R.randrange(9)], ["background"],
                     ["mode"], ["permissions"], ["focus", R.random() < .5], ["look", R.random() < .5], ["sees", R.random() < .5], ["lost"], ["reconnect"], ["history"], ["set", pick("theme", "context", "model"), pick("", "long", "m2")], ["copy", pick("", "code", "output", "command", "x")], ["copy id"],
                     ["open agent", R.randrange(9)], ["handed", R.choice(IDS)], ["found"], ["pull", pick("acme/shop#1", "https://github.com/a/b/pull/7")], ["review", R.randrange(4)], ["page of settings", R.random() < .3], ["host", pick("", "", "box")], ["complete"]])


# What a command asks for, and the event that answers it.
ASKS = [("/settings", ["settings.get", "settings.set"]), ("/kinds", ["kinds.get", "kinds.set", "kinds.add", "kinds.remove"]), ("/plugins", ["plugin.list", "plugin.add", "plugin.update", "plugin.remove", "plugin.switch"]),
        ("/skills", ["skill.list", "plugin.add", "plugin.update", "skill.switch"]), ("/pr", ["pull.list", "pull.look", "pull.update"]), ("/resume", ["session.list"]), ("/archive", ["session.list", "session.archive"]), ("/links", ["session.list"]),
        ("/go", ["session.list"]), ("/review", ["session.list"]), ("/delete", ["session.losses"]), ("/app", ["folder.github"]), ("/trust", ["folder.trust"]), ("/export", ["session.export"]), ("/new", ["session.open"]), ("/clear", ["session.open"])]
TELLS = [("/rewind", "points"), ("/undo", "points"), ("/fork", "points"), ("/diff", "points"), ("/compact part", "points"), ("/mcp", "mcp"), ("/allow", "rules"), ("/ask", "rules"), ("/permissions", "rules"), ("/model", "models"), ("/session c", "checkpoints"),
         ("/schedule", "schedules"), ("/usage", "quota"), ("/context", "context"), ("/queue", "queue")]
AFTER = ["settings.set", "settings.get", "kinds.set", "kinds.remove", "plugin.switch", "skill.switch", "plugin.remove", "plugin.update", "plugin.add", "plugin.list", "session.archive", "session.delete", "move.back", "pull.post", "session.open", "review.read"]


def of(name):
    while True:
        e = R.choice(EVENTS)()
        if e["event"] == name:
            return ["event", S, None, e]


def tell(name, **k):
    return ["event", S, None, ev(name, **k)]


def some(*all):
    """These steps, a few of them left out."""
    return [x for x in all if R.random() < .93]


def moves():
    return [R.choice([["menu", "step", R.random() < .3], ["menu", "seek", R.choice(["c", "1", "x", ""])], ["menu", "source", R.random() < .3], ["menu", "sort"], ["menu", "leap", 9, False]]) for _ in range(R.randrange(4))]


def answers():
    return [R.choice([["key", R.choice("1234567")], ["give", R.randrange(5)], ["step answer", R.random() < .3], ["step answer", False], ["turn answer", R.random() < .4], ["tick answer"], ["amend"], ["type", pick("5", "-2.50", "1e3", "no", words()), 99],
                      ["say", pick("7", "yes", "3.0", words()), False], ["page", R.random() < .4], ["tick", 700], ["decline"], ["escape"], ["choose"], ["edits"], ["complete"]]) for _ in range(R.randrange(1, 9))]


def opening():
    o = {"beside": "s0", "side": pick("side", "side", "intent", "ask"), "anew": R.random() < .5, "model": pick("", "m2"), "effort": pick("", "high"), "like_model": "m1", "env": {"B": "2", "A": "1"}, "dirs": ["/x"]}
    if R.random() < .3:
        o["beside"] = ""
    if R.random() < .3:
        o["permissions"] = pick("ask", "all")
    return ["begin", o, R.random() < .6, pick("", "", S)]


OPENED = lambda: [["answer", "session.open", {"session": S, "intent": R.random() < .2}], ["answer", "folder.info", {"trusted": True, "skills": [{"name": "intent", "description": "x"}], "kinds": R.choice([[], [{"name": "ask"}, {"name": "side"}]])}], ["answer", "session.list", {"sessions": [session() for _ in range(3)]}],
                  ["answer", "settings.get", settings()], tell("ready", model="m1", effort="", cwd="/home/me/shop", resumed=False)]
BESIDE = ["new", "clear", "delete", "resume", "archive", "intent", "intent pin What: a", "intent pin", "side", "side new x", "btw why?", "move box", "go -", "fork", "help", "tasks", "intents", "/pr", "settings", "model", "app", "write", "find x", "tidy", "ship it", "x"]

FLOWS = [
    lambda: some(opening(), *OPENED(), ["say", words(), False], tell("busy"), tell("answer", text="So:\n\n```intent\nWhat: a\nDone when: b\n```\nand " + words()), tell("idle", aborted=False), ["say", "/" + R.choice(BESIDE), False], *moves(), ["choose"],
                 ["answer", "session.list", {"sessions": [session() for _ in range(3)]}], *moves(), ["choose"], ["type", "/" + pick("", "i", "s", "de"), 9], ["complete"], ["say", pick("@ask why", "/intent pin What: b\nc", "/delete", "/new"), False], *OPENED(), ["say", "/" + R.choice(BESIDE), False]),
    lambda: some([pick("beside", "beside", "of session"), pick("side", "intent", "ask", "s2"), R.random() < .5], *OPENED(), of("user"), tell("delta", text="a\n```int"), tell("delta", text="ent\nWhat"), tell("answer", text="a\n```intent\nWhat: x\n```"), ["write intent", words()], ["command", R.choice(BESIDE)]),
    lambda: some(tell("tool_start", id="a", tool="agent", args="Look"), ["conversation", "a"], ["is agent", R.choice([ev("agent", call="a", title="Look", name="", model=pick("", "m2"), used=tally())])], of("answer"), tell("busy"), ["type", words(), 99], ["say", pick("go on", "!ls", "/model m2", "/find x", "/tmp/x y", "/help"), R.random() < .5], ["within", "a"],
                 of("queue"), pick(["force"], ["recall", True], ["escape"], ["interrupt"]), ["within", "a"], of("permission"), ["tick", 900], ["key", "1"], ["within", "a"]),
    lambda: some(["stand under", "s2"], ["as here"], *OPENED(), ["files", R.sample(["/home/me/shop/a.rs", "/x/y z.png", "rel.txt", "/home/me/shop/pic.PNG"], 2)], ["intent line", pick("\n- What: the ü\nWhy: b", "ask", "side", "m1:long", text())]),
    lambda: some(["command", pick("rewind", "rewind", "undo", "fork", "diff")], of("points"), *moves(), ["choose"], ["event", S, None, ev("plan", at=pick("t0", "t1", "t2", "back"), files=files(), left=R.choice([[], ["big"]]), why=pick("", "", "x"))],
                 *moves(), ["choose"], of("moved"), ["answer", "session.open", {"session": "s2"}]),
    lambda: some(["command", "compact part"], of("points"), *moves(), ["choose"], of("points"), *moves(), ["choose"], *moves(), ["choose"]),
    lambda: some(["say", "/session checkpoints" + pick("", " 1", " #2", " x"), False], of("checkpoints"), *moves(), ["choose"], of("checkpoints"), ["escape"]),
    lambda: some(["tick", 5000], tell("busy"), tell("tool_start", id="a", tool="agent", args="Look at it\nall"), of("agent"), ["event", S, "a", ev("tool_start", id="b", tool=pick("agent", "bash", "read"), args="Read")], ["event", S, "b", ev("tool_start", id="c", tool="bash", args="ls")],
                 tell("tasks", list=[{"id": "agent-1", "call": "a", "log": ""}, {"id": "task-1", "call": pick("d", "q"), "command": "npm run dev", "log": "/tmp/1.log"}]), tell("tool_end", id="a", ok=True, output="at work as agent-1; you are told when it is done", ms=1),
                 of("schedules"), ["tick", 22_400], ["command", "tasks"], *moves(), pick(["stop"], ["choose"], ["tick", 1000]), ["event", S, "a", ev("tool_end", id="b", ok=R.random() < .6, output="agent done, 0 commands", ms=5)], ["event", S, "a", ev("idle", aborted=R.random() < .3)],
                 tell("idle", aborted=False), ["tick", 60_000], tell("tasks", list=[]), ["stop"], ["tick", 1000], ["command", "tasks"], *moves(), ["choose"], ["handed", "a"]),
    lambda: some(["say", "/resume" + pick("", " fix", " cart"), False], ["answer", "session.list", {"sessions": [session("s%d" % n) for n in range(2, R.randrange(3, 9))]}], *moves(), *moves(), ["answer", "session.find", {"sessions": [{"id": "s3", "text": "here"}]}], ["unread"], ["copy id"], *moves(), ["choose"],
                 ["answer", "session.open", {"session": "s3", "joined": True, "past": 2, "turns": 1}]),
    lambda: some(["say", pick("/archived", "/archived fix", "/links", "/go", "/go cart", "/review"), False], ["answer", "session.list", {"sessions": [session() for _ in range(R.randrange(1, 7))] + [session(S)]}], *moves(), ["choose"], ["answer", "session.archive", answer("session.archive")], ["answer", "session.open", {"session": "s3"}],
                 ["answer", "review.read", answer("review.read")], *moves(), ["choose"]),
    lambda: some(tell("user", text="hi"), ["command", pick("archive", "delete")], ["answer", "session.archive", answer("session.archive")], ["answer", "session.losses", answer("session.losses")], *moves(), ["choose"], ["answer", "session.delete", {}], ["answer", "session.archive", answer("session.archive")], ["answer", "session.open", {"session": "s4"}]),
    lambda: some(of("pull"), of("notes"), ["command", pick("pr post", "pr", "pr comment " + text(), "pr diff", "pr look")], *moves(), ["choose"], ["answer", "pull.post", {"url": "u"}], ["answer", "pull.look", answer("pull.look")], ["answer", "pull.list", answer("pull.list")], *moves(), ["choose"]),
    lambda: some(tell("busy"), of(pick("question", "question", "permission")), ["tick", 800], *answers(), *answers(), of("question"), ["tick", 800], *answers()),
    lambda: some(tell("busy"), of("permission"), of("permission"), of("question"), ["tick", 800], *answers(), of("settled"), of("answered"), ["tick", 800], *answers()),
    lambda: some(tell("busy"), ["say", words(5) or "x", R.random() < .5], of("queue"), ["say", pick("/model m2", "/compact", "/new", "/rewind", "/goal win", "!ls", words(5)), R.random() < .5], of("queue"), ["say", words(), False], R.choice([["recall", True], ["force"], ["waiting"], ["escape"]]),
                 of("taken_back"), tell("idle", aborted=R.random() < .5), of("queue"), tell("due", to=0, id=R.randrange(1, 6), line=pick("/new", "/rewind", "/compact"))),
    lambda: some(["say", "/mcp", False], of("mcp"), *moves(), ["choose"], *moves(), ["choose"], ["say", "/mcp", False], of("mcp")),
    lambda: some(["say", pick("/allow", "/permissions", "/ask"), False], of("rules"), ["menu", "leap", 9, False], ["choose"], *moves(), ["choose"], *moves(), ["choose"]),
    lambda: some(["command", "model"], of("models"), *moves(), ["menu", "turn", R.random() < .3], ["menu", "turn", False], ["menu", "size"], ["choose"], of("model_changed"), ["command", "effort"], *moves(), ["choose"]),
    lambda: some(["command", "settings"], ["answer", "settings.get", settings()], ["menu", "leap", R.randrange(40), False], ["choose"], *moves(), ["choose"], ["answer", "settings.set", settings()], *moves(), ["choose"], ["say", pick("50", "x, y", ""), False], ["escape"], ["answer", "settings.set", settings()]),
    lambda: some(["command", "kinds"], ["answer", "kinds.get", answer("kinds.get")], *moves(), ["choose"], *moves(), ["choose"], *moves(), ["choose"], ["answer", "kinds.set", answer("kinds.set")], *moves(), ["choose"], ["escape"], of("models"), *moves(), ["choose"]),
    lambda: some(["command", pick("plugins", "skills")], ["answer", "plugin.list", answer("plugin.list")], ["answer", "skill.list", answer("skill.list")], *moves(), ["choose"], *moves(), ["choose"], ["answer", "plugin.switch", {}], ["answer", "skill.switch", {}], ["answer", "plugin.update", answer("plugin.update")], ["answer", "plugin.remove", {}], *moves(), ["choose"]),
    lambda: some(tell("busy"), tell("user", text="one"), tell("delta", text="half"), of("queue"), ["lost"], ["reconnect"], tell("user", text="one"), ["answer", "session.open", {"session": S, "joined": R.random() < .5, "past": 2}], tell("user", text="one"), tell("ready", model="m1", effort="", cwd="/home/me/shop", resumed=True), of("queue")),
    lambda: some(tell("user", text="one"), tell("answer", text="two"), tell("user", text="three"), tell("answer", text="four"), of("pill"), of("user"), of("pill"), ["fold", R.randrange(6), False], of("pill_read"), ["scrolls", 0, R.randrange(9)], of("pill_read"), ["scrolls", R.randrange(3), 30], of("pill_read"), of("compacted"), of("pill_gone")),
    lambda: some(tell("tool_start", id="a", tool="read", args="a.rs"), tell("tool_end", id="a", ok=True, output="x", ms=1), tell("tool_start", id="b", tool="read", args="b.rs, lines 1-3"), tell("tool_end", id="b", ok=True, output="y", ms=1), tell("tool_start", id="c", tool="read", args="a.rs, line 9"),
                 tell("tool_end", id="c", ok=R.random() < .7, output="z", ms=1), tell("answer", text="so"), ["fold", R.randrange(5), False], ["fold", R.randrange(5), False], ["escape"], ["thoughts"], ["unfold"]),
    lambda: some(["say", "/find " + pick("one", "o", "it"), False], ["say", "/find", False], ["found"], ["type", "/fi", 3], ["complete"]),
    lambda: some(["say", words(3) or "go", False], pick(tell("busy"), of("tasks"), of("permission"), tell("idle", aborted=False)), pick(["command", "sub"], ["command", "cd /tmp"], ["command", "new"], ["command", "go -"], ["command", "resume"], ["command", "fork"]),
                 ["answer", "session.list", answer("session.list")], pick(["choose"], ["take"]), of("moved"), ["say", words(3), False], ["command", "resume"], ["answer", "session.list", answer("session.list")], *moves(), ["choose"], ["event", "s2", None, ev("user", text="elsewhere")],
                 ["answer", "session.open", {"session": pick("s2", "s3")}], ["event", "s3", None, ev("user", text="here")], ["answer", "session.open", {"session": pick(S, "s2", "s3")}], ["command", "go -"], ["answer", "session.open", {"session": S}]),
    lambda: some(tell("user", text="one"), tell("title", text="The parser"), tell("busy"), ["command", "fork"], of("points"), *moves(), ["choose"], tell("moved", to="s2", how="fork", text=""), ["answer", "session.open", {"session": "s2"}], ["event", "s2", None, ev("ready", model="m1", effort="", cwd="/home/me/shop", resumed=True)],
                 ["tick", 1500], ["command", "go -"], ["answer", "session.open", {"session": S}]),
    lambda: some(["command", pick("new", "clear", "sub")], ["answer", "session.open", NO_RUNTIME], ["choose"], ["answer", "runtime.install", pick("No way there.", {}, {})], pick(["choose"], ["escape"], ["tick", 1]), ["answer", "runtime.install", {}], ["answer", "session.open", {"session": S}],
                 tell("ready", model="m1", effort="", cwd="/home/me/shop", resumed=False)),
    lambda: some(["command", "kinds"], ["answer", "kinds.get", answer("kinds.get")], *moves(), pick(["choose"], ["take"]), ["menu", "leap", R.randrange(6), False], pick(["choose"], ["take"]), *moves(), ["choose"], ["answer", "kinds.set", answer("kinds.set")], of("models"), ["escape"], ["back"], ["escape"], ["escape"]),
    lambda: some(["command", pick("settings", "settings model", "settings size", "settings credit")], ["answer", "settings.get", settings()], ["menu", "leap", R.randrange(40), False], pick(["choose"], ["take"]), of("models"), ["choose"], of("models"), ["escape"], ["back"], ["answer", "settings.set", settings()], ["escape"], ["escape"]),
    lambda: some(["answer", "folder.info", answer("folder.info")], ["type", *mid()], *moves(), pick(["choose"], ["complete"], ["take"]), ["type", *mid()], pick(["choose"], ["complete"]), ["say", mid()[0], False]),
    lambda: some(["say", words(4) or "x", False], tell("busy"), of("queue"), pick(tell("error", text="It can't be reached.", way="retry"), ["escape"]), tell("idle", aborted=R.random() < .5), of("queue"), ["say", "/doctor", False], tell("tool_start", id="own-1", tool="!", args="bloodcode doctor"), of("queue"), ["command", "rename"], tell("title", text="The parser"), ["command", "rename"]),
    lambda: some(["say", "/plan do it", False], tell("mode", mode="plan", permissions="ask"), tell("busy"), tell("answer", text="# Plan"), tell("idle", aborted=False), of("landed"), *moves(), ["choose"]),
]


def script():
    FOCUS[:] = R.sample(EVENTS, R.randrange(3, 9)) + [e for e in EVENTS if R.random() < .5 and e()["event"] in ("busy", "idle", "tool_start", "tool_end", "user", "answer")]
    k = R.random()
    if k < .08:
        return [tree_step() for _ in range(25)]
    if k < .16:
        return [pair_step() for _ in range(25)]
    out = []
    if R.random() < .9:
        out += [["found"], ["answer", "session.open", {"session": S}], ["answer", "folder.info", answer("folder.info")], ["answer", "settings.get", settings()], ["event", S, None, ev("ready", model="m1", effort="", cwd="/home/me/shop", resumed=False)]]
        if isinstance(out[2][2], str):
            out[2][2] = {}
    # What is asked for is mostly answered, and with what fits.
    for _ in range(R.randrange(20, 80)):
        if R.random() < .25:
            out += R.choice(FLOWS)()
        one = step()
        out.append(one)
        if one[0] in ("command", "say") and R.random() < .9:
            line = one[1] if one[0] == "say" else "/" + one[1]
            for begins, all in ASKS:
                if line.startswith(begins):
                    out += [["answer", m, answer(m)] for m in all]
            for begins, name in TELLS:
                if line.startswith(begins):
                    out.append(of(name))
        if one[0] == "choose" and R.random() < .8:
            out += [["answer", m, answer(m)] for m in R.sample(AFTER, 5)]
            if R.random() < .3:
                out.append(of("plan"))
    return out


def main(R, script):
    """Has both go through what `script` makes up with `R`."""
    rust, blood = sys.argv[1:3]
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    many = int(sys.argv[4]) if len(sys.argv) > 4 else 200
    R.seed(seed)
    d = tempfile.mkdtemp(prefix="views")
    steps = os.path.join(d, "steps")
    with open(steps, "w") as f:
        f.write("\n\n".join("\n".join(json.dumps(s, ensure_ascii=False) for s in script()) for _ in range(many)))
    env = {**os.environ, "RUST_BACKTRACE": "0"}
    subprocess.run([rust, steps, d + "/rust"], check=True, env=env, stderr=subprocess.DEVNULL)
    # Ours ends with a trap where Rust panics. The script where it did is left out, and the rest goes on.
    parts = open(steps).read().split("\n\n")
    out, at, trapped = [], 0, []
    while at < len(parts):
        with open(d + "/rest", "w") as f:
            f.write("\n\n".join(parts[at:]))
        r = subprocess.run([blood, d + "/rest"], capture_output=True, text=True, errors="replace")
        done = r.stdout.split("\n\n")
        if r.returncode == 0:
            out += done
            break
        n = r.stdout.count("\n\n")
        trapped.append((at + n, r.stderr.split("\n")[0]))
        out += done[:n] + [done[n] + '["trapped"]' if len(done) > n else '["trapped"]']
        at += n + 1
    with open(d + "/blood", "w") as f:
        f.write("\n\n".join(out))
    # Lines are parted by \n alone: a text may hold other letters that part lines for Python.
    a, b = (open(d + "/" + n, encoding="utf-8").read().split("\n\n") for n in ("rust", "blood"))
    wrong = {}
    lines = 0
    for i, (x, y) in enumerate(zip(a, b)):
        x, y = x.split("\n"), y.split("\n")
        last = 0
        for k in range(max(len(x), len(y))):
            p, q = (x[k] if k < len(x) else "", y[k] if k < len(y) else "")
            lines += 1
            if p.startswith('["step"'):
                last = k
            if p == '["panicked"]' and q == '["trapped"]':
                break
            if p == '["panicked"]':
                wrong.setdefault("the Rust app panics", []).append((i, last, x, y, k))
                break
            if p != q and (not p or not q or json.loads(p) != json.loads(q)):
                key = (json.loads(x[last])[1][:1] + (json.loads(p)[:2] if p else ["nothing"]))
                wrong.setdefault(json.dumps(key)[:90], []).append((i, last, x, y, k))
                break
    for at, why in trapped[:20]:
        print(f"script {at}: {why}")
    print(f"{len(a)} scripts, {lines} lines, {sum(map(len, wrong.values()))} differ, in {d}")
    for key, all in sorted(wrong.items(), key=lambda w: -len(w[1])):
        i, last, x, y, k = min(all, key=lambda w: w[4])
        print(f"\n--- {len(all)}x {key}  (script {i}, line {k})")
        print("  step  " + x[last][:600])
        for name, z in (("rust ", x), ("blood", y)):
            print(f"  {name} " + (z[k] if k < len(z) else "(no more)")[:900])


if __name__ == "__main__":
    main(R, script)
