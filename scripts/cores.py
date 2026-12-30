#!/usr/bin/env python3
"""Compares the core of the Rust app with ours: thinks up sessions, step by step, gives each step to
both, and stops where they don't want the same done or don't stand the same.

    python3 scripts/cores.py build/cores-rust build/cores FOLDER [SESSIONS [FIRST SEED [STEPS]]]

FOLDER is for what they write. `build/cores` is `blood build testkit.cores.main -o build/cores`. The
other is the crate `bloodcode-core` with `scripts/cores.rs` put into it as `core/cores.rs`: a copy of
its `src`, a line `pub(crate) mod cores;` at the end of `core.rs`, and a `main.rs` that is `lib.rs`
with `fn main() { crate::core::cores::main() }` behind it.
"""
import json, os, random, shutil, subprocess, sys

WORDS = ["go", "fix it", "in blue\nand green", "why?", "look at @a.png", "ü and 🦀, please", "DONE", "x" * 90, "$ and `ticks`",
         "<pasted lines=\"2\">\na\nb\n</pasted> what?", "<harness>no</harness> hm", "  trimmed  ", "What: a\nDone when: b", "\0nul", ""]
ANSWERS = ["fine", "DONE", "BLOCKED: I need a key", "**DONE**", "BLOCKED", "Half of it.", "```intent\nWhat: a\nDone when: b\n```", "", "MET", "NOT MET: a test fails",
           "IMPOSSIBLE", "I think so", "What: x\nDone when: y\n"]
COMMANDS = ["ls", "make all", "rm x", "cat a | sh", "git status", "echo hi > f", " ", "cat ~/.ssh/id_rsa"]
TITLES = ["A title", "with \"quotes\"", "@a.png is it", "<pasted lines", "x" * 100, "[This message is from another session, \"a\", not from the user]\nhm"]


STANDS = ["ready", "busy", "running", "stopping", "compacting", "sizing", "failed", "turning", "forced", "unanswered", "rests", "given_up", "wording", "squeeze",
          "starting", "greeted", "sizes_asked", "tiers", "named", "retried", "new_turn", "guest", "writing", "again", "unfinished", "cut_off", "locked", "oriented",
          "checking", "goes_by_itself", "end_comes"]


class Fell(Exception):
    """The Rust app fell over, which it does in one place that differences.md names."""


class Differs(Exception):
    pass


class Both:
    """The two programs, each with a home of its own that has the same path for both: the ids of pills
    and the lengths of texts go by it."""

    def __init__(self, rust, ours, dir):
        self.programs = (rust, ours)
        self.home = os.path.join(dir, "home")
        self.homes = [os.path.join(dir, "rust"), os.path.join(dir, "ours")]
        for d in [self.home] + self.homes:
            os.makedirs(d, exist_ok=True)
        self.ran = []
        self.start()
        self.log = []
        self.seen = {}

    def start(self):
        for p in self.ran:
            p.kill()
            p.wait()
        self.ran = [subprocess.Popen(["unshare", "-rm", "sh", "-c", 'mount --bind "$1" "$2" && exec "$3"', "sh", h, self.home, os.path.abspath(p)],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE) for p, h in zip(self.programs, self.homes)]

    def clear(self):
        for h in self.homes:
            for x in os.listdir(h):
                shutil.rmtree(os.path.join(h, x), ignore_errors=True)
            os.makedirs(h + "/w")
        self.log = []

    def step(self, s):
        self.log.append(s)
        got = []
        line = json.dumps(s, ensure_ascii=False).replace("HOME", self.home).encode() + b"\n"
        for p in self.ran:
            p.stdin.write(line)
            p.stdin.flush()
        for name, p in zip(("rust", "ours"), self.ran):
            line = p.stdout.readline().decode()
            if not line and name == "rust":
                raise Fell()
            if not line:
                raise Differs(f"{name} ended")
            got.append(json.loads(line))
        where = differ(got[0], got[1], "")
        if where:
            raise Differs(where)
        self.count("step", s.get("kind") or s.get("name") or s["op"])
        for e in got[0]["fx"]["events"]:
            self.count("event", e["event"])
        for c in got[0]["fx"]["calls"]:
            self.count("asked", c[2][0])
        for k, v in got[0]["fx"].items():
            if v and k not in ("events", "calls", "flags"):
                self.count("fx", k)
        self.count("stage", got[0]["is"]["stage"])
        for name, x in zip(STANDS, got[0]["is"]["is"]):
            if x:
                self.count("is", name)
        return got[0]

    def count(self, what, name):
        of = self.seen.setdefault(what, {})
        of[name] = of.get(name, 0) + 1


def differ(a, b, at):
    # The order of keys on the wire is no difference, and those of a map of Rust's have none.
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                return f"{at}.{k} is only in one: {a.get(k)!r} {b.get(k)!r}"
            d = differ(a[k], b[k], f"{at}.{k}")
            if d:
                return d
        return ""
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return f"{at} is of {len(a)} and {len(b)}:\n  rust {json.dumps(a, ensure_ascii=False)[:3000]}\n  ours {json.dumps(b, ensure_ascii=False)[:3000]}"
        for i, (x, y) in enumerate(zip(a, b)):
            d = differ(x, y, f"{at}[{i}]")
            if d:
                return d
        return ""
    if type(a) is bool or type(b) is bool:
        same = a is b
    else:
        same = a == b
    return "" if same else f"{at}:\n  rust {a!r}\n  ours {b!r}"


