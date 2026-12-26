#!/usr/bin/env python3
"""How long both apps take and how much memory, on the same machine and with the same work.

    blood build cli.main --release -o build/cheaphand
    export CHEAPHAND_TEST_RUNTIME=.../copilot-runtime
    scripts/measure.py RUST_CHEAPHAND build/cheaphand [NAME...]

It goes through the list of measurements below several times (`-n 5`), each time with both programs,
one after the other, and in the other order the next time. Each measurement has a home, a project and
a server of its own, the real Copilot runtime, and a scripted model in a process of its own. It prints
the median of each, and the least and the most in brackets. With names only those are taken.

`own` memory is what `/proc/PID/smaps_rollup` calls anonymous: heap and stacks. `all` is all that is
resident, with the pages of the program itself, which others share or the system can drop. `woken` is
how often a thread of the process began to run again by itself (voluntary context switches).

    --json FILE   writes all numbers there
    -n N          how many times (5)
    --many N      how many sessions at once (100)
    --turns N     how many turns the long session has (3000)
"""
import argparse, fcntl, http.server, json, os, platform, pty, re, select, shutil, signal, socket, statistics, struct, subprocess, sys, tempfile, termios, threading, time
import urllib.request

RUNTIME = os.environ.get("CHEAPHAND_TEST_RUNTIME", "")
PATIENCE = 180

# ---------------------------------------------------------------- the model

LONG = "".join("Paragraph %d says **something** about `it` in a few words.\n\n" % i for i in range(700)) + "The end of it."
WORDS = "a word or two " * 170


