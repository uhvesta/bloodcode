#!/usr/bin/env python3
"""Has the engine of the Rust app and ours run the same conversations, with the real Copilot runtime
and a scripted model, and compares all that passes: what each sends to the runtime, what the runtime
sends to the model for each, and what each tells its user.

    blood build testkit.drive.main -o build/drive
    export CHEAPHAND_TEST_RUNTIME=.../copilot-runtime
    python3 scripts/sessions.py build/drive-rust build/drive [-v] [-k FOLDER] [SCENE...]

`build/drive-rust` is `scripts/drive.rs`, linked with the Rust app's core:

    rustc --edition 2024 -O scripts/drive.rs -Ldependency=DEPS --extern cheaphand_core=.. \\
        --extern cheaphand_protocol=.. --extern serde_json=.. --extern tokio=.. -o build/drive-rust

`$SUMS` names the MCP server that the scenes `servers` need, `blood build testkit.sums.main`. A program that writes down all frames stands between each and its runtime. Both have a home of their
own, which has the same path for both by a mount of its own, so this runs on Linux as root, or where
a user may have namespaces. Ids, times and what a guess of time goes into are masked, and nothing
else is. A scene that is a number is a conversation thought up from that. Without scenes it runs all of them. `-k` keeps what was written down.
"""
import collections, difflib, http.server, itertools, json, os, queue, random, re, shutil, subprocess, sys, tempfile, threading, time, urllib.parse, urllib.request

VERBOSE = "-v" in sys.argv
KEEP = sys.argv[sys.argv.index("-k") + 1] if "-k" in sys.argv else ""
ARGS = [a for a in sys.argv[1:] if not a.startswith("-") and a != KEEP]
RUNTIME = os.environ.get("CHEAPHAND_TEST_RUNTIME", "")
PATIENCE = 40
# After a beginning and before an end the app asks how full the conversation is. Whether what is said
# comes before the answer is chance.
QUIET = 0.4

# ---------------------------------------------------------------- between the app and the runtime

PROXY = r'''#!/usr/bin/env python3
import os, subprocess, sys, threading
at = os.path.dirname(os.path.abspath(sys.argv[0]))
p = subprocess.Popen([open(at + "/real").read()] + sys.argv[1:], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
name = "frames-%d" % os.getpid()
log = open(at + "/" + name, "ab", 0)
open(at + "/runtimes", "a").write(name + "\n")
open(at + "/pids", "a").write("%d\n" % p.pid)
lock = threading.Lock()
def pump(r, w, mark):
    while True:
        n, head = 0, b""
        while True:
            line = r.readline()
            if not line:
                try: w.close()
                except OSError: pass
                return
            head += line
            if line.lower().startswith(b"content-length:"): n = int(line.split(b":")[1])
            if line in (b"\r\n", b"\n"): break
        body = r.read(n)
        with lock: log.write(mark + body.replace(b"\n", b" ") + b"\n")
        try:
            w.write(head + body)
            w.flush()
        except OSError: return
threading.Thread(target=pump, args=(sys.stdin.buffer, p.stdin, b">"), daemon=True).start()
pump(p.stdout, sys.stdout.buffer, b"<")
sys.stdout.close()
os._exit(p.wait() & 255)
'''

# ---------------------------------------------------------------- the model


def says(text, **more): return dict(text=text, calls=[], **more)
def call(tool, args, **more): return dict(text="", calls=[(tool, args)], **more)
def bash(command, **more): return call("bash", {"command": command}, **more)
def fails(status, text): return dict(text=text, calls=[], status=status)
def served(server, tool, args, **more): return call("mcp", {"server": server, "tool": tool, "args": args}, **more)
def both(*all): return dict(text=all[0]["text"], calls=[c for s in all for c in s["calls"]])


class Model:
    """Answers with what comes next for the first text of `when` that the request holds, or with what
    comes next of `rest`. The last answer for a text is given again and again."""

    def __init__(self, rest, when, parts=()):
        """`parts`: the tasks of sub-agents, which are only in what those were told."""
        self.parts = [[t, list(all), {}] for t, all in parts]
        self.kinds = [[t, list(all), 0] for t, all in when] + [["", list(rest), 0]]
        self.asked, self.lock = [], threading.Lock()
        me = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a): pass

            def do_GET(self): self.give(404, "application/json", b"{}")

            def give(self, status, kind, body):
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                s, tag = me.next(body.decode())
                time.sleep(s.get("after", 0))
                if s.get("status"): return self.give(s["status"], "application/json", json.dumps({"error": {"message": s["text"], "type": "error"}}).encode())
                pace = s.get("pace", 0)
                chunk = lambda d, end=None: {"id": "x", "object": "chat.completion.chunk", "created": 0, "model": "scripted", "choices": [{"index": 0, "delta": d, "finish_reason": end}]}
                out = [chunk({"role": "assistant", "content": ""})]
                for w in re.findall(r"\S+\s*", s["text"]): out.append(chunk({"content": w}))
                for i, (tool, args) in enumerate(s["calls"]):
                    out.append(chunk({"tool_calls": [{"index": i, "id": "call_%s_%d" % (tag, i), "type": "function", "function": {"name": tool, "arguments": json.dumps(args)}}]}))
                out.append(chunk({}, "tool_calls" if s["calls"] else "stop"))
                n = s.get("tokens", 100)
                usage = {"prompt_tokens": n, "completion_tokens": 10, "total_tokens": n + 10, "prompt_tokens_details": {"cached_tokens": s.get("cached", 0)}}
                last = dict(chunk({}), choices=[], usage=usage)
                if "cost" in s: last["copilot_usage"] = {"total_nano_aiu": s["cost"] * 1_000_000, "token_details": []}
                out.append(last)
                if not pace: return self.give(200, "text/event-stream", "".join("data: %s\n\n" % json.dumps(c) for c in out).encode() + b"data: [DONE]\n\n")
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True
                try:
                    for c in out:
                        self.wfile.write(("data: %s\n\n" % json.dumps(c)).encode())
                        time.sleep(pace)
                    self.wfile.write(b"data: [DONE]\n\n")
                except OSError: pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.url = "http://127.0.0.1:%d/v1" % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def next(self, body):
        with self.lock:
            r = json.loads(body)
            self.asked.append(r)
            told = "".join(json.dumps(m["content"]) for m in r["messages"] if m["role"] == "user")
            for i, (t, all, known) in enumerate(self.parts):
                if t in told and "You are a sub-agent" in body:
                    n = min(sum(m["role"] == "tool" for m in r["messages"]), len(all) - 1)
                    known[n] = known.get(n, 0) + 1
                    return all[n], "p%d_%d_%d" % (i, n, known[n])
            for i, k in enumerate(self.kinds):
                if k[0] in body:
                    n = k[2]
                    k[2] += 1
                    if n >= len(k[1]) and (not k[1] or i == len(self.kinds) - 1): return says("(the script is over)"), "over%d" % n
                    return k[1][min(n, len(k[1]) - 1)], "%d_%d" % (i, n)


# ---------------------------------------------------------------- an MCP server on the web