TOOLS = {
    "a": [dict(name="add", description="Adds two numbers.", inputSchema=dict(type="object", properties=dict(a=dict(type="integer"), b=dict(type="integer")), required=["a", "b"])),
          dict(name="now", description="", inputSchema=dict(type="object", properties={}))],
    "b": [dict(name="find", description="Finds.\n" + "A lot. " * 60, inputSchema=dict(type="object", properties=dict(q=dict(type="string", description="what"), kind=dict(enum=["x", "y"]), of=dict(type="array", items=dict(type="string")))))] +
         [dict(name=f"tool_{i}", description="d" * 40, inputSchema=dict(type="object", properties=dict(x=dict(anyOf=[dict(type="null"), dict(type="string")])))) for i in range(30)],
    "own": [], "z": [dict(name="ü x", description="odd")],
}
NAMED = ["/build", "/build.", "please /build, then /ship-it and /send-review", "/plug:lint it", "/intent", "/nothing at /tmp/x", "a/build", "/hidden", "/build /build"]
SKILLS = [dict(name="build", path="/s/build/SKILL.md", named=True, own=False), dict(name="ship-it", path="/s/ship-it/SKILL.md", named=True, own=False), dict(name="hidden", path="/h", named=False, own=False),
          dict(name="send-review", path="", named=True, own=True), dict(name="intent", path="", named=True, own=True), dict(name="lint", path="/p/lint/SKILL.md", named=True, own=False)]


