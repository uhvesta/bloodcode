#!/usr/bin/env python3
"""Holds what our server sends against what the Rust app's sends, line by line.

It starts both in fresh homes, with the real Copilot runtime and a scripted model as provider, has
clients say the same things to each over its socket, and compares every line that comes back. Ids,
times and the folder that all is in are masked first; nothing else is.

    blood build cli.main --release -o build/bloodcode
    export BLOODCODE_TEST_RUNTIME=.../copilot-runtime
    scripts/wire.py RUST build/bloodcode [NAME...]

Each scene below is run on both. With names only those scenes run. `-v` shows all lines.
"""
import base64, http.server, json, os, re, shutil, signal, socket, subprocess, sys, tempfile, threading, time, urllib.request

from sessions import Web

VERBOSE = "-v" in sys.argv
ARGS = [a for a in sys.argv[1:] if not a.startswith("-")]
RUNTIME = os.environ.get("BLOODCODE_TEST_RUNTIME", "")
PATIENCE = 40
# `build/server` has no `bloodcode names`; the whole program has.
NO_NAMES = "-n" in sys.argv


# ---------------------------------------------------------------- the model

def words(text):
    return re.findall(r"\S+\s*", text) or ([text] if text else [])


class Model:
    """Says what the last message of the user has as `{"steps": [...]}`: a text, or a tool with its
    arguments. Without that it says `ok`."""

    def __init__(self):
        me = self
        self.asked, self.cut = [], set()

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_):
                pass

            def do_GET(self):
                self.send_response(404)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                me.asked.append(body)
                step = me.step(body)
                time.sleep(step.get("wait", 0))
                if "status" in step:
                    data = json.dumps({"error": {"message": step["say"], "type": "error"}}).encode()
                    self.send_response(step["status"])
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True
                n = "c%d" % len(me.asked)

                def send(v):
                    self.wfile.write(b"data: " + json.dumps(v).encode() + b"\n\n")
                    self.wfile.flush()

                def piece(delta, finish=None):
                    send({"id": n, "object": "chat.completion.chunk", "created": 1, "model": "scripted",
                          "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]})

                piece({"role": "assistant", "content": ""})
                for w in words(step.get("think", "")):
                    piece({"reasoning_content": w})
                for i, w in enumerate(words(step.get("say", ""))):
                    # The wire breaks in the midst of it, the first time.
                    if i == step.get("cut") and step["say"] not in me.cut:
                        me.cut.add(step["say"])
                        time.sleep(0.3)
                        self.wfile.flush()
                        self.connection.shutdown(socket.SHUT_RDWR)
                        return
                    piece({"content": w})
                calls = step.get("calls", [])
                for i, (tool, args) in enumerate(calls):
                    # The number of the request would tell in which order two sessions asked.
                    call = "call_%s_%d" % (re.sub(r"\W", "", json.dumps(args))[:24], i)
                    piece({"tool_calls": [{"index": i, "id": call, "type": "function",
                                           "function": {"name": tool, "arguments": json.dumps(args)}}]})
                piece({}, "tool_calls" if calls else "stop")
                t = step.get("tokens", 100)
                send({"id": n, "object": "chat.completion.chunk", "created": 1, "model": "scripted", "choices": [],
                      "usage": {"prompt_tokens": t, "completion_tokens": 10, "total_tokens": t + 10,
                                "prompt_tokens_details": {"cached_tokens": 0}}})
                self.wfile.write(b"data: [DONE]\n\n")

        class Server(http.server.ThreadingHTTPServer):
            def handle_error(self, *_):
                """Whoever asked is gone, as after a stop."""

        self.server = Server(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.url = "http://127.0.0.1:%d/v1" % self.server.server_port
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def step(self, body):
        said, since = "", 0
        for m in body.get("messages", []):
            if m["role"] == "user":
                c = m["content"]
                said, since = c if isinstance(c, str) else "".join(p.get("text", "") for p in c), 0
            elif m["role"] == "assistant":
                since += 1
        at = said.find('{"steps"')
        if at < 0:
            return {"say": "ok"}
        steps = json.JSONDecoder().raw_decode(said[at:])[0]["steps"]
        s = steps[since] if since < len(steps) else "done"
        if isinstance(s, str):
            return {"say": s}
        # After a summary there is no answer yet in what it is asked.
        if s.get("once"):
            if s["bash"] in self.cut:
                return {"say": "Counted."}
            self.cut.add(s["bash"])
        if "bash" in s:
            return {**s, "calls": [("bash", {"command": s["bash"]})]}
        if "tool" in s:
            return {**s, "calls": [(s["tool"], s["args"])]}
        return s


def steps(*all):
    return "go " + json.dumps({"steps": list(all)})


# ---------------------------------------------------------------- a server and its clients

class Side:
    def __init__(self, name, program, config):
        self.name = name
        self.dir = os.path.realpath(tempfile.mkdtemp(prefix="w", dir="/tmp"))
        self.home = self.dir + "/home"
        self.work = self.dir + "/work"
        os.makedirs(self.home)
        os.makedirs(self.work + "/.git")
        self.model = Model()
        self.config = {
            "model": "scripted", "runtime": RUNTIME, "permissions": "all",
            "provider": {"type": "openai", "base_url": self.model.url, "wire_api": "completions", "api_key_env": "SCRIPTED_KEY"},
            **config,
        }
        self.write("home/config.json", json.dumps(self.config))
        self.env = {
            "HOME": self.dir, "BLOODCODE_HOME": self.home, "COPILOT_HOME": self.dir + "/copilot", "SCRIPTED_KEY": "none",
            "PATH": os.environ["PATH"], "LANG": "C.UTF-8", "SHELL": "/bin/sh", "PS1": "$ ", "ENV": "", "USER": os.environ.get("USER", "root"),
            "BLOODCODE_RESTS_AFTER": "600",
        }
        self.program = program
        self.clients = []
        self.start()

    def start(self, *more):
        self.process = subprocess.Popen([self.program, "serve", *more], env=self.env, cwd=self.dir, stdin=subprocess.DEVNULL,
                                        stdout=subprocess.DEVNULL, stderr=open(self.dir + "/errors", "ab"))
        for _ in range(1000):
            if os.path.exists(self.home + "/server.sock"):
                return
            if self.process.poll() is not None:
                break
            time.sleep(0.01)
        raise SystemExit("%s doesn't start: %s" % (self.name, open(self.dir + "/errors").read()))

    def write(self, name, text, mode=0o644):
        at = os.path.join(self.dir, name)
        os.makedirs(os.path.dirname(at), exist_ok=True)
        with open(at, "w") as f:
            f.write(text)
        os.chmod(at, mode)

    def other(self):
        """Another server of the same program with a home of its own, as on another machine."""
        o = Other(self)
        self.others = getattr(self, "others", []) + [o]
        return o

    def run(self, command, cwd=None):
        env = {**self.env, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z",
               "GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@a", "GIT_COMMITTER_NAME": "a", "GIT_COMMITTER_EMAIL": "a@a"}
        subprocess.run(command, shell=True, check=True, cwd=cwd or self.work, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def client(self):
        c = Client(self, "client %d" % (len(self.clients) + 1))
        self.clients.append(c)
        return c

    def moment(self):
        """Two sessions of the same millisecond stand in the list by their ids, which are random."""
        time.sleep(0.005)

    def watcher(self):
        """One that looks again and again until something is so. What it gets isn't compared."""
        return Client(self, "watcher")

    def end(self):
        for o in getattr(self, "others", []):
            o.process.terminate()
            o.process.wait(20)
        if self.process.poll() is None:
            self.process.send_signal(signal.SIGTERM)
            try:
                self.process.wait(20)
            except subprocess.TimeoutExpired:
                if "-k" in sys.argv:
                    raise SystemExit("%s doesn't end: %d" % (self.name, self.process.pid))
                self.process.kill()
                self.process.wait()
                self.kept = {}
                shutil.rmtree(self.dir, ignore_errors=True)
                return "doesn't end"
        self.kept = kept(self, self.masks)
        left = "left its socket behind" if os.path.exists(self.home + "/server.sock") else ""
        shutil.rmtree(self.dir, ignore_errors=True)
        return left


class Other:
    def __init__(self, side):
        self.side, self.home, self.dir = side, side.dir + "/two/home", side.dir
        side.write("two/home/config.json", json.dumps(side.config))
        env = {**side.env, "HOME": side.dir + "/two", "BLOODCODE_HOME": self.home, "COPILOT_HOME": side.dir + "/two/copilot"}
        self.process = subprocess.Popen([side.program, "serve"], env=env, cwd=side.dir, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(1000):
            if os.path.exists(self.home + "/server.sock"):
                break
            time.sleep(0.01)

    def client(self):
        c = Client(self.side, "client %d, there" % (len(self.side.clients) + 1), self.home)
        self.side.clients.append(c)
        return c


class Client:
    def __init__(self, side, name, home=None, port=None):
        self.side, self.name = side, name
        if port:
            self.s = socket.create_connection(("127.0.0.1", port))
        else:
            self.s = socket.socket(socket.AF_UNIX)
            self.s.connect((home or side.home) + "/server.sock")
        self.lines, self.over, self.last = [], False, 0
        self.more = threading.Condition()
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        held = b""
        while True:
            try:
                b = self.s.recv(1 << 16)
            except OSError:
                b = b""
            with self.more:
                held += b
                *whole, held = held.split(b"\n")
                self.lines += [l.decode() for l in whole]
                self.over |= not b
                self.more.notify_all()
            if not b:
                return

    def raw(self, line):
        self.s.sendall(line.encode() + b"\n")

    def wait(self, fits, what):
        """The first line that fits, from the ones that nobody waited for yet."""
        until, at = time.time() + PATIENCE, getattr(self, "at", 0)
        with self.more:
            while True:
                while at < len(self.lines):
                    v = json.loads(self.lines[at])
                    at += 1
                    if fits(v):
                        self.at = at
                        return v
                if self.over or time.time() > until:
                    raise Missing("%s, %s: %s never came. The last lines: %s" % (self.side.name, self.name, what, "\n".join(self.lines[-6:])))
                self.more.wait(1)

    def send(self, method, **params):
        self.last += 1
        self.raw(json.dumps({"jsonrpc": "2.0", "id": self.last, "method": method, "params": params}))
        return self.last

    def ask(self, method, **params):
        """Sends it and waits for the answer, wherever it stands."""
        n = self.send(method, **params)
        return self.answer(n, method)

    def answer(self, n, method="it"):
        until = time.time() + PATIENCE
        with self.more:
            while True:
                for l in self.lines:
                    v = json.loads(l)
                    if v.get("id") == n and "method" not in v:
                        return v
                if self.over or time.time() > until:
                    raise Missing("%s, %s: no answer to %s. The last lines: %s" % (self.side.name, self.name, method, "\n".join(self.lines[-6:])))
                self.more.wait(1)

    def quiet(self, long=0.5):
        """Waits until nothing more comes."""
        n = -1
        while n != len(self.lines):
            n = len(self.lines)
            time.sleep(long)
        self.at = n

    def event(self, name, session=None, **has):
        def fits(v):
            p = v.get("params", {})
            return v.get("method") == "event" and p.get("event") == name and (session is None or p["session"] == session) and all(p.get(k) == x for k, x in has.items())
        return self.wait(fits, "the event " + name)["params"]

    def idle(self, session=None):
        return self.wait(lambda v: v.get("method") == "event" and v["params"]["event"] == "idle" and "agent" not in v["params"]
                         and session in (None, v["params"]["session"]), "the end of the turn")

    def open(self, **params):
        r = self.ask("session.open", **params)
        return r["result"]["session"] if "result" in r else r

    def new(self, **params):
        s = self.open(cwd=self.side.work, **params)
        self.event("ready", s)
        return s

    def say(self, session, text, queue=False):
        # What is waited for next comes of this.
        with self.more:
            self.at = len(self.lines)
        return self.ask("session.prompt", session=session, text=text, queue=queue)

    def turn(self, session, *all):
        self.say(session, steps(*all) if all else "hello")
        self.idle(session)

    def close(self):
        self.s.close()


class Missing(Exception):
    pass


# ---------------------------------------------------------------- comparing

ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
# Times, and what goes by them; numbers of processes and ports.
TIMES = {"at", "used", "ago", "created", "ms", "works", "made", "ended", "unread", "sent", "resets", "due", "next", "pid", "last", "first"}


COUNTS = {"context", "before", "after", "tokens"}


class Mask:
    def __init__(self, side):
        self.side, self.ids, self.tokens = side, {}, []

    def text(self, s):
        s = s.replace(self.side.dir, "DIR").replace(self.side.model.url, "MODEL")
        # Where a stand-in on the web is, and what it is told that nobody can guess.
        if hasattr(self.side, "mask"):
            s = s.replace(self.side.mask, "WEB")
        s = re.sub(r"(state=|code_challenge=|127\.0\.0\.1(?:%3A|:))[\w-]+", r"\1ANY", s)
        s = ID.sub(lambda m: self.ids.setdefault(m[0], "ID%d" % (len(self.ids) + 1)), s)
        s = re.sub(r"shell-\d+-", "shell-PID-", s)
        s = re.sub(r"\b\d+\.\ds\b", "SECONDS", s)
        s = re.sub(r"\b20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d[\d.]*(Z|\+00:00)", "DATE", s)
        s = re.sub(r"(/spaces/)[0-9a-z-]+", r"\1NAME", s)
        # An id makes more tokens or fewer, and so does the name of the folder. How many there are is
        # compared apart.
        def tokens(m):
            self.tokens.append(int(m[2]))
            return m[1] + "TOKENS"
        s = re.sub(r"(; context )(\d+)(?= of)", tokens, s)
        return re.sub(r"\b1[78]\d{11}\b", "TIME", s)

    def value(self, v, key=""):
        if isinstance(v, dict):
            return {self.text(k): self.value(x, k) for k, x in v.items()}
        if isinstance(v, list):
            return [self.value(x, key) for x in v]
        # What was put aside has a short name.
        if key == "id" and isinstance(v, str) and re.fullmatch("[0-9a-f]{6}", v):
            return self.ids.setdefault(v, "ID%d" % (len(self.ids) + 1))
        if key in ("build", "sum", "bytes"):
            return key.upper()
        if isinstance(v, str):
            return self.text(v)
        # `ago` is 0 where it was in this very millisecond.
        if isinstance(v, (int, float)) and not isinstance(v, bool) and key in TIMES and (v > 0 or key == "ago"):
            return "TIME"
        if isinstance(v, int) and not isinstance(v, bool) and key in COUNTS and v > 0:
            self.tokens.append(v)
            return "TOKENS"
        return v


def of(line):
    v = json.loads(line)
    if v.get("method") == "event":
        return ("event", v["params"]["session"])
    return ("answer", json.dumps(v.get("id")))


def masked(mask, line):
    """The line with its members in their order: that counts too."""
    return json.dumps(mask.value(json.loads(line)), ensure_ascii=False, separators=(",", ":"))


def grown(lines):
    """Pieces that came one after the other are one: how the runtime cuts them is a matter of time.
    So is how often it is told that a list changed."""
    out = []
    for l in lines:
        v = json.loads(l)
        p = v.get("params", {})
        e = p.get("event")
        if e in ("sessions", "intents", "settings") and p.get("session") == "":
            continue
        # A command that is over at once may have its output only in its end.
        if e == "tool_output":
            continue
        if e in ("delta", "thinking") and out:
            was = json.loads(out[-1])["params"] if "params" in out[-1] else {}
            if was.get("event") == e and was.get("session") == p.get("session") and was.get("id") == p.get("id") and was.get("agent") == p.get("agent"):
                was["text"] += p["text"]
                v["params"] = was
                out[-1] = json.dumps(v)
                continue
        out.append(l)
    return out


def raw_of(line):
    """`line` as whoever writes no spaces would: what isn't so is a difference in itself."""
    return json.dumps(json.loads(line), ensure_ascii=False, separators=(",", ":"))


def apart(mask, lines):
    """What `grown` leaves out: which lists were said to have changed, and the output of each command."""
    lists, output = set(), {}
    for l in lines:
        p = json.loads(l).get("params", {})
        if p.get("event") in ("sessions", "intents", "settings") and p.get("session") == "":
            lists.add(masked(mask, l))
        elif p.get("event") == "tool_output":
            k = json.dumps(mask.value([p["session"], p.get("agent"), p["id"]]))
            output[k] = output.get(k, "") + mask.text(p["text"])
    return lists, output


# The runtime's own, what is for one machine alone, and what hangs on which moment a program was in.
NOT_KEPT = re.compile(r"/own/bin/|/\.git/|/logs/|\.lock$|\.sock$|/runtime/|/token$|/snapshots/.*/(index|objects|logs|config|description|hooks|info|branches|FETCH_HEAD|ORIG_HEAD|COMMIT_EDITMSG)|context\.jsonl|\.sending|/known|/output-\d+-")


def kept(side, mask):
    """The files of the home, by names and with words in which ids and times are evened out."""
    out = {}
    for home in ("home", "two/home"):
        for at, _, names in os.walk(os.path.join(side.dir, home)):
            for n in sorted(names):
                path = os.path.join(at, n)
                rel = os.path.relpath(path, side.dir)
                if NOT_KEPT.search("/" + rel) or not os.path.isfile(path):
                    continue
                with open(path, "rb") as f:
                    body = f.read()
                # A turn without changes is written down only if it was still on when the first copy was made.
                if n == "turns.json" and all(not t["files"] for t in json.loads(body or b"{}").get("turns", [])):
                    continue
                try:
                    if n.endswith(".json"):
                        body = json.dumps(mask.value(json.loads(body)), ensure_ascii=False)
                    elif n.endswith(".jsonl"):
                        body = "\n".join(json.dumps(mask.value(json.loads(l)), ensure_ascii=False) for l in body.decode().splitlines())
                    else:
                        body = mask.text(body.decode("utf-8", "replace"))
                except ValueError:
                    body = mask.text(body.decode("utf-8", "replace"))
                mode = os.stat(path).st_mode & 0o777
                # What comes of ids that nobody told of stands in any order.
                out.setdefault(re.sub(r"[0-9a-f]{40}|ID\d+", "ID", re.sub(r"(/snapshots/)[\w.-]+-\d+/|(/own/servers/)[0-9a-f]{16}|(/pills/)[0-9a-f]{6}", lambda m: (m[1] or m[2] or m[3]) + ("OF/" if m[1] else "OF"), mask.text(rel))), []).append("%o %s" % (mode, re.sub(r"\bID\d+|\b[0-9a-f]{40}\b", "ID", body)))
    return {k: sorted(v) for k, v in out.items()}


def compare(name, rust, ours):
    """How many lines there were, and what differs."""
    wrong, n = [], 0
    masks = [Mask(rust), Mask(ours)]
    rust.masks, ours.masks = masks
    whole = []
    for a, b in zip(rust.clients, ours.clients):
        lines = []
        for c, m in ((a, masks[0]), (b, masks[1])):
            got = list(c.lines)
            n += len(got) if c is a else 0
            for l in got:
                if raw_of(l) != l and len(wrong) < 20 and c is b:
                    wrong.append("%s: written otherwise than serde does: %s" % (c.name, l[:300]))
            lines.append([masked(m, l) for l in grown(got)])
            whole.append(apart(m, got))
        (p, x), (q, y) = whole[-2:]
        if p != q:
            wrong.append("%s: told that these changed: Rust %s, ours %s" % (a.name, sorted(p), sorted(q)))
        # Of one that is over at once nothing may have come before its end.
        for k in set(x) & set(y):
            if x[k] != y[k]:
                wrong.append("%s, the output of %s:\n      Rust %r\n      ours %r" % (a.name, k, x[k][-300:], y[k][-300:]))
        if VERBOSE:
            for who, x in zip(("Rust", "ours"), lines):
                print("\n".join("  %s, %s | %s" % (who, a.name, l[:400]) for l in x))
        if lines[0] == lines[1]:
            continue
        # What goes on at the same time in two sessions, or in one and in a helper, comes in any order.
        kinds = []
        for x in lines:
            k = {}
            for l in x:
                k.setdefault(of(l), []).append(l)
            kinds.append(k)
        before = len(wrong)
        for k in list(kinds[0]) + [k for k in kinds[1] if k not in kinds[0]]:
            x, y = kinds[0].get(k, []), kinds[1].get(k, [])
            if x == y:
                continue
            if sorted(x) == sorted(y):
                at = next(i for i in range(len(x)) if x[i] != y[i])
                order.append("%s, %s, %s: Rust has %s where ours has %s" % (name, a.name, k, x[at][:160], y[at][:160]))
                continue
            left = list(y)
            only = [l for l in x if not (l in left and not left.remove(l))]
            for i in range(max(len(only), len(left))):
                p, q = (only[i] if i < len(only) else "nothing"), (left[i] if i < len(left) else "nothing")
                at = next((j for j in range(min(len(p), len(q))) if p[j] != q[j]), 0)
                cut = lambda s: s if len(s) < 700 else s[:60] + " ... " + s[max(0, at - 200):at + 400]
                wrong.append("%s, %s, only there:\n      Rust %s\n      ours %s" % (a.name, k, cut(p), cut(q)))
        if len(wrong) == before and all(kinds[0].get(k) == kinds[1].get(k) for k in kinds[0]):
            between.append("%s, %s" % (name, a.name))
    x, y = masks[0].tokens, masks[1].tokens
    if x and y and abs(sum(x) / len(x) - sum(y) / len(y)) > 0.05 * sum(x) / len(x):
        wrong.append("tokens: %d and %d on average" % (sum(x) / len(x), sum(y) / len(y)))
    return n, wrong


def compare_files(name, rust, ours):
    wrong, x, y = [], rust.kept, ours.kept
    for k in sorted(set(x) | set(y)):
        p, q = x.get(k, []), y.get(k, [])
        if p != q:
            one = next(((a, b) for a, b in zip(p, q) if a != b), ("%d files" % len(p), "%d files" % len(q)))
            at = max(len(os.path.commonprefix(one)) - 80, 0)
            wrong.append("the file %s:\n      Rust ..%s\n      ours ..%s" % (k, one[0][at:at + 300], one[1][at:at + 300]))
    files[name] = sum(len(v) for v in x.values())
    return wrong


order, between, files = [], [], {}
SCENES = []


def scene(f=None, **config):
    if f is None:
        return lambda g: scene(g, **config)
    SCENES.append((f.__name__, f, config))
    return f


# ---------------------------------------------------------------- the scenes

@scene
def wrong_requests(s):
    """Lines that aren't requests, and every method with parameters that are wrong."""
    c = s.client()
    for l in ["{", "[]", "1", '"a"', '{"id":1}', '{"jsonrpc":"2.0","id":"x","method":"nothing"}', '{"jsonrpc":"2.0","id":[1],"method":"server.nothing"}',
              '{"jsonrpc":"2.0","id":2.5,"method":"session.nothing","params":{"session":"a"}}', '{"jsonrpc":"2.0","method":"server.info"}',
              '{"jsonrpc":"2.0","id":3,"method":"session.nothing","params":[]}', '{"jsonrpc":"2.0","id":4,"method":5}', '{"id":7,"result":{}}', '{"a":1,"a":2,"id":8}',
              '{"jsonrpc":"2.0","id":null,"method":"session.list"}', "", "tru", '{"id":9,"method":"server.info","params":null}', '{"id":1,"method":"a"} x', '{"id":1,}', '"\\ud800"', "\t{\"id\":12,\"method\":\"b\"}"]:
        c.raw(l)
    for i, m in enumerate(METHODS):
        for j, p in enumerate(PARAMS):
            if m in ("server.stop", "server.info") or m == "code.names" and NO_NAMES or m == "session.open" and j in (0, 2, 5) or m.startswith("pull.list"):
                continue
            c.raw(json.dumps({"jsonrpc": "2.0", "id": "%s/%d" % (m, j), "method": m, "params": {k: s.dir + "/nowhere" if v == NOWHERE else v for k, v in p.items()}}))
            c.answer("%s/%d" % (m, j), m)
    c.ask("server.info")


METHODS = """server.info server.stop file.put folder.github folder.info folder.files settings.get settings.set kinds.get kinds.set kinds.add kinds.remove runtime.install
folder.worktree folder.trust session.pair file.read file.end file.write shell.open shell.list shell.watch shell.write shell.size shell.got shell.close plugin.list plugin.add
plugin.update plugin.remove plugin.switch skill.list skill.switch intents.get intents.add intents.change intents.run intents.start intents.stop intents.laid intents.undo intents.nothing
move.look move.room move.pack move.begin move.read move.write move.place move.leave move.settle move.drop move.back move.nothing session.list session.find session.delete
session.losses session.archive about.change session.look pull.read pull.list pull.look pull.update pull.post review.list code.names review.diff review.read
notes.list notes.change notes.send notes.nothing session.export session.open session.leave session.close session.prompt session.unqueue session.take_back session.later session.done session.force session.force_stop
session.run session.answer session.reply session.abort session.wrap_up session.shell session.background session.kill session.mode session.permissions session.yolo session.rule
session.rules session.goal session.intent session.resume session.retry session.btw session.schedule session.unschedule session.models session.quota session.usage session.model session.profile
session.compact session.read_pill session.checkpoints session.uncompact session.context session.rename session.points session.stir session.fork session.plan session.rewind session.diff
session.add_dir session.mcp session.mcp_login session.mcp_switch session.login session.report session.say session.halt session.within""".split()

# Stands for a folder that isn't there, beside those of the side that is asked.
NOWHERE = "$NOWHERE"
PARAMS = [
    {}, {"session": "3a4088d6-0000-4000-8000-000000000000", "cwd": NOWHERE, "root": NOWHERE, "path": "x", "name": "x", "id": 1, "on": True, "url": "x"},
    {"session": 5, "cwd": 5, "sessions": 5, "change": 5, "name": 5, "data": 5, "url": 5, "take": 5, "room": 5, "parcel": 5, "going": 5, "on": 5},
    {"session": "a", "cwd": "relative", "sessions": ["a", 1], "change": {"do": "nothing"}, "name": "../x", "data": "%%%", "url": "owner/repo", "take": {}, "room": {}, "parcel": {"id": "../x"}, "going": {}, "text": "a", "shell": "a", "key": "nothing", "value": "a", "on": "yes"},
    {"session": "a", "cwd": "/usr/share", "sessions": ["a"], "change": {}, "name": "", "data": "QUJ", "source": "nowhere", "at": -1, "id": "a", "root": "", "path": "", "take": {"session": "a"}, "room": {}, "mode": "nothing", "decision": "nothing"},
    {"session": "", "change": {"do": "add"}, "resume": 1},
]


@scene
def files_and_settings(s):
    s.write("work/a.txt", "one\ntwo\n")
    s.write("work/b/c.md", "# Hi\n")
    s.write("work/.gitignore", "ignored\n")
    s.write("work/ignored", "x")
    s.write("work/bytes", "\x00\x01")
    s.write("work/AGENTS.md", "Be brief.\n")
    s.write("work/.github/skills/tidy/SKILL.md", "---\nname: tidy\ndescription: Tidies up\n---\nTidy.\n")
    s.write("home/skills/own/SKILL.md", "---\nname: own\ndescription: \"Of the \\\"user\\\"\"\n---\nOwn.\n")
    s.run("rm -rf .git; git init -q -b main; git add -A; git commit -qm first; git remote add origin https://github.com/some/thing.git")
    c, w = s.client(), s.work
    c.ask("server.info")
    for m in ("folder.info", "folder.files", "folder.github", "folder.trust", "folder.info", "plugin.list", "skill.list", "review.list", "kinds.get"):
        c.ask(m, cwd=w)
    c.ask("folder.info", cwd=w + "/b/..")
    r = c.ask("file.read", cwd=w, path="a.txt")
    c.ask("file.read", cwd=w, path="none.txt")
    c.ask("file.read", cwd=w, path="b")
    c.ask("file.read", cwd=w, path="bytes")
    c.ask("file.read", cwd="", path=w + "/a.txt")
    c.ask("file.end", cwd=w, path="a.txt", size=5)
    c.ask("file.end", cwd=w, path="none.txt", size=5)
    stamp = r["result"].get("stamp", "")
    c.ask("file.write", cwd=w, path="a.txt", text="three\n", stamp=stamp)
    c.ask("file.write", cwd=w, path="a.txt", text="four\n", stamp=stamp)
    c.ask("file.write", cwd=w, path="new.txt", text="new\n", stamp="")
    c.ask("file.write", cwd=w, path="no/such/new.txt", text="new\n", stamp="")
    c.ask("review.diff", root=w)
    c.ask("file.put", name="picture one.png", data=base64.b64encode(b"abc").decode())
    c.ask("file.put", name="picture one.png", data="YWJj\n")
    c.ask("file.put", name="x", data="YWJ=")
    c.ask("file.put", name="x", data="YW=j")
    c.ask("file.put", name="ä.png", data="")
    c.ask("settings.get")
    c.ask("settings.set", key="theme", value="light")
    c.ask("settings.set", key="most_credits", value="12")
    c.ask("settings.set", key="most_credits", value="a lot")
    c.ask("settings.set", key="provider", value="x")
    c.ask("settings.set", key="most_credits", value="")
    c.ask("session.list")
    c.ask("settings.set", key="theme", value="default")
    c.event("settings")
    c.ask("skill.switch", name="own", on=False)
    c.ask("skill.list", cwd=w)
    c.ask("skill.switch", name="own", on=True)
    c.ask("skill.switch", name="none", on=True)
    c.ask("folder.worktree", cwd=w, name="branch")
    c.ask("folder.worktree", cwd=w, name="branch")
    c.ask("folder.worktree", cwd=w, name="bad..name")
    c.ask("review.list", cwd=w)
    c.ask("folder.worktree", cwd=s.dir, name="branch")
    c.ask("session.find", text="nothing")
    s.write("home/config.json", "{ broken")
    c.ask("settings.get")
    c.ask("settings.set", key="theme", value="light")
    c.ask("folder.info", cwd=w)
    c.ask("session.open", cwd=w)


@scene
def kinds(s):
    c, w = s.client(), s.work
    c.ask("kinds.get", cwd=w)
    c.ask("kinds.add", cwd=w, name="critic", of="side", models="")
    c.ask("kinds.add", cwd=w, name="critic", of="side", models="")
    c.ask("kinds.add", cwd=w, name="Bad Name", of="side", models="")
    c.ask("kinds.add", cwd=w, name="x", of="none", models="")
    c.ask("kinds.set", cwd=w, name="critic", key="description", value="Finds fault")
    c.ask("kinds.set", cwd=w, name="critic", key="tools", value="view, grep")
    c.ask("kinds.set", cwd=w, name="critic", key="tools", value="nothing")
    c.ask("kinds.set", cwd=w, name="critic", key="prompt", value="Be hard: {{tools}}")
    c.ask("kinds.set", cwd=w, name="critic", key="prompt", value="Be hard.")
    c.ask("kinds.set", cwd=w, name="critic", key="offered", value="sometimes")
    c.ask("kinds.set", cwd=w, name="critic", key="description")
    c.ask("kinds.remove", cwd=w, name="critic")
    c.ask("kinds.remove", cwd=w, name="critic")
    c.ask("kinds.remove", cwd=w, name="side")


@scene
def a_session(s):
    c = s.client()
    c.ask("session.list")
    a = c.new()
    c.turn(a)
    c.turn(a, {"bash": "echo hi; echo there"}, "It said *hi*.")
    c.turn(a, {"bash": "echo x > made.txt; exit 3"}, "Made it.")
    c.ask("session.list")
    c.ask("session.list", cwd=s.work, near=s.work, elsewhere=True)
    c.ask("session.find", text="*hi*")
    c.ask("session.rename", session=a, title="A title")
    c.event("title", a)
    for m, p in [("rules", {}), ("context", {}), ("usage", {}), ("points", {}), ("mcp", {}), ("checkpoints", {}), ("models", {})]:
        c.ask("session." + m, session=a, **p)
        c.event({"usage": "spending"}.get(m, m), a)
    c.ask("session.mode", session=a, mode="plan")
    c.event("mode", a)
    c.ask("session.permissions", session=a, mode="ask")
    c.event("mode", a)
    c.ask("session.yolo", session=a, on=True)
    c.event("mode", a)
    c.ask("session.rule", session=a, verdict="deny", rule="bash(rm:*)", keep="session")
    c.event("rules", a)
    c.ask("session.export", session=a, inline=True)
    c.ask("session.export", session=a)
    c.ask("session.export", session=a, path="made.txt")
    c.ask("session.shell", session=a, command="echo mine", share=False)
    c.event("tool_end", a)
    c.ask("session.goal", session=a, text="")
    c.event("goal", a)
    d = s.client()
    d.ask("session.open", resume=a)
    d.ask("session.list")
    c.turn(a)
    d.idle(a)
    c.ask("session.close", session=a)
    # It goes on in the other window.
    c.say(a, "not too late")
    d.event("user", a, text="not too late")
    d.idle(a)
    d.ask("session.close", session=a)
    d.event("stopped", a)
    w = s.watcher()
    while any(x["open"] for x in w.ask("session.list")["result"]["sessions"]):
        time.sleep(0.1)
    w.close()
    d.ask("session.list")
    d.ask("session.open", resume=a)
    d.event("ready", a)
    d.turn(a)
    d.ask("session.list", cwd=s.work)


@scene
def questions(s):
    """What asks, and what two windows do at the same time."""
    c, d = s.client(), s.client()
    a = c.new(permissions="ask")
    d.ask("session.open", resume=a)
    c.say(a, steps({"bash": "touch one"}, {"bash": "touch two"}, {"bash": "touch three"}, "All asked."))
    p = c.event("permission", a)
    c.ask("session.list")
    d.event("permission", a)
    d.ask("session.answer", session=a, id=p["id"], decision="once")
    p = c.event("permission", a)
    c.ask("session.answer", session=a, id=p["id"], decision="deny", feedback="Not that one.")
    p = c.event("permission", a)
    c.ask("session.answer", session=a, id=p["id"], decision="always", rule="bash(touch:*)", keep="session")
    c.ask("session.answer", session=a, id="none", decision="once")
    c.idle(a)
    d.idle(a)
    c.turn(a, {"tool": "ask_user", "args": {"question": "Red or blue?", "choices": ["Red", "Blue"]}}, "It is.") if False else None
    c.say(a, steps({"bash": "sleep 1"}, "Slept."))
    c.event("tool_start", a)
    c.say(a, "first of two")
    d.say(a, "second of two", queue=True)
    v = d.wait(lambda v: v.get("method") == "event" and v["params"]["event"] == "queue" and v["params"]["list"][-1:] and v["params"]["list"][-1]["text"] == "second of two", "both wait")
    d.ask("session.unqueue", session=a, id=v["params"]["list"][-1]["id"])
    c.idle(a)
    c.quiet()
    c.say(a, steps({"bash": "sleep 30"}, "Slept."))
    c.event("tool_start", a)
    c.quiet()
    c.ask("session.leave", session=a)
    d.ask("session.abort", session=a)
    d.idle(a)
    d.ask("session.close", session=a)
    d.event("stopped", a)


@scene
def beside(s):
    c = s.client()
    a = c.new()
    c.turn(a, "The answer is 42.")
    b = c.open(beside=a)
    c.event("ready", b)
    c.turn(b, "A side answer.")
    c.ask("session.list", beside=a)
    c.ask("session.open", beside=a)
    c.ask("session.open", beside=a, side="ask")
    c.ask("session.open", beside=b)
    c.ask("session.open", beside="none")
    c.ask("session.open", beside=a, resume=a)
    c.ask("session.open", beside=a, anew=True, side="side")
    c.ask("session.list")
    c.ask("session.losses", sessions=[a])
    c.ask("session.delete", sessions=[a])


@scene
def the_tree(s):
    c, w = s.client(), s.client()
    c.ask("session.list")
    a = c.new()
    c.turn(a, "One.")
    b = c.open(parent=a)
    c.event("ready", b)
    c.turn(b, "Two.")
    own = c.open()
    c.event("ready", own)
    c.turn(own, {"bash": "echo kept > file; pwd"}, "Three.")
    c.ask("session.list")
    for change in [{"do": "stand", "standing": "done"}, {"do": "stand", "standing": "nowhere"}, {"do": "pin", "on": True}, {"do": "unread", "on": True}, {"do": "tag", "tag": "red", "on": True},
                   {"do": "tag", "tag": "", "on": True}, {"do": "link", "session": b, "label": "see"}, {"do": "link", "session": "none", "label": ""}, {"do": "unlink", "session": b},
                   {"do": "attach", "target": "https://example.com/a"}, {"do": "attach", "target": s.work}, {"do": "attach", "target": "nowhere"}, {"do": "detach", "id": 1}, {"do": "detach", "id": 9},
                   {"do": "prompt", "text": "Be brief."}, {"do": "move", "parent": b}, {"do": "move", "parent": ""}]:
        c.ask("about.change", session=a, change=change)
    c.ask("about.change", session=b, change={"do": "move", "parent": own})
    c.ask("about.change", session="none", change={"do": "pin", "on": True})
    c.ask("session.list")
    c.ask("session.look", session=a, on=True)
    c.ask("session.look", session=a, on=False)
    w.ask("session.losses", sessions=[own])
    w.ask("session.archive", session=own)
    w.ask("session.archive", session=own, on=False)
    w.ask("session.delete", sessions=[own])
    w.ask("session.delete", sessions=[own], force=True)
    c.ask("session.close", session=own)
    c.event("stopped", own)
    w.ask("session.delete", sessions=[own])
    w.ask("session.delete", sessions=[own], force=True)
    w.ask("session.list")


@scene
def intents(s):
    c = s.client()
    c.ask("intents.get")
    a = c.ask("intents.add", title="Build it", text="", open="What color?")["result"]["session"]
    s.moment()
    b = c.ask("intents.add", title="", text="What: The door\nDone when: It opens", open="", parent=a)["result"]["session"]
    s.moment()
    d = c.ask("intents.add", title="Paint it", text="Done when: It is red", open="", parent=a)["result"]["session"]
    s.moment()
    c.ask("intents.add", title="", text="", open="")
    s.moment()
    c.ask("intents.add", title="x", parent="none")
    c.ask("intents.get")
    for x, change in [(a, {"do": "title", "text": "Build the house"}), (a, {"do": "ready"}), (a, {"do": "text", "text": "What: A house\nDone when: It stands"}), (d, {"do": "move", "parent": a, "before": b}),
                      (d, {"do": "move", "parent": "none"}), (d, {"do": "agree"}), (d, {"do": "not_yet", "text": "x"}), (d, {"do": "reopen"}), (d, {"do": "draft"}), ("none", {"do": "draft"})]:
        c.ask("intents.change", session=x, change=change)
    c.ask("intents.start", session=b)
    c.ask("intents.run", at_once=2)
    c.ask("intents.get")
    c.ask("session.list")
    c.ask("intents.change", session=a, change={"do": "ready", "under": True})
    c.ask("intents.start", session=a)
    c.ask("intents.start", session=b)
    # Its model says `ok` twice, and then it needs its user.
    w = s.watcher()
    until = time.time() + PATIENCE
    while time.time() < until:
        t = w.ask("intents.get")["result"]
        if next(i for i in t["intents"] if i["id"] == b)["stage"] == "needs_you":
            break
        time.sleep(0.1)
    w.close()
    c.ask("intents.get")
    c.ask("intents.stop", session=b)
    c.ask("intents.change", session=b, change={"do": "agree"})
    c.ask("intents.undo", session=a)
    c.ask("intents.laid", session=a, name="none")
    c.ask("intents.get")
    c.ask("session.open", resume=b)
    c.ask("session.intent", session=b, to="pin", text="What: Another door")
    c.ask("intents.get")


@scene
def comments(s):
    s.write("work/a.rs", "fn a() {}\nfn b() {}\nfn c() {}\n")
    s.run("rm -rf .git; git init -q -b main; git add -A; git commit -qm first")
    c = s.client()
    a = c.new()
    c.turn(a, "Ready.")
    at = {"file": "a.rs", "side": "new", "line": 2}
    c.ask("notes.list", session=a)
    c.ask("notes.change", session=a, change={"do": "add", "root": s.work, "at": at, "code": "fn b() {}", "text": "why? " + steps("[#1] Because.\n\nThat is all.")})
    c.ask("notes.change", session=a, change={"do": "add", "root": s.work, "at": at, "code": "fn b() {}", "text": "  "})
    c.ask("notes.change", session=a, change={"do": "add", "root": s.work, "at": at, "code": "fn b() {}", "text": "@nobody what"})
    c.ask("notes.change", session=a, change={"do": "add", "root": s.work, "at": at, "code": "fn b() {}", "text": "@! nobody what"})
    c.ask("notes.change", session=a, change={"do": "remove", "id": 9})
    c.ask("notes.change", session=a, change={"do": "remove", "id": 2})
    c.ask("notes.send", session=a)
    c.idle(a)
    c.ask("notes.list", session=a)
    c.ask("notes.send", session=a)
    c.ask("notes.send", session=a, only=7)
    c.ask("notes.change", session=a, change={"do": "reply", "id": 1, "text": "@ask is it?"})
    c.wait(lambda v: v.get("method") == "event" and v["params"]["event"] == "notes" and v["params"]["threads"][0]["said"][-1].get("agent"), "an answer")
    # What the turn changed is looked at once it is over.
    c.quiet()
    s.write("work/a.rs", "// new\nfn a() {}\nfn b() {}\nfn c() {}\n")
    c.ask("review.diff", root=s.work)
    c.ask("notes.list", session=a)
    c.ask("notes.change", session=a, change={"do": "reply", "id": 1, "text": "@ask /clear"})
    c.ask("notes.change", session=a, change={"do": "reply", "id": 1, "text": "@ask /nothing"})
    c.ask("notes.change", session=a, change={"do": "resolve", "id": 1, "on": True})
    c.ask("session.open", resume=a)


@scene
def shells(s):
    c, d = s.client(), s.client()
    r = c.ask("shell.open", cwd=s.work, cols=60, rows=10)
    t = r["result"]["id"]
    d.ask("shell.list")
    out = lambda c: b"".join(base64.b64decode(json.loads(l)["params"]["data"]) for l in c.lines if '"shell_output"' in l)
    def until(c, text):
        end = time.time() + PATIENCE
        while text not in out(c):
            if time.time() > end:
                raise Missing("%s: the shell never said %r: %r" % (s.name, text, out(c)))
            time.sleep(0.02)
    until(c, b"$ ")
    c.ask("shell.write", shell=t, data=base64.b64encode(b"stty size; echo $TERM $COLORTERM $TERM_PROGRAM $PWD | wc -w; tty >/dev/null && echo yes\n").decode())
    until(c, b"yes\r\n$ ")
    c.ask("shell.size", shell=t, cols=100, rows=30)
    c.ask("shell.write", shell=t, data=base64.b64encode(b"stty size; sleep 5\n").decode())
    until(c, b"30 100")
    time.sleep(0.2)
    d.ask("shell.list")
    c.ask("shell.write", shell=t, data=base64.b64encode(b"\x03").decode())
    until(c, b"^C")
    d.ask("shell.watch", shell=t)
    c.ask("shell.got", shell=t, at=5)
    c.ask("shell.write", shell=t, data="%")
    c.ask("shell.write", shell=t, data=base64.b64encode(b"exit\n").decode())
    c.event("shell_ended")
    d.event("shell_ended")
    c.ask("shell.list")
    c.ask("shell.close", shell=t)
    t = c.ask("shell.open", cwd=s.work)["result"]["id"]
    until(c, b"$ ")
    c.ask("shell.close", shell=t)
    c.ask("shell.list")
    c.ask("shell.open", cwd=s.dir + "/nowhere")
    # It would be a matter of time how its pieces are cut.
    for x in (c, d):
        x.lines = [l for l in x.lines if '"shell_output"' not in l]


@scene
def links(s):
    """A connection that outlives its wire."""
    c = s.client()
    c.raw('{"jsonrpc":"2.0","method":"link.begin","params":{"link":"one","got":0}}')
    c.wait(lambda v: v.get("method") == "link.made", "link.made")
    c.ask("session.list")
    a = c.new()
    c.raw('{"jsonrpc":"2.0","method":"link.ping","params":{"got":2}}')
    c.wait(lambda v: v.get("method") == "link.pong", "link.pong")
    c.turn(a)
    n = sum(1 for l in c.lines if '"method":"link.' not in l)
    c.close()
    time.sleep(0.2)
    d = s.client()
    d.last = c.last
    d.raw(json.dumps({"jsonrpc": "2.0", "method": "link.begin", "params": {"link": "one", "got": n}}))
    d.wait(lambda v: v.get("method") == "link.made", "link.made")
    d.turn(a)
    e = s.client()
    e.raw('{"jsonrpc":"2.0","method":"link.begin","params":{"link":"one","got":0}}')
    e.wait(lambda v: v.get("method") == "link.made", "link.made")
    f = s.client()
    f.raw('{"jsonrpc":"2.0","method":"link.begin","params":{}}')
    f.wait(lambda v: "error" in v, "a refusal")


@scene
def agents(s):
    """A sub-agent, and a session that another one starts."""
    c = s.client()
    c.ask("session.list")
    a = c.new()
    c.turn(a, {"tool": "agent", "args": {"task": steps({"bash": "echo from below"}, "It says so.")}}, "Done with it.")
    l = c.ask("session.list")["result"]["sessions"]
    child = next(x["id"] for x in l if x.get("how") == "handed")
    c.ask("session.report", session=child)
    c.idle(a)
    d = s.client()
    d.ask("session.open", resume=child)
    d.event("ready", child)
    d.turn(child, "Gone on with.")
    d.ask("session.list")


@scene
def going_back(s):
    c = s.client()
    a = c.new()
    c.turn(a, {"bash": "echo 1 > one.txt"}, "First.")
    c.turn(a, {"bash": "echo 2 > two.txt"}, "Second.")
    c.ask("session.points", session=a)
    p = c.event("points", a)["list"]
    c.ask("session.plan", session=a, at=p[-1]["id"])
    c.event("plan", a)
    c.ask("session.diff", session=a, turn=p[-1]["id"])
    c.event("diff", a)
    c.ask("session.fork", session=a)
    c.event("moved", a)
    c.ask("session.rewind", session=a, at=p[-1]["id"], talk=True, files=True)
    m = c.event("moved", a)
    c.ask("session.open", resume=m["to"])
    c.event("ready", m["to"])
    c.turn(m["to"])
    c.ask("session.list")


@scene(move_sessions=True)
def moving(s):
    c = s.client()
    a = c.new()
    c.turn(a, "Here.")
    g = c.ask("move.look", session=a)["result"]
    c.ask("move.look", session="none")
    c.ask("move.room", going=g)
    take = {"session": a}
    room = c.ask("move.room", going=g)["result"]
    p = c.ask("move.pack", sessions=[a], take=take, room=room)
    c.ask("move.back", session=a)
    c.ask("move.drop", session=a)
    c.ask("move.read", id="none", at=0)


@scene(move_sessions=True)
def from_one_to_another(s):
    """A session goes to another machine and comes back."""
    s.write("work/a.txt", "one\n")
    s.run("rm -rf .git; git init -q -b main; git add -A; git commit -qm first")
    s.write("work/a.txt", "one\ntwo\n")
    c, d = s.client(), s.other().client()
    a = c.new()
    c.turn(a, "Here.")
    def move(x, y, to):
        g = x.ask("move.look", session=a)["result"]
        room = y.ask("move.room", going=g)["result"]
        take = {"session": a}
        p = x.ask("move.pack", sessions=[a], take=take, room=room)["result"]
        x.ask("session.open", resume=a)
        y.ask("move.begin", parcel=p)
        at = 0
        while at < p["bytes"]:
            r = x.ask("move.read", id=p["id"], at=at)
            y.ask("move.write", id=p["id"], at=at, data=r["result"]["data"])
            at += len(base64.b64decode(r["result"]["data"]))
        # How it is packed is no matter of what is said: the numbers and the pieces aren't compared.
        for z in (x, y):
            with z.more:
                z.lines = [l for l in z.lines if '"data"' not in l]
        y.ask("move.place", id=p["id"], room=room)
        y.ask("move.place", id=p["id"], room=room)
        x.ask("move.leave", id=p["id"], session=a, to=to)
        x.ask("move.leave", id=p["id"], session=a, to=to)
        y.ask("session.list")
        y.ask("move.settle", id=p["id"], session=a)
        y.ask("move.settle", id=p["id"], session=a)
        x.ask("move.drop", id=p["id"], session=a)
        for z in (x, y):
            z.ask("session.list")
    move(c, d, "box")
    c.ask("session.open", resume=a)
    c.ask("session.archive", session=a, on=False)
    d.ask("session.open", resume=a)
    d.event("ready", a)
    d.quiet()
    d.turn(a, {"bash": "echo three >> a.txt; cat a.txt"}, "There.")
    d.ask("session.close", session=a)
    move(d, c, "home")
    c.ask("session.open", resume=a)
    c.event("ready", a)
    c.quiet()
    c.turn(a, {"bash": "cat a.txt"}, "Back.")
    d.ask("move.back", session=a)
    d.ask("session.list")


@scene
def waiting(s):
    """What waits while the model works, and what is done with it."""
    s.write("home/commands/tidy.md", "---\ndescription: Tidies\n---\nTidy $ARGUMENTS up.\n")
    c, d = s.client(), s.client()
    a = c.new()
    d.ask("session.open", resume=a)
    # Long enough for all that is asked meanwhile.
    c.say(a, steps({"bash": "sleep 2"}, "One."))
    c.event("tool_start", a)
    c.say(a, "first")
    c.say(a, "second")
    d.say(a, "third", True)
    c.ask("session.later", session=a, line="/rewind")
    c.ask("session.later", session=a, line="/plan", then=[{"method": "mode", "mode": "plan"}])
    c.ask("session.later", session=a, line="/x", then=[{"method": "nothing"}])
    c.ask("session.take_back", session=a, id=9)
    c.ask("session.take_back", session=a, id=1)
    c.event("taken_back", a)
    c.ask("session.unqueue", session=a, id=2)
    c.ask("session.unqueue", session=a, id=77)
    c.ask("session.background", session=a, call="none")
    c.ask("session.kill", session=a, id="none")
    due = c.event("due", a)
    c.ask("session.done", session=a, id=due["id"])
    c.event("mode", a)
    c.quiet(1)
    c.say(a, steps({"bash": "sleep 30"}, "Never."))
    c.event("tool_start", a)
    # The command itself begins a moment later.
    c.quiet()
    c.say(a, "now", True)
    c.quiet(0.3)
    c.ask("session.force", session=a)
    c.event("answer", a, text="ok")
    c.quiet(1)
    c.ask("session.take_back", session=a)
    c.ask("session.run", session=a, name="tidy", args="the shelf")
    c.idle(a)
    c.ask("session.run", session=a, name="nothing")
    c.ask("session.stir", session=a)
    c.ask("session.wrap_up", session=a)
    c.quiet(1)
    c.say(a, steps({"tool": "bash", "args": {"command": "echo a; sleep 30", "background": True}}, "It runs."))
    c.event("tasks", a)
    c.idle(a)
    c.quiet(1)
    t = json.loads([l for l in c.lines if '"event":"tasks"' in l][-1])["params"]["list"]
    if t:
        c.ask("session.kill", session=a, id=t[0]["id"])
    c.quiet(1)
    c.say(a, steps({"bash": "sleep 30"}))
    c.event("tool_start", a)
    c.quiet()
    c.ask("session.wrap_up", session=a)
    c.quiet(1)
    c.ask("session.abort", session=a)
    c.quiet(1)


@scene
def failing(s):
    """The model fails, and what goes on after that."""
    c = s.client()
    a = c.new()
    c.say(a, steps({"status": 400, "say": "No such thing"}))
    c.event("error", a)
    c.idle(a)
    c.quiet(1)
    c.ask("session.retry", session=a)
    c.quiet(2)
    c.ask("session.resume", session=a)
    c.turn(a, "Fine.")
    c.ask("session.retry", session=a)
    c.quiet(1)
    c.say(a, steps({"status": 402, "say": "Nothing left"}))
    c.event("error", a)
    c.quiet(1)
    c.ask("session.list")


@scene
def put_aside(s):
    """The conversation is summarized, in part and whole, and put back."""
    c = s.client()
    a = c.new()
    c.turn(a, "One is said.")
    c.turn(a, "Two is said.")
    c.turn(a, "Three is said.")
    c.ask("session.points", session=a)
    p = c.event("points", a)["list"]
    c.ask("session.compact", session=a, **{"with": "They counted.", "label": "Counting", "from": p[0]["id"], "to": p[1]["id"]})
    pill = c.event("pill", a)["id"]
    c.ask("session.read_pill", session=a, id=pill)
    c.event("pill_read", a)
    c.ask("session.read_pill", session=a, id="none")
    c.ask("session.checkpoints", session=a)
    c.event("checkpoints", a)
    c.ask("session.uncompact", session=a, id=pill)
    c.event("pill_gone", a)
    c.quiet()
    c.ask("session.uncompact", session=a)
    c.ask("session.compact", session=a, focus="numbers", show=True)
    c.event("draft", a)
    c.quiet()
    c.ask("session.compact", session=a, focus="numbers")
    c.event("pill", a)
    c.quiet()
    c.turn(a, "After it.")
    c.ask("session.context", session=a)
    c.event("context", a)
    d = s.client()
    d.ask("session.open", resume=a)
    d.quiet()


@scene
def on_the_side(s):
    """Questions on the side, schedules, the model, folders, servers and what the account has."""
    s.write("more/x.txt", "x")
    c = s.client()
    a = c.new()
    c.turn(a, "Hello.")
    c.ask("session.btw", session=a, text="what is this?")
    c.event("aside", a)
    c.ask("session.schedule", session=a, text="look", seconds=3600)
    c.event("schedules", a)
    c.ask("session.schedule", session=a, text="look once", seconds=1, once=True)
    c.idle(a)
    c.quiet(1)
    c.ask("session.unschedule", session=a, id=1)
    c.event("schedules", a)
    c.ask("session.unschedule", session=a, id=7)
    c.ask("session.model", session=a, id="other", effort="low")
    c.event("model_changed", a)
    c.ask("session.model", session=a, id="")
    c.turn(a)
    c.ask("session.add_dir", session=a, path=s.dir + "/more")
    c.ask("session.add_dir", session=a, path=s.dir + "/none")
    c.ask("session.quota", session=a)
    c.quiet(1)
    c.ask("session.mcp", session=a)
    c.event("mcp", a)
    c.ask("session.mcp_switch", session=a, name="kb", on=False)
    c.quiet(1)
    c.ask("session.mcp_switch", session=a, name="", on=False)
    c.quiet(1)
    c.ask("session.mcp_login", session=a, name="none")
    c.quiet(1)
    c.ask("session.done", session=a, id=5)
    c.ask("session.gone", session=a, to=5)
    c.quiet()


@scene
def below(s):
    """What is said to a sub-agent while it works, and after."""
    c = s.client()
    a = c.new()
    c.ask("session.pair", session=a, on=True)
    c.say(a, steps({"tool": "agent", "args": {"task": steps({"bash": "sleep 3"}, "It says so.", "And so.")}}, "Done with it."))
    v = c.wait(lambda v: v.get("method") == "event" and v["params"]["event"] == "tool_start" and v["params"].get("agent"), "a command below")
    g = v["params"]["agent"]
    c.ask("session.say", session=a, agent=g, text="by threes")
    c.quiet(0.2)
    c.ask("session.within", session=a, agent=g, command={"method": "take_back"})
    c.quiet(0.2)
    c.ask("session.within", session=a, agent=g, command={"method": "mode", "mode": "plan"})
    c.ask("session.within", session=a, agent="none", command={"method": "force"})
    c.ask("session.say", session=a, agent="none", text="x")
    c.ask("session.halt", session=a, agent="none")
    c.idle(a)
    c.quiet(1)
    c.say(a, steps({"tool": "agent", "args": {"task": steps({"bash": "sleep 30"}, "Never.")}}, "Stopped it."))
    v = c.wait(lambda v: v.get("method") == "event" and v["params"]["event"] == "tool_start" and v["params"].get("agent"), "another command below")
    c.ask("session.halt", session=a, agent=v["params"]["agent"])
    c.idle(a)
    c.quiet(1)


@scene
def asked_by_the_model(s):
    """Questions of the model with choices and fields, and what they are answered with."""
    c = s.client()
    a = c.new()
    ask = lambda **q: {"tool": "ask", "args": q}
    c.say(a, steps(ask(question="Which bank?", choices=[{"label": "A", "about": "The first"}, {"label": "B"}]), "So be it."))
    q = c.event("question", a)
    d = s.client()
    d.ask("session.open", resume=a)
    d.event("question", a)
    d.ask("session.reply", session=a, id="none", text="A")
    d.ask("session.reply", session=a, id=q["id"], text="A")
    c.idle(a)
    c.say(a, steps(ask(question="Which?", choices=[{"label": "A"}]), "Well."))
    q = c.event("question", a)
    c.ask("session.reply", session=a, id=q["id"], how="decline")
    c.idle(a)
    c.say(a, steps(ask(question="And which?"), "Then not."))
    c.event("question", a)
    c.ask("session.abort", session=a)
    c.quiet(1)


@scene
def what_is_wanted(s):
    """An intent that is pinned, autopilot, a session that is told something, and files that are written."""
    s.run("rm -rf .git; git init -q -b main; git commit -q --allow-empty -m first")
    c = s.client()
    a = c.new()
    c.ask("session.pair", session=a, on=True)
    c.ask("session.intent", session=a, to="draft", text="What: a page")
    c.event("intent", a)
    c.ask("session.intent", session=a, to="pin", text="What: a shop\nDone when: it sells")
    c.event("intent", a)
    c.turn(a, {"bash": "echo x > made.txt"}, "Made.")
    c.quiet()
    for to in ("unpin", "clear", "back"):
        c.ask("session.intent", session=a, to=to)
        c.event("intent", a)
    c.ask("session.intent", session=a, to="nothing")
    b = c.new()
    c.turn(b, "Another.")
    c.ask("session.rename", session=b, title="The docs")
    c.event("title", b, text="The docs")
    c.say(a, steps({"tool": "agent", "args": {"task": "Use v2.", "session": "the docs"}}, "Told it."))
    c.event("told", b)
    c.quiet(1)
    c.ask("session.mode", session=a, mode="autopilot")
    c.event("mode", a)
    c.say(a, "go on by yourself")
    c.quiet(2)


@scene
def plugins(s):
    s.write("market/marketplace.json", '{"plugins": [{"name": "kit", "description": "For work", "source": "./kit"}, {"name": "two", "source": "./two"}]}')
    s.write("market/kit/plugin.json", '{"name": "kit", "version": "1"}')
    s.write("market/kit/skills/tidy/SKILL.md", "---\ndescription: Tidies up\n---\nTidy.\n")
    s.write("market/kit/tools/t.json", '{"description": "d", "command": "c"}')
    s.write("market/kit/hooks.json", '{"hooks": {"stop": [{"type": "command", "bash": "true"}]}}')
    s.write("market/kit/.mcp.json", '{"mcpServers": {"m": {"command": "false"}}}')
    c, w = s.client(), s.work
    for source in ("../market", "kit@../market", "kit@../market", "none@../market", "two@../market", "../nowhere", "http://127.0.0.1:1/x.git", "", "a/b/c"):
        c.ask("plugin.add", cwd=w, source=source)
    c.ask("plugin.list", cwd=w)
    c.ask("skill.list", cwd=w)
    c.ask("folder.info", cwd=w)
    c.ask("skill.switch", cwd=w, name="tidy", on=False)
    c.ask("plugin.switch", cwd=w, name="kit", on=False)
    c.ask("plugin.list", cwd=w)
    c.ask("plugin.switch", cwd=w, name="kit", on=True)
    c.ask("plugin.switch", cwd=w, name="none", on=True)
    c.ask("plugin.update", cwd=w)
    s.write("market/kit/plugin.json", '{"name": "kit", "version": "2"}')
    c.ask("plugin.update", cwd=w, name="kit")
    c.ask("plugin.update", cwd=w, name="none")
    c.ask("plugin.remove", cwd=w, name="kit")
    c.ask("plugin.remove", cwd=w, name="kit")
    c.ask("plugin.list", cwd=w)


@scene
def reviews(s):
    """What an agent sends for review, and names in the code."""
    s.write("work/a.py", "def begin():\n    return 1\n\n\nprint(begin())\n")
    c = s.client()
    a = c.new()
    left = "mkdir -p $BLOODCODE_SENDS && echo '{\"root\": \"'$PWD'\", \"branch\": \"b\", \"base\": \"main\", \"title\": \"Count on\", \"body\": \"Why: more\", \"files\": 1, \"add\": 1, \"del\": 0}' > $BLOODCODE_SENDS/1.json"
    c.turn(a, {"bash": "rm -rf .git; git init -qb main && git add . && git -c user.name=a -c user.email=a@b.c commit -qm begin && git switch -qc b && echo 'x = begin()' >> a.py"},
           {"bash": left}, "Sent.")
    w, got = s.watcher(), []
    for _ in range(300):
        l = w.ask("session.list")["result"]["sessions"]
        got = l[0]["about"].get("attachments", [])
        if got:
            break
        time.sleep(0.05)
    w.close()
    c.quiet(1)
    c.ask("session.list")
    c.ask("intents.get")
    n = got[0]["id"]
    c.ask("review.read", session=a, id=n)
    c.ask("review.read", session=a, id=99)
    c.ask("review.read", session="none", id=n)
    c.ask("about.change", session=a, change={"do": "looked", "id": n})
    c.ask("about.change", session=a, change={"do": "dealt", "id": n})
    c.ask("about.change", session=a, change={"do": "dealt", "id": 99})
    c.ask("session.list")
    c.ask("review.diff", root=s.work)
    if not NO_NAMES:
        c.ask("code.names", root=s.work, get="names", paths=["a.py"])


GH = r"""#!/bin/sh
f="$HOME/forge"; repo="$f/acme/shop.git"; at=refs/pull/142/head
[ "$1" = auth ] && exit 0
[ -f "$f/broken" ] && { cat "$f/broken" >&2; exit 1; }
case "$*" in
*v3.diff*) git -C "$repo" diff main...$at ;;
*pulls/142/reviews*|*issues/142/comments*)
  cat > "$f/posted"; echo '{"html_url":"https://github.com/acme/shop/pull/142#review-1"}' ;;
*repos/acme/shop/compare/*)
  a="$*"; r="${a##*/compare/}"; from="${r%%...*}"; to="${r##*...}"
  if git -C "$repo" merge-base --is-ancestor "$from" "$to" 2>/dev/null; then s=ahead; else s=diverged; fi
  echo "{\"status\":\"$s\",\"ahead_by\":$(git -C "$repo" rev-list --count "$from..$to")}" ;;
*author:@me*) cat "$f/mine" ;;
*review-requested:@me*) cat "$f/reviews" ;;
*repos/acme/shop/pulls/142*) sed "s/HEAD/$(git -C "$repo" rev-parse $at)/" "$f/pull" ;;
*) echo "gh: Not Found (HTTP 404)" >&2; exit 1 ;;
esac
"""


@scene
def pulls(s):
    """Sessions about a pull request, with a program that stands in for `gh`."""
    s.write("bin/gh", GH, 0o755)
    s.write(".gitconfig", '[url "file://%s/forge/"]\n\tinsteadOf = https://github.com/\n[protocol "file"]\n\tallow = always\n[user]\n\tname = Bo\n\temail = bo@example.com\n' % s.dir)
    s.write("forge/pull", '{"title": "Take the coupon off once", "body": "It came off twice.", "state": "open", "draft": false, "merged": false, "base": {"ref": "main"}, "head": {"sha": "HEAD"}}')
    entry = '{"number": %d, "title": "%s", "user": {"login": "%s"}, "draft": false, "updated_at": "2026-12-0%dT10:00:00Z", "repository_url": "https://api.github.com/repos/acme/shop"}'
    s.write("forge/mine", '{"items": [%s,%s]}' % (entry % (142, "Take the coupon off once", "bo", 9), entry % (139, "Round prices", "bo", 4)))
    s.write("forge/reviews", '{"items": [%s]}' % (entry % (140, "Send the invoice", "ada", 8)))
    s.write("forge/work/README.md", "The shop.\n")
    s.run("mkdir -p acme && git init -q --bare -b main acme/shop.git && cd work && git init -q -b main && git remote add origin ../acme/shop.git && git add . && git commit -qm Begin && git push -q origin main"
          " && git checkout -qb fix && echo x > cart.rs && git add . && git commit -qm 'Take it off' && git push -q origin +HEAD:refs/pull/142/head", s.dir + "/forge")
    env = s.env = {**s.env, "PATH": s.dir + "/bin:" + s.env["PATH"]}
    # The server has to find it too, for what is asked without a session.
    s.process.send_signal(signal.SIGTERM)
    s.process.wait(20)
    s.start()
    c = s.client()
    c.ask("pull.list")
    for url in ("acme/shop#142", "https://github.com/acme/shop/pull/142", "acme/shop#7", "acme/shop"):
        c.ask("pull.read", url=url)
    a = c.open(pull="acme/shop#142", env=env)
    c.event("ready", a)
    c.ask("session.list")
    c.ask("session.losses", sessions=[a])
    c.turn(a, {"bash": "git diff --stat origin/main...HEAD"}, "So it is.")
    c.quiet()
    c.ask("pull.look", session=a)
    s.run("echo y > more.rs && git add . && git commit -qm More && git push -q origin +HEAD:refs/pull/142/head", s.dir + "/forge/work")
    c.ask("pull.look", session=a)
    c.ask("pull.update", session=a)
    c.ask("pull.update", session=a)
    c.quiet()
    s.run("git commit -q --amend -m Better && git push -q origin +HEAD:refs/pull/142/head", s.dir + "/forge/work")
    c.ask("pull.look", session=a)
    c.ask("pull.update", session=a)
    c.quiet()
    n = c.ask("notes.change", session=a, change={"do": "add", "root": "", "at": {"file": "cart.rs", "side": "new", "line": 1}, "code": "x", "text": "Why x?"})["result"]["threads"][0]["id"]
    c.ask("pull.post", session=a)
    c.ask("pull.post", session=a, notes=[{"id": 99, "text": "x"}])
    c.ask("pull.post", session=a, notes=[{"id": n, "text": "Why x?"}])
    c.ask("pull.post", session=a, text="Thanks!")
    c.ask("notes.list", session=a)
    c.ask("session.open", pull="acme/shop#7", env=env)
    c.ask("session.open", pull="nothing", env=env)
    s.write("forge/broken", "To get started with GitHub CLI, please run:  gh auth login")
    c.ask("pull.look", session=a)
    c.ask("session.open", pull="acme/shop#142", env=env)


@scene
def by_a_port(s):
    """The port wants the token, and a connection there goes on over another wire."""
    s.process.send_signal(signal.SIGTERM)
    s.process.wait(20)
    with socket.socket() as l:
        l.bind(("127.0.0.1", 0))
        port = l.getsockname()[1]
    s.start("--port", str(port))
    for _ in range(500):
        if os.path.exists(s.home + "/token"):
            break
        time.sleep(0.01)
    token = open(s.home + "/token").read().strip()
    def far(name):
        c = Client(s, name, port=port)
        s.clients.append(c)
        return c
    begin = lambda **p: json.dumps({"jsonrpc": "2.0", "method": "link.begin", "params": p})
    for i, l in enumerate(["GET / HTTP/1.1\r\nHost: localhost\r\n\r\n", '{"jsonrpc":"2.0","id":1,"method":"server.info"}', begin(link="x", got=0), begin(link="x", got=0, token="wrong"),
                           begin(link="x", got=0, token=token[1:]), "x" * 100000]):
        c = far("stranger %d" % i)
        try:
            c.raw(l)
        except OSError:
            pass
        for _ in range(500):
            if c.over:
                break
            time.sleep(0.01)
        assert c.over, "stranger %d is not let go of" % i
    c = far("far")
    c.raw(begin(link="one", got=0, token=token))
    c.wait(lambda v: v.get("method") == "link.made", "link.made")
    c.ask("server.info")
    a = c.new()
    c.turn(a, "Hi.")
    c.ask("session.export", session=a, inline=True)
    c.raw('{"jsonrpc":"2.0","method":"link.end"}')
    for _ in range(500):
        if c.over:
            break
        time.sleep(0.01)
    d = far("again")
    d.raw(begin(link="one", got=5, token=token))
    d.wait(lambda v: v.get("method") == "link.made" or "error" in v, "link.made")


@scene
def stopping(s):
    c, d = s.client(), s.client()
    a = c.new()
    c.say(a, steps({"bash": "sleep 30"}, "Never."))
    c.event("tool_start", a)
    c.quiet()
    d.ask("server.stop")
    d.ask("server.stop", force=False)
    d.ask("server.stop", force=True)
    for x in (c, d):
        for _ in range(500):
            if x.over:
                break
            time.sleep(0.01)


# ---------------------------------------------------------------- running

@scene
def out_of_the_archive(s):
    """Looking at a session that was put away changes nothing, and writing in it does."""
    c = s.client()
    a = c.new()
    c.turn(a, "Here.")
    b = c.open(parent=a)
    c.event("ready", b)
    c.turn(b, "Under it.")
    c.ask("session.archive", session=a, force=True)
    c.ask("session.list")
    d = s.client()
    d.ask("session.open", resume=a)
    d.quiet()
    d.ask("session.list")
    d.turn(a, "Back.")
    d.ask("session.list")
    d.ask("session.archive", session=b)
    d.ask("session.shell", session=b, command="echo mine", share=False)
    # Whether it is through by then shows in how much there is to tell.
    c.quiet()
    d.ask("session.open", resume=b)
    d.quiet()
    d.ask("session.shell", session=b, command="echo mine", share=False)
    d.event("tool_end", b)
    d.ask("session.list")
    d.ask("session.later", session=b, line="/rewind")
    d.quiet()
    d.ask("session.list")


@scene
def forbidden_later(s):
    """What a session forbids by now holds in what it handed off."""
    c = s.client()
    a = c.new()
    c.turn(a, {"tool": "agent", "args": {"task": steps("Counted.")}}, "Handed on.")
    child = next(x["id"] for x in c.ask("session.list")["result"]["sessions"] if x.get("how") == "handed")
    c.ask("session.open", resume=child)
    c.event("ready", child)
    for verdict, rule in (("deny", "bash(touch:*)"), ("ask", "bash(rm:*)"), ("allow", "bash(make:*)")):
        c.ask("session.rule", session=a, verdict=verdict, rule=rule, keep="session")
        c.quiet()
    c.turn(child, {"bash": "touch counted; ls"}, "I tried.")
    c.ask("session.rule", session=child, verdict="deny", rule="bash(touch:*)", keep="session", remove=True)
    c.ask("session.rules", session=child)
    c.quiet()
    c.ask("session.rule", session=a, verdict="deny", rule="bash(touch:*)", keep="session", remove=True)
    c.quiet()
    c.turn(child, {"bash": "touch counted; ls"}, "I did.")
    c.turn(a, "Well.")
    c.ask("session.points", session=a)
    p = c.event("points", a)["list"]
    c.ask("session.rewind", session=a, at=p[-1]["id"], talk=True, files=False)
    to = c.event("moved", a)["to"]
    c.ask("session.open", resume=to)
    c.event("ready", to)
    c.ask("session.rule", session=to, verdict="deny", rule="bash(seq:*)", keep="session")
    c.quiet()
    c.ask("session.rules", session=child)
    c.quiet()


# An MCP server with one tool, which writes down that it was started.
SERVER = r"""echo $$ >> "$1"
while read -r l; do
    case $l in
        *'"initialize"'*) r='{"protocolVersion":"2025-06-18","capabilities":{"tools":{}},"serverInfo":{"name":"x","version":"1"}}' ;;
        *'"tools/list"'*) r='{"tools":[{"name":"add","description":"Adds what it has.","inputSchema":{"type":"object","properties":{"a":{"type":"number"}}}},{"name":"take","description":"Takes it away. And more.","inputSchema":{"type":"object","properties":{}}},{"name":"look","description":"Looks.","inputSchema":{"type":"object","properties":{}}}]}' ;;
        *'"tools/call"'*) r='{"content":[{"type":"text","text":"five"}]}' ;;
        *'"id"'*) r='{}' ;;
        *) continue ;;
    esac
    id=${l#*\"id\":}
    echo "{\"jsonrpc\":\"2.0\",\"id\":${id%%[,\}]*},\"result\":$r}"
done"""


def with_servers(s):
    s.write("server", SERVER)
    config = {**s.config, "permissions": "ask", "mcp_servers": {
        "own": {"command": "sh", "args": [s.dir + "/server", s.dir + "/own"]},
        "one": {"command": "sh", "args": [s.dir + "/server", s.dir + "/one"], "runs": "shared", "description": "What all have"},
        "soon": {"command": "sh", "args": [s.dir + "/server", s.dir + "/soon"], "runs": "session"},
        "broken": {"command": "sh", "args": ["-c", "echo no >&2; exit 3"]}}}
    s.write("home/config.json", json.dumps(config))


@scene
def servers(s):
    """MCP servers: looked up, called by the rules, shared, switched off and gone."""
    with_servers(s)
    c = s.client()
    a = c.new()
    c.quiet(1.5)
    call = lambda server, tool, **args: {"tool": "mcp", "args": {"server": server, "tool": tool, "args": args}}
    c.ask("session.mcp", session=a)
    c.quiet()
    c.turn(a, {"tool": "mcp", "args": {}}, {"tool": "mcp", "args": {"server": "own"}}, {"tool": "mcp", "args": {"server": "nobody"}}, "Looked.")
    for one in (call("own", "add", a=1), call("one", "add"), call("soon", "take"), call("own", "nothing"), call("broken", "add")):
        c.say(a, steps(one, "Called."))
        v = c.wait(lambda v: v.get("method") == "event" and v["params"]["event"] in ("permission", "idle"), "a question or the end")["params"]
        if v["event"] == "permission":
            c.ask("session.answer", session=a, id=v["id"], decision="once")
            c.idle(a)
        c.quiet()
    c.ask("session.rule", session=a, verdict="deny", rule="own/add", keep="session")
    c.ask("session.rule", session=a, verdict="allow", rule="one", keep="session")
    c.quiet()
    c.turn(a, call("own", "add"), call("one", "look"), "By the rules.")
    c.quiet()
    c.ask("session.context", session=a)
    c.event("context", a)
    c.ask("session.mcp", session=a)
    c.quiet()
    c.ask("session.mcp_switch", session=a, name="one", on=False)
    c.quiet(1)
    c.turn(a, call("one", "look"), "It is off.")
    c.ask("session.mcp_switch", session=a, name="one", on=True)
    c.quiet(1)
    c.ask("session.mcp", session=a)
    c.quiet()
    # A sub-agent has them too.
    c.turn(a, {"tool": "agent", "args": {"task": steps(call("one", "look"), "It has it.")}}, "It said so.")
    c.quiet()
    c.ask("session.close", session=a)
    c.event("stopped", a)


@scene
def without_a_runtime(s):
    """There is no Copilot runtime, and no way to fetch one."""
    s.process.terminate()
    s.process.wait(20)
    os.makedirs(s.dir + "/bin")
    for p in ("sh", "bash", "git", "tar", "uname"):
        if shutil.which(p):
            os.symlink(shutil.which(p), s.dir + "/bin/" + p)
    s.env["PATH"] = s.dir + "/bin"
    s.write("home/config.json", json.dumps({k: v for k, v in s.config.items() if k != "runtime"}))
    s.start()
    c = s.client()
    c.ask("session.open", cwd=s.work)
    c.ask("runtime.install")
    c.ask("session.open", cwd=s.work)
    c.raw('{"jsonrpc":"2.0","method":"link.begin","params":{"link":"one","got":0}}')
    c.wait(lambda v: v.get("method") == "link.made", "link.made")


@scene
def forked_at_work(s):
    """A copy of a session while that works, and one that is left goes on."""
    c = s.client()
    a = c.new()
    c.turn(a, "Said.")
    c.say(a, steps({"bash": "sleep 3; echo slept"}, "Done here."))
    c.event("tool_start", a)
    c.quiet()
    c.ask("session.fork", session=a)
    to = c.event("moved", a)["to"]
    d = s.client()
    d.ask("session.open", resume=to)
    d.quiet()
    c.idle(a)
    c.quiet()
    d.turn(to, "In the copy.")
    d.ask("session.list")
    c.say(a, steps({"bash": "sleep 30"}, "Never."))
    c.event("tool_start", a)
    c.say(a, "waits", True)
    c.quiet()
    c.ask("session.close", session=a)
    c.event("stopped", a)
    c.ask("session.open", resume=a)
    c.idle(a)
    c.quiet()


@scene
def skills_in_a_message(s):
    for name in ("tidy", "ship"):
        s.write("home/skills/%s/SKILL.md" % name, "---\nname: %s\ndescription: %ss up\n---\nDo it.\n" % (name, name.title()))
    c = s.client()
    a = c.new()
    c.say(a, "/tidy the shop and /ship it, but not /nothing")
    c.idle(a)
    c.ask("session.run", session=a, name="tidy", args="the shelf and /ship")
    c.quiet()
    c.say(a, "/tidy the shelf and /ship")
    c.idle(a)
    c.ask("session.context", session=a)
    c.event("context", a)


@scene
def thought_and_broken_off(s):
    """What the model thinks, an answer that breaks off, and a context that the model edits."""
    c = s.client()
    a = c.new()
    c.turn(a, {"think": "First this, and then that.", "say": "Thought through."})
    c.quiet()
    c.turn(a, {"say": "one two three four five six seven eight nine ten", "cut": 6})
    c.quiet(1)
    f = '"$BLOODCODE_HOME/sessions/$BLOODCODE_SESSION/context.jsonl"'
    c.turn(a, {"bash": "seq 1 2000"}, {"bash": "f=%s; sed -i.old 's/1\\\\n2\\\\n3[^\"]*/counted/' $f; echo trimmed" % f}, {"bash": "echo oops > %s" % f}, "Edited.")
    c.quiet()


@scene
def stopped_at_the_edge(s):
    """What comes too late, is taken back as it goes in, or waits for a summary that is given up."""
    c, d = s.client(), s.client()
    a = c.new()
    d.ask("session.open", resume=a)
    c.say(a, steps({"say": "Said at last.", "wait": 3}))
    c.event("busy", a)
    c.quiet(0.7)
    c.ask("session.take_back", session=a)
    c.quiet(4)
    c.turn(a, "Two birds.")
    c.ask("session.compact", session=a, focus=json.dumps({"steps": [{"say": "The gist.", "wait": 6}]}))
    c.event("compacting", a)
    c.say(a, "how many?")
    c.quiet(1)
    c.ask("session.force", session=a)
    c.event("uncompacted", a)
    c.idle(a)
    c.quiet(1)


@scene
def too_late(s):
    """A message that is taken back in the moment in which it is said, and one to a session that is done."""
    c, d = s.client(), s.client()
    a = c.new()
    c.turn(a, "Hello.")
    c.quiet()
    line = lambda n, method, **params: json.dumps({"jsonrpc": "2.0", "id": n, "method": method, "params": dict(params, session=a)})
    c.raw(line("x", "session.prompt", text=steps({"say": "Never heard.", "wait": 2}), queue=False) + "\n" + line("y", "session.take_back"))
    c.event("taken_back", a)
    c.quiet(1)
    c.turn(a, "Going on.")
    c.quiet()
    child = steps({"bash": "sleep 1"}, "Seven.")
    c.say(a, steps({"tool": "agent", "args": {"task": child}}, "Handed on.", "Noted."))
    b = c.event("child", a)["child"]
    d.ask("session.open", resume=b)
    c.idle(a)
    d.event("idle", b)
    d.ask("session.prompt", session=b, text="really?", queue=False)
    d.event("stopped", b)
    d.quiet(1)
    if any('"unheard"' in l for l in d.lines):
        d.ask("session.open", resume=b)
        d.event("ready", b)
        d.quiet()
        d.say(b, "really?")
        d.idle(b)
    d.quiet(1)
    c.quiet(1)


@scene(output_limit=700000)
def far_past_the_limit(s):
    """One step takes more than there is room for, and the runtime summarizes by itself."""
    c = s.client()
    a = c.new()
    c.turn(a, {"bash": "seq 100001 170000", "once": True}, "Counted.")
    c.quiet(2)
    c.turn(a)
    c.quiet(1)


@scene
def signing_in(s):
    """A sign-in with a code, a page and a plain file, one that is refused, and what the account has. A
    script stands in for the runtime, and another for GitHub."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "account.py")) as f:
        s.write("runtime", "#!%s\n%s" % (sys.executable, f.read().split("\n", 1)[1]), 0o755)
    s.write("home/config.json", json.dumps({"runtime": s.dir + "/runtime", "snapshots": False}))
    c = s.client()
    a = c.new()
    c.quiet(1)
    c.ask("session.quota", session=a)
    c.ask("session.models", session=a)
    c.quiet(1)
    for how in ("no", "plain", "plain", "page", ""):
        s.write("copilot/sign-in", how)
        c.ask("session.login", session=a)
        c.event("device", a)
        c.quiet(1)
        if how == "plain":
            c.ask("session.answer", session=a, id="login-plaintext", decision="deny" if not os.path.exists(s.dir + "/copilot/tried") else "once")
            s.write("copilot/tried", "")
            c.quiet(1)
    c.ask("session.quota", session=a)
    c.event("quota", a)
    c.ask("session.models", session=a)
    c.event("models", a)
    c.quiet()
    b = c.new()
    c.ask("session.login", session=b)
    c.quiet(1)


@scene
def signing_in_to_a_server(s):
    """An MCP server on the web wants a sign-in, which is done by opening the page it names."""
    web = Web()
    s.write("home/config.json", json.dumps({**s.config, "mcp_servers": {"web": {"type": "http", "url": web.url + "/mcp"}}}))
    s.mask = web.url
    c = s.client()
    a = c.new()
    c.quiet(1)
    call = {"tool": "mcp", "args": {"server": "web", "tool": "add", "args": {"a": 1, "b": 2}}}
    c.turn(a, call, "It wants a sign-in.")
    c.quiet(1)
    c.ask("session.mcp", session=a)
    c.quiet()
    c.ask("session.mcp_login", session=a, name="web")
    url = c.event("device", a)["url"]
    urllib.request.urlopen(url).read()
    c.quiet(1.5)
    c.ask("session.mcp", session=a)
    c.quiet()
    c.turn(a, call, "Three.")
    c.quiet(1)


def main():
    rust, ours, *names = ARGS
    total, bad = 0, 0
    for name, f, config in SCENES:
        if names and name not in names:
            continue
        sides, broke = [], []
        for who, program in (("Rust", rust), ("ours", ours)):
            s = Side(who, os.path.abspath(program), config)
            sides.append(s)
        def go(s):
            try:
                f(s)
            except Missing as e:
                broke.append(str(e))
            except (KeyError, StopIteration, TypeError) as e:
                broke.append("%s: %r at line %d" % (s.name, e, e.__traceback__.tb_next.tb_lineno))
        threads = [threading.Thread(target=go, args=(s,)) for s in sides]
        [t.start() for t in threads]
        [t.join() for t in threads]
        time.sleep(0.3)
        n, wrong = compare(name, *sides)
        for s in sides:
            for c in s.clients:
                c.close()
            left = s.end()
            if left:
                wrong.append("%s %s" % (s.name, left))
        wrong += compare_files(name, *sides)
        total += n
        bad += len(wrong) + len(broke)
        print("%-22s %5d lines %s" % (name, n, "the same" if not wrong and not broke else "%d DIFFERENCES" % (len(wrong) + len(broke))), flush=True)
        for w in broke + wrong[:25]:
            print("    " + w)
    if order:
        print("In another order within one session:\n    " + "\n    ".join(order))
    if between:
        print("In another order between sessions, or an event and an answer: " + "; ".join(between))
    print("%d lines, %d files, %d differences" % (total, sum(files.values()), bad))
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
