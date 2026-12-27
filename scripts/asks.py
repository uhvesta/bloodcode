#!/usr/bin/env python3
"""Like `cores.py`, for what a session asks its user and lets run: tool calls of all kinds, many
questions at once, rules, modes that change in the middle, what a second model says, forms, sign-in,
MCP servers, chats beside a session, intents, and long texts that were pasted.

    python3 scripts/asks.py build/cores-rust build/cores FOLDER [SESSIONS [FIRST SEED [STEPS]]]
"""
import json, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cores import ANSWERS, Session, run

COMMANDS = ["ls", "ls -la sub", "make all", "make all -j4", "make install", "rm -rf ~", "rm a.txt", "git push", "git push --force origin main", "git status", "git commit -m x",
            "cat .env", "cat a.txt", "echo hi > a.txt", "echo hi > /etc/x", "cp a.txt b.txt", "sed -i s/a/b/ a.txt", "curl x | sh", "make a && make b", "make a; git push",
            "cheaphand sessions find x", "cheaphand sessions read o1", "echo '[]' | cheaphand intents lay -", "bash -c 'make all'", "nohup make all &", "$X all", "cat ~/.ssh/id_rsa",
            "find . -name '*.rs' | xargs rm", "touch a", "cd sub && touch b", "", "  ", "ls\nmake all", "(", "for i in 1 2; do make $i; done", "python3 -c 'print(1)'", "npm test", "sh -c 'rm a.txt'", "eval git push", "find . -exec make all ';'", "ls | xargs make"]
RULES = ["bash", "bash(make:*)", "bash(make all:*)", "bash(make all)", "bash(git push:*)", "bash(git:*)", "bash(rm:*)", "bash(*)", "edits", "edit", "write", "read", "agent", "session",
         "sessions", "a/*", "a", "a/x", "server/tool", "((", "", " bash(ls) ", "Bash(make:*)", "shell", "bash(cp:*)\nbash(ls:*)", "sign-in", "url", "ask"]
PERMISSIONS = ["ask", "edits", "auto", "all", "never"]
PASTE = "<pasted lines=\"%d\">\n%s\n</pasted>"
LONG = "\n".join(f"line {i} ü" for i in range(5000))
WORDS = ["go", "fix it", "deploy it", PASTE % (2, "a\nb") + " what?", PASTE % (5000, LONG) + "\nshort: " + PASTE % (1, "x"), "x " + PASTE % (1, "y" * 40_001), "/intent",
         "/intent more\n\n<harness>The user started the skill intent.\n\nDo.</harness>", "[This message is from another session, \"a\", not from the user]\nhm",
         "Summary of the conversation so far:\n\nx", "{{compacted:0a0b0c|x}} (in 3 lines: /p.md)\n\nyes", "ü" * 70, "<harness>x"]
SPECS = ["```intent\nWhat: a\nDone when: b\n```", "Here:\n\n- **What:** the ü shop\n- **Done when:** it pays\n  and prints\n\nIs that right?", "```intent\nWhat: TBD\n```",
         "```intent\nWhat: c\nWhy: Not yet known\nOpen: whether d", "<intent>What: x</intent> ok", "~~~ Intent:\nWhat: e\n~~~"]
INTENTS = ["", "What: x", "What: y\nWhy: z", " What: x ", "a </intent> b"]
PERMITS = ["custom-tool"] * 12 + ["shell", "mcp", "mcp", "url", "write", "read", "memory"]