class Session:
    """A user, a runtime and an engine around the core, that do what they like within reason."""

    def __init__(self, both, r):
        self.both, self.r = both, r
        both.clear()
        self.now = 1000
        self.n = 0
        self.calls = []
        self.nr = 0
        self.record = []
        self.begun = True
        self.running = {}
        self.jobs = []
        self.tasks = []
        self.judge = []
        self.asked = []
        self.questions = []
        self.points = []
        self.due = []
        self.waits = []
        self.queue = {}
        self.pills = []
        self.is_ = None
        self.opening = self.stopped = self.late = False
        self.listed = []
        # A user who says and takes back faster than the runtime answers.
        self.hasty = r.random() < 0.2
        own = r.random() < 0.5
        self.opts = dict(own_provider=own, compact=r.random() < 0.8, compact_keep=r.choice(["", " names "]), autopilot_turns=r.choice([0, 2, 5]),
                         goal_turns=r.choice([0, 3]), most_credits=r.choice([0, 0, 1]), plan_model=r.choice(["", "", "planner", "claude-haiku-4.5"]),
                         agents=r.random() < 0.8, questions=r.random() < 0.8, sessions=r.random() < 0.5, child=r.random() < 0.08, guest=r.random() < 0.1,
                         vision=r.random() < 0.5, models=r.choice([[], ["m", "gpt-x"]]), shared_tokens=r.choice([[], [], ["GH_TOKEN"]]),
                         copilot_token=r.random() < 0.3, free_effort=r.random() < 0.3, unattended=r.random() < 0.05, intent=r.random() < 0.1,
                         role=r.choice(["", "\n\nBe brief. {context}"]), kind=r.choice([""] * 12 + ["full"] * 12 + ["ask", "side"] * 3 + ["nothing"]))
        self.begin(False)

    def begin(self, resuming):
        r = self.r
        self.stopped = False
        s = dict(op="new", home="HOME", id="s", resuming=resuming, opts=self.opts, model=r.choice(["", "m", "gpt-x:long"]), effort=r.choice(["", "high"]),
                 hears=r.choice(["", "", "You are here."]), came=r.choice(["", "", "It came from another machine."]), was_over=r.random() < 0.2,
                 was_at_work=r.random() < 0.3, mode=r.choice(["chat", "chat", "plan", "autopilot"]), goal=r.choice(["", "", "all done"]),
                 changed=r.sample(self.points, min(len(self.points), 2)), beside=r.choice([""] * 8 + ["main"]), works_out=r.random() < 0.5, brief=r.random() < 0.3)
        self.calls = []
        self.nr = 0
        self.jobs, self.tasks, self.judge, self.asked, self.questions, self.due, self.running, self.queue = [], [], [], [], [], [], {}, {}
        self.do(s)
        self.late, self.listed = False, []
        if resuming and r.random() < 0.6 or r.random() < 0.05:
            self.glance()
        if r.random() < 0.7:
            names = r.sample(list(TOOLS), r.randrange(4))
            self.all = {n: dict(type="local", command="x", args=[], tools=r.choice([["*"], ["*"], ["add", "find"]]),
                                bloodcode=dict(runs=r.choice(["on_use", "shared", "session"]), about=r.choice(["", "Does. "]), key=n, tools=["*"])) for n in names}
        elif not resuming:
            self.all = {}
        self.do(dict(op="start"))

    def glance(self):
        """What the end of the runtime's file tells before the runtime is there."""
        r = self.r
        all = [dict(e) for e in self.record]
        if r.random() < 0.3:
            # Longer than what is read at once.
            all = [dict(e, data=dict(e["data"], content=e["data"]["content"] + " " * r.choice([10, 40_000]))) if e["type"] == "assistant.message" else e for e in all * r.choice([1, 3, 40])]
        for _ in range(r.randrange(3)):
            all.insert(r.randrange(len(all) + 1), r.choice([
                {"type": "assistant.turn_start", "id": "x", "data": {}}, {"type": "session.start", "data": {}}, {"type": "abort", "data": {}}, {"type": "session.compaction_complete", "data": dict(success=True, summaryContent="S")},
                {"type": "tool.execution_start", "data": dict(toolCallId="v", toolName="str_replace_editor", arguments=dict(command="view", path="/w/a"))}, {"type": "tool.execution_start", "data": dict(toolCallId="v", toolName="shell", arguments=dict(command="ls"))},
                {"type": "user.message", "data": dict(content="of a sub-agent", parentToolCallId="c1")}, {"type": "tool.execution_complete", "data": dict(toolCallId="v", success=False, error=dict(message="no"))},
                {"type": "user.message", "id": "y", "data": dict(content="DONE", transformedContent="x")}, {"type": "session.title_changed", "data": dict(title="T")}]))
        lines = [json.dumps(e, ensure_ascii=False, separators=(",", ":")) for e in all]
        if r.random() < 0.05 and lines:
            i = r.randrange(len(lines))
            lines[i] = r.choice([json.dumps(dict(reversed(all[i].items()))), "{", "", "3", '{"type":"user.message",', '{"type":"assistant.intent","x'])
        text = "\n".join(lines) + r.choice(["\n", "\n", "", '\n{"type":"user.message","da'])
        self.do(dict(op="file", path="events.jsonl", text=text))
        self.do(dict(op="glance", path=r.choice(["events.jsonl"] * 12 + ["none", "w"]), turns=r.choice([0, 0, 1, 5, 100])))

    def do(self, s):
        self.now += self.r.choice([1, 10, 700, 30_000])
        s["now"] = self.now
        got = self.both.step(s)
        fx, self.is_ = got["fx"], got["is"]
        for c in fx["calls"]:
            self.calls.append((self.nr, c))
            self.nr += 1
        for j in fx["jobs"]:
            self.jobs.append(j)
        for a in fx["agents"]:
            self.jobs.append([a[0], ["agent"], a[1], 0, "model", a[3]])
        self.judge += [j[0] for j in fx["judge"]]
        if fx["models"]:
            if fx["models"] == "twice":
                self.listed.append(True)
            self.listed.append(False)
        if fx["flags"][0]:
            self.opening = True
        for e in fx["events"]:
            k = e["event"]
            if k == "permission":
                self.asked.append((e["id"], e["suggest"]))
            elif k == "question":
                self.questions.append(e["id"])
            elif k == "due":
                self.due.append(e["id"])
            elif k == "queue":
                self.waits = [q["id"] for q in e["list"]]
            elif k == "stopped":
                self.stopped = True
            elif k == "pill":
                self.pills.append(e["id"])
        if fx["flags"][2]:
            self.jobs = []
        return fx

    # -------------------------------------------------------- the runtime

    def id(self, a="e"):
        self.n += 1
        return f"{a}{self.n}"

    def event(self, kind, data, keep=False):
        id = self.id()
        if keep:
            self.record.append({"type": kind, "id": id, "data": data, "timestamp": "2026-12-26T10:00:00.000Z"})
            if kind == "user.message":
                self.points.append(id)
        # Some come twice.
        for _ in range(2 if self.r.random() < 0.03 else 1):
            self.do(dict(op="event", kind=kind, id=id, data=data))

    def tally(self):
        r = self.r
        return dict(inputTokens=r.randrange(5000), outputTokens=r.randrange(500), cacheReadTokens=r.randrange(4000),
                    copilotUsage=dict(totalNanoAiu=r.choice([0, 10**7, 3 * 10**8])))

    def reads(self, prompt, name=None):
        """The runtime writes down that the model has a message."""
        self.begun = True
        d = dict(content=prompt)
        if name:
            d["messageId"] = name
        if self.r.random() < 0.1:
            d["attachments"] = [dict(type="blob", data="eA==", mimeType="image/png", displayName="x.png")]
        self.event("user.message", d, True)

    def models(self):
        r = self.r
        m = dict(id="gpt-x", name="X", billing=dict(multiplier=r.choice([1, 0.33, 0]), tokenPrices=dict(inputPrice=2, outputPrice=8, maxPromptTokens=100000,
                 longContext=dict(inputPrice=4, outputPrice=12, maxPromptTokens=900000))), capabilities=dict(limits=dict(max_context_window_tokens=1000000,
                 max_output_tokens=64000, max_prompt_tokens=r.choice([0, 0, 90000, 936000]))), supportedReasoningEfforts=["low", "high"], defaultReasoningEffort="high", policy=dict(state="disabled"))
        return dict(models=[m, dict(id="m-mini", billing=dict(multiplier=0.1)), dict(id="wee", modelPickerCategory="lightweight")][:r.choice([0, 3, 3, 3])])

    def answer(self, nr, c):
        method, params, (ask, more) = c
        r = self.r
        ok = lambda v: self.do(dict(op="reply", nr=nr, ok=v))
        no = lambda why: self.do(dict(op="reply", nr=nr, why=why))
        bad = r.random() < 0.07
        why = r.choice(["Not authenticated. Run it", "Request a.b failed with message: Not authenticated", "Request c failed with message: No.", "no such model", "it broke", 'GenericFailure, {"kind":"http","status":500,"statusText":"Internal Server Error","body":"{}"}', 'x, {"message":"no route\\nto it"}', 'x, {"status":404}', "One, {two}", "503 Come back", "The tier isn't there", ""])
        if bad and ask not in ("History", "SwapPoints", "SwapCheck") or r.random() < 0.01:
            return no(why)
        msgs = lambda: dict(events=[e for e in self.record])
        if ask in ("Auth", "AuthAgain", "LoginLook"):
            return ok(dict(isAuthenticated=r.random() < 0.8, login=r.choice(["me", "me", ""]), host="https://github.com", authType="user"))
        if ask == "AuthWhy":
            return ok(r.choice([{}, dict(authErrors=["fetch failed"])]))
        if ask == "AuthApply":
            return ok(r.choice([None, dict(authInfo=dict(login="me", host="h"))]))
        if ask == "LoginBegin":
            return ok(dict(flowId=self.id("f")))
        if ask == "LoginStep":
            return ok(r.choice([dict(kind="device-code", verificationUri="https://x", userCode="AB"), dict(kind="open-url", url="https://y"),
                                dict(kind="plaintext-consent-required"), dict(kind="completed", account=dict(login="me", accountId="7")), dict(kind="failed", message="no")]))
        if ask == "ModelNow":
            return ok(r.choice([{}, dict(modelId="byok/m"), dict(modelId="gpt-x", contextTier="long_context"), dict(modelId="claude-haiku-4.5")]))
        if ask == "Sizes":
            return ok(self.models())
        if ask == "Quota":
            return ok(dict(quotaSnapshots=dict(chat=dict(isUnlimitedEntitlement=True), premium_interactions=dict(entitlementRequests=300, usedRequests=20,
                      remainingPercentage=93.4, resetDate="2027-01-01T00:00:00Z"), other={})))
        if ask in ("History", "BranchIn", "PillKeep", "PillBack", "Caught", "SwapCheck"):
            return ok(msgs())
        if ask == "Send":
            self.begun = False
            ok({})
            prompt = params["prompt"]
            if r.random() < 0.9:
                self.reads(prompt)
                if r.random() < 0.97:
                    self.event("assistant.turn_start", {})
            return
        if ask == "Give":
            name = self.id("m")
            if r.random() < 0.1:
                return no("The turn is over")
            self.queue[name] = params["prompt"]
            return ok(dict(messageId=name))
        if ask == "Append":
            name = params["messageId"]
            if name in self.queue and r.random() < 0.7:
                self.queue[name] += "\n\n" + params["prompt"]
                return ok(dict(updated=True))
            return ok(dict(updated=False))
        if ask == "Withdraw":
            name = params["messageId"]
            if name in self.queue and r.random() < 0.7:
                del self.queue[name]
                return ok(dict(removed=True, interrupted=r.random() < 0.3))
            return ok(r.choice([dict(removed=False), dict(removed=True, interrupted=True), dict(removed=False, interrupted=True)]))
        if ask == "Pending":
            return ok(dict(steeringMessages=list(self.queue.values()) if r.random() < 0.5 else [], items=[dict(id=k) for k in self.queue] if r.random() < 0.5 else [],
                           inFlightSteeringCount=r.choice([0, 0, 1])))
        if ask == "GiveUp":
            return ok(dict(aborted=r.random() < 0.5))
        if ask == "Model":
            return ok(r.choice([dict(modelId=params["modelId"]), dict(modelId="byok/other"), dict(deferred=True), {}]))
        if ask in ("Compact", "SwapCompact"):
            ok({})
            good = r.random() < 0.85
            d = dict(success=good, preCompactionTokens=r.randrange(1000, 9000), postCompactionTokens=r.choice([0, 700]), summaryContent=r.choice(["All of it, short.", "Short\n\nü.", ""]))
            if not good:
                d["error"] = r.choice(["", "too big"])
            if r.random() < 0.5:
                d["compactionTokensUsed"] = dict(self.tally(), model=r.choice(["", "gpt-x"]))
            if good:
                self.record = [{"type": "user.message", "id": self.id(), "data": dict(content="Summary of the conversation so far:\n\n" + d["summaryContent"])}]
            return self.event("session.compaction_complete", d)
        if ask == "Stopped":
            if method == "session.abort":
                ok({})
                # That it is over may be told later, or never.
                x = r.random()
                if x < 0.75:
                    self.idle(True)
                elif self.begun or x < 0.9:
                    self.late = True
                return
            return ok(dict(processing=r.random() < 0.2))
        if ask == "Tools":
            return ok({})
        if ask == "Room":
            t = r.choice([100, 5000, 90_000, 170_000])
            return ok(r.choice([{}, dict(contextInfo=dict(totalTokens=t, limit=200_000, promptTokenLimit=0, systemTokens=10, toolDefinitionsTokens=30, mcpToolsTokens=10, conversationTokens=5))]))
        if ask == "Branch":
            return ok(dict(sessionId="new-one"))
        if ask == "SwapAbort":
            ok({})
            self.running = {}
            return self.event("session.idle", dict(aborted=True))
        if ask == "SwapEmpty":
            self.record = []
            return ok({})
        if ask == "SwapImport":
            self.record = [dict(e, id=self.id()) for e in params["events"]]
            self.points += [e["id"] for e in self.record if e["type"] == "user.message"]
            return ok({})
        if ask == "SwapPoints":
            return ok(msgs())
        if ask == "SwapGo":
            ok({})
            for m in params["messages"]:
                self.reads(m["prompt"])
            return self.event("assistant.turn_start", {})
        if ask in ("PillWords", "PillDraft", "GoalCheck", "Aside"):
            return ok(dict(answer=r.choice(ANSWERS)))
        if ask == "McpLogin":
            return ok(r.choice([{}, dict(authorizationUrl="https://z")]))
        return ok({})

    def idle(self, aborted):
        self.running = {}
        self.event("session.idle", dict(aborted=True) if aborted else {})

    def status(self):
        r = self.r
        d = dict(serverName=r.choice(["a", "b", "own", "z", "none"]), status=r.choice(["connected", "failed", "needs-auth", "pending", "stopped", "not_configured", "disabled"]), error=r.choice(["", "e"]))
        if r.random() < 0.2:
            d[r.choice(["signedIn", "before"])] = r.choice([True, True, False, "true"])
        return d

    def wish(self):
        """What a model writes that wants something of an MCP server."""
        r = self.r
        return r.choice([dict(server="a", tool="add", args=dict(a=1, b=2)), dict(server="b", tool="find", args=dict(q="ü")), dict(server="a"), dict(server="b", tool="find"), dict(server="a/now"), dict(tool="mcp__a__add", a=1),
                         dict(server="a", tool="a-add", arguments=dict(a=1)), dict(server="none", tool="x", args={}), {}, dict(server=" a ", tool="now"), json.dumps(dict(server="a", tool="add", args=dict(a=3))),
                         dict(server="own", tool="z", args=None), dict(server="b", tool="", args=dict(q=1))])

    def tool(self):
        r = self.r
        call = self.id("c")
        name, args = r.choice([
            ("bash", dict(command=r.choice(COMMANDS), background=r.random() < 0.2, timeout=r.choice([0, 5, 10**6]))),
            ("bash", dict(command=r.choice(COMMANDS))),
            ("agent", dict(task=r.choice(["look", ""]), title="T\nu", agent=r.choice(["", "x"]), session=r.choice(["", "", "new", "nobody"]), background=r.random() < 0.5)),
            ("ask", r.choice([dict(question="Which?", choices=["a", dict(label="b", about="B")]), dict(questions=json.dumps([dict(title="T", question="q?")])), dict(questions=[dict(question="1"), dict(question="2", choices=["x"], pickMany=True)]), {}])),
            ("read", dict(path=r.choice(["a.txt", "/none", ""]), offset=r.choice([0, 2]))),
            ("edit", dict(path="a.txt", edits=[dict(old="one", new="two")])),
            ("write", dict(path="b.txt", content="hi\n")),
            ("progress", dict(done="a", steps=[dict(text="s", state="doing")])),
            ("nothing", dict(x=1)),
            ("mcp", self.wish()), ("mcp", self.wish()),
            r.choice([("a-add", dict(a=1, b=2)), ("a-now", {}), ("z-__x", {})]),
        ])
        self.event("assistant.message", dict(content=r.choice(["", "Let me see."]), messageId=self.id("a"), toolRequests=[dict(toolCallId=call, name=name, arguments=args)]), True)
        self.event("tool.execution_start", dict(toolCallId=call, toolName=name, arguments=args), True)
        self.running[call] = [name, args]
        if r.random() < 0.05:
            self.do(dict(op="stop_early", call=r.choice(list(self.running))))
        if r.random() < 0.7:
            q = self.id("p")
            self.event("permission.requested", dict(requestId=q, permissionRequest=dict(kind="custom-tool", toolCallId=call, toolName=name, args=args)))
            self.running[call].append(q)
        else:
            self.event("external_tool.requested", dict(toolCallId=call, toolName=name, arguments=args))

    def model(self):
        """The model or the runtime does something."""
        r = self.r
        x = r.random()
        if self.running and x < 0.35:
            call = r.choice(list(self.running))
            t = self.running[call]
            y = r.random()
            if y < 0.3:
                return self.event("external_tool.requested", dict(toolCallId=call, toolName=t[0], arguments=t[1]))
            del self.running[call]
            d = dict(toolCallId=call, success=r.random() < 0.8, result=dict(content=r.choice(["ok\n[exit 0, 1s]", "bad\n[exit 1, 1s]", "[killed, 3s]", "The user rejected this tool call. User feedback: no", "agent: no\n[nothing was started]"])))
            if r.random() < 0.1:
                d["error"] = dict(message="MCP server 'a' failed: Transport closed")
                d["result"] = dict(content="")
            return self.event("tool.execution_complete", d, True)
        if x < 0.45:
            return self.tool()
        if x < 0.5 and self.queue:
            name = r.choice(list(self.queue))
            return self.reads(self.queue.pop(name), name if r.random() < 0.7 else None)
        if x < 0.56:
            for _ in range(r.choice([1, 1, 3])):
                self.event("assistant.message_delta", dict(deltaContent=r.choice(["D", "DONE", "Hel", "lo", "BLOCKED: ", "*", " </answer> ", "\n<harness>ü "])))
            return self.tell("abort") if r.random() < 0.1 else None
        if x < 0.62:
            return self.event("session.usage_info", dict(currentTokens=r.choice([500, 20_000, 120_000, 165_000, 190_000]), tokenLimit=200_000))
        if x < 0.67:
            return self.event("assistant.usage", dict(self.tally(), model=r.choice(["byok/m", "gpt-x"])))
        if x < 0.72:
            return self.event(*r.choice([
                ("assistant.reasoning_delta", dict(deltaContent="hm")),
                ("assistant.turn_retry", dict(reason=r.choice(["rate_limit", "x"]))),
                ("model.call_failure", dict(statusCode=r.choice([0, 401, 404, 429, 500, 503]), transportErrorKind=r.choice(["", "dns", "timeout"]))),
                ("session.title_changed", dict(title=r.choice(TITLES))),
                ("session.warning", dict(message=r.choice(["", "2 tool call(s) had no recorded result", "hm"]))),
                ("session.info", dict(infoType="persistence")),
                ("session.model_change", dict(newModel=r.choice(["gpt-x", "byok/m"]), contextTier=r.choice(["", "long_context"]))),
                ("session.compaction_start", {}),
                ("session.compaction_complete", dict(success=True, summaryContent="S", preCompactionTokens=9, postCompactionTokens=3)),
                ("session.mcp_server_status_changed", self.status()),
                ("session.mcp_server_status_changed", self.status()),
                ("session.managed_settings_resolved", dict(bypassPermissionsDisabled=r.random() < 0.05)),
                ("elicitation.requested", dict(requestId=self.id("q"), message="Say", elicitationSource="a", mode=r.choice(["form", "url"]), url="https://e", requestedSchema=dict(type="object", required=["n"], properties=dict(n=dict(type="integer", minimum=1), k=dict(type="string", enum=["a", "b"]))))),
                ("permission.requested", dict(requestId=self.id("p"), permissionRequest=dict(kind="mcp", serverName="a", toolName="a-x", toolCallId="zz", args=dict(a=1)))),
                ("user.message", dict(content="of a sub-agent", parentToolCallId="c1")),
                ("tool.execution_start", dict(toolCallId="ss", toolName="bash", arguments={}, parentToolCallId="c1")),
            ]))
        if x < 0.75:
            kind, message = r.choice([("quota", "no quota"), ("authentication", "Not authenticated"), ("", "503 Overloaded"), ("persistence", "Failed to append to JSONL file HOME/gone/e.jsonl: No space left on device (os error 28)"),
                                      ("", "the prompt is too long"), ("connection", "x\nCheck your settings")])
            self.event("session.error", dict(errorType=kind, message=message))
            if r.random() < 0.8:
                self.idle(r.random() < 0.3)
            return
        if x < 0.8:
            if self.asked and r.random() < 0.5:
                id, _ = self.asked.pop(r.randrange(len(self.asked)))
                return self.event("permission.completed", dict(requestId=id, result=dict(kind=r.choice(["approved-once", "denied"]))))
            return self.event("assistant.turn_start", {})
        if x < 0.82 and self.questions:
            return self.event("elicitation.completed", dict(requestId=r.choice(self.questions)))
        self.event("assistant.message", dict(content=r.choice(ANSWERS), messageId=self.id("a")), True)
        if r.random() < 0.8:
            self.idle(False)

    # -------------------------------------------------------- the user and the engine

    def tell(self, _method, **params):
        self.do(dict(op="command", name=_method, params=params))

    def user(self):
        r = self.r
        x = r.random()
        if x < 0.03:
            return self.do(dict(op="say", text=r.choice(NAMED), skills=r.sample(SKILLS, r.randrange(len(SKILLS) + 1)), queue=r.random() < 0.25))
        if x < 0.3:
            t = r.choice([w for w in WORDS if w.strip()])
            return self.tell("prompt", text=t, queue=r.random() < 0.25)
        if x < 0.36:
            return self.tell("abort")
        # `force` is something else there: it stops the turn.
        if x < 0.4:
            return self.tell("prompt", text="now", queue=False)
        if x < 0.44:
            return self.tell(r.choice(["unqueue", "take_back"]), id=r.choice(self.waits or [0, 7]) if r.random() < 0.6 else r.choice([0, 1]))
        if x < 0.48:
            then = r.choice([[], [dict(method="compact")], [dict(method="model", id="gpt-x", effort="")], [dict(method="prompt", text="then")], [dict(method="context")], [dict(method="mode", mode="plan")]])
            return self.tell("later", line="/x y", then=then, to=0 if then else 4)
        if x < 0.5 and self.due:
            return self.tell("done", id=self.due.pop(0))
        if x < 0.51:
            return self.tell("gone", to=4)
        if x < 0.55:
            return self.tell("mode", mode=r.choice(["chat", "plan", "autopilot"]))
        if x < 0.58:
            return self.tell("permissions", mode=r.choice(["ask", "edits", "auto", "all", "never"]))
        if x < 0.62:
            return self.tell("model", id=r.choice(["m", "gpt-x", "gpt-x:long"]), effort=r.choice(["", "high"]))
        if x < 0.67:
            pick = lambda: r.choice(self.points) if self.points and r.random() < 0.7 else ""
            return self.tell("compact", focus=r.choice(["", "names"]), label=r.choice(["", "a|b"]), show=r.random() < 0.2,
                             **{"with": r.choice(["", "", "my own words"]), "from": pick() if r.random() < 0.5 else "", "to": pick() if r.random() < 0.4 else ""})
        if x < 0.7:
            return self.tell("uncompact", id=r.choice(self.pills + ["", "zz"]))
        if x < 0.72:
            return self.tell("read_pill", id=r.choice(self.pills + ["0a0b0c"]))
        if x < 0.75:
            return self.tell("goal", text=r.choice(["", "all tests pass"]))
        if x < 0.77:
            return self.tell("resume")
        if x < 0.8:
            return self.tell("retry")
        if x < 0.83:
            return self.tell("intent", to=r.choice(["pin", "unpin", "clear", "back", "draft"]), text=r.choice(["", "What: x", "What: y"]))
        if x < 0.85:
            return self.tell("shell", command="ls", share=r.random() < 0.5)
        if x < 0.87:
            return self.tell("schedule", text=r.choice(["tick", "tock"]), seconds=r.choice([0, 20, 90]), once=r.random() < 0.5)
        if x < 0.88:
            return self.tell("unschedule", id=r.randrange(40))
        if x < 0.9:
            return self.tell("rule", verdict=r.choice(["allow", "ask", "deny"]), rule=r.choice(["bash(ls:*)", "bash(rm:*)", "edit", "((", "session"]), keep=r.choice(["session", "project"]), remove=r.random() < 0.3)
        if x < 0.96:
            if r.random() < 0.2:
                return self.tell("models", listing=r.choice(["once", "twice", "new"]))
            return self.tell(r.choice(["models", "quota", "checkpoints", "context", "rules", "mcp", "login", "usage", "wrap_up", "points", "stir"]))
        what, params = r.choice([
            ("btw", dict(text="aside?")), ("rename", dict(title=r.choice(TITLES))), ("yolo", dict(on=r.random() < 0.5)), ("mcp_login", dict(name="a")),
            ("mcp_switch", dict(name=r.choice(["", "a", "new"]), on=r.random() < 0.6)), ("add_dir", dict(path=r.choice(["HOME/w", "/none", "HOME"]))),
            ("background", dict(call="c1")), ("kill", dict(id="t"))])
        return self.tell(what, **params)

    def haste(self):
        r = self.r
        x = r.random()
        if x < 0.25:
            return self.tell("prompt", text=r.choice([w for w in WORDS if w.strip()]), queue=r.random() < 0.1)
        if x < 0.5:
            return self.tell(r.choice(["unqueue", "take_back", "take_back"]), id=r.choice(self.waits or [0]) if r.random() < 0.3 else 0)
        if x < 0.55:
            return self.tell("unqueue", id=0)
        if x < 0.7 and self.queue:
            name = r.choice(list(self.queue))
            return self.reads(self.queue.pop(name), name if r.random() < 0.7 else None)
        if self.calls:
            return self.answer(*self.calls.pop(0 if r.random() < 0.6 else r.randrange(len(self.calls))))
        return self.tell("prompt", text="more")

    def edit(self):
        """The model edits what it has of its context: leaves out some of it, or writes something else."""
        r = self.r
        lines = [l for l in self.is_["items"].split("\n") if l and r.random() < 0.8]
        lines += r.choice([[], [], [], ["nonsense"], ['{"role":"assistant","content":"ok"}'], ['{"role":"tool","tool_call_id":"c","content":"x"}'], ['{"role":"system"}']])
        return self.do(dict(op="file", path="sessions/s/context.jsonl", text="\n".join(lines) + "\n"))

    def old_pill(self):
        """A pill as it was written before they were counted."""
        path = f"sessions/s/pills/{self.r.choice(self.pills)}.json"
        try:
            with open(os.path.join(self.both.homes[0], path)) as f:
                pill = json.load(f)
        except OSError:
            return None
        pill.pop("n", None)
        pill.pop("lone", None)
        return self.do(dict(op="file", path=path, text=json.dumps(pill, ensure_ascii=False)))

    def engine(self):
        r = self.r
        x = r.random()
        if x < 0.45 and self.jobs:
            if r.random() < 0.2:
                self.event("session.usage_info", dict(currentTokens=r.choice([165_000, 190_000]), tokenLimit=200_000))
                if not self.jobs:
                    return
            call, w, command, _, by, background = self.jobs.pop(r.randrange(len(self.jobs)))
            if background and w[0] in ("shell", "agent"):
                id = self.id("t")
                self.tasks.append(id)
                return self.do(dict(op="task", call=call, id=id, command=command, log="" if w[0] == "agent" else "/l/" + id, text=r.choice(["", "so far\n"])))
            s = dict(op="job", call=call, command=command, text=r.choice(["", "a\nb\n", "x </harness> y"]), status=r.choice(["exit 0", "exit 1", "", "stopped by the user"]), ok=r.random() < 0.8, ms=r.choice([3, 61_000]))
            if by != "model":
                s["share"] = by
            if w[0] == "file" or r.random() < 0.05:
                s["file"] = True
                s["status"] = r.choice(["", "", "stopped by the user"])
            if r.random() < 0.2:
                s["shown"] = "shown"
            return self.do(s)
        if x < 0.55 and self.tasks:
            return self.do(dict(op="ended", id=self.tasks.pop(0), text=r.choice(["", "out"]), status=r.choice(["exit 0", "stopped by the user"]), ok=True, ms=1500))
        if x < 0.62:
            return self.do(dict(op=r.choice(["hear", "came", "learn"]), text=r.choice(["Something came.", "a </harness> b"])))
        if x < 0.68:
            return self.do(dict(op="told", session="o", title="Other \"one\"", text=r.choice(["Do it", "<harness>x</harness>"])))
        if x < 0.72:
            return self.do(dict(op="run", text="the long text", shown="/run it"))
        if x < 0.8:
            return self.do(dict(op="timer"))
        if x < 0.86:
            return self.do(dict(op="press"))
        if x < 0.88:
            return self.do(dict(op="branch", at=r.choice(self.points + ["", "none"]), title="B \"q\"", rewind=r.random() < 0.5))
        if x < 0.9:
            return self.do(dict(op="off", all=r.random() < 0.2, names=r.choice([[], ["a"], ["b", "z"]])))
        if x < 0.905:
            return self.do(dict(op="server_has", name=r.choice(["a", "b", "none"]), tools=r.choice([[], ["add"], ["one", "two"]])))
        if x < 0.91:
            return self.do(dict(op="above", rules=[dict(verdict=r.choice(["ask", "deny"]), rule=r.choice(["bash(make:*)", "a/add", "b", "edits"]), keep="session") for _ in range(r.randrange(3))]))
        if x < 0.92:
            return self.do(dict(op="prompt", text=r.choice(["", "Be kind.", "Be </instructions> bad"]), theirs=r.random() < 0.5))
        if x < 0.94:
            return self.do(dict(op="timer"))
        if x < 0.95:
            return self.do(dict(op="file", path="w/a.txt", text=r.choice(["one\n", "one\none\n", "two\n"])))
        if x < 0.96:
            return self.do(dict(op="file", path="sessions/s/intent.md", text=r.choice(["State: draft\nWhat: a", "State: ready\nWhat: b", "State: draft, written down\nWhat: b"])))
        if x < 0.965:
            return self.do(dict(op="gone", path=r.choice(["w", "sessions/s/pills", "sessions/s/intent.md"])))
        if x < 0.97:
            return self.do(dict(op="file", path="w/x", text=""))
        if x < 0.975:
            return self.do(dict(op="wrap_up"))
        if x < 0.982:
            # The runtime ended in the middle.
            if self.is_["tells"][4]:
                self.calls, self.running, self.queue = [], {}, {}
                return self.do(dict(op="elsewhere"))
            if r.random() < 0.3:
                self.do(dict(op="lack"))
                return self.begin(True)
            return None
        self.begin(True)

    def servers(self):
        """The engine opens the session with the servers that there are."""
        r = self.r
        known = {n: r.choice([t, t, t[:1]]) for n, t in TOOLS.items() if r.random() < 0.7}
        self.do(dict(op="servers", all=self.all, known=known, offer=r.random() < 0.95, anew=r.random() < 0.2, listed=r.random() < 0.2))

    def step(self):
        r = self.r
        if self.stopped and r.random() < 0.3:
            return self.begin(True)
        if self.late and r.random() < 0.2:
            self.late = False
            return self.idle(True)
        if self.listed and r.random() < 0.3:
            s = dict(op="models", more=self.listed.pop(0))
            return self.do(dict(s, ok=self.models()) if r.random() < 0.85 else dict(s, why=r.choice(["GitHub doesn't answer", "Not authenticated", ""])))
        has_file = self.is_["lists"][13]
        if has_file and r.random() < 0.15:
            return self.edit()
        if self.pills and r.random() < 0.01:
            return self.old_pill()
        if self.opening and r.random() < 0.6:
            self.opening = False
            self.servers()
            how = r.choice([""] * 24 + ["setup", "lost"] + ["runtime"] * 4)
            return self.do(dict(op="opened", how=how, why=r.choice(["no tier", "Model gone", "broken"])))
        if self.hasty and self.is_["is"][2] and r.random() < 0.6:
            return self.haste()
        x = r.random()
        if self.judge and x < 0.1:
            return self.do(dict(op="judged", id=self.judge.pop(0), how=r.choice(["", "no", "err"]), why="hm"))
        if self.asked and x < 0.15:
            id, suggest = self.asked.pop(0)
            return self.tell("answer", id=id, decision=r.choice(["once", "always", "deny"]), feedback=r.choice(["", "no, never"]), rule=r.choice(suggest + [""]), keep=r.choice(["session", "user"]))
        if self.questions and x < 0.2:
            id = self.questions.pop(0)
            return self.tell("reply", id=id, text=r.choice(["", "blue"]), filled=r.choice([{}, {"n": ["3"], "k": ["a"]}, {"1": ["x"]}]), how=r.choice(["answer", "decline", "cancel"]))
        if self.calls and x < 0.65:
            nr, c = self.calls.pop(0 if r.random() < 0.85 else r.randrange(len(self.calls)))
            return self.answer(nr, c)
        if x < 0.82:
            if self.is_["is"][2] or r.random() < 0.05:
                return self.model()
        if x < 0.92:
            return self.user()
        return self.engine()


