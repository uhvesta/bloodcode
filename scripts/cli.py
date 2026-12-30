#!/usr/bin/env python3
"""Runs two programs with the same command lines in equal fresh homes and says where they differ.

    scripts/cli.py RUST OURS [--runtime copilot-runtime] [--random N] [--seed S] [-k WORD] [-v]

Each case has the same folders at the same paths, made anew for each of the two. Compared are
standard output, standard error, the exit code and every file that is left. What can't be the same
is evened out first: ids, times, process numbers and ports.

RUST is the program of the Rust app at 95e387d, built as `rust.py` says, OURS is `blood build cli.main`. With
`--runtime` whole tasks are run with `-p` as well, against the real runtime and a scripted model that
says what the one of `testkit` does. What the model was asked is compared too.
"""
import argparse, http.server, itertools, json, os, pty, random, re, select, shutil, signal, stat, subprocess, sys, tempfile, threading, time

VERBS = ["serve", "stop", "login", "setup", "doctor", "sessions", "skills", "mcp", "plugin", "config", "intents", "models", "prompt", "profiles", "review", "completions", "bridge", "names"]
SUBS = {
    "sessions": ["find", "read", "remove", "archive"],
    "skills": ["list", "add", "update", "remove", "on", "off"],
    "plugin": ["list", "add", "update", "remove", "on", "off"],
    "mcp": ["list", "import", "add", "remove", "on", "off"],
    "intents": ["lay"],
}
ALIASES = ["skill", "plugins", "todo", "profile"]
OPTIONS = ["-p", "--print", "--output", "--json", "-c", "--continue", "-r", "--resume", "-m", "--model", "--effort", "--mode", "--plan", "--autopilot", "--goal", "--agent", "--profile", "-w", "--worktree", "--max-turns", "--max-credits", "--permissions", "--yolo", "--allow", "--ask", "--deny", "--add-dir", "--host", "--connect", "--trust", "-C", "--cd", "-h", "--help", "-V", "--version", "--leave", "--port", "--all", "-n", "--older", "-e", "--env", "-H", "--header", "--title", "--body", "--base"]
WORDS = ["x", "", "-", "--", "chat", "plan", "ask", "all", "text", "json", "5", "0", "-1", "99999", "+3", "abc", "a=b", "A: b", "zsh", "bash", "é", "two words", "--=x", "-x", "-cx", "-cr", "-mfoo", "-m=foo", "--model=", "--yolo=1", "--mod", "--trus", "--prnt", "--outptu", "--helpp", "--lave", "sesions", "stp", "enable", "install", "disable", "uninstall", "help"]


def say(text="", *calls, tokens=100, status=0, after=0, cost=None):
    return {"text": text, "calls": list(calls), "tokens": tokens, "status": status, "after": after, "cost": cost}


def bash(command):
    return say("", ("bash", {"command": command}))