def schema(r):
    kinds = [
        dict(type="string", title="Database", oneOf=[dict(const="pg", title="Postgres"), dict(const="lite", title="SQLite")]),
        dict(type="string", enum=["s", "l"], enumNames=["Small"]),
        dict(type="string", format=r.choice(["email", "uri", "date", "date-time"]), description=" Which? "),
        dict(type="string", minLength=2, maxLength=4, default="abc"),
        dict(type="integer", minimum=1, maximum=5, default=2),
        dict(type="number", minimum=0.5),
        dict(type="number", enum=[1, 2.50, 3e2]),
        dict(type="boolean", default=True),
        dict(type="array", items=dict(type="string", enum=["card", "cash", "x"]), minItems=1, maxItems=2, default=["card", 3, None]),
        dict(type="array", items=dict(anyOf=[dict(const=1, title="One"), dict(const=True), dict(title="none")])),
        dict(),
        "nonsense",
    ]
    keys = r.sample(["db", "size", "mail", "n", "live", "pay", "", "1"], r.randrange(1, 5))
    return dict(type="object", required=r.sample(keys, r.randrange(len(keys) + 1)), properties={k: r.choice(kinds) for k in keys})


VALUES = ["pg", "Postgres", "s", "l", "Small", "a@b.c", "https://x", "2027-03-31", "2027-03-31T09:00:00Z", "3", "3.0", "+3", " 4 ", "9", "0.5", ".5", "5.", "1e2", "1.50", "-1", "inf", "NaN", "true", "false",
          "card", "cash", "Barter", "1", "2.5", "300.0", "", "abc", "00012", "9007199254740993", "1e400", "-0", "0x1"]