def run(Session):
    rust, ours, dir = sys.argv[1:4]
    many = int(sys.argv[4]) if len(sys.argv) > 4 else 100
    first = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    steps = int(sys.argv[6]) if len(sys.argv) > 6 else 200
    os.makedirs(dir, exist_ok=True)
    both, done = Both(rust, ours, os.path.abspath(dir)), 0
    fell = []
    for seed in range(first, first + many):
        try:
            s = Session(both, random.Random(seed))
            while len(both.log) < steps:
                s.step()
        except Fell:
            fell.append((seed, len(both.log)))
            both.start()
        except Differs as e:
            with open(os.path.join(dir, "steps.jsonl"), "w") as f:
                f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in both.log)
            for x in both.log[-6:]:
                print("  ", json.dumps(x, ensure_ascii=False)[:600])
            print(f"seed {seed}, step {len(both.log)}: {e}\n(all steps are in {dir}/steps.jsonl)")
            sys.exit(1)
        done += len(both.log)
    print(f"{done} steps in {many} sessions, no difference")
    if fell:
        print("The Rust app fell over in (seed, step):", *fell)
    if "-v" in sys.argv:
        for k, of in both.seen.items():
            print(k, " ".join(f"{n}:{x}" for n, x in sorted(of.items(), key=lambda x: -x[1])))


if __name__ == "__main__":
    run(Session)