def model():
    """Serves a model that says what follows from the last message alone, and prints its port."""

    # Many ask at once, and what they measure isn't this.
    HEAD = b'data: {"id": "c1", "object": "chat.completion.chunk", "created": 1, "model": "scripted", "choices": [{"index": 0, "delta": {"content": '
    TAIL = b'}, "finish_reason": null}]}\n\n'
    pieces = {s: [json.dumps(w) for w in re.findall(r"\S+\s*", s)] for s in (LONG, WORDS + "It is done.")}

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        wbufsize = 1 << 16

        def log_message(self, *_):
            pass

        def do_GET(self):
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            said, results = "", 0
            for m in reversed(body.get("messages", [])):
                if m["role"] == "tool":
                    results += 1
                if m["role"] == "user":
                    c = m["content"]
                    said = c if isinstance(c, str) else "".join(p.get("text", "") for p in c)
                    break
            say, command, pace = "I heard.", None, 0
            if "work" in said and results < 3:
                say, command = "", "seq 1 2000; sleep 0.1"
            elif "work" in said:
                say, pace = WORDS + "It is done.", 0.002
            elif "run" in said and results < 20:
                say, command = "", "true"
            elif "change" in said and results < 1:
                say, command = "", "sh change.sh"
            elif "write a lot" in said:
                say, pace = LONG, 0.0005
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True

            def send(choices, **more):
                self.wfile.write(b"data: " + json.dumps({"id": "c1", "object": "chat.completion.chunk", "created": 1, "model": "scripted", "choices": choices, **more}).encode() + b"\n\n")

            def piece(delta, finish=None):
                send([{"index": 0, "delta": delta, "finish_reason": finish}])

            piece({"role": "assistant", "content": ""})
            for w in pieces.get(say) or [json.dumps(w) for w in re.findall(r"\S+\s*", say)]:
                self.wfile.write(HEAD + w.encode() + TAIL)
                if pace:
                    self.wfile.flush()
                    time.sleep(pace)
            if command:
                piece({"tool_calls": [{"index": 0, "id": "call_%d" % results, "type": "function", "function": {"name": "bash", "arguments": json.dumps({"command": command})}}]})
            piece({}, "tool_calls" if command else "stop")
            send([], usage={"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110, "prompt_tokens_details": {"cached_tokens": 0}})
            self.wfile.write(b"data: [DONE]\n\n")

    class Server(http.server.ThreadingHTTPServer):
        daemon_threads = True
        request_queue_size = 1024

        def handle_error(self, *_):
            """Whoever asked was killed."""

    server = Server(("127.0.0.1", 0), Handler)
    print(server.server_port, flush=True)
    server.serve_forever()


# ---------------------------------------------------------------- what a process takes

def text_of(path):
    try:
        with open(path) as f:
            return f.read()
    except OSError:
        return ""


def memory(pid):
    """What is its own and all that it has, in MB."""
    s = text_of("/proc/%d/smaps_rollup" % pid)
    kb = lambda k: int((re.search(k + r":\s+(\d+)", s) or [0, 0])[1])
    return kb("Anonymous") / 1024, kb("Rss") / 1024


def busy(pid):
    """Milliseconds that it kept a processor busy, of all threads that live and lived."""
    w = text_of("/proc/%d/stat" % pid).rpartition(")")[2].split()
    return (int(w[11]) + int(w[12])) * 1000 / os.sysconf("SC_CLK_TCK") if w else 0


def woken(pid):
    """How often each of its threads began to run again by itself."""
    n = {}
    for t in os.listdir("/proc/%d/task" % pid):
        n[t] = int((re.search(r"\nvoluntary_ctxt_switches:\s+(\d+)", text_of("/proc/%d/task/%s/status" % (pid, t))) or [0, 0])[1])
    return n


def runtimes(pid):
    """The runtimes that a server has started."""
    out, of = [], {}
    for p in filter(str.isdigit, os.listdir("/proc")):
        w = text_of("/proc/%s/stat" % p)
        if w:
            name, rest = w[w.index("(") + 1:w.rindex(")")], w[w.rindex(")") + 2:].split()
            of.setdefault(int(rest[1]), []).append((int(p), name))
    look = [pid]
    while look:
        for p, name in of.get(look.pop(), []):
            look.append(p)
            if name.startswith("copilot-runtime"):
                out.append(p)
    return out


# ---------------------------------------------------------------- a home with a program

class Place:
    def __init__(self, program):
        self.program = program
        self.dir = os.path.realpath(tempfile.mkdtemp(prefix="m", dir="/tmp"))
        self.home, self.work = self.dir + "/home", self.dir + "/work"
        os.makedirs(self.home)
        os.makedirs(self.work + "/.git")
        self.server = None
        self.model = subprocess.Popen([sys.executable, __file__, "--model"], stdout=subprocess.PIPE, text=True)
        port = int(self.model.stdout.readline())
        with open(self.home + "/config.json", "w") as f:
            json.dump({"model": "scripted", "runtime": RUNTIME, "permissions": "all", "details": "folded",
                       "provider": {"type": "openai", "base_url": "http://127.0.0.1:%d/v1" % port, "wire_api": "completions", "api_key_env": "SCRIPTED_KEY"}}, f)
        self.env = {
            "HOME": self.dir, "CHEAPHAND_HOME": self.home, "COPILOT_HOME": self.dir + "/copilot", "SCRIPTED_KEY": "none", "PATH": os.environ["PATH"],
            "LANG": "C.UTF-8", "SHELL": "/bin/sh", "USER": "someone", "TERM": "xterm-256color", "COLORTERM": "truecolor", "CHEAPHAND_RESTS_AFTER": "600",
            # As the front ends start their server. The last is ours alone, and nothing to the Rust app.
            "MALLOC_ARENA_MAX": "2", "MALLOC_TRIM_THRESHOLD_": "262144", "BLOOD_RT_NOCACHE": "1",
        }

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if self.server and self.server.poll() is None:
            self.server.send_signal(signal.SIGTERM)
            try:
                self.server.wait(20)
            except subprocess.TimeoutExpired:
                self.server.kill()
                self.server.wait()
        self.model.kill()
        self.model.wait()
        shutil.rmtree(self.dir, ignore_errors=True)

    def serve(self):
        """Starts the server, and gives how long it takes until a client has its first answer."""
        at = self.home + "/server.sock"
        from_ = time.perf_counter()
        self.server = subprocess.Popen([self.program, "serve"], env=self.env, cwd=self.dir, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open(self.dir + "/errors", "ab"))
        while True:
            try:
                c = Client(at)
                break
            except OSError:
                if self.server.poll() is not None:
                    raise SystemExit("The server ended: " + text_of(self.dir + "/errors"))
                time.sleep(0.0005)
        try:
            c.ask("server.info")
        except ConnectionError:
            raise SystemExit("The server hung up: " + text_of(self.dir + "/errors"))
        return c, time.perf_counter() - from_

    def run(self, *args, cwd=None, stdin=None):
        """How long the command takes, in ms, and what it prints."""
        from_ = time.perf_counter()
        r = subprocess.run([self.program, *args], env=self.env, cwd=cwd or self.work, input=stdin, stdin=None if stdin is not None else subprocess.DEVNULL, capture_output=True, text=True)
        took = (time.perf_counter() - from_) * 1000
        if r.returncode:
            raise SystemExit("%s %s: %s" % (self.program, args, r.stderr))
        return took, r.stdout


class Client:
    """One connection to a server. It keeps of each session only how often it heard which event."""

    def __init__(self, path):
        self.s = socket.socket(socket.AF_UNIX)
        self.s.connect(path)
        self.held, self.nr, self.answers, self.seen, self.bytes = [], 0, {}, {}, 0

    def send(self, method, **params):
        self.nr += 1
        self.s.sendall(json.dumps({"jsonrpc": "2.0", "id": self.nr, "method": method, "params": params}).encode() + b"\n")
        return self.nr

    def hear(self, until):
        left = until - time.time()
        if left <= 0 or not select.select([self.s], [], [], left)[0]:
            return False
        b = self.s.recv(1 << 18)
        if not b:
            raise SystemExit("The server is gone")
        self.bytes += len(b)
        self.held.append(b)
        if b"\n" not in b:
            return True
        *lines, rest = b"".join(self.held).split(b"\n")
        self.held = [rest]
        for l in lines:
            v = json.loads(l)
            if "method" not in v:
                self.answers[v["id"]] = v
            elif v["method"] == "event" and "agent" not in v["params"]:
                p = v["params"]
                s = self.seen.setdefault(p["session"], {})
                s[p["event"]] = s.get(p["event"], 0) + 1
                if p["event"] == "error":
                    s.setdefault("wrong", []).append(p["text"])
                if p["event"] == "diff":
                    self.diff = p["text"]
        return True

    def until(self, fits, what):
        end = time.time() + PATIENCE
        while not fits():
            if not self.hear(end) and time.time() >= end:
                raise SystemExit("%s never came" % what)

    def answer(self, n):
        self.until(lambda: n in self.answers, "an answer")
        v = self.answers.pop(n)
        if "error" in v:
            raise SystemExit(json.dumps(v["error"]))
        return v["result"]

    def ask(self, method, **params):
        return self.answer(self.send(method, **params))

    def open(self, place, resume=("",)):
        """Opens these at once, and waits until all are ready."""
        asked = [self.send("session.open", cwd=place.work, env=place.env, **({"resume": r} if r else {})) for r in resume]
        ids = [self.answer(n)["session"] for n in asked]
        self.until(lambda: all(self.seen.get(i, {}).get("ready") for i in ids), "ready")
        return ids

    def turn(self, ids, text, event="idle"):
        """Says it to all of them at once, and gives how long it takes until all are done."""
        from_ = time.perf_counter()
        for i in ids:
            self.seen[i] = {}
            self.send("session.prompt", session=i, text=text)
        self.until(lambda: all(self.seen[i].get(event) for i in ids), event)
        return (time.perf_counter() - from_) * 1000


class Screen:
    """A window in a terminal of 100 by 40, of which it is only known where which letters stand."""

    def __init__(self, place, *args):
        self.w, self.h = 100, 40
        self.rows, self.x, self.y = [[" "] * self.w for _ in range(self.h)], 0, 0
        self.held, self.bytes, self.from_ = "", 0, time.perf_counter()
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.chdir(place.work)
            os.execve(place.program, [place.program, *args], place.env)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", self.h, self.w, 0, 0))

    PART = re.compile(r"\x1b\[([0-9;:?<>=]*)[ !]?([@-~])|\x1b\]([^\x07\x1b]*)(?:\x07|\x1b\\)|\x1b[()][0-9A-Z]|\x1b[=>78DEM]|\x1bP[^\x1b]*\x1b\\")

    def feed(self, b):
        self.bytes += len(b)
        s, i = self.held + b.decode("utf8", "replace"), 0
        self.held = ""
        while i < len(s):
            c = s[i]
            if c == "\x1b":
                m = self.PART.match(s, i)
                if not m:
                    if len(s) - i < 4096:
                        self.held = s[i:]
                        return
                    i += 1
                    continue
                i = m.end()
                args, kind = m[1], m[2]
                if m[3] is not None and m[3].endswith("?"):
                    os.write(self.fd, b"\x1b]%s;rgb:1010/1010/1010\x07" % m[3].split(";")[0].encode())
                elif kind == "c" and not args.strip("0"):
                    os.write(self.fd, b"\x1b[?62c")
                elif kind == "n" and args == "6":
                    os.write(self.fd, b"\x1b[%d;%dR" % (self.y + 1, self.x + 1))
                elif kind and not args.startswith(("?", "<", ">", "=")):
                    n = [int(a) if a.isdigit() else 0 for a in args.split(";")]
                    if kind in "Hf":
                        self.y, self.x = max(n[0], 1) - 1, max(n[1] if len(n) > 1 else 1, 1) - 1
                    elif kind == "G":
                        self.x = max(n[0], 1) - 1
                    elif kind == "d":
                        self.y = max(n[0], 1) - 1
                    elif kind in "ABCD":
                        d = max(n[0], 1)
                        self.x += {"C": d, "D": -d}.get(kind, 0)
                        self.y += {"B": d, "A": -d}.get(kind, 0)
                    elif kind == "K" and self.y < self.h:
                        self.rows[self.y][self.x if n[0] == 0 else 0:] = [" "] * (self.w - (self.x if n[0] == 0 else 0))
                    elif kind == "J" and n[0] in (2, 3):
                        self.rows = [[" "] * self.w for _ in range(self.h)]
                continue
            i += 1
            if c == "\r":
                self.x = 0
            elif c == "\n":
                self.y = min(self.y + 1, self.h - 1)
            elif c >= " ":
                if 0 <= self.y < self.h and 0 <= self.x < self.w:
                    self.rows[self.y][self.x] = c
                self.x += 1

    def read(self, most):
        if not select.select([self.fd], [], [], most)[0]:
            return False
        try:
            self.feed(os.read(self.fd, 1 << 16))
        except OSError:
            raise SystemExit("The window ended:\n" + self.text())
        return True

    def text(self):
        return "\n".join("".join(r).rstrip() for r in self.rows)

    def sees(self, what, gone=False):
        """How long it took until it stands there, in ms, since the last keys."""
        end = time.time() + PATIENCE
        while (what in self.text()) == gone:
            if time.time() > end:
                raise SystemExit("%r never stood there:\n%s" % (what, self.text()))
            self.read(1)
        return (time.perf_counter() - self.from_) * 1000

    def press(self, keys):
        self.from_ = time.perf_counter()
        b = keys.encode()
        while b:
            # A terminal takes only so much before the program reads.
            if select.select([], [self.fd], [], 0.001)[1]:
                b = b[os.write(self.fd, b[:1024]):]
            self.read(0)

    def quiet(self, long=0.3):
        while self.read(long):
            pass

    def close(self):
        os.kill(self.pid, signal.SIGKILL)
        while True:
            try:
                if not os.read(self.fd, 1 << 16):
                    break
            except OSError:
                break
        os.close(self.fd)
        os.waitpid(self.pid, 0)


# ---------------------------------------------------------------- the measurements

LIST = {}


def measured(f):
    LIST[f.__name__] = f
    return f


def rest(pid, long=5):
    b, w = busy(pid), woken(pid)
    time.sleep(long)
    # Of those that ended meanwhile it isn't known any more.
    return (busy(pid) - b) / long, sum(n - w.get(t, 0) for t, n in woken(pid).items()) / long


def middle(xs):
    return statistics.median(xs)


@measured
def start(p, o):
    """The program by itself."""
    yield "`cheaphand --version`", "ms", middle([p.run("--version")[0] for _ in range(20)])
    yield "`cheaphand --help`", "ms", middle([p.run("--help")[0] for _ in range(20)])
    c, took = p.serve()
    yield "the server, until its first answer", "ms", took * 1000
    yield "`cheaphand sessions` with none", "ms", middle([p.run("sessions")[0] for _ in range(10)])


@measured
def server(p, o):
    """A server with a few sessions."""
    c, _ = p.serve()
    pid = p.server.pid
    time.sleep(0.5)
    own, all_ = memory(pid)
    yield "server without a session, own", "MB", own
    yield "server without a session, all", "MB", all_
    from_ = time.perf_counter()
    first = c.open(p)
    yield "the first session, until it is ready (starts a runtime)", "ms", (time.perf_counter() - from_) * 1000
    from_ = time.perf_counter()
    more = c.open(p)
    yield "a second one", "ms", (time.perf_counter() - from_) * 1000
    c.turn(first, "hello")
    yield "a turn without a tool", "ms", middle([c.turn(first, "hello") for _ in range(30)])
    yield "a turn with 20 commands that do nothing", "ms", middle([c.turn(first, "run") for _ in range(3)])
    ids = first + more + c.open(p, [""] * 3)
    for _ in range(3):
        c.turn(ids, "hello")
    time.sleep(1)
    own, all_ = memory(pid)
    yield "server with five sessions, own", "MB", own
    yield "server with five sessions, all", "MB", all_
    cpu, wakes = rest(pid)
    yield "server at rest, of a processor", "ms/s", cpu
    yield "server at rest, woken", "a second", wakes


@measured
def window(p, o):
    """The window in the terminal, with a server that runs already."""
    c, _ = p.serve()
    first, ready = [], []
    for _ in range(5):
        t = Screen(p)
        first.append(t.sees("cheaphand 0."))
        ready.append(t.sees("scripted"))
        t.close()
    yield "window, the first picture", "ms", middle(first)
    yield "window, until messages are taken", "ms", middle(ready)
    t = Screen(p)
    t.sees("scripted")
    t.quiet()
    took, typed = [], ""
    for i in range(40):
        typed += "abcdefghij"[i % 10]
        t.press(typed[-1])
        took.append(t.sees(typed))
    yield "a key, until it shows", "ms", middle(took)
    t.press("\x03")
    t.sees(typed, gone=True)
    t.quiet()
    # A long answer.
    b, s, wrote = busy(t.pid), busy(p.server.pid), t.bytes
    t.press("write a lot\r")
    yield "an answer of 700 paragraphs, until its end shows", "ms", t.sees("The end of it.")
    t.quiet()
    yield "the window's work for the answer", "ms", busy(t.pid) - b
    yield "the server's work for the answer", "ms", busy(p.server.pid) - s
    yield "what went to the terminal for it", "KB", (t.bytes - wrote) / 1024
    # Pasted text.
    b = busy(t.pid)
    t.press("\x1b[200~" + "\n".join("Line %d of what was pasted, with some words in it." % i for i in range(20000)) + "\x1b[201~")
    yield "a paste of 1 MB, until it shows", "ms", t.sees("Pasted")
    yield "the window's work for the paste", "ms", busy(t.pid) - b
    t.press("\x03")
    t.quiet()
    own, all_ = memory(t.pid)
    yield "window after that, own", "MB", own
    yield "window after that, all", "MB", all_
    cpu, wakes = rest(t.pid)
    yield "window at rest, woken", "a second", wakes
    t.close()


def big_change(p, lines):
    """All that is there is put into a repository, with a file of so many lines and a script that changes half of them."""
    with open(p.work + "/big.txt", "w") as f:
        f.write("".join("line %d of it\n" % i for i in range(lines)))
    with open(p.work + "/change.sh", "w") as f:
        f.write("sed -i 's/^line \\([0-9]*[02468]\\) of/Line \\1 is of/' big.txt\n")
    git = {**p.env, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@a", "GIT_COMMITTER_NAME": "a", "GIT_COMMITTER_EMAIL": "a@a"}
    shutil.rmtree(p.work + "/.git", ignore_errors=True)
    subprocess.run("git init -q -b main && git config gc.auto 0 && git add . && git commit -qm Begin", shell=True, check=True, cwd=p.work, env=git, stdout=subprocess.DEVNULL)


@measured
def files(p, o):
    """A project of 100,000 files in Git, and a change of 100,000 lines."""
    shutil.rmtree(p.work)
    for d in range(1000):
        os.makedirs("%s/part%d/src" % (p.work, d))
        for f in range(100):
            with open("%s/part%d/src/file%d.txt" % (p.work, d, f), "w") as out:
                out.write("%d %d\n" % (d, f))
    big_change(p, 200000)
    c, _ = p.serve()
    t = Screen(p)
    t.sees("scripted")
    t.press("@")
    yield "100,000 files, the list after an `@`", "ms", t.sees("part0/")
    took, typed = [], ""
    for k in "part77/file7":
        typed += k
        t.press(k)
        took.append(t.sees("@" + typed))
        t.quiet(0.05)
    yield "a key after that `@`", "ms", middle(took)
    t.close()
    ids = c.open(p)
    from_ = time.perf_counter()
    c.turn(ids, "change it", "tool_end")
    yield "100,000 files, the first command, with a copy of them", "ms", (time.perf_counter() - from_) * 1000
    c.until(lambda: c.seen[ids[0]].get("idle"), "the end")
    time.sleep(1)
    from_ = time.perf_counter()
    d = c.ask("review.diff", root=p.work)
    assert len(d["diff"]) > 1000000, d["diff"][:200]
    yield "a change of 100,000 lines for the review", "ms", (time.perf_counter() - from_) * 1000
    time.sleep(1)
    yield "server after these changes, own", "MB", memory(p.server.pid)[0]


@measured
def change(p, o):
    """A small project, in which one command changes 100,000 lines."""
    big_change(p, 200000)
    c, _ = p.serve()
    ids = c.open(p)
    from_ = time.perf_counter()
    c.turn(ids, "change it")
    yield "a turn that changes 100,000 lines", "ms", (time.perf_counter() - from_) * 1000
    time.sleep(1)
    from_ = time.perf_counter()
    c.seen[ids[0]] = {}
    c.ask("session.diff", session=ids[0], turn="", since=True)
    c.until(lambda: c.seen[ids[0]].get("diff"), "the change")
    yield "that change, until the client has it", "ms", (time.perf_counter() - from_) * 1000
    assert len(c.diff) > 100000, c.diff[:200]
    time.sleep(1)
    yield "server after that change, own", "MB", memory(p.server.pid)[0]


@measured
def many(p, o):
    """Many sessions at once, and those again after the server was killed in the middle."""
    n = o.many
    p.env["CHEAPHAND_RESTS_AFTER"] = "1"
    c, _ = p.serve()
    pid = p.server.pid
    from_ = time.perf_counter()
    ids = c.open(p, [""] * n)
    yield "%d sessions opened at once, all" % n, "ms", (time.perf_counter() - from_) * 1000
    yield "a turn in each at once, all", "ms", c.turn(ids, "keep this in mind")
    while runtimes(pid):
        time.sleep(0.05)
    time.sleep(1)
    own, all_ = memory(pid)
    yield "server with %d sessions that rest, own" % n, "MB", own
    yield "server with %d sessions that rest, all" % n, "MB", all_
    cpu, wakes = rest(pid)
    yield "server with %d sessions at rest, woken" % n, "a second", wakes
    yield "an answer of one that rested", "ms", middle([c.turn([i], "are you there?") for i in ids[:5]])
    most = [0]
    over = threading.Event()

    def look():
        while not over.wait(0.2):
            most[0] = max(most[0], sum(memory(q)[0] for q in [pid] + runtimes(pid)))

    t = threading.Thread(target=look)
    t.start()
    b = busy(pid)
    took = c.turn(ids, "work")
    over.set()
    t.join()
    yield "all %d at work with three commands and a long answer" % n, "ms", took
    yield "the server's work for all that", "ms", busy(pid) - b
    yield "memory at most then, with all runtimes", "MB", most[0]
    c.turn(ids, "work", "tool_start")
    for q in [pid] + runtimes(pid):
        os.kill(q, signal.SIGKILL)
    p.server.wait()
    c, _ = p.serve()
    from_ = time.perf_counter()
    c.open(p, ids)
    yield "%d opened again after the server was killed" % n, "ms", (time.perf_counter() - from_) * 1000


@measured
def rounds(p, o):
    """20 sessions that work and rest, again and again."""
    p.env["CHEAPHAND_RESTS_AFTER"] = "0.2"
    c, _ = p.serve()
    pid = p.server.pid
    ids = c.open(p, [""] * 20)
    for i in range(12):
        c.turn(ids, "work")
        while runtimes(pid):
            time.sleep(0.05)
    time.sleep(1)
    own, all_ = memory(pid)
    yield "server after 20 sessions had 12 rounds of work, own", "MB", own
    yield "server after 20 sessions had 12 rounds of work, all", "MB", all_


def long_session(p, turns):
    """A session whose one turn is there again and again, each time with ids of its own."""
    c, _ = p.serve()
    i = c.open(p)[0]
    c.turn([i], "go on")
    p.server.send_signal(signal.SIGTERM)
    p.server.wait()
    at = p.dir + "/copilot/session-state/%s/events.jsonl" % i
    said = text_of(at)
    turn = [l for l in said.split("\n") if l and not re.search("session.start|session.shutdown|system.message", l)]
    all_ids = "|".join(re.escape(json.loads(l)["id"]) for l in turn)
    pieces = re.split("(%s)" % all_ids, "\n".join(turn) + "\n")
    nr = {}
    for k in pieces[1::2]:
        nr.setdefault(k, len(nr))
    with open(at, "w") as f:
        f.write(said)
        for n in range(turns):
            f.write("".join("%08x-0000-4000-8000-%012x" % (n, nr[k]) if j % 2 else k for j, k in enumerate(pieces)))
    # Its title and all else by which it is found is there already.
    return i


@measured
def long(p, o):
    """A session of thousands of turns that is opened again."""
    i = long_session(p, o.turns)
    c, _ = p.serve()
    pid = p.server.pid
    t = Screen(p, "-r", i)
    yield "a session of %d turns, until its end shows" % o.turns, "ms", t.sees("I heard.")
    yield "the server's work to open it", "ms", busy(pid)
    time.sleep(3)
    own, all_ = memory(pid)
    yield "server with that session, own", "MB", own
    yield "server with that session, all", "MB", all_
    yield "window with it, own", "MB", memory(t.pid)[0]
    t2 = Screen(p, "-r", i)
    yield "a second window on it", "ms", t2.sees("I heard.")
    t2.close()
    time.sleep(1)
    yield "server after the second window, own", "MB", memory(pid)[0]
    t.close()


@measured
def listing(p, o):
    """A list of 1,000 sessions."""
    c, _ = p.serve()
    i = c.open(p)[0]
    c.turn([i], "hello")
    p.server.send_signal(signal.SIGTERM)
    p.server.wait()
    for n in range(1000):
        j = "%08x-0000-4000-8000-000000000000" % n
        for at in (p.home + "/sessions/", p.dir + "/copilot/session-state/"):
            shutil.copytree(at + i, at + j)
            for f in ("session.json", "events.jsonl", "workspace.yaml"):
                if os.path.exists(at + j + "/" + f):
                    s = text_of(at + j + "/" + f).replace(i, j)
                    with open(at + j + "/" + f, "w") as out:
                        out.write(s)
    c, _ = p.serve()
    from_ = time.perf_counter()
    r = c.ask("session.list")
    assert len(r["sessions"]) > 1000, len(r["sessions"])
    yield "a list of 1,000 sessions, the first", "ms", (time.perf_counter() - from_) * 1000
    took = []
    b = busy(p.server.pid)
    for _ in range(20):
        from_ = time.perf_counter()
        c.ask("session.list")
        took.append((time.perf_counter() - from_) * 1000)
    yield "that list again", "ms", middle(took)
    yield "`cheaphand sessions` with 1,000", "ms", middle([p.run("sessions")[0] for _ in range(5)])
    yield "words looked for in 1,000 sessions", "ms", middle([p.run("sessions", "find", "heard")[0] for _ in range(3)])


@measured
def task(p, o):
    """A task without a window, `-p`."""
    yield "`-p hello`, from start to end", "ms", middle([p.run("-p", "hello")[0] for _ in range(5)])
    yield "`-p` with 20 commands that do nothing", "ms", middle([p.run("-p", "run")[0] for _ in range(3)])


# ---------------------------------------------------------------- the table

def commit():
    at = os.path.dirname(os.path.abspath(__file__))
    r = lambda *a: subprocess.run(["git", "-C", at, *a], capture_output=True, text=True).stdout.strip()
    return r("rev-parse", "--short", "HEAD") + (" with changes" if r("status", "--porcelain", "-uno") else "")


def machine():
    cpu = (re.search(r"model name\s*: (.*)", text_of("/proc/cpuinfo")) or [0, platform.processor()])[1]
    ram = int((re.search(r"MemTotal:\s+(\d+)", text_of("/proc/meminfo")) or [0, 0])[1])
    return "%d x %s, %d GB, %s %s, load %.1f" % (os.cpu_count(), cpu, round(ram / 1024 / 1024), platform.system(), platform.release(), os.getloadavg()[0])


def brief(n):
    return "%.0f" % n if n >= 100 else "%.1f" % n if n >= 10 else "%.2f" % n


def told(xs):
    return "%s (%s–%s)" % (brief(middle(xs)), brief(min(xs)), brief(max(xs)))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("rust")
    a.add_argument("ours")
    a.add_argument("names", nargs="*")
    a.add_argument("-n", type=int, default=5)
    a.add_argument("--many", type=int, default=100)
    a.add_argument("--turns", type=int, default=3000)
    a.add_argument("--json")
    o = a.parse_args()
    if not os.access(RUNTIME, os.X_OK):
        raise SystemExit("CHEAPHAND_TEST_RUNTIME doesn't name the Copilot runtime")
    names = o.names or list(LIST)
    for n in names:
        if n not in LIST:
            raise SystemExit("There is no %s, only %s" % (n, ", ".join(LIST)))
    both = [("Rust app", os.path.abspath(o.rust)), ("ours", os.path.abspath(o.ours))]
    got, began = {}, "Commit %s, %s, %s" % (commit(), time.strftime("%Y-%m-%d"), machine())
    for turn in range(o.n):
        for name in names:
            for who, program in both if turn % 2 == 0 else both[::-1]:
                print("%d/%d %s, %s    " % (turn + 1, o.n, name, who), end="\r", file=sys.stderr, flush=True)
                with Place(program) as p:
                    for i, (what, unit, n) in enumerate(LIST[name](p, o)):
                        got.setdefault((name, i, what, unit), {}).setdefault(who, []).append(n)
        if o.json:
            with open(o.json, "w") as f:
                json.dump({"run": began, "numbers": [[*k, v] for k, v in got.items()]}, f, indent=1)
    print("%s; load at the end %.1f. Medians of %d, with the least and the most.\n" % (began, os.getloadavg()[0], o.n))
    print("| | | Rust app | Ours | Ours / Rust |\n|---|---|---|---|---|")
    for name in names:
        for (of, _, what, unit), v in got.items():
            if of == name:
                r, w = v["Rust app"], v["ours"]
                print("| %s | %s | %s | %s | %s |" % (what, unit, told(r), told(w), "%.2f" % (middle(w) / middle(r)) if middle(r) else ""))


if __name__ == "__main__":
    model() if sys.argv[1:] == ["--model"] else main()