class Model:
    """Says what the script has, one thing for each request, and keeps what it was asked."""

    def __init__(self, script):
        self.rest, self.asked, self.lock = list(script), [], threading.Lock()
        model = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                with model.lock:
                    model.asked.append(body)
                    n = len(model.asked)
                    one = model.rest.pop(0) if model.rest else say("Nothing more.")
                try:
                    model.answer(self, one, n)
                except OSError:
                    pass

        self.http = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.http.daemon_threads = True
        self.url = "http://127.0.0.1:%d/v1" % self.http.server_port
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def answer(self, h, one, n):
        time.sleep(one["after"])
        if one["status"]:
            body = json.dumps({"error": {"message": one["text"], "type": "error"}}).encode()
            h.send_response(one["status"]), h.send_header("Content-Type", "application/json"), h.send_header("Content-Length", str(len(body))), h.end_headers()
            h.wfile.write(body)
            return
        h.send_response(200), h.send_header("Content-Type", "text/event-stream"), h.send_header("Connection", "close"), h.end_headers()

        def piece(delta, finish=None, **more):
            v = {"id": "c%d" % n, "object": "chat.completion.chunk", "created": 1, "model": "scripted", "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}
            v.update(more)
            h.wfile.write(("data: %s\n\n" % json.dumps(v)).encode())

        piece({"role": "assistant", "content": ""})
        for w in re.findall(r"[^ ]* |[^ ]+", one["text"]):
            piece({"content": w})
        for i, (tool, args) in enumerate(one["calls"]):
            piece({"tool_calls": [{"index": i, "id": "call_%d_%d" % (n, i), "type": "function", "function": {"name": tool, "arguments": json.dumps(args)}}]})
        piece({}, "tool_calls" if one["calls"] else "stop")
        last = {"usage": {"prompt_tokens": one["tokens"], "completion_tokens": 10, "total_tokens": one["tokens"] + 10, "prompt_tokens_details": {"cached_tokens": 0}}, "choices": []}
        if one["cost"] is not None:
            last["copilot_usage"] = {"total_nano_aiu": one["cost"] * 1000000}
        piece({}, **last)
        h.wfile.write(b"data: [DONE]\n\n")
        h.close_connection = True

    def close(self):
        self.http.shutdown(), self.http.server_close()


class Case:
    def __init__(self, name, args, stdin="", files=None, env=None, tty=False, before=None, cwd="work", keep=False, steps=None, limit=60, script=None, signals=None, reads=None, shell=None):
        self.shell = shell
        self.script, self.signals, self.reads = script, signals, reads
        limit = 15 if tty else limit
        self.name, self.args, self.stdin, self.files, self.env = name, args, stdin, files or {}, env or {}
        self.tty, self.before, self.cwd, self.keep, self.steps, self.limit = tty, before, cwd, keep, steps, limit


def even(text, root):
    """Takes out what differs from one run to the next."""
    text = re.sub(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", "<uuid>", text)
    text = re.sub(r"\b1[6-9]\d{8}(\d{3})?(\d{6})?\b", "<time>", text)
    text = re.sub(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|\+00:00)", "<date>", text)
    text = re.sub(r"bloodcode -r [0-9a-f]{8}\b", "bloodcode -r <id>", text)
    text = re.sub(r"(?m)^( *)(?!abc0|dead|1111)[0-9a-f]{8}(  |#)", r"\1<id>\2", text)
    # The runtime counts tokens, and an id has now more of them and now fewer.
    text = re.sub(r"context \d+ of", "context <n> of", text)
    text = re.sub(r"\"context\":\d+", "\"context\":<n>", text)
    text = re.sub(r"summarized: ([\d.]+k?) to \d+ tokens", r"summarized: \1 to <n> tokens", text)
    text = re.sub(r"\"(before|after|context_current_tokens)\":\d+", r'"\1":<n>', text)
    # It says the title and the size of the context at the same time.
    text = re.sub(r"((?:\{\"event\":\"usage\"[^\n]*\n)+)(\{\"event\":\"title\"[^\n]*\n)", r"\2\1", text)
    # How long something took.
    text = re.sub(r"\b\d+\.\ds\b", "<n>s", text)
    text = re.sub(r"(\"(?:ms|took|duration|millis|elapsed)\\?\": ?)\d+", r"\1<n>", text)
    text = re.sub(r"127\.0\.0\.1:\d+", "127.0.0.1:<port>", text)
    text = re.sub(r"\bpid[ =:]+\d+", "pid <n>", text)
    text = re.sub(r"(compacted:|/pills/)[0-9a-f]{6}\b", r"\1<id>", text)
    text = re.sub(r"/\.part-\d+", "/.part-<n>", text)
    return text


def tree(root, home):
    """Every file with its mode and what is in it."""
    out, several = {}, {}
    for at, dirs, files in os.walk(root):
        dirs.sort()
        for name in sorted(dirs + files):
            path = os.path.join(at, name)
            rel = even(os.path.relpath(path, root), root)
            st = os.lstat(path)
            if stat.S_ISLNK(st.st_mode):
                out[rel] = "link to " + os.readlink(path)
            elif stat.S_ISDIR(st.st_mode):
                out[rel] = "folder %o" % (st.st_mode & 0o7777)
            elif stat.S_ISREG(st.st_mode):
                body = open(path, "rb").read()
                # A turn without changes is written down only if it was still on when the first copy was made.
                if rel.endswith("/turns.json") and all(not t["files"] for t in json.loads(body or b"{}").get("turns", [])):
                    continue
                # What the stand-in for the runtime was asked, not how often: a command that has its answer
                # ends, whatever else is on its way.
                if rel == "home/.copilot/asked":
                    lines = {even(l, root) for l in body.decode().splitlines(True)}
                    body = "".join(sorted(l for l in lines if not re.search(r"session\.(detach|account|model|options)", l))).encode()
                # What the runtime keeps is its own.
                if rel.startswith(("home/.bloodcode/logs/", "home/.copilot/session-state/<uuid>/")) or "/.git/" in "/" + rel or "/snapshots/" in rel and rel.endswith("/index"):
                    body = b"(not compared)"
                # Of two sessions either can come first, by their ids.
                same = "file %o\n%s" % (st.st_mode & 0o7777, even(body.decode("utf-8", "replace"), root))
                several.setdefault(rel, []).append(same)
                out[rel] = "\n".join(sorted(several[rel]))
            else:
                out[rel] = "other %o" % stat.S_IFMT(st.st_mode)
    return out


def prepare(root, case, runner):
    shutil.rmtree(root, ignore_errors=True)
    for d in ["home", "work", "bin", "tmp"]:
        os.makedirs(os.path.join(root, d))
    for tool in ["bash", "git", "sh", "env", "cat", "sed", "ls", "tar", "head", "sleep", "printf", "echo", "true", "false", "touch", "rm", "mkdir", "grep", "find", "wc", "seq", "sort"]:
        real = shutil.which(tool)
        if real:
            os.symlink(real, os.path.join(root, "bin", tool))
    for n, (name, body) in enumerate(case.files.items()):
        if name == "settings":
            continue
        path = os.path.join(root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(body.replace("ROOT", root) if isinstance(body, str) else json.dumps(body).replace("ROOT", root))
        # No two at the same time, since some of them are listed by it.
        os.utime(path, (1700000000 + 60 * n,) * 2)
    env = {"HOME": root + "/home", "PATH": root + "/bin", "TMPDIR": root + "/tmp", "LANG": "C.UTF-8", "TERM": "xterm", "USER": "you"}
    env.update({k: v.replace("ROOT", root) for k, v in case.env.items()})
    if runner:
        with open(root + "/home/.bloodcode/config.json" if os.path.isdir(root + "/home/.bloodcode") else os.makedirs(root + "/home/.bloodcode", 0o700) or root + "/home/.bloodcode/config.json", "w") as f:
            f.write(json.dumps(runner).replace("ROOT", root))
        env["SCRIPTED_KEY"] = "key"
    if case.before:
        case.before(root, env)
    return env


def run_tty(argv, env, cwd, limit):
    """With a terminal at all three ends, 80 by 24."""
    import fcntl, struct, termios
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(cwd)
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
        os.execve(argv[0], argv, env)
    out, end = b"", time.time() + limit
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], 0.2)
        if r:
            try:
                some = os.read(fd, 65536)
            except OSError:
                break
            if not some:
                break
            out += some
    else:
        os.kill(pid, signal.SIGKILL)
    _, how = os.waitpid(pid, 0)
    os.close(fd)
    return out.decode("utf-8", "replace"), "", os.waitstatus_to_exitcode(how)


def run_one(program, args, env, cwd, stdin, limit, tty=False, signals=None, reads=None):
    if tty:
        return run_tty([program] + args, env, cwd, limit)
    if signals or reads is not None:
        # A signal once something was said, or a reader that has seen enough after so many bytes.
        p = subprocess.Popen([program] + args, env=env, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        out = ""
        if reads is not None:
            out = p.stdout.read(reads).decode("utf-8", "replace")
            p.stdout.close()
        for wait, sig in signals or []:
            time.sleep(wait)
            if p.poll() is None:
                p.send_signal(sig)
        err = p.stderr.read()
        if reads is None:
            out = p.stdout.read().decode("utf-8", "replace")
        return out, err.decode("utf-8", "replace"), p.wait(limit)
    p = subprocess.Popen([program] + args, env=env, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    try:
        out, err = p.communicate(stdin.encode() if isinstance(stdin, str) else stdin, timeout=limit)
        code = p.returncode
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        out, err = p.communicate()
        code = "too long"
    return out.decode("utf-8", "replace"), err.decode("utf-8", "replace"), code


def run_case(program, case, root, runtime):
    model = Model(case.script) if case.script is not None else None
    runner = None
    if model:
        provider = {"type": "openai", "base_url": model.url, "wire_api": "completions", "api_key_env": "SCRIPTED_KEY"}
        runner = dict({"model": "scripted", "runtime": runtime, "provider": provider}, **case.files.get("settings", {}))
    env = prepare(root, case, runner)
    parts = []
    for args, stdin in case.steps or [(case.args, case.stdin)]:
        args = [a.replace("ROOT", root) for a in args]
        if case.shell:
            out, err, code = run_one("/bin/sh", ["-c", case.shell.replace("ROOT", root).replace("CH", program)], env, os.path.join(root, case.cwd), stdin, case.limit)
        else:
            out, err, code = run_one(program, args, env, os.path.join(root, case.cwd), stdin, case.limit, case.tty, case.signals, case.reads)
        parts.append({"args": args, "out": even(out, root), "err": even(err, root), "code": code})
    # A server that a command started ends, so that nothing is written after this.
    if case.keep:
        subprocess.run([program, "stop"], env=env, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    left = tree(root, root + "/home")
    if model:
        model.close()
        for n, one in enumerate(model.asked):
            left["(request %d to the model)" % (n + 1)] = even(json.dumps(one, indent=1, ensure_ascii=False), root)
    return parts, left


def differ(a, b, name=""):
    """What differs, line by line. Of long ones only what is around it."""
    import difflib
    x, y = a.split("\n"), b.split("\n")
    if len(x) == len(y):
        out = []
        for p, q in zip(x, y):
            if p != q and max(len(p), len(q)) > 200:
                at = max(len(os.path.commonprefix([p, q])) - 60, 0)
                out += ["- .." + p[at:at + 180], "+ .." + q[at:at + 180]]
        if out:
            return "\n".join(["%s from %s on" % (name, "Rust to ours")] + out[:20])
    return "\n".join(list(difflib.unified_diff(a.split("\n"), b.split("\n"), name + " (Rust)", name + " (ours)", lineterm="", n=1))[:40])


# -- The cases -------------------------------------------------------------------------------------

def helps():
    every = [[]] + [[v] for v in VERBS + ALIASES] + [[v, s] for v in SUBS for s in SUBS[v]]
    for path in every:
        for flag in ["--help", "-h"]:
            yield Case("help", path + [flag])
        if path:
            yield Case("help", path[:-1] + ["help", path[-1]])
    yield Case("help", ["help"])
    yield Case("help", ["mcp", "help", "help"])
    for width in [30, 60, 79, 121, 500, 0]:
        for path in [[], ["mcp", "add"], ["sessions", "find"], ["sessions"]]:
            for flag in ["--help", "-h"]:
                yield Case("help of a width", path + [flag], env={"COLUMNS": str(width)})
    for path in [[], ["mcp", "add"], ["sessions"]]:
        for flag in ["--help", "-h"]:
            yield Case("help in a terminal", path + [flag], tty=True)
    for env in [{"NO_COLOR": "1"}, {"CLICOLOR_FORCE": "1"}, {"CLICOLOR": "0"}, {"TERM": "dumb"}]:
        yield Case("help and colors", ["--help"], env=env, tty=True)
        yield Case("help and colors", ["--foo"], env=env)
    for shell in ["bash", "elvish", "fish", "powershell", "zsh"]:
        yield Case("completions", ["completions", shell])


def wrong():
    lines = """--foo|--modle x|-z|--model|--mode foo|--mode|--permissions x|--output xml|--max-turns abc|-p|-p x y|-c -r x|--plan --autopilot|--goal x y|--goal x -p y|--yolo --permissions ask|--plan --mode plan|--autopilot --mode plan|--host a -p x|--connect 1 -p x|--output json|--plan --mode chat|serve --port 99999|serve --port abc|serve --port -1
serve foo|sessions foo|sessions fnd x|mcp add|mcp add x|mcp foo|plugin ad x|plugin add|completions|completions tcsh|completions bsh|intents lay|intents lay x|sessions remove|sessions remove --older 5 x|sessions read x y --all|--yolo --permissions all
review --title|--host a --connect b|doctor x|doctor --foo|models --m|-m x stop|--trust doctor --cd|--version|-V|serve --version|--model=x --model y|--yolo=1|--yolo --yolo|-cx|-mfoo -C|help foo|mcp help foo|--goal x y|sessions remove --older x|help mcp add extra|-w b -c|-n 3|sessions find -n x|mcp on|--ask|-r a -r b
serve --leave --trust=1|-c --yolo=1|-c x --trust=1|mcp add -e A=b --trust=1|--leave serve|--prt serve|--port= serve|sessions -- read|mcp help --help|mcp help -x|help --help|-c=1|--jso|--ver|mcp add --zz|--max-turns 99999999999999999999999|sessions find --trust|--cd nowhere|-C nowhere doctor"""
    for line in lines.replace("\n", "|").split("|"):
        yield Case("wrong", line.split(" "))
        # `serve foo` is a message, and would open the window.
        first, second = (line.split(" ") + [""])[:2]
        if first != "help" and (second[:1] in ("", "-") or first in ("mcp", "plugin", "completions", "intents") or second in SUBS.get(first, []) or first.startswith("-") and second not in VERBS):
            yield Case("wrong in a terminal", line.split(" ") + ["--nope"], tty=True)
    yield Case("wrong", ["--cd", ""])
    yield Case("wrong", ["--output", ""])
    yield Case("wrong", ["--max-turns", ""])
    yield Case("wrong", ["-p", ""])
    yield Case("wrong", ["-p", "-"])
    yield Case("wrong", ["-p", "x", "-r"])
    yield Case("wrong", ["-p", "x", "-r", "nobody"])
    yield Case("wrong", ["-p", "x", "-c"])
    yield Case("wrong", ["--host", "box", "-p", "x"])
    yield Case("wrong", ["--host", "you@box:src", "-p", "x"])
    yield Case("wrong", ["--host", "ssh://you@box:22", "-p", "x"])
    yield Case("wrong", ["--host", ":x"])
    yield Case("wrong", ["--connect", "70000"])
    yield Case("wrong", ["--connect", "7000", "-p", "x"])


def safe(args):
    """Whether a line made at random can be run: nothing is installed, and nothing stays."""
    words = [a for a in args if a]
    return not any(w in words for w in ["setup", "login", "serve", "bridge", "names", "models", "intents", "todo", "doctor"]) or "--nope" in args


def at_random(n, seed):
    r = random.Random(seed)
    for _ in range(n):
        args = []
        for _ in range(r.randint(1, 5)):
            kind = r.random()
            if kind < 0.45:
                args.append(r.choice(OPTIONS))
            elif kind < 0.65:
                v = r.choice(VERBS + ALIASES)
                args.append(v)
                if v in SUBS and r.random() < 0.7:
                    args.append(r.choice(SUBS[v]))
            else:
                args.append(r.choice(WORDS))
        if not safe(args):
            args.insert(r.randint(0, len(args)), "--nope")
        # What stands behind these is taken as it is.
        if "--nope" in args and ("--" in args or "add" in args or "-p" in args or any(a.startswith("-") and args[i + 1:i + 2] == ["--nope"] for i, a in enumerate(args))):
            args = [a for a in args if a not in ("--", "add")]
            args = ["--nope"] + [a for a in args if a != "--nope"]
        yield Case("at random", args, limit=30)


# An MCP server with a few tools, which writes down that it was started.
SERVER = r"""echo x >> "$1"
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

# Every setting, with values that it takes and others that it may not.
SETTINGS = [(k, [v.split() for v in good.split("|")], [v.split() for v in bad.split("|") if v]) for k, good, bad in [
    ("model", "gpt|a b", ""), ("effort", "low|high|xhigh", ""), ("profile", "lean|full|mine", ""), ("profile_rules", "a*: lean|a*: lean, b: full", "x|: lean"),
    ("permissions", "ask|edits|auto|all|never", "yolo|x"), ("mode", "chat|plan|autopilot", "x"), ("allow", "bash(npm test:*)|own/add, bash", "(|bash("), ("ask", "bash(rm:*)", "bash("), ("deny", "bash(rm:*), edit(/etc)", "x y("),
    ("compact", "false|on|no", "maybe|2"), ("compact_at", "60%|400k|5m", "x|0%|101%|60"), ("compact_rules", ">800k: 500k|a*: 60%, b: 5k", "x|a:"), ("compact_keep", "the names of files", ""),
    ("autopilot_turns", "0|7|+3", "x|-1|1.5"), ("goal_turns", "9", "x"), ("most_credits", "50", "a lot"), ("keep_warm", "off", "x"), ("plan_model", "big", ""), ("side_model", "small high", ""), ("judge_model", "small", ""),
    ("notify", "always|off|away", "x"), ("notify_on", "done|question, error", "x|done, x"), ("notify_command", "say done", ""), ("theme", "dark|light|auto", "pink"), ("background", "terminal", "x"), ("colorblind", "true", "x"),
    ("text_size", "110|80", "111|x"), ("details", "some|all", "x"), ("editor_mode", "vim", "emacs"), ("paste_pill", "0|3", "x"), ("show_credits", "false", "x"), ("pair", "yes", "x"), ("keep_steps", "off", "x"), ("status_command", "date +%H", ""),
    ("sandbox", "true", "x"), ("sandbox_network", "false", "x"), ("questions", "false", "x"), ("snapshots", "false", "x"), ("agents", "false", "x"), ("agent_depth", "1|5", "0|6|x"), ("bash_timeout", "5", "x"), ("output_limit", "100", "x"),
    ("tools", "web_fetch|a, b", ""), ("skill_dirs", "~/a, /b", ""), ("plugins", "/a", ""), ("plugins_off", "a", ""), ("skills_off", "a, b", ""), ("machines", "box, me@box", "-x|a b"), ("move_sessions", "true", "x"), ("trusted", "/x", ""),
    ("prompt_file", "ROOT/tmp/prompt", "/none|x"), ("runtime", "ROOT/tmp/run", "/none"), ("provider", "x", "{}"), ("mcp", "false", "x"), ("mcp_off", "a", ""), ("mcp_runs", "shared|session", "often"), ("mcp_listed", "true", "x"), ("mcp_servers", "x", "{}"),
]]

SKILL = "---\nname: %s\ndescription: %s\n---\nDo it.\n"


def commands():
    servers = {"files": {"command": "npx", "args": ["-y", "some-server"]}, "web": {"type": "http", "url": "https://x.example/mcp"}}
    config = "home/.bloodcode/config.json"
    yield Case("config", ["config"])
    for key in ["model", "nothing", "permissions", "mcp_servers", ""]:
        yield Case("config", ["config", key])
    for line in ["model gpt", "model a b", "permissions edits", "permissions nope", "autopilot_turns 7", "autopilot_turns x", "sandbox true", "sandbox maybe", "compact_at 60%", "compact_at x", "machines a, b", "nope 1", "model default", "notify_on done", "notify_on x", "mcp false", "provider {\"base_url\":\"http://x\"}", "allow bash(npm test:*)", "allow (", "skills_off a, b", "theme dark", "theme pink", "mcp_runs shared", "mcp_runs often", "mcp_listed true", "mcp_listed x", "text_size 120%", "text_size 7", "text_size x"]:
        yield Case("config", ["config"] + line.split(" "), steps=[(["config"] + line.split(" "), ""), (["config", line.split(" ")[0]], ""), (["config"], "")])
        yield Case("config with some", ["config"] + line.split(" "), files={config: {"model": "old", "mcp_servers": servers, "unknown": 1}})
    for key, good, bad in SETTINGS:
        tries = [(["config", key] + v, "") for v in good + bad + [["default"]]]
        steps = [s for t in tries for s in (t, (["config", key], ""))]
        yield Case("every setting", [key], files={"tmp/prompt": "Be brief.", "tmp/run": ""}, steps=steps + [(["config"], "")])
        for body in [5, "x", True, ["x"], {"x": 1}, None, -1, 1.5, "", [], [5]]:
            yield Case("every setting in the file", [key], files={config: {key: body}}, steps=[(["config", key], ""), (["sessions"], "")])
    yield Case("config of an agent", ["config", "mcp", "true"], env={"BLOODCODE_SENDS": "ROOT/tmp/sends"})
    for body in ["{", "[]", "", "{\"model\": 5}", "{\"model\": \"x\", \"mode\": \"nope\"}", "{\"permissions\": \"yes\"}", "{\"allow\": [\"(\"]}", "{\"nope\": 1, \"autopilot_turns\": -1}"]:
        for args in [["config"], ["sessions"], ["doctor"], ["mcp"], ["prompt"]]:
            yield Case("settings that are wrong", args, files={config: body})
    for args in [["sessions"], ["sessions", "--all"], ["sessions", "find"], ["sessions", "find", "x"], ["sessions", "find", "after:x"], ["sessions", "find", "after:2020-01-01", "-n", "2"], ["sessions", "read", "x"], ["sessions", "remove", "x"], ["sessions", "remove", "--older", "3"], ["sessions", "archive", "x"], ["stop"], ["skills"], ["plugin"], ["plugins", "list"], ["mcp"], ["mcp", "list"], ["mcp", "list", "x"], ["prompt"], ["prompt", "--profile", "lean"], ["prompt", "--profile", "nope"], ["profiles"], ["profiles", "full"], ["profiles", "lean"], ["profiles", "nope"], ["profile", "side"], ["review"], ["doctor"], ["plugin", "update"], ["plugin", "update", "x"], ["plugin", "remove", "x"], ["plugin", "on", "x"], ["skills", "on", "x"], ["skills", "remove", "x"], ["skills", "update", "x"], ["mcp", "import"], ["mcp", "remove", "x"], ["mcp", "on", "all"], ["mcp", "off", "all"], ["mcp", "on", "x"], ["mcp", "off", "x"], ["intents", "lay", "-"], ["sessions", "find", "--trust"], ["--trust", "prompt"], ["mcp", "--trust"], ["config", "--trust"]]:
        yield Case("in an empty home", args)
        yield Case("in a terminal", args, tty=True)
    adds = [["a", "npx", "-y", "s", "--root", "/"], ["a", "https://x.example"], ["a", "-e", "A=b", "-e", "C = d", "run"], ["a", "-e", "bad", "run"], ["a", "-H", "K: v", "http://x"], ["a", "-H", "K: v", "run"], ["a", "-e", "A=b", "http://x"], ["a", "-H", "nope", "http://x"], ["files", "run"], ["a b", "é"], ["a", "http://x", "y"]]
    for add in adds:
        yield Case("mcp add", ["mcp", "add"] + add, files={config: {"mcp_servers": servers}}, steps=[(["mcp", "add"] + add, ""), (["mcp"], "")])
    yield Case("mcp add", [], steps=[(s.split(" "), "") for s in ["mcp off all", "mcp add a run", "mcp", "mcp off a", "mcp add b run", "mcp on all", "mcp", "mcp on a", "mcp off zzz", "mcp", "mcp remove a", "mcp remove b", "mcp", "config"]])
    yield Case("mcp import", [], files={config: {"mcp_servers": servers}, "home/.claude.json": {"mcpServers": {"files": {"command": "x"}, "new": {"command": "y"}}}, "home/.copilot/mcp-config.json": {"mcpServers": {"two": {"url": "http://z"}, "new": {"command": "z"}}}}, steps=[(["mcp", "import"], ""), (["mcp"], ""), (["mcp", "import"], "")])
    yield Case("mcp import", ["mcp", "import"], files={"home/.claude.json": "{"})
    # How each runs and what it is for, and what no server can have.
    for one in [{"command": "x", "runs": "shared", "description": "For all"}, {"command": "x", "runs": "often"}, {"command": "x", "runs": 5}, {"command": "x", "description": ["a"]}, {"url": "http://x", "runs": "shared"}]:
        for args in [["mcp", "list"], ["prompt"], ["doctor"]]:
            yield Case("how a server runs", args, files={config: {"mcp_servers": dict(servers, own=one), "mcp_runs": "session"}})
    # Folders whose names begin as that of the home does.
    for name in ["home-too", "home.too", "home", "home..", "home_x", "a/home"]:
        yield Case("doctor beside the home", ["doctor", "-C", "ROOT/" + name], files={name + "/x": ""})
    logs = {"home/.bloodcode/logs/server.log": "".join("line %d of ROOT/home\n" % i for i in range(20)) + "x" * 400 + " ghp_0123456789abcdefghijABCDEFGHIJ012345\n", "home/.bloodcode/logs/runtime.log": "Bearer abc.def token=5 https://u:p@h/x\n\n\n"}
    yield Case("doctor and the logs", ["doctor"], files=logs)
    others = {"tmp/claude/.claude.json": {"mcpServers": {"theirs": {"command": "x"}}}, "tmp/claude/skills/his/SKILL.md": SKILL % ("his", "His own"), "tmp/copilot/mcp-config.json": {"mcpServers": {"cop": {"command": "y"}}}, "tmp/copilot/skills/hers/SKILL.md": SKILL % ("hers", "Hers")}
    for env in [{}, {"CLAUDE_CONFIG_DIR": "ROOT/tmp/claude"}, {"COPILOT_HOME": "ROOT/tmp/copilot"}, {"CLAUDE_CONFIG_DIR": "ROOT/tmp/claude", "COPILOT_HOME": "ROOT/tmp/copilot"}]:
        yield Case("the folders of others", ["mcp", "import"], files=others, env=env, steps=[(["mcp", "import"], ""), (["mcp"], ""), (["skills"], ""), (["sessions", "--all"], "")])
    plug = {"tmp/shop/.claude-plugin/plugin.json": {"name": "shop", "version": "1.2", "description": "Sells"}, "tmp/shop/skills/sell/SKILL.md": SKILL % ("sell", "Sell things"), "tmp/shop/commands/buy.md": "Buy it", "tmp/shop/hooks/hooks.json": {"hooks": {}}, "tmp/one/skills/knit/SKILL.md": SKILL % ("knit", "Knit a hat"), "tmp/bare/SKILL.md": SKILL % ("bare", "One alone"), "tmp/nothing/x": "x"}
    yield Case("plugins", [], files=plug, steps=[(s.split(" "), "") for s in ["plugin add ROOT/tmp/shop", "plugin", "skills", "plugin add ROOT/tmp/shop", "plugin off shop", "plugin", "skills", "plugin remove shop", "plugin", "plugin on shop", "config plugins_off"]])
    yield Case("plugins", [], files=plug, steps=[(s.split(" "), "") for s in ["skills add ROOT/tmp/one", "skills", "skills off knit", "skills", "skills on knit", "skills remove knit", "skills", "skills add ROOT/tmp/shop", "skills remove sell", "skills update sell", "plugin update", "plugin update shop", "plugin add ROOT/tmp/nothing", "plugin add ROOT/tmp/nowhere", "plugin add ROOT/tmp/bare", "skills"]])
    project = {"work/.claude/skills/own/SKILL.md": SKILL % ("own", "Of the project"), "work/AGENTS.md": "Be kind.\n", "work/.mcp.json": {"mcpServers": {"proj": {"command": "p", "args": ["q"]}}}, "home/.claude/skills/mine/SKILL.md": SKILL % ("mine", "Of the user"), "work/.bloodcode/profiles/x.md": "---\nname: x\ndescription: An X\ntools: [read]\n---\nBe X. {context}\n"}
    for args in [["skills"], ["mcp"], ["prompt"], ["profiles"], ["profiles", "x"], ["doctor"], ["plugin"], ["skills", "off", "mine"], ["skills", "off", "own"], ["skills", "remove", "mine"], ["skills", "remove", "lay-out"], ["skills", "update", "mine"], ["prompt", "--profile", "x"]]:
        yield Case("a project", args, files=project)
        yield Case("a project that is trusted", args + ["--trust"], files=project)
    def repo(root, env):
        git = lambda *a: subprocess.run(["git", *a], cwd=root + "/work", env=dict(env, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_DATE="2020-01-01T00:00:00Z", GIT_COMMITTER_DATE="2020-01-01T00:00:00Z"), check=True, stdout=subprocess.DEVNULL)
        git("init", "-q", "-b", "main"), git("config", "user.name", "you"), git("config", "user.email", "you@example.com")
        open(root + "/work/a", "w").write("one\n")
        git("add", "."), git("commit", "-qm", "One")
        open(root + "/work/a", "w").write("two\n")
        os.makedirs(root + "/tmp/sends")
    agent = {"BLOODCODE_SENDS": "ROOT/tmp/sends"}
    yield Case("a worktree", [], before=repo, steps=[(["-w", "side", "-p", ""], ""), (["-w", "side", "x"], ""), (["-w", "bad..name", "x"], ""), (["--worktree", "main", "x"], "")])
    yield Case("a worktree without a repository", ["-w", "side", "x"])
    for args, text in [(["review"], ""), (["review", "--title", "T", "--body", "B"], ""), (["review", "--title", "T", "--body", "-"], "From a pipe\n"), (["review", "--base", "nope"], ""), (["review", "--base", "main", "--title", "x"], ""), (["review", "--body", "--title"], "")]:
        yield Case("a review", args, stdin=text, before=repo, env=agent)
        yield Case("a review without a session", args, stdin=text, before=repo)
    lay = json.dumps({"title": "Goal", "todo": [{"title": "One"}, {"title": "Two", "todo": [{"title": "Three"}]}]})
    for text in ["", "x", "- One\n- Two\n  - Three\n", lay, "# Goal\n\n- [ ] One\n"]:
        yield Case("laying out", ["intents", "lay", "-"], stdin=text, before=repo, env=agent, limit=40)
    yield Case("putting away", ["sessions", "archive", "a", "b"], before=repo, env=agent)
    foreign = {"home/.copilot/session-state/11111111-2222-4333-8444-555555555555/workspace.yaml": "id: 11111111-2222-4333-8444-555555555555\ncwd: ROOT/work\nsummary: A talk\n", "home/.copilot/session-state/11111111-2222-4333-8444-555555555555/events.jsonl": "\n".join(json.dumps(e) for e in [{"type": "session.start", "data": {"sessionId": "11111111-2222-4333-8444-555555555555", "version": 1, "producer": "copilot-agent", "copilotVersion": "1.0", "startTime": "2025-01-01T00:00:00.000Z"}, "id": "a", "timestamp": "2025-01-01T00:00:00.000Z", "parentId": None}, {"type": "user.message", "data": {"content": "Where is the cart?"}, "id": "b", "timestamp": "2025-01-01T00:00:01.000Z", "parentId": "a"}, {"type": "assistant.message", "data": {"messageId": "m", "content": "In cart.rs."}, "id": "c", "timestamp": "2025-01-01T00:00:02.000Z", "parentId": "b"}]) + "\n"}
    own = {}
    for i, (title, cwd) in enumerate([("The cart", "work"), ("Cart again", "work"), ("Elsewhere", "home"), ("", "work")]):
        id = "%08x-0000-4000-8000-00000000000%d" % (0xabc00000 + i, i)
        own["home/.bloodcode/sessions/%s/session.json" % id] = {"cwd": "ROOT/" + cwd, "title": title, "model": "m", "used": 1600000000000 + i * 86400000, "created": 1600000000000}
        own["home/.bloodcode/sessions/%s/transcript.jsonl" % id] = ""
    own["home/.bloodcode/sessions/deadbeef-0000-4000-8000-000000000009/session.json"] = "{"
    for files in [own, foreign, dict(own, **foreign)]:
        for args in [["sessions"], ["sessions", "--all"], ["sessions", "find"], ["sessions", "find", "cart"], ["sessions", "find", "cart", "after:2021-01-01"], ["sessions", "find", "title:cart"], ["sessions", "find", "in:work", "-n", "1"], ["sessions", "find", "\"the cart\""], ["sessions", "read", "abc0"], ["sessions", "read", "abc00000"], ["sessions", "read", "The cart"], ["sessions", "read", "1111"], ["sessions", "read", "1111", "cart"], ["sessions", "read", "1111#1"], ["sessions", "read", "1111", "--all"], ["sessions", "remove", "abc"], ["sessions", "remove", "abc00000"], ["sessions", "remove", "--older", "9999999"], ["-p", "x", "-r", "abc"], ["-r", "abc00000"], ["-c"], ["doctor"]]:
            yield Case("sessions", args, files=files)
        yield Case("sessions for an agent", ["sessions", "find", "cart"], files=files, env={"BLOODCODE_SESSION": "abc00000-0000-4000-8000-000000000000"})


def pipes():
    yield Case("the window without a terminal", [])
    yield Case("the window without a terminal", ["fix", "it"])
    yield Case("a setting that nobody reads", ["config"], tty=False)


def servers():
    """What starts a server or asks one."""
    yield Case("a server", [], keep=True, steps=[(["intents"], ""), (["intents", "--json"], ""), (["todo"], ""), (["doctor"], ""), (["sessions"], ""), (["stop"], ""), (["stop"], "")])


def builds():
    """A front end of another build has the server replaced, and one of the same doesn't."""
    pid = "/usr/bin/pgrep -f '^CH serve'"
    for name, between in {"the same": "", "another": "/bin/cp CH CH.new; printf x >> CH.new; /bin/mv CH.new CH"}.items():
        yield Case("the build", [name], keep=True, shell="CH intents; a=$(%s); %s\nCH intents; b=$(%s); [ -n \"$a\" ] && [ \"$a\" = \"$b\" ] && echo it stays || echo another one" % (pid, between, pid))


def account():
    """A sign-in and what fetches the runtime, with programs that stand in for all that needs the network."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "account.py")) as f:
        runtime = "#!%s\n%s" % (sys.executable, f.read().split("\n", 1)[1])
    files = {"home/.bloodcode/config.json": {"runtime": "ROOT/tmp/copilot-runtime", "snapshots": False}, "tmp/copilot-runtime": runtime}

    def runs(root, env):
        for at in ["tmp/copilot-runtime", "bin/npm", "bin/curl"]:
            if os.path.exists(os.path.join(root, at)):
                os.chmod(os.path.join(root, at), 0o755)

    each = [(["doctor"], ""), (["models"], ""), (["login"], "n\n"), (["login"], "y\n"), (["models"], ""), (["login"], "n\n"), (["login"], ""), (["login"], "yes\ny\n"), (["doctor"], "")]
    for how in ["", "page", "plain", "no"]:
        for env in [{}, {"GH_TOKEN": "ghp_yes"}, {"GITHUB_TOKEN": "ghp_no"}, {"COPILOT_GITHUB_TOKEN": "ghp_yes", "GH_TOKEN": "ghp_no"}, {"GH_TOKEN": "ghp_no", "GITHUB_TOKEN": "ghp_yes"}, {"COPILOT_GITHUB_TOKEN": "ghp_no"}]:
            if how == "" or not env:
                yield Case("a sign-in", [how, *env], files=dict(files, **{"home/.copilot/sign-in": how}), env=env, before=runs, steps=each)
    for why in ["(401) Unauthorized", "error sending request for url (https://api.github.com/user)"]:
        yield Case("a sign-in", [why], files=dict(files, **{"home/.copilot/why": why}), before=runs, steps=[(["doctor"], ""), (["models"], "")])
    places = {"npm": "ROOT/home/.bloodcode/runtime/node_modules/@microsoft/copilot-sdk-linux-x64/prebuilds/linux-x64"}
    puts = '#!/bin/sh\necho "npm $*"\nmkdir -p %(npm)s && cat ROOT/tmp/copilot-runtime > %(npm)s/copilot-runtime && chmod +x %(npm)s/copilot-runtime\n' % places
    fetches = '#!/bin/sh\necho "curl $*" >&2\nfor a; do [ "$last" = --output ] && echo x > "$a"; last=$a; done\n'
    provider = {"home/.bloodcode/config.json": {"provider": {"base_url": "http://x"}}}
    for name, made in {"npm": {"bin/npm": puts}, "npm that fails": {"bin/npm": "#!/bin/sh\necho no >&2; exit 1\n", "bin/curl": fetches}, "npm that does nothing": {"bin/npm": "#!/bin/sh\n"}, "nothing": {}, "curl": {"bin/curl": fetches}, "no network": {"bin/curl": "#!/bin/sh\nexit 6\n"}, "a refusal": {"bin/curl": "#!/bin/sh\nexit 22\n"}}.items():
        for more in [{"home/.copilot/x": ""}, {"home/.copilot/signed-in": ""}, provider]:
            yield Case("setup", ["setup", name], files=dict({"tmp/copilot-runtime": runtime}, **made, **more), before=runs, steps=[(["setup"], ""), (["doctor"], "")])
    yield Case("setup for a proxy", ["setup"], files={"bin/curl": '#!/bin/sh\nenv | grep -i proxy >&2; exit 6\n'}, before=runs, env={"HTTPS_PROXY": "http://p:1", "ALL_PROXY": "http://q:2"})


def bridged():
    """What stands at the far end of `--host`: it joins its input and output to the server."""
    call = lambda n, method, **params: json.dumps({"jsonrpc": "2.0", "id": n, "method": method, "params": params}) + "\n"
    lines = call(1, "settings.get") + call(2, "nothing.there") + call(3, "sessions.list") + "no json\n"
    yield Case("bridge", ["bridge"], keep=True, shell="{ cat ROOT/tmp/in; sleep 3; } | CH bridge", files={"tmp/in": lines})
    yield Case("bridge", ["bridge"], shell="CH bridge < /dev/null", files={"home/.bloodcode/config.json": "{"})


def by_settings():
    """A task for each setting that a task goes by, with the real runtime."""
    touch, long = bash("touch made; echo x"), bash("seq 1 3000")
    done = say("Done.")
    agent = say("", ("agent", {"task": "Look around"}))
    skill = {"tmp/more/knit/SKILL.md": SKILL % ("knit", "Knit a hat"), "home/.bloodcode/skills/own/SKILL.md": SKILL % ("own", "Mine")}
    plug = {"tmp/shop/.claude-plugin/plugin.json": {"name": "shop"}, "tmp/shop/skills/sell/SKILL.md": SKILL % ("sell", "Sell things")}
    serves = {"own": {"command": "sh", "args": ["ROOT/tmp/server", "ROOT/tmp/own"]}}
    asks = lambda **args: say("", ("mcp", args), after=1)
    looks = [asks(), asks(server="own", tool="add", args={"a": 1}), done]
    a_lot = [bash("seq 1 6000"), say("One."), say("Two."), say("It was about a walrus."), say("Three."), say("Four.")]
    again = [(["-p", "first"], ""), (["-c", "-p", "second"], ""), (["-c", "-p", "third"], "")]
    tool = {"home/.bloodcode/tools/env.json": {"description": "Its variables", "command": "env | grep '^BLOODCODE_\\|^arg_' | sort", "parameters": {"properties": {"to": {"type": "string"}}}}}
    for settings, files, script, *how in [
        ({"model": "other"}, {}, [done]), ({"model": "other:long"}, {}, [done]), ({"effort": "high"}, {}, [done]), ({"profile": "lean"}, {}, [done]), ({"profile": "none"}, {}, [done]),
        ({"profile_rules": ["scr*: lean"]}, {}, [done]), ({"profile_rules": ["x*: lean", "*: full"]}, {}, [done]),
        ({"permissions": "auto", "judge_model": "judge"}, {}, [bash("sh -c 'touch made'"), say("ALLOW"), done]), ({"permissions": "auto"}, {}, [bash("sh -c 'touch made'"), say("ASK: why"), done]),
        *[({"permissions": m, "profile": "lean"}, {}, [touch, say("", ("write", {"path": "b", "content": "b"})), done, done, done]) for m in ["ask", "edits", "auto", "all", "never"]],
        ({"mode": "plan"}, {}, [touch, say("The plan."), done]), ({"mode": "autopilot", "permissions": "all"}, {}, [touch, say("Half."), say("More."), done, done, done, done, done]),
        ({"mode": "plan", "plan_model": "planner"}, {}, [say("The plan."), done]), ({"mode": "autopilot", "autopilot_turns": 2}, {}, [say("%d." % n) for n in range(9)]), ({"mode": "autopilot", "autopilot_turns": 0}, {}, [say("%d." % n) for n in range(7)] + [say("DONE")]), ({"mode": "autopilot"}, {}, [say("One."), say("BLOCKED: a key")]),
        ({"goal_turns": 2}, {}, [say("%d." % n) for n in range(9)], [(["-p", "/goal ship it"], "")]), ({"most_credits": 1, "permissions": "all"}, {}, [say("", ("bash", {"command": "sleep 1"}), cost=1500), bash("ls"), done, done]),
        ({"allow": ["bash(touch:*)", "bash(echo:*)"]}, {}, [touch, done]), ({"permissions": "all", "ask": ["bash(touch:*)"]}, {}, [touch, done]), ({"permissions": "all", "deny": ["bash(touch:*)"]}, {}, [touch, done]), ({"permissions": "all", "deny": ["bash"]}, {}, [done]),
        ({"compact": False, "compact_at": "10k", "permissions": "all"}, {}, a_lot, again), ({"compact_at": "10k", "permissions": "all"}, {}, a_lot, again), ({"compact_rules": ["scr*: 10k"], "compact_at": "90%", "permissions": "all"}, {}, a_lot, again), ({"compact_at": "10k", "compact_keep": "Every walrus.", "permissions": "all"}, {}, a_lot, again),
        ({"sandbox": True, "permissions": "all"}, {}, [touch, done]), ({"questions": False}, {}, [done]), ({"questions": True}, {}, [say("", ("ask", {"questions": [{"question": "Which?", "options": ["a", "b"]}]})), done]),
        *[({"snapshots": on, "profile": "lean", "permissions": "all"}, {}, [say("", ("write", {"path": "b", "content": "b"})), done]) for on in [True, False]],
        ({"agents": False}, {}, [agent, done]), *[({"agent_depth": n, "permissions": "all"}, {}, [agent, agent, done, done, done]) for n in [1, 2]],
        ({"bash_timeout": 1, "permissions": "all"}, {}, [bash("echo begun; sleep 20"), done]), ({"output_limit": 1000, "permissions": "all"}, {}, [long, done]), ({"permissions": "all"}, {}, [long, done]),
        ({"tools": ["web_fetch"]}, {}, [done]), ({"tools": ["nothing_such"]}, {}, [done]), ({"skill_dirs": ["ROOT/tmp/more"]}, skill, [done]), ({"skills_off": ["own", "lay-out"]}, skill, [done]),
        ({"plugins": ["ROOT/tmp/shop"]}, plug, [done]), ({"plugins": ["ROOT/tmp/shop"], "plugins_off": ["shop"]}, plug, [done]), ({"plugins": ["ROOT/tmp/none"]}, plug, [done]),
        *[({"trusted": t}, {"work/AGENTS.md": "Be kind.\n", "work/.bloodcode/config.json": {"deny": ["bash"], "permissions": "all", "model": "of-the-project"}}, [done]) for t in [[], ["ROOT/work"], ["ROOT"]]],
        ({"prompt_file": "ROOT/tmp/prompt"}, {"tmp/prompt": "Be brief."}, [done]), ({"prompt_file": "ROOT/tmp/none"}, {}, [done]), ({"runtime": "ROOT/tmp/none"}, {}, []),
        *[(dict(more, mcp_servers=serves, permissions="all"), {"tmp/server": SERVER}, looks) for more in [{}, {"mcp": False}, {"mcp_off": ["own"]}, {"mcp_runs": "shared"}, {"mcp_runs": "session"}, {"mcp_listed": True}]],
        ({"permissions": "all"}, tool, [say("", ("env", {"to": "x"})), done]), ({"permissions": "all"}, {}, [bash("env | grep '^BLOODCODE_' | sort; command -v bloodcode; bloodcode --version"), done]),
        ({"keep_warm": True, "permissions": "all"}, {"home/.bloodcode/cache.toml": '[models."scr*"]\nlasts = "4s"\nbefore = "2s"\n'}, [say("", ("bash", {"command": "sleep 5"}), tokens=9000), done, done, done]),
        ({"keep_warm": False, "permissions": "all"}, {"home/.bloodcode/cache.toml": '[models."scr*"]\nlasts = "4s"\nbefore = "2s"\n'}, [say("", ("bash", {"command": "sleep 5"}), tokens=9000), done]),
        *[({}, {"home/.bloodcode/cache.toml": t}, [done]) for t in ["on = [", "on", "on = tru", "lasts = 5", "lasts = '5m", 'lasts = "soon"', "[models.x\n", "[models.x]\nnope = 1", "most = -1", "most = 01"]],
    ]:
        yield Case("a task by its settings", [json.dumps(settings)], files=dict(files, settings=settings), script=script, steps=how[0] if how else [(["-p", "do it", "--output", "json"], "")])


def tasks():
    """Whole tasks with the real runtime."""
    shape = [bash("echo one; echo two >&2"), say("It is done.", tokens=2000, cost=340)]
    for form in [[], ["--output", "text"], ["--output", "json"], ["--output", "stream"], ["--json"]]:
        yield Case("a task", ["-p", "do it", "--yolo"] + form, script=shape)
        yield Case("a task that needs a yes", ["-p", "do it"] + form, script=[bash("touch made"), say("I can't.")])
        yield Case("a task that fails", ["-p", "do it"] + form, script=[say("no such model", status=400)])
        yield Case("a task with input", ["-p", "sum it up"] + form, stdin="a\nb\n", script=[say("Two lines.")])
        yield Case("a task from input", ["-p", "-"] + form, stdin="what is this", script=[say("A question.")])
        yield Case("a task with nothing to say", ["-p", "do it"] + form, script=[say("")])
        yield Case("a goal", ["-p", "/goal ship it", "--max-turns", "2"] + form, script=[say("Working."), say("Still."), say("More."), say("Yet.")])
    long = "".join("line %d\n" % i for i in range(400))
    yield Case("a task with input", ["-p", "sum it up"], stdin=long, script=[say("Many lines.")])
    yield Case("a task with input", ["-p", "sum it up"], stdin=b"\xff\xfe bytes \n", script=[say("Bytes.")])
    yield Case("a task with options", ["-p", "do it", "--allow", "bash(touch:*)", "--deny", "bash(rm:*)", "--effort", "high", "--plan"], script=[bash("touch made"), say("Done.")])
    yield Case("a task with options", ["-p", "do it", "--permissions", "nope"], script=[])
    yield Case("a task with options", ["-p", "do it", "--profile", "lean", "-m", "other"], script=[bash("ls"), say("Done.")])
    yield Case("a task with options", ["-p", "do it", "--agent", "nobody"], script=[])
    yield Case("a task with options", ["-p", "do it", "--allow", "("], script=[])
    yield Case("a task with options", ["-p", "do it", "--autopilot", "--max-turns", "1", "--yolo"], script=[bash("ls"), say("Half."), say("Done.")])
    yield Case("a task with options", ["-p", "do it", "--add-dir", "../tmp", "-w", "side"], script=[say("Done.")])
    yield Case("a task with a file", ["-p", "look", "--yolo"], files={"work/a.txt": "one\ntwo\n"}, script=[say("", ("read", {"path": "a.txt"})), say("", ("edit", {"path": "a.txt", "old": "one", "new": "1"})), say("", ("write", {"path": "b.txt", "content": "b"})), say("Done.")])
    yield Case("a task with a command that fails", ["-p", "do it", "--yolo"], script=[bash("echo bad; exit 3"), say("It failed.")])
    yield Case("a task with an agent", ["-p", "do it", "--yolo"], script=[say("", ("agent", {"description": "Look", "prompt": "Look around"})), bash("ls"), say("I looked."), say("Done.")])
    asks = lambda after=0, **args: say("", ("mcp", args), after=after)
    for runs in ["on_use", "shared", "session"]:
        has = {"own": {"command": "sh", "args": ["ROOT/tmp/server", "ROOT/tmp/own"], "runs": runs, "description": "Adds"}, "no": {"command": "false"}}
        for more in [[], ["--yolo"], ["--allow", "own/add"], ["--yolo", "--deny", "own"], ["--yolo", "--profile", "lean"]]:
            yield Case("a task with a server", ["-p", "do it"] + more, files={"work/.mcp.json": {"mcpServers": has}, "tmp/server": SERVER}, script=[asks(after=2), asks(server="own"), asks(server="own", tool="add", args={"a": 1}), asks(server="no", tool="x"), asks(server="nobody"), say("Done.")], steps=[(["-p", "do it", "--trust"] + more, "")])
    own = {"home/.bloodcode/skills/%s/SKILL.md" % n: SKILL % (n, n) for n in ["tidy", "ship"]}
    yield Case("a task with skills", ["-p", "/tidy the shop and /ship it, not /nothing"], files=own, script=[say("Done.")])
    yield Case("going on", [], script=[say("One."), say("Two."), say("Three.")], steps=[(["-p", "first"], ""), (["-p", "second", "-c"], ""), (["sessions"], ""), (["-p", "third", "-c", "--output", "json"], ""), (["sessions", "find", "second"], ""), (["sessions", "remove", "--older", "0"], ""), (["sessions"], "")])
    yield Case("models", ["models"], script=[])
    for sig in [signal.SIGINT, signal.SIGTERM, signal.SIGHUP]:
        for form in ["text", "json", "stream"]:
            yield Case("a task that is stopped", ["-p", "do it", "--yolo", "--output", form], script=[bash("echo begun; sleep 30"), say("Done.")], signals=[(4, sig)])
    yield Case("a task that is stopped twice", ["-p", "do it", "--yolo"], script=[bash("trap '' TERM INT; sleep 30"), say("Done.")], signals=[(4, signal.SIGINT), (0.3, signal.SIGINT)])
    yield Case("a task that nobody reads", ["-p", "do it", "--yolo", "--output", "stream"], script=shape, reads=10)
    yield Case("a task that nobody reads", ["-p", "do it", "--yolo"], script=shape, reads=0)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("rust"), p.add_argument("ours")
    p.add_argument("--runtime", default="")
    p.add_argument("--random", type=int, default=300), p.add_argument("--seed", type=int, default=1)
    p.add_argument("-k", default=""), p.add_argument("-v", action="store_true"), p.add_argument("--keep-going", type=int, default=30)
    a = p.parse_args()
    base = tempfile.mkdtemp(prefix="cli-")
    root = os.path.join(base, "r")
    # Both have the same name at the same place, since some of them say where they are.
    prog = os.path.join(base, "p", "bloodcode")
    os.makedirs(os.path.dirname(prog))
    all_cases = itertools.chain(helps(), wrong(), commands(), pipes(), servers(), builds(), account(), bridged(), by_settings() if a.runtime else [], tasks() if a.runtime else [], at_random(a.random, a.seed))
    count, bad, kinds = 0, 0, {}
    for case in all_cases:
        if a.k and a.k not in case.name and a.k not in " ".join(case.args):
            continue
        got = []
        for which in [a.rust, a.ours]:
            shutil.copy2(which, prog)
            got.append(run_case(prog, case, root, a.runtime))
        count += 1
        (rp, rt), (op, ot) = got
        said = []
        for x, y in zip(rp, op):
            for part in ["out", "err"]:
                if x[part] != y[part]:
                    said.append("$ bloodcode %s\n%s" % (" ".join(map(repr, x["args"])), differ(x[part], y[part], part)))
            if x["code"] != y["code"]:
                said.append("$ bloodcode %s\nexit code %s (Rust), %s (ours)" % (" ".join(map(repr, x["args"])), x["code"], y["code"]))
        for name in sorted(set(rt) | set(ot)):
            if rt.get(name) != ot.get(name):
                said.append("%s\n%s" % (name, differ(rt.get(name, "(not there)"), ot.get(name, "(not there)"), name)))
        k = kinds.setdefault(case.name, [0, 0])
        k[0] += 1
        if said:
            bad += 1
            k[1] += 1
            print("--- %s: %s\n%s\n" % (case.name, " ".join(map(repr, case.args)), "\n".join(said)), flush=True)
            if bad >= a.keep_going:
                print("(and so on)")
                break
        elif a.v:
            print("same: %s: %s" % (case.name, " ".join(map(repr, case.args))), flush=True)
    for name, (n, b) in kinds.items():
        print("%5d %s%s" % (n, name, ", %d of them not the same" % b if b else ""))
    print("%d cases, %d not the same" % (count, bad))
    shutil.rmtree(base, ignore_errors=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