class Web:
    """Has the tool `add` for whoever signed in, which one does by opening the page that it sends to."""

    def __init__(self):
        self.good, self.count, self.renews, self.lock = set(), 0, True, threading.Lock()
        me = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass

            def give(self, status, body=None, **more):
                body = b"" if body is None else json.dumps(body).encode()
                self.send_response(status)
                for k, v in more.items(): self.send_header(k.replace("_", "-"), v)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                path, _, query = self.path.partition("?")
                if path.startswith("/.well-known/oauth-protected-resource"): return self.give(200, {"resource": me.url + "/mcp", "authorization_servers": [me.url]})
                if path.startswith("/.well-known/oauth-authorization-server"):
                    return self.give(200, {"issuer": me.url, "authorization_endpoint": me.url + "/authorize", "token_endpoint": me.url + "/token", "registration_endpoint": me.url + "/register",
                                           "response_types_supported": ["code"], "grant_types_supported": ["authorization_code", "refresh_token"], "code_challenge_methods_supported": ["S256"],
                                           "token_endpoint_auth_methods_supported": ["none"]})
                if path == "/authorize":
                    q = urllib.parse.parse_qs(query)
                    return self.give(302, Location="%s?code=x&state=%s" % (q["redirect_uri"][0], q["state"][0]))
                self.give(405 if path == "/mcp" else 404)

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
                if self.path == "/register": return self.give(201, {**json.loads(body), "client_id": "cheaphand"})
                if self.path == "/token":
                    with me.lock:
                        if "refresh_token=" in body and not me.renews: return self.give(400, {"error": "invalid_grant"})
                        me.count += 1
                        token = "token-%d" % me.count
                        me.good.add(token)
                    return self.give(200, {"access_token": token, "token_type": "Bearer", "expires_in": 3600, "refresh_token": "again"})
                if self.path != "/mcp": return self.give(404)
                if (self.headers.get("Authorization") or "")[7:] not in me.good:
                    return self.give(401, {"error": "invalid_token"}, WWW_Authenticate='Bearer resource_metadata="%s/.well-known/oauth-protected-resource"' % me.url)
                q = json.loads(body)
                if q.get("id") is None: return self.give(202)
                p, v = q.get("params") or {}, {"jsonrpc": "2.0", "id": q["id"]}
                if q["method"] == "initialize": v["result"] = {"protocolVersion": p.get("protocolVersion"), "capabilities": {"tools": {}}, "serverInfo": {"name": "web", "version": "1"}}
                elif q["method"] == "tools/list": v["result"] = {"tools": [{"name": "add", "description": "Adds", "inputSchema": {"type": "object", "properties": {"a": {"type": "number"}, "b": {"type": "number"}}}}]}
                elif q["method"] == "tools/call": v["result"] = {"content": [{"type": "text", "text": "sum=%d" % sum(p["arguments"].values())}]}
                else: v["error"] = {"code": -32601, "message": "Method not found"}
                self.give(200, v)

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def runs_out(self, renews):
        """No token holds any more, and there is a new one for the old if it `renews`."""
        with self.lock: self.good, self.renews = set(), renews


# ---------------------------------------------------------------- one of the two


class Fell(Exception): pass