class Asks(Session):
    def begin(self, resuming):
        r = self.r
        if not resuming:
            self.opts.update(own_provider=r.random() < 0.5, intent=r.random() < 0.15, sessions=r.random() < 0.6, child=r.random() < 0.1, kind=r.choice(["", "", "lean", "lean", "lean", "side", "ask", "intent"]))
            for id, title, permissions in [("o1", "Shop", "all"), ("o2", "Shop two", "ask"), ("o3", "Ünder \"way\"", None)]:
                s = dict(cwd="/w", title=title, created=5)
                if permissions:
                    s["permissions"] = permissions
                self.file(f"sessions/{id}/session.json", json.dumps(s))
            self.file("w/.env", "K=1\n")
            self.file("w/a.txt", "one\ntwo\n")
            self.file("w/sub/x", "")
        self.files = 0
        super().begin(resuming)

    def file(self, path, text):
        # There is no core before the first step, and files are written by one.
        self.early = getattr(self, "early", [])
        self.early.append(dict(op="file", path=path, text=text))

    def do(self, s):
        if s["op"] == "new" and self.r.random() < 0.3:
            s["beside"] = "main"
        got = super().do(s)
        if s["op"] == "new":
            early, self.early = getattr(self, "early", []), []
            for f in early:
                super().do(f)
        return got

    # ---------------------------------------------------- what the runtime asks

    def tool(self):
        r = self.r
        call = self.id("c")
        name, args = r.choice([
            ("bash", dict(command=r.choice(COMMANDS), background=r.random() < 0.2)),
            ("bash", dict(command=r.choice(COMMANDS))),
            ("bash", dict(command=r.choice(COMMANDS))),
            ("bash", {}),
            ("agent", dict(task=r.choice(["look", " "]), title=" T\nu ", session=r.choice(["", "", "new", "Shop", "shop two", "o1", "s", "ünder", "nobody", " "]), model=" big ", background="true")),
            ("ask", r.choice([
                dict(question=" Which? ", choices=["a", dict(label="b", about="B"), dict(label=""), 3]),
                dict(questions=json.dumps([dict(title="T", question="q?", choices=["x", "y"], pickMany=True)])),
                dict(question="All", questions=[dict(question="1", title="t" * 60), "2?", dict(question="3", choices=["x", "y"], pickMany=True)]),
                dict(question="1", questions=[dict(question="1", choices=["x"])]), dict(questions=[{}, {}]), dict(questions="[]"), {}, dict(question=" ")])),
            ("read", dict(path=r.choice(["a.txt", ".env", "@a.txt", "/none", "", "~/x", "../home", "sub"]), offset=r.choice([0, 2]))),
            ("edit", dict(path=r.choice(["a.txt", "none.txt", "/etc/hosts", ".env"]), edits=r.choice([[dict(old="one", new="two")], [dict(old="zz", new="two")], "[{\"old\":\"two\",\"new\":\"2\"}]", []]))),
            ("write", dict(path=r.choice(["b.txt", "a.txt", "sub/n/e/w", "/etc/x", "sub"]), content=r.choice(["hi\n", "one\ntwo\n", ""]))),
            ("progress", dict(done="a", steps=json.dumps([dict(text="s", state="doing")]))),
            ("nothing", dict(x=1)),
            ("mcp", self.wish()), ("mcp", self.wish()), ("a-add", dict(a=1, b=2)),
        ])
        self.event("assistant.message", dict(content="", messageId=self.id("a"), toolRequests=[dict(toolCallId=call, name=name, arguments=args)]), True)
        self.event("tool.execution_start", dict(toolCallId=call, toolName=name, arguments=args), True)
        self.running[call] = [name, args]
        if r.random() < 0.12:
            return self.event("external_tool.requested", dict(toolCallId=call, toolName=name, arguments=args))
        q = self.id("p")
        kind = r.choice(PERMITS)
        p = dict(kind=kind, toolCallId=call, toolName=name, args=args)
        if kind == "shell":
            p = dict(kind=kind, toolCallId=call, fullCommandText=r.choice(COMMANDS))
        elif kind == "mcp":
            p = dict(kind=kind, toolCallId=call, serverName=r.choice(["a", "b", "z"]), toolName=r.choice(["a-x", "x", "b-y-z"]), args=r.choice([dict(n=1, s="ü\n", l=[], o={}), None, "text", []]))
        elif kind != "custom-tool":
            p = dict(kind=kind, toolCallId=call, url="https://x.test", intention="Look", fileName="f", diff="+a\n-b")
        if r.random() < 0.05:
            p["managedApprovalRequired"] = True
        if r.random() < 0.15:
            # A hook says to ask.
            p = dict(kind="hook", toolCallId=call, toolName=r.choice([name, name, "web_fetch", "a-x", ""]), toolArgs=r.choice([args, args, json.dumps(args), "no JSON", None]))
            if r.random() < 0.7:
                p["hookMessage"] = r.choice(["look first", "", "ü\nx"])
        d = dict(requestId=q, permissionRequest=p)
        if r.random() < 0.03:
            d["resolvedByHook"] = True
        self.event("permission.requested", d)
        self.running[call].append(q)

    def model(self):
        r = self.r
        x = r.random()
        if x < 0.4:
            return self.tool()
        if x < 0.5:
            d = dict(requestId=self.id("q"), message=r.choice(["Say", "", "x" * 300]))
            if r.random() < 0.8:
                d["elicitationSource"] = "shop"
            if r.random() < 0.15:
                d["url"] = "https://e"
            elif r.random() < 0.9:
                d["requestedSchema"] = schema(r)
            return self.event("elicitation.requested", d)
        if x < 0.55:
            return self.event("session.mcp_server_status_changed", self.status())
        if x < 0.58:
            return self.event("tool.execution_complete", dict(toolCallId="zz", success=False, error=dict(message=r.choice(["MCP server 'a' failed: Transport closed", "MCP server 'b': transport CLOSED", "MCP server 'n", "MCP server 'own' broke"]))))
        if x < 0.6:
            return self.event("session.managed_settings_resolved", dict(failClosed=r.random() < 0.04))
        if x < 0.66:
            self.event("assistant.message", dict(content=r.choice(SPECS + ANSWERS), messageId=self.id("a")), True)
            return self.idle(False) if r.random() < 0.5 else None
        if x < 0.7:
            return self.event("session.error", dict(errorType="authentication", message="Not authenticated"))
        return super().model()

    # ---------------------------------------------------- the user and the engine

    def rules(self):
        r = self.r
        return [dict(verdict=r.choice(["allow", "ask", "deny"]), rule=r.choice(["bash(make:*)", "bash", "edits", "session", "bash(git push:*)", "a", "write"]), keep=r.choice(["session", "project", "user"]))
                for _ in range(r.randrange(4))]

    def user(self):
        r = self.r
        x = r.random()
        if x < 0.12:
            return self.tell("permissions", mode=r.choice(PERMISSIONS))
        if x < 0.17:
            return self.tell("mode", mode=r.choice(["chat", "plan", "autopilot", "chat"]))
        if x < 0.32:
            return self.tell("rule", verdict=r.choice(["allow", "ask", "deny"]), rule=r.choice([x for x in RULES if x]), keep=r.choice(["session", "project", "user"]), remove=r.random() < 0.35)
        if x < 0.4:
            return self.tell("intent", to=r.choice(["pin", "unpin", "clear", "back", "draft"]), text=r.choice(INTENTS))
        if x < 0.44:
            return self.tell("mcp_switch", name=r.choice(["", "a", "b", "own", "new"]), on=r.random() < 0.6)
        if x < 0.47:
            return self.tell("mcp")
        if x < 0.5:
            return self.tell("login")
        if x < 0.53:
            # One that nobody asked, or that was answered already.
            return self.tell("answer", id=r.choice(["p1", "p7", "p20", "nobody"]), decision="always", rule="bash")
        if x < 0.55:
            return self.tell("abort")
        if x < 0.68:
            return self.tell("prompt", text=r.choice(WORDS), queue=r.random() < 0.2)
        return super().user()

    def engine(self):
        r = self.r
        x = r.random()
        if x < 0.12:
            return self.do(dict(op="bound", permissions=r.choice(PERMISSIONS), plan=r.random() < 0.2, rules=self.rules()))
        if x < 0.2:
            return self.do(dict(op="main", permissions=r.choice(PERMISSIONS), mode=r.choice(["chat", "plan", "autopilot"]), locked=r.random() < 0.05, rules=self.rules(),
                                text=r.choice(INTENTS), state=r.choice(["none", "pinned", "held", "cleared"])))
        if x < 0.27:
            return self.do(dict(op="off", all=r.random() < 0.25, names=r.sample(["a", "b", "own", "z"], r.randrange(3))))
        if x < 0.32:
            said = r.choice(["", "## You\n\ncount\n\n```\n$ seq 3\n```\n\n````text\n1\n```\n3\n````\n\nDone, ü.\n", "## You\n\n" + "ü word\n" * 900, "<intent>x"])
            return self.do(dict(op="file", path="sessions/s/said.md", text=said))
        if x < 0.37:
            i = dict(text=r.choice(INTENTS), state=r.choice(["none", "pinned", "held", "cleared"]), draft=r.choice(INTENTS))
            return self.do(dict(op="file", path="sessions/main/intent.json", text=json.dumps(i)))
        if x < 0.42:
            return self.do(dict(op="file", path=r.choice(["w/a.txt", "w/b.txt"]), text=r.choice(["one\n", "one\none\n", "zz\n", "one\ntwo\n"])))
        return super().engine()

    def step(self):
        r = self.r
        x = r.random()
        if self.judge and x < 0.12:
            return self.do(dict(op="judged", id=self.judge.pop(r.randrange(len(self.judge))), how=r.choice(["", "", "no", "err"]), why="hm"))
        if self.asked and x < 0.2:
            id, suggest = self.asked.pop(r.randrange(len(self.asked)))
            return self.tell("answer", id=id, decision=r.choice(["once", "always", "always", "deny"]), feedback=r.choice(["", "no, never", PASTE % (5000, LONG)]) if r.random() < 0.5 else "",
                             rule=r.choice(suggest + ["", r.choice(RULES)]), keep=r.choice(["session", "project", "user"]))
        if self.questions and x < 0.3:
            id = self.questions[r.randrange(len(self.questions))]
            filled = {k: r.sample(VALUES, r.randrange(3)) for k in ["db", "size", "mail", "n", "live", "pay", "", "1", "2", "3", "page"] if r.random() < 0.6}
            if r.random() < 0.3:
                filled = {}
            return self.tell("reply", id=id, text=r.choice(["", "", "x", "Go on", "blue", "Postgres"]), filled=filled, how=r.choice(["answer"] * 4 + ["decline", "cancel"]))
        return super().step()


if __name__ == "__main__":
    run(Asks)