class World:
    """One of the two programs, with a home, a project and a model of its own."""

    def __init__(self, program, dir, name, scene):
        self.at = os.path.join(dir, "at")
        self.real = os.path.join(dir, name)
        for d in (self.at, self.real + "/home", self.real + "/work"): os.makedirs(d, exist_ok=True)
        self.model = Model(scene.get("rest", []), scene.get("when", []), scene.get("parts", []))
        self.config = {"model": "scripted", "runtime": self.at + "/runtime", "permissions": "all",
                       "provider": {"type": "openai", "base_url": self.model.url, "wire_api": "completions", "api_key_env": "SCRIPTED_KEY"}, **scene.get("config", {})}
        self.web = Web()
        if "mcp_servers" in self.config: self.config["mcp_servers"] = json.loads(json.dumps(self.config["mcp_servers"]).replace("$WEB", self.web.url))
        if "models" in scene: self.config["provider"]["models"] = scene["models"]
        self.write("runtime", PROXY)
        os.chmod(self.real + "/runtime", 0o755)
        self.write("real", RUNTIME)
        self.save()
        for k, v in scene.get("files", {}).items(): self.write(k, v)
        git = ["git", "-C", self.real + "/work", "-c", "user.name=a", "-c", "user.email=a@example.com"]
        for a in (["init", "-qb", "main"], ["add", "-A"], ["commit", "-qm", "begin", "--allow-empty"]): subprocess.run(git + a, check=True)
        env = {"HOME": self.at, "CHEAPHAND_HOME": self.at + "/home", "COPILOT_HOME": self.at + "/copilot", "SCRIPTED_KEY": "none", "PATH": os.environ["PATH"]}
        self.log = open(self.real + "/said-to-stderr", "wb")
        self.p = subprocess.Popen(["unshare", "-rm", "sh", "-c", 'mount --bind "$1" "$2" && cd "$2/work" && exec "$3" "$4"', "sh", self.real, self.at, os.path.abspath(program), str(scene.get("stays", 0))],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log, env=env)
        self.lines, self.queue, self.ids = [], queue.Queue(), {}
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        for l in self.p.stdout: self.queue.put(json.loads(l))
        self.queue.put(None)

    def write(self, name, text):
        path = os.path.join(self.real, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w" if isinstance(text, str) else "wb").write(text)

    def save(self): self.write("home/config.json", json.dumps(self.config))

    def set(self, **more):
        self.config = {**json.load(open(self.real + "/home/config.json")), **more}
        self.save()

    def send(self, v):
        self.p.stdin.write((json.dumps(v) + "\n").encode())
        self.p.stdin.flush()

    def until(self, fits, what):
        until = time.time() + PATIENCE
        while True:
            try: v = self.queue.get(timeout=max(0.01, until - time.time()))
            except queue.Empty: raise Fell("%s never came. The last lines:\n%s" % (what, "\n".join(json.dumps(l)[:300] for l in self.lines[-12:])))
            if v is None: raise Fell("it ended before %s" % what)
            self.lines.append(v)
            if fits(v): return v

    def open(self, name="a", ready=True, **start):
        """The folder is the project, unless it says another."""
        start.setdefault("cwd", self.at + "/work")
        if start.get("resume") in self.ids: start["resume"] = self.ids[start["resume"]]
        if start.get("maker") in self.ids: start["maker"] = self.ids[start["maker"]]
        self.send({"open": name, "start": start})
        v = self.until(lambda v: v.get("of") == name and ("id" in v or "cant" in v), "the session " + name)
        if "cant" in v: return
        self.ids[name] = v["id"]
        if ready:
            self.event("ready", name)
            time.sleep(QUIET)

    def tell(self, what, who="a", **params): self.send({"to": who, "tell": what, "params": params})

    def word(self, what, who="a", **more): self.send({"to": who, "word": what, **more})

    def event(self, kind, name="a", by=None, **has):
        """Waits for one of this kind, of the session itself or of the sub-agent `by`, with these fields."""
        def fits(v):
            e = v.get("event") or {}
            return v.get("of") == name and e.get("event") == kind and (by == "any" or e.get("agent") == by) and all((x(e.get(k)) if callable(x) else e.get(k) == x) for k, x in has.items())
        return self.until(fits, "%s of %s" % (kind, name))["event"]

    def say(self, text, name="a", queue=False): self.tell("prompt", name, text=text, queue=queue)
    def idle(self, name="a"): return self.event("idle", name)

    def turn(self, text, name="a"):
        self.say(text, name)
        self.idle(name)

    def close(self, name="a"):
        time.sleep(QUIET)
        self.send({"leave": name})
        self.until(lambda v: v.get("of") == name and v.get("ended"), "the end of " + name)

    def answer(self, decision="once", name="a", **more):
        q = self.event("permission", name, by="any")
        self.tell("answer", name, id=q["id"], decision=decision, **{"feedback": "", "rule": "", "keep": "session", **more})
        return q

    def kill(self):
        """Ends the newest runtime at once."""
        pid = open(self.real + "/pids").read().split()[-1]
        subprocess.run(["kill", "-9", pid])

    def end(self):
        try:
            self.send({"end": True})
            while self.queue.get(timeout=PATIENCE) is not None: pass
        except (OSError, queue.Empty): pass
        self.p.kill()
        self.p.wait()
        self.model.server.shutdown()
        self.web.server.shutdown()

    def frames(self):
        """What it sent to its runtimes, each runtime by itself, in the order in which they started."""
        out = []
        if not os.path.exists(self.real + "/runtimes"): return out
        for f in open(self.real + "/runtimes").read().split():
            all = [l for l in open(os.path.join(self.real, f), "rb").read().decode().split("\n") if l]
            out.append([json.loads(l[1:]) for l in all if l[0] == ">"])
        return out


# ---------------------------------------------------------------- the scenes

SCENES = collections.OrderedDict()


def scene(**setup):
    def add(f):
        SCENES[f.__name__] = (setup, f)
        return f
    return add


JUDGE, CHILD, KEEP_THIS = "You decide whether a coding agent may run", "You are a sub-agent", "KEEP-THIS"
DOT = bytes([137, 80, 78, 71, 13, 10, 26, 10, 0, 0, 0, 13, 73, 72, 68, 82, 0, 0, 0, 8, 0, 0, 0, 8, 8, 2, 0, 0, 0, 75, 109, 41, 220, 0, 0, 0, 18, 73, 68, 65, 84, 120, 156, 99, 248,
             207, 192, 128, 21, 97, 23, 29, 180, 18, 0, 40, 255, 63, 193, 110, 236, 223, 97, 0, 0, 0, 0, 73, 69, 78, 68, 174, 66, 96, 130])


@scene(rest=[says("Hello."), bash("echo one; echo two > b; false"), says("Done."), says("A dot."), says("Because."), says("Aye."), says("Late.")], files={"work/dot.png": DOT})
def talk(w):
    w.open()
    w.turn("hello")
    w.turn("run it")
    w.turn("what is in @dot.png and @gone.png?")
    w.tell("btw", text="why though?")
    w.event("aside")
    w.tell("rename", title="Plums")
    w.event("title", text="Plums")
    w.tell("context"); w.event("context")
    w.tell("points"); w.event("points")
    w.tell("usage"); w.event("spending")
    w.tell("models"); w.event("models")
    w.tell("model", id="other-1", effort="")
    w.event("model_changed")
    w.turn("who are you?")
    w.tell("shell", command="echo mine; false", share=True)
    w.event("tool_end")
    w.turn("and that?")
    w.tell("diff", turn="", since=True); w.event("diff")
    w.close()


@scene(rest=[bash("touch a"), says("one"), bash("rm a"), says("two"), bash("touch b"), bash("touch b"), says("three"), bash("make x"), says("four"), bash("make y"), says("five")],
       when=[(JUDGE, [says("ALLOW"), says("DENY: not that one"), says("ALLOW")])], config={"permissions": "ask"}, files={"work/Makefile": "x y:\n\t@echo $@\n"})
def permissions(w):
    w.open()
    w.say("go"); w.answer(); w.idle()
    w.say("take it away"); w.answer("deny", feedback="keep it"); w.idle()
    w.say("again"); w.answer("always", rule="bash(touch *)"); w.idle()
    w.tell("permissions", mode="auto")
    w.turn("make it")
    w.say("the other")
    w.answer("once")
    w.idle()
    w.tell("rules"); w.event("rules")
    w.close()


@scene(rest=[call("agent", {"task": "Count the words."}), says("So it is."), both(call("agent", {"task": "Look left.", "title": "Left"}), call("agent", {"task": "Look right."})), says("Both ways."),
             call("agent", {"task": "Go deep.", "background": True}), says("It runs."), says("It is deep."), call("agent", {"agent": "helper", "task": "Help."}), says("Helped."), says("Last.")],
       when=[("Count the words.\"", [bash("echo 7"), says("seven")]), ("Look left.\"", [says("left").copy()]), ("Look right.\"", [says("right", after=1.0)]),
             ("The floor.\"", [says("the floor")]), ("Go deep.\"", [call("agent", {"task": "The floor."}, after=0.5), says("deep", after=0.5)]), ("Be brief.", [bash("echo help"), says("brief")])],
       files={"home/agents/helper.md": "---\nname: helper\ndescription: Helps out\nmodel: wee-mini\n---\nBe brief.\n"})
def agents(w):
    w.open()
    w.turn("count")
    w.turn("look around")
    w.turn("deeper")
    w.event("answer", text="It is deep.")
    w.idle()
    w.turn("help")
    w.tell("usage"); w.event("spending")
    w.close()
    w.open("b", resume="a")
    w.turn("and now?", "b")
    w.close("b")


@scene(rest=[call("agent", {"task": "Count the words."}), says("Counted."), says("Hm.")], when=[(CHILD, [bash("echo 7"), says("seven"), says("eight, sorry")])])
def handed_on(w):
    w.open()
    w.turn("split it")
    child = next(v["event"]["child"] for v in w.lines if (v.get("event") or {}).get("event") == "child")
    w.word("release", text=child)
    w.until(lambda v: v.get("wants") == "gone", "that it let go")
    w.open("c", resume=child)
    w.turn("really?", "c")
    w.close("c")
    w.turn("and?")
    w.close()


@scene(rest=[bash("echo half"), says("Half of it."), says("All of it."), bash("echo on"), says("Going on."), says("DONE"), says("Chat.")],
       when=[("Is it met now?", [says("NOT MET: half is missing"), says("MET: all there")])])
def goals(w):
    w.open()
    w.tell("goal", text="write it")
    w.idle()
    w.tell("mode", mode="autopilot")
    w.turn("go on by yourself")
    w.tell("mode", mode="chat")
    w.turn("talk")
    w.tell("usage"); w.event("spending")
    w.close()


@scene(rest=[call("bash", {"command": "echo begun; sleep 1.5; echo over", "background": True}), says("It runs."), says("It ended."), call("bash", {"command": "echo on; sleep 60", "background": True}), says("Another."),
             bash("sleep 60"), says("Stopped."), call("bash", {"command": "sleep 60", "timeout": 1}), says("Too long.")])
def jobs(w):
    w.open()
    w.turn("in the background")
    w.event("answer", text="It ended.")
    w.idle()
    w.turn("one more")
    list = [v["event"]["list"] for v in w.lines if (v.get("event") or {}).get("event") == "tasks"][-1]
    w.tell("kill", id=list[0]["id"])
    w.event("tasks")
    w.say("wait")
    w.event("tool_start")
    w.tell("abort")
    w.idle()
    w.turn("with a limit")
    w.close()


@scene(rest=[bash("seq 1 6000"), says("Counted."), says("Two."), says("Three."), bash("seq 1 6000"), says("Counted again."), says("Five."), says("Six."), says("Seven."), says("Eight.")],
       when=[(KEEP_THIS, [says("<overview>\nThey counted.\n</overview>\n\n<checkpoint_title>All counted</checkpoint_title>")]), ("Summarize only the part", [says("A part.")])],
       config={"compact_at": "10k", "compact_keep": KEEP_THIS + ": the count"})
def compaction(w):
    w.open()
    w.turn("count")
    w.turn("and now?")
    w.tell("checkpoints"); w.event("checkpoints")
    w.turn("and then?")
    w.tell("points")
    list = w.event("points")["list"]
    w.tell("compact", focus="", **{"with": "My own words."}, label="", **{"from": ""}, to="", show=False)
    pill = w.event("pill")["id"]
    w.tell("read_pill", id=pill); w.event("pill_read")
    w.tell("uncompact", id=pill); w.event("pill_gone")
    w.turn("count again")
    w.turn("so?")
    w.tell("points")
    list = w.event("points")["list"]
    w.tell("plan", at=list[-1]["id"]); w.event("plan")
    w.tell("rewind", at=list[-1]["id"], talk=True, files=True, mine=False)
    w.ids["b"] = w.event("moved")["to"]
    w.close()
    w.open("b", resume="b")
    w.turn("otherwise", "b")
    w.tell("fork", "b", at="")
    w.ids["c"] = w.event("moved", "b")["to"]
    w.close("b")
    w.open("c", resume="c")
    w.turn("a copy", "c")
    w.tell("checkpoints", "c"); w.event("checkpoints", "c")
    w.close("c")


WARM = dict(tokens=9000, cached=8900, cost=20)


@scene(rest=[bash("sleep 2.5; echo two", **WARM), says("Done.", **WARM), call("agent", {"task": "Look around."}, **WARM), says("Seen.", **WARM), says("Again.", **WARM)],
       when=[("Reply with OK and nothing else.", [says("OK", **WARM)]), (CHILD, [bash("sleep 1.6", **WARM), says("a report", **WARM)])],
       files={"home/cache.toml": "[models.\"script*\"]\nlasts = \"2s\"\nbefore = \"1s\"\n"})
def warm(w):
    w.open()
    w.turn("go")
    w.turn("hand it on")
    w.tell("usage"); w.event("spending")
    w.turn("and?")
    w.close()


@scene(rest=[says("Noted."), bash("echo ran"), says("Ran."), says("Beside."), says("Here."), says("Plum.")], stays=0)
def rests(w):
    w.open(rests=300)
    time.sleep(1.5)
    w.tell("rename", title="Plums"); w.event("title", text="Plums")
    time.sleep(1.5)
    w.turn("the word is plum")
    time.sleep(1.5)
    w.turn("run it")
    time.sleep(1.5)
    w.tell("btw", text="aside?"); w.event("aside")
    time.sleep(1.5)
    w.tell("model", id="other", effort=""); w.event("model_changed")
    time.sleep(1.5)
    w.turn("here?")
    time.sleep(1.5)
    w.tell("stir")
    time.sleep(0.5)
    w.tell("points"); w.event("points")
    w.close()


def server_is(w, status, name="a", server="sums"):
    """Waits until a server is like that, and leaves only the last of the answers."""
    until = time.time() + PATIENCE
    while True:
        w.tell("mcp", name)
        s = next(x for x in w.event("mcp", name)["list"] if x["name"] == server)
        if s["status"] == status: return s
        if time.time() > until: raise Fell("%s never was %s but %s" % (server, status, s))
        w.lines.pop()
        time.sleep(0.1)


def server_known(w, name="a", server="sums"):
    """Waits until what it has is known, which it was started for once, beside the turns."""
    until = time.time() + PATIENCE
    while not server_is(w, "unused", name, server)["tools"]:
        if time.time() > until: raise Fell("what %s has never was known" % server)
        w.lines.pop()
        time.sleep(0.1)
    time.sleep(QUIET)


def add(server="sums", a=2, b=3): return served(server, "add", {"a": a, "b": b})
def runs(w, file): return len([p for p in (open(w.real + "/" + file).read().split() if os.path.exists(w.real + "/" + file) else []) if os.path.exists("/proc/" + p)])


SUMS = os.path.abspath(os.environ["SUMS"]) if os.environ.get("SUMS") else ""
SIX = {"command": SUMS, "args": ["6"]}


@scene(rest=[add(), says("5"), says("Off."), call("mcp", {"server": "sums"}), call("mcp", {"server": "sums", "tool": "more_2"}), served("sums", "nothing", {}), served("other", "x", {}), says("On."),
             add(a=15), says("Filled."), add(a=15), says("No."), add(a=16), served("sums", "more_7", {"a": 1, "b": 1}), says("One more."), says("Here.")], config={"mcp_servers": {"sums": SIX}})
def servers(w):
    w.open()
    server_known(w)
    w.turn("add")
    server_is(w, "connected")
    w.tell("mcp_switch", name="sums", on=False)
    server_is(w, "disabled")
    w.turn("without")
    w.tell("mcp_switch", name="sums", on=True)
    server_is(w, "connected")
    w.turn("with")
    for how, filled in (("answer", {"way": ["even"], "of": ["Broken"], "exact": ["false"], "digits": ["2"]}), ("decline", {})):
        w.say("a form")
        q = w.event("question")
        w.tell("reply", id=q["id"], text="", filled=filled, how=how)
        w.idle()
    w.turn("another tool")
    w.tell("mcp_switch", name="", on=False)
    time.sleep(QUIET)
    w.tell("mcp"); w.event("mcp")
    w.close()
    # What it has is known from then on.
    w.open("b", resume="a")
    w.tell("mcp_switch", "b", name="", on=True)
    server_is(w, "unused", "b")
    w.turn("and now?", "b")
    w.tell("context", "b"); w.event("context", "b")
    w.close("b")


@scene(rest=[add(), says("5"), add(), says("5"), add(), says("No."), says("Bye.")], config={"mcp_servers": {"sums": SIX}, "permissions": "ask"})
def servers_asked(w):
    """The calls are asked about as any other, and forbidden like them."""
    w.open()
    server_known(w)
    w.say("add"); w.answer(); w.idle()
    w.say("add again"); w.answer("always", rule="sums/*"); w.idle()
    w.tell("rule", verdict="deny", rule="sums/add", keep="session", remove=False)
    time.sleep(QUIET)
    w.turn("and again")
    w.tell("rule", verdict="deny", rule="sums/*", keep="session", remove=False)
    time.sleep(QUIET)
    w.turn("bye")
    w.close()


@scene(rest=[add(a=13), says("It broke off."), add(), says("5"), add(a=14), says("Again."), add(), says("5")], config={"mcp_servers": {"sums": SIX}})
def servers_die(w):
    """One ends in the middle of a call, and never answers another."""
    w.open()
    server_known(w)
    w.turn("add")
    w.turn("try again")
    w.say("the slow one")
    w.event("tool_start")
    time.sleep(1.5)
    w.tell("abort")
    w.idle()
    time.sleep(2.5)
    w.turn("go on")
    w.close()


@scene(rest=[add(), add(), says("5")], config={"mcp_servers": {"sums": {"command": "sh", "args": ["-c", "until [ -e \"$HOME/go\" ]; do sleep 0.05; done; exec '%s' 6" % SUMS]}}})
def servers_begin(w):
    """A call is stopped while its server starts, and never made."""
    w.open()
    w.say("add")
    w.event("tool_output", text=lambda t: "is starting" in t)
    server_is(w, "pending")
    w.tell("abort")
    w.idle()
    time.sleep(2.5)
    w.write("go", "")
    w.turn("add")
    server_is(w, "connected")
    w.close()


def writes(file, more="6"): return {"command": "sh", "args": ["-c", "echo $$ >> \"$HOME/%s\"; exec '%s' %s" % (file, SUMS, more)]}


@scene(when=[("(three)", [add("both", a=15), add("each"), says("three")]), ("(two)", [both(add("both"), add("kept")), says("two")]), ("(one)", 2 * [add("each"), add("both"), add("kept"), says("one")])],
       config={"mcp_servers": {"each": writes("each"), "both": {**writes("both"), "runs": "shared"}, "kept": {**writes("kept"), "runs": "session"}}})
def servers_run(w):
    """One that runs on use, one that sessions share and one that runs with its session."""
    w.open()
    server_is(w, "connected", server="kept")
    for s in ("each", "both"): server_known(w, server=s)
    w.open("b")
    server_is(w, "connected", "b", "kept")
    w.turn("(one)")
    w.turn("(one)", "b")
    w.turn("(two)", "b")
    w.say("(three)")
    q = w.event("question")
    w.tell("reply", id=q["id"], text="", filled={}, how="cancel")
    w.idle()
    w.lines.append({"of": "a", "runs": [runs(w, f) for f in ("each", "both", "kept")]})
    w.close()
    time.sleep(1)
    w.lines.append({"of": "b", "runs": [runs(w, f) for f in ("each", "both", "kept")]})
    w.close("b")
    time.sleep(1)
    w.lines.append({"of": "", "runs": [runs(w, f) for f in ("each", "both", "kept")]})


@scene(rest=[says("ok"), call("sums-add", {"a": 2, "b": 3}), says("5"), call("sums-more_3", {"a": 2, "b": 3}), says("5")], config={"mcp_servers": {"sums": SIX}, "mcp_listed": True})
def servers_listed(w):
    """Their tools as they are, with all that each takes."""
    w.open()
    w.turn("go")
    server_known(w)
    w.close()
    w.open("b")
    w.turn("add", "b")
    w.turn("and more", "b")
    w.tell("context", "b"); w.event("context", "b")
    w.close("b")


@scene(rest=[served("quits", "x", {}), served("missing", "x", {}), says("Too bad."), says("So be it.")],
       config={"mcp_servers": {"quits": {"command": "sh", "args": ["-c", "echo no such file >&2; exit 3"]}, "missing": {"command": "/no/such"}, "bare": {"url": "${NOT_SET}"}, "off": {**SIX, "disabled": True}}})
def servers_fail(w):
    w.open()
    for s in ("quits", "missing"): server_is(w, "failed", server=s)
    time.sleep(QUIET)
    w.turn("use them")
    w.tell("mcp"); w.event("mcp")
    w.tell("mcp_switch", name="quits", on=False)
    server_is(w, "disabled", server="quits")
    w.open("b")
    w.turn("and here?", "b")
    w.tell("mcp", "b"); w.event("mcp", "b")
    w.close("b")
    w.close()


def signs_in(w):
    w.tell("mcp_login", name="web")
    url = w.event("device")["url"]
    urllib.request.urlopen(url).read()
    w.event("note", text=lambda t: t.endswith("is signed in."))
    time.sleep(QUIET)


@scene(rest=[both(add("web"), add("key"), add("gone")), says("ok")] + 5 * [add("web"), says("ok")],
       config={"mcp_servers": {"web": {"url": "$WEB/mcp"}, "key": {"url": "$WEB/mcp", "headers": {"Authorization": "Bearer old"}}, "gone": {"url": "http://127.0.0.1:9/mcp"}}})
def servers_web(w):
    """A sign-in on the web, which runs out twice, a key that is refused, and an address where nobody answers."""
    w.open()
    w.turn("add")
    signs_in(w)
    w.turn("add")
    w.web.runs_out(True)
    w.turn("add")
    w.web.runs_out(False)
    w.turn("add")
    server_is(w, "needs-auth", server="web")
    signs_in(w)
    server_is(w, "connected", server="web")
    w.turn("add")
    w.close()


@scene(rest=[both(call("agent", {"task": "Left of it."}), call("agent", {"task": "Right of it."})), says("Both."), call("agent", {"task": "Help it.", "agent": "helper"}), says("Helped."),
             call("agent", {"task": "Look at it.", "agent": "looker"}), says("Looked."), call("agent", {"task": "Forbidden."}), says("No.")],
       parts=[("Left of it.", [add(), says("left")]), ("Right of it.", [add(a=4), says("right")]), ("Help it.", [add(a=5), says("helped")]), ("Look at it.", [says("looked")]), ("Forbidden.", [add(), says("no")])],
       files={"home/agents/helper.md": "---\ndescription: helps\ntools: mcp__sums__add\n---\nHelp.\n", "home/agents/looker.md": "---\ndescription: looks\ntools: Read, Bash\n---\nLook.\n"},
       config={"mcp_servers": {"sums": SIX}})
def servers_below(w):
    """Sub-agents have the servers of their session, and its rules."""
    w.open()
    server_known(w)
    for t in ("both", "help", "look"): w.turn(t)
    w.tell("rule", verdict="deny", rule="sums/add", keep="session", remove=False)
    time.sleep(QUIET)
    w.turn("forbidden")
    w.close()


@scene(rest=[add(), says("5"), says("Noted."), add(), says("5")], config={"mcp_servers": {"sums": writes("ran")}})
def servers_rest(w):
    """One that was used runs on while its session has no runtime of its own."""
    w.open(rests=300)
    w.turn("add")
    time.sleep(2)
    w.turn("note it")
    time.sleep(2)
    w.turn("add again")
    w.lines.append({"of": "a", "runs": runs(w, "ran"), "ran": len(open(w.real + "/ran").read().split())})
    w.close()


@scene(rest=[says("One."), says("Two."), says("Three."), says("Four.")], files={"home/skills/%s/SKILL.md" % n: "---\nname: %s\ndescription: Does it.\n---\nBody.\n" % n for n in ("ship", "tidy")})
def skills(w):
    """Those that a message names go along with it, wherever it names them."""
    w.open()
    w.turn("Go by /ship and /tidy, then /send-review. Look in /usr/bin and /ship too.")
    w.tell("run", name="send-review", args="after /tidy and /send-review")
    w.idle()
    w.turn("/ship the shop")
    w.turn("Look in /usr/bin.")
    w.close()


@scene(rest=[says("Noted."), bash("echo half; sleep 3; echo whole"), says("All done."), says("I am the copy."), says("The first part of it. </answer> And then the rest, which nobody ever reads.", pace=0.4),
             says("Fine."), says("Copied.")])
def copies(w):
    """A session is copied while it works, and after an answer of which only a part was read."""
    w.open()
    w.turn("the word is plum")
    w.say("go")
    w.event("tool_output")
    w.tell("fork", at="")
    w.ids["b"] = w.event("moved")["to"]
    w.idle()
    w.open("b", resume="b")
    w.turn("which word?", "b")
    w.close("b")
    w.say("tell me")
    w.event("delta", text=lambda t: "And" in t)
    w.tell("abort")
    w.idle()
    time.sleep(QUIET)
    w.tell("fork", at="")
    w.ids["c"] = w.event("moved")["to"]
    w.close()
    w.open("d", resume="a")
    w.turn("go on", "d")
    w.close("d")
    w.open("c", resume="c")
    w.turn("and you?", "c")
    w.close("c")


@scene(rest=[call("agent", {"task": "Play it.", "model": "Tiny Flash 2 high"}), says("ok"), call("agent", {"task": "Play it.", "model": "tiny flash 2"}), says("ok"), call("agent", {"task": "Play it.", "model": "huge"}), says("so")],
       parts=[("Play it.", [says("It was fun.")])], models=["scripted", "tiny-2-flash", "tiny-2-flash-long"])
def named_models(w):
    w.open()
    for t in ("a tiny one that thinks", "a tiny one", "a huge one"): w.turn(t)
    w.tell("usage"); w.event("spending")
    w.close()


@scene(rest=[call("bash", {"command": "sleep 60", "background": True}, **WARM), says("It runs.", **WARM), says("Yes.", **WARM), bash("sleep 1.6", **WARM), says("Done.", **WARM)],
       when=[("Reply with OK and nothing else.", [says("OK", **WARM)])], files={"home/cache.toml": "background = \"2.5s\"\n[models.\"script*\"]\nlasts = \"2s\"\nbefore = \"1s\"\n"})
def warm_behind(w):
    """A command in the background keeps the cache warm for a while only."""
    w.open()
    w.turn("start it")
    time.sleep(5)
    w.turn("does it run?")
    time.sleep(1.5)
    w.turn("and now?")
    w.tell("usage"); w.event("spending")
    w.close()


@scene(rest=[bash("touch a"), says("No."), call("agent", {"task": "Make b."}), says("Neither.")], parts=[("Make b.", [bash("touch b"), says("I may not.")])])
def above(w):
    """The session above says what is forbidden from now on."""
    w.open()
    w.word("above", rules=[{"verdict": "deny", "rule": "bash(touch *)", "keep": "session"}])
    time.sleep(QUIET)
    w.turn("make it")
    w.turn("have it made")
    w.tell("rules"); w.event("rules")
    w.close()


@scene(rest=[], when=[("cut off by an error", [says("Never mind.")]), ("(ask)", [call("ask", {"question": "Which one?"}), says("Never mind.")]), ("(run)", [bash("touch ran"), says("Never mind.")])], config={"permissions": "ask"})
def killed_asking(w):
    """What a runtime asked goes with it."""
    for text, kind in (("(ask)", "question"), ("(run)", "permission")):
        w.open()
        w.say(text)
        w.event(kind)
        time.sleep(0.3)
        w.kill()
        w.event("answer", text="Never mind.")
        w.idle()
        w.close()


@scene(rest=[says("Hi."), bash("touch late"), says("Fine.")])
def killed_waiting(w):
    """A command that waits for the copy of the files is stopped, and never begins."""
    import fcntl
    w.open()
    w.turn("hi")
    at = next(d for d in (os.path.join(w.real, "home/snapshots", n) for n in os.listdir(w.real + "/home/snapshots")) if os.path.isdir(d))
    with open(at + "/cheaphand.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        w.say("go")
        w.tell("kill", id=w.event("tool_start")["id"])
        w.event("tool_end")
    w.idle()
    w.close()


@scene(rest=[says("One."), says("Two."), says("Three.")], when=[("This is a chat beside", [bash("cat src.txt"), says("Beside.")]), ("Here the user finds out with you", [says("Found out."), says("```intent\nWhat: a\nDone when: b\n```")])],
       files={"work/src.txt": "source\n"})
def beside(w):
    w.open(sessions=True)
    w.tell("intent", to="pin", text="What: the shop\nDone when: 3 < 4"); w.event("intent")
    w.turn("first")
    w.open("s", side="side", maker="a")
    w.turn("what is there?", "s")
    w.open("i", side="intent", maker="a")
    w.turn("find out", "i")
    w.tell("run", "i", name="intent", args="for shops")
    w.idle("i")
    w.word("heard", text="Something changed.")
    w.turn("second")
    w.tell("intent", to="clear", text=""); w.event("intent")
    w.word("says", text="Hear this.")
    w.idle()
    for n in "sia": w.close(n)


@scene(rest=[bash("touch at-work; sleep 20"), says("On."), says("After.")], when=[("cut off by an error", [says("All done.")])])
def killed(w):
    w.open()
    w.say("long one")
    while not os.path.exists(w.real + "/work/at-work"): time.sleep(0.05)
    time.sleep(0.3)
    w.kill()
    w.idle()
    w.turn("and?")
    w.close()


@scene(rest=[call("read", {"path": "a.txt"}), both(call("edit", {"path": "a.txt", "edits": [{"old": "two", "new": "2"}]}), call("write", {"path": "n/b.txt", "content": "b\n"})), bash("cat a.txt"), says("Done."),
             call("greet", {"name": "$(x) you"}), says("Greeted."), says("Checked.")],
       files={"work/a.txt": "one\ntwo\n", "home/tools/greet.json": json.dumps({"description": "Greets.", "parameters": {"properties": {"name": {"type": "string"}}}, "command": "echo \"hi $arg_name\""}),
              "home/plugins/kit/plugin.json": '{"name": "kit"}', "home/plugins/kit/commands/check.md": "Look at $ARGUMENTS.\n",
              "home/plugins/kit/skills/tidy/SKILL.md": "---\nname: tidy\ndescription: Tidies up\n---\nTidy.\n",
              "home/plugins/kit/hooks/hooks.json": json.dumps({"hooks": {"preToolUse": [{"type": "command", "bash": "cat >> $COPILOT_PLUGIN_ROOT/seen; echo '{}'"}]}}), "work/AGENTS.md": "Be kind.\n"})
def lean(w):
    w.open(model="wee-mini")
    w.turn("count")
    w.turn("greet")
    w.tell("run", name="check", args="it all")
    w.idle()
    w.close()


@scene(rest=[fails(402, "Nothing left"), says("Again."), fails(400, "No"), says("Fine."), fails(529, "Overloaded"), says("At last.")], when=[("cut off by an error", [says("On I go.")])])
def faults(w):
    w.open()
    w.turn("paint")
    w.tell("retry"); w.idle()
    w.turn("more")
    w.turn("and more")
    w.close()


@scene(rest=[bash("sleep 1"), says("ok"), bash("sleep 60"), says("forced"), says("last")], when=[("summary", [says("The gist of it.")])])
def waiting(w):
    w.open()
    w.say("go"); w.event("tool_start")
    w.say("look at this"); w.say("and that")
    w.idle()
    w.say("again"); w.event("tool_start")
    w.say("faster")
    w.event("queue", list=lambda l: len(l) == 1)
    w.tell("force")
    w.event("answer", text="forced")
    w.idle()
    time.sleep(1)
    w.close()


def mixed(seed):
    """A conversation that is thought up: each turn has its own replies, and between turns it is taken
    back, summarized, copied, closed and opened again, and whatever else a user does."""
    r = random.Random(seed)
    n = r.randint(6, 12)

    def step(i, deep):
        k = r.random()
        if k < 0.3: return bash(r.choice(["echo %d" % i, "seq 1 %d" % r.choice([5, 300, 3000]), "echo %d >> f%d" % (i, r.randint(1, 3)), "cat f1 f2; false", "rm -f f1", "printf 'a\\tb'", "ls nowhere", "echo image:dot.png"]))
        if k < 0.4: return both(bash("echo left"), bash("sleep 0.3; echo right > r"))
        if k < 0.55 and deep: return call("agent", {"task": "Part %d of it." % r.randint(1, 3)})
        if k < 0.6: return call("nothing", {"a": 1})
        if k < 0.65: return fails(r.choice([400, 402]), "No")
        return says(r.choice(["Fine.", "Done %d." % i, "**Look**:\n\n```\ncode\n```", "ü and 🦀", "a " * r.choice([3, 400])]), cost=r.randint(1, 50), tokens=r.choice([100, 900, 7000]))

    turns = [("(turn %d%s)" % (i, r.choice(["", " with @dot.png", "\nin two lines", " \"$x\" & <b>"])), [step(i, True) for _ in range(r.randint(0, 3))] + [says("End of %d." % i, cost=i)]) for i in range(n)]
    parts = [("Part %d of it." % i, [bash("echo part %d" % i), says("part %d" % i)]) for i in (1, 2, 3)]
    after = [r.choice(["", "", "compact", "pill", "back", "rewind", "fork", "again", "again", "btw", "model", "shell", "intent", "clear", "kinds", "mode", "aside", "rest", "retitle"]) for _ in turns]
    setup = dict(rest=[], when=[("why?", [says("Because.")]), ("cut off by an error", [says("On I go.")]), ("Summarize", [says("<overview>\nIt went on.\n</overview>\n\n<checkpoint_title>So far</checkpoint_title>", cost=9)])]
                 # The task of a sub-agent is in the messages of the one that gave it, too, but not as the last.
                 + [(t.split(")")[0].split("\n")[0].split(" with")[0].split(' "')[0].replace("(", "(") , all) for t, all in reversed(turns)],
                 config=r.choice([{}, {"compact_at": "20k"}, {"profile": "lean"}]), files={"work/dot.png": DOT, "work/f1": "one\n"}, parts=parts)

    def go(w):
        name, k = "a", 0
        w.open(**({"rests": 900} if "rest" in after else {}))
        for (text, _), then in zip(turns, after):
            w.say(text, name)
            while True:
                v = w.until(lambda v: v.get("of") == name and ((v.get("event") or {}).get("event") == "permission" or ((v.get("event") or {}).get("event") == "idle" and not v["event"].get("agent"))), "idle of " + name)["event"]
                if v["event"] == "idle": break
                w.tell("answer", name, id=v["id"], decision="once" if k % 3 else "deny", feedback="", rule="", keep="session")
            if then == "compact": w.tell("compact", name, focus=r2(k, ["", "the numbers"]), **{"with": "", "label": "", "from": "", "to": "", "show": False}); until_quiet(w, name)
            if then == "pill": w.tell("compact", name, focus="", **{"with": "In short: %d." % k, "label": "L%d" % k, "from": "", "to": "", "show": False}); until_quiet(w, name)
            if then == "back": w.tell("uncompact", name, id=""); until_quiet(w, name)
            if then in ("rewind", "fork"):
                # How far the copies of the files are by then is chance.
                time.sleep(QUIET)
                w.tell("points", name)
                list = w.event("points", name)["list"]
                at = list[len(list) // 2]["id"] if list else ""
                if then == "rewind" and at:
                    w.tell("plan", name, at=at); w.event("plan", name)
                    w.tell("rewind", name, at=at, talk=True, files=k % 2 == 0, mine=False)
                else: w.tell("fork", name, at="")
                w.ids["next"] = w.event("moved", name)["to"]
                then = "next"
            if then in ("next", "again"):
                w.close(name)
                w.ids.setdefault("next", w.ids[name])
                if then == "again": w.ids["next"] = w.ids[name]
                k += 1
                w.open("a%d" % k, resume="next")
                name = "a%d" % k
            if then == "btw": w.tell("btw", name, text="why?"); w.until(lambda v: v.get("of") == name and (v.get("event") or {}).get("event") in ("aside", "error"), "an answer beside")
            if then == "model": w.tell("model", name, id="other-%d" % (k % 2), effort=""); w.event("model_changed", name)
            if then == "shell": w.tell("shell", name, command="echo mine", share=k % 2 == 0); w.event("tool_end", name)
            if then == "intent": w.tell("intent", name, to="pin", text="What: %d" % k); w.event("intent", name)
            if then == "clear": w.tell("intent", name, to="clear", text="")
            if then == "kinds":
                for x, e in (("context", "context"), ("usage", "spending"), ("checkpoints", "checkpoints"), ("rules", "rules")): w.tell(x, name); w.event(e, name)
                w.tell("diff", name, turn="", since=True); w.event("diff", name)
            if then == "mode": w.tell("mode", name, mode="plan"); w.event("mode", name)
            if then == "rest": time.sleep(2.5)
            if then == "retitle": w.tell("rename", name, title="T%d" % k); w.event("title", name, text="T%d" % k)
            k += 1
        w.close(name)

    return setup, go


def r2(k, of): return of[k % len(of)]


def until_quiet(w, name):
    """A summary ends with a pill, a word that there is nothing to do, or a failure."""
    w.until(lambda v: v.get("of") == name and (v.get("event") or {}).get("event") in ("pill", "uncompacted", "note", "error", "pill_gone"), "what came of a summary")
    time.sleep(0.5)


# ---------------------------------------------------------------- comparing


UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


class Mask:
    """Names each id by when it first came."""

    def __init__(self): self.ids = {}

    def text(self, t):
        t = UUID.sub(lambda m: self.ids.setdefault(m[0], "ID%d" % (len(self.ids) + 1)), t)
        # A pill's id and a file with output are named by the time.
        t = re.sub(r"(?<=compacted:)[0-9a-f]{6}\b|(?<=pills/)[0-9a-f]{6}\b|^[0-9a-f]{6}$", lambda m: self.ids.setdefault(m[0], "PILL%d" % (len(self.ids) + 1)), t)
        t = re.sub(r"(cheaphand's copy) \d+ \d{13}\b", r"\1 PROCESS TIME", t)
        t = re.sub(r"output-\d{13}-", "output-TIME-", t)
        t = re.sub(r"127\.0\.0\.1(:|%3A)\d+(?!\d)(?<!:9)", "ADDRESS", t)
        t = re.sub(r"\b(state|code_challenge)=[\w-]+", r"\1=SECRET", t)
        t = re.sub(r"20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(\+00:00|Z)", "TIME", t)
        # The meter of a command, which has how long it took and how big the conversation is by then.
        t = re.sub(r"\b\d+(\.\d+)?k? of \d+k? tokens", "SIZE", t)
        t = re.sub(r", after \d+(\.\d+)?( ?ms|s| ?min)\b", ", after TOOK", t)
        return re.sub(r"(agent done|exit \d+|killed[^;\]]*|calls?(?: \d+)?|commands?|steps?|\.txt), \d+(\.\d+)?( ?ms|s| ?min)\b", r"\1, TOOK", t)

    def all(self, v, key=""):
        if isinstance(v, dict): return {k: self.all(x, k) for k, x in v.items()}
        if isinstance(v, list): return [self.all(x, key) for x in v]
        if isinstance(v, str): return self.text(v)
        # How long the ids are in tokens differs.
        if key in ("context", "tokens", "before", "after") and isinstance(v, int) and v > 0: return "SIZE"
        if key in ("ms", "at", "since", "began", "ended", "from", "until", "now", "seconds_left") and isinstance(v, (int, float)): return key.upper()
        return v


def events(lines):
    """What was told, with the pieces of a text put together. Whether the output of a quick command is
    told before its end or only with that is chance."""
    ends = {(v["of"], v["event"].get("id")): v["event"].get("output", "") for v in lines if (v.get("event") or {}).get("event") == "tool_end"}
    m, out = Mask(), []
    for v in lines:
        e = v.get("event") or {}
        if e.get("event") == "tool_output" and e.get("text", "").strip() in ends.get((v["of"], e.get("id")), ""): continue
        v = m.all(v)
        e = v.get("event") or {}
        if e.get("event") in ("delta", "tool_output", "reasoning_delta"):
            last = (out[-1].get("event") or {}) if out else {}
            key = "text" if "text" in e else "output"
            if last.get("event") == e["event"] and out[-1]["of"] == v["of"] and last.get("agent") == e.get("agent") and last.get("id") == e.get("id"):
                last[key] = last.get(key, "") + e.get(key, "")
                continue
        out.append(v)
    return [json.dumps(v, sort_keys=True, ensure_ascii=False) for v in out]


def near(a, b):
    """The two around the first letter that differs."""
    n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    cut = lambda t: ("..." if n > 80 else "") + t[max(0, n - 80):n + 160]
    return cut(a), cut(b)


def differ(what, a, b):
    if a == b: return 0
    print("  %s, %d and %d of them:" % (what, len(a), len(b)))
    shown = bad = 0
    for op, i, j, k, l in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
        if op == "equal": continue
        bad += max(j - i, l - k)
        for x, y in itertools.zip_longest(a[i:j], b[k:l]):
            shown += 1
            if not VERBOSE and shown > 8: break
            if x is None or y is None: print("    %s %s" % ("rust only:" if y is None else "ours only:", (x or y)[:100000 if VERBOSE else 400]))
            else: print("    rust: %s\n    ours: %s" % near(x, y))
    # Who comes first where several are at work is chance.
    loose = lambda all: collections.Counter(re.sub(r"\b(ID|PILL)\d+", "ID", re.sub(r'"id": \d+', '"id": N', l)) for l in all)
    x, y = loose(a), loose(b)
    if x == y:
        print("    They are the same in another order.")
        return 0
    print("    Whatever the order:")
    for l, r in itertools.islice(itertools.zip_longest(sorted((x - y).elements()), sorted((y - x).elements())), 1000 if VERBOSE else 5):
        if l is None or r is None: print("    %s %s" % ("rust only:" if r is None else "ours only:", (l or r)[:100000 if VERBOSE else 400]))
        else: print("    rust: %s\n    ours: %s" % near(l, r))
    bad = sum((x - y).values()) + sum((y - x).values())
    return bad


def run(name, dir, rust, ours):
    setup, f = mixed(int(name)) if name.isdigit() else SCENES[name]
    worlds = [World(rust, dir, "rust", setup), World(ours, dir, "ours", setup)]
    fell = [None, None]

    def go(i):
        try: f(worlds[i])
        except Exception as e: fell[i] = "%s: %s" % (type(e).__name__, e)

    all = [threading.Thread(target=go, args=(i,)) for i in (0, 1)]
    for t in all: t.start()
    for t in all: t.join()
    for w in worlds: w.end()
    for who, e in zip(("rust", "ours"), fell):
        if e: print("  %s fell: %s" % (who, e))
    got = []
    for w in worlds:
        frames = []
        for i, r in enumerate(w.frames()):
            m = Mask()
            # After a stop the app asks again and again whether the turn is over, and the scene `servers`
            # how those are: how often is chance.
            r = [x for x in r if x.get("method") not in ("session.metadata.isProcessing", "session.mcp.list")]
            asked = 0
            for x in r:
                x = m.all(x)
                if "method" in x and "id" in x: x["id"] = asked = asked + 1
                frames.append("%d %s" % (i, json.dumps(x, ensure_ascii=False)))
        m = Mask()
        got.append((frames, [json.dumps(m.all(r), ensure_ascii=False) for r in w.model.asked], events(w.lines)))
    bad = sum(differ(what, a, b) for what, a, b in zip(("What the runtime was sent", "What the model was sent", "What was told"), *got)) + sum(1 for e in fell if e)
    print("%s: %d frames, %d requests, %d events, %s" % (name, len(got[0][0]), len(got[0][1]), len(got[0][2]), "the same" if not bad else "%d lines differ" % bad), flush=True)
    return bad


def main():
    rust, ours, names = ARGS[0], ARGS[1], ARGS[2:] or list(SCENES)
    bad = 0
    for n in names:
        if n.startswith("servers") and not SUMS:
            print("%s: left out, since $SUMS isn't set" % n)
            continue
        dir = tempfile.mkdtemp(prefix="s", dir="/tmp")
        try: bad += run(n, dir, rust, ours)
        finally:
            if KEEP:
                shutil.rmtree(os.path.join(KEEP, n), ignore_errors=True)
                shutil.copytree(dir, os.path.join(KEEP, n), symlinks=True, ignore=shutil.ignore_patterns("*.sock"))
            shutil.rmtree(dir, ignore_errors=True)
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
