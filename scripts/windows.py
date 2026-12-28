#!/usr/bin/env python3
"""Runs the Rust app's window and ours in two terminals of the same size, gives both the same keys and
mouse, each with a project and a scripted model of its own, and compares what stands in each cell, its
colors, the caret and the title after every step.

    blood build term.alone.main -o build/window
    export BLOODCODE_TEST_RUNTIME=...the Copilot runtime
    scripts/windows.py DEMO RUST build/window [NAME...]

DEMO is the program of that name in the reference's testkit, RUST its `bloodcode`, whose server both
windows talk to. In place of build/window it can be the whole program (`blood build cli.main -o
build/bloodcode`), which then talks to a server of its own. Without names it goes through all of SCENES. A number is the seed of a scene made up by chance. The terminals are tmux's (3.4 was used).
With KEEP=1 a scene goes on after a difference, and with SHOW=1 it prints what each step shows.
"""
import base64, glob, json, os, random, re, shutil, socket, subprocess, sys, tempfile, time

SOCKET = f"windows-{os.getpid()}"
ESC = "\x1b"
UP, DOWN, RIGHT, LEFT = (f"{ESC}[{c}" for c in "ABCD")
HOME, END = f"{ESC}[H", f"{ESC}[F"
PGUP, PGDN, DEL = f"{ESC}[5~", f"{ESC}[6~", f"{ESC}[3~"
ENTER, TAB, BACK, BTAB = "\r", "\t", "\x7f", f"{ESC}[Z"


def ctrl(c):
    return chr(ord(c.lower()) & 31)


def alt(c):
    return ESC + c


def paste(t):
    return f"{ESC}[200~{t}{ESC}[201~"


def mouse(kind, x, y):
    """Columns and rows count from 0. 0 is the left button, 32 a move with it, 64 and 65 the wheel."""
    up = kind == "up"
    n = {"down": 0, "up": 0, "drag": 32, "wheel up": 64, "wheel down": 65}[kind]
    return f"{ESC}[<{n};{x + 1};{y + 1}{'m' if up else 'M'}"


def click(x, y):
    return mouse("down", x, y) + mouse("up", x, y)


class Do:
    """A step that isn't keys."""

    def __init__(self, name, f):
        self.name, self.f = name, f


def size(w, h):
    return Do(f"{w} by {h}", lambda t: t.tmux("resize-window", "-t", t.name, "-x", str(w), "-y", str(h)))


def press_on(text, dx=0, times=1, low=False):
    """Clicks on the place where `text` stands, or with `low` on the last such place."""

    def f(t):
        rows = [r for r, _ in t.rows()]
        for y, r in reversed(list(enumerate(rows))) if low else enumerate(rows):
            if text in r:
                x = r.index(text) + dx
                t.keys(click(x, y) * times)
                return
        raise Missing(f"{t.name}: no {text!r} to click on\n" + "\n".join(rows))

    return Do(f"click on {text!r}", f)


def drag(a, b, dx=0, ex=0):
    """Selects from where `a` stands to where `b` does."""

    def f(t):
        rows = [r for r, _ in t.rows()]
        at = {}
        for y, r in enumerate(rows):
            for w in (a, b):
                if w in r and w not in at:
                    at[w] = (r.index(w), y)
        if a not in at or b not in at:
            raise Missing(f"{t.name}: no {a!r} or {b!r}\n" + "\n".join(rows))
        (x, y), (u, v) = at[a], at[b]
        t.keys(mouse("down", x + dx, y))
        t.keys(mouse("drag", (x + u) // 2, (y + v) // 2))
        t.keys(mouse("drag", u + ex, v))

    return Do(f"select from {a!r} to {b!r}", f)


def told(*args):
    """Runs the program with these arguments beside the window, as in another terminal."""
    return Do("bloodcode " + " ".join(args), lambda t: subprocess.run([t.program, *args], env=t.all, cwd=t.cwd, capture_output=True, stdin=subprocess.DEVNULL))


def config(**k):
    """Changes the settings in their file."""

    def f(t):
        path = os.path.join(t.env["BLOODCODE_HOME"], "config.json")
        with open(path) as was:
            now = json.load(was)
        with open(path, "w") as out:
            json.dump(now | k, out)

    return Do(f"set {', '.join(k)}", f)


def again(t):
    """Goes on with the session that was just left."""
    t.start("-r " + t.last)


class Missing(Exception):
    pass


def until(text, most=60):
    d = Do(f"until {text!r}", lambda t: t.wait_for(text, most))
    return d


def quiet(t):
    was, since = None, time.time()
    end = since + 20
    while time.time() < min(end, since + 1.2):
        now = t.state()
        if now != was:
            was, since = now, time.time()
        time.sleep(0.1)


# Until nothing changes any more, and what came is there for a moment.
QUIET = Do("quiet", quiet)


def gone(text, most=60):
    return Do(f"until {text!r} is gone", lambda t: t.wait_for(text, most, False))


def file(path, text):
    """Writes a file into the project."""

    def f(t):
        os.makedirs(os.path.dirname(os.path.join(t.env["HOME"], path)), exist_ok=True)
        with open(os.path.join(t.env["HOME"], path), "w") as out:
            out.write(text)

    return Do(f"write {path}", f)


SGR = re.compile(r"\x1b\[([0-9;:]*)m|\x1b[()][A-Z0-9]|\x1b\]8;[^\x1b]*\x1b\\|[\x0e\x0f]")


def cells(line, style):
    """The text of a captured line, and the style of each of its letters. `style` goes on from line to
    line."""
    text, styles, at = "", [], 0
    for m in list(SGR.finditer(line)) + [None]:
        piece = line[at : m.start() if m else len(line)]
        text += piece
        styles += [tuple(sorted(style.items()))] * len(piece)
        if m:
            at = m.end()
            if m.group(1) is not None:
                change(style, m.group(1))
    return text, styles


def change(style, codes):
    n = [int(c or 0) for c in re.split("[;:]", codes)] if codes else [0]
    i = 0
    while i < len(n):
        c = n[i]
        if c == 0:
            style.clear()
        elif c in (38, 48, 58):
            wide = 3 if n[i + 1] == 5 else 5
            style[c] = tuple(n[i + 1 : i + wide])
            i += wide - 1
        elif c in (39, 49, 59):
            style.pop(c - 1, None)
        elif 30 <= c <= 37 or 90 <= c <= 97:
            style[38] = (c,)
        elif 40 <= c <= 47 or 100 <= c <= 107:
            style[48] = (c,)
        elif c == 22:
            style.pop(1, None), style.pop(2, None)
        elif 23 <= c <= 29:
            style.pop(c - 20, None)
        else:
            style[c] = True
        i += 1


# What is of one run alone: ids, commits, ports, the time, and how many tokens the name of its folder has.
OWN = [re.compile(r"(?<=localhost:)\d+"), re.compile(r"[\d.]+k?(?=/\d+k\b)"), re.compile(r"^  +[0-9a-f-]{8,}$"), re.compile(r"\b\d+(?= of( *$| *│))"), re.compile(r"\b[\d.]+k?(?= of 128k )"), re.compile(r"(?<=• )[0-9a-f]{7}(?= )"), re.compile(r"(?<=output-)\d+"), re.compile(r"(?<=system prompt  ) *\d+"), re.compile(r"(?<=conversation  ) *\d+(?=  )"), re.compile(r"\b[\d.k]+(?=/\d+k\b)"), re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f-]{22}\b"), re.compile(r"(?<=127\.0\.0\.1:)\d+")]
SESSION = re.compile(r"(?<=bloodcode -r )[0-9a-f]{8}")
CLOCK = re.compile(r"\b\d\d:\d\d(:\d\d)?\b")
SECONDS = re.compile(r"\b\d+(\.\d)?(?= ?(s|ms|min)\b)")


# The folder that is made for a session has a name by chance, which is longer or shorter.
SPACE = re.compile(r"(?<=/spaces/)[a-z]+-[a-z]+")


def without_space(text, styles):
    """The row as if that name had always the same length."""
    m = SPACE.search(text)
    if not m:
        return text, styles
    more = len(m[0]) - 12
    a, b = text[: m.start()] + "a-made-space", text[m.end() :]
    x, y = styles[: m.start()] + [styles[m.start()]] * 12, styles[m.end() : len(text)]
    # What stands at the right of the row stays there.
    gap = b.find("   ")
    if gap >= 0:
        cut = max(-more, 0)
        b, y = b[:gap] + " " * max(more, 0) + b[gap + cut :], y[:gap] + [y[gap]] * max(more, 0) + y[gap + cut :]
    return a + b, x + y


def with_room(text, styles):
    """The row as if the context had always as many digits: what is at its left stands further left then."""
    m = re.search(r"([\d.]+k?)/\d+k\b", text)
    n = 3 - len(m[1]) if m else 0
    gap = text.rfind("  " + " " * n, 0, m.start()) if m else -1
    if n <= 0 or gap < 0:
        return text, styles
    at = m.start()
    return text[:gap] + text[gap + n : at] + "0" * n + text[at:], styles[:gap] + styles[gap + n : at] + [styles[at]] * n + styles[at:]


class Terminal:
    def __init__(self, name, demo, program, w, h, more):
        self.name = name
        self.program = program.split()[-1]
        self.world = subprocess.Popen([demo], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.env = {}
        self.cwd = ""
        for l in self.world.stdout:
            if m := re.match(r"export (\w+)='(.*)'", l):
                self.env[m[1]] = m[2]
            elif l.startswith("cd "):
                self.cwd = l[4:].rstrip("'\n")
            elif not l.strip():
                break
        if not self.cwd:
            raise SystemExit("The demo doesn't run. Is $BLOODCODE_TEST_RUNTIME set?")
        # What is different in every world: the name of its folder.
        self.world_name = os.path.basename(self.env["HOME"])
        e = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "BLOODCODE_TEST_RUNTIME", "TMUX_TMPDIR", "TMPDIR")}
        e |= self.env
        e |= {"PS1": "$ ", "EDITOR": "ed-it", "SHELL": "/bin/sh", "HISTFILE": "", "BASH_SILENCE_DEPRECATION_WARNING": "1"}
        # An editor for the message: it adds a line.
        bin = os.path.join(self.env["HOME"], "bin")
        os.makedirs(bin, exist_ok=True)
        with open(os.path.join(bin, "ed-it"), "w") as f:
            f.write('#!/bin/sh\necho "and a line of the editor" >> "$1"\n')
        # Both under one name and path. Our window alone takes no options, only a session.
        named = os.path.join(bin, "bloodcode")
        if " " in program:
            with open(named, "w") as f:
                f.write(f'#!/bin/sh\n[ "$1" = -r ] && set -- "$(ls "$BLOODCODE_HOME/sessions" | grep "^$2")"\nexec {program} "$@"\n')
        else:
            shutil.copy(program, named)
        for n in ("ed-it", "bloodcode"):
            os.chmod(os.path.join(bin, n), 0o755)
        e["PATH"] = bin + ":" + e["PATH"]
        self.all = e | {"TERM": "xterm-256color", "COLORTERM": "truecolor"} | more
        self.tmux("-f", "/dev/null", "new-session", "-d", "-s", name, "-x", str(w), "-y", str(h), "-c", self.cwd, "env", "-i",
                  *[f"{k}={v}" for k, v in self.all.items()], "bash", "--norc", "--noprofile", "-i")
        self.raw = os.path.join(self.env["HOME"], "raw")
        self.tmux("pipe-pane", "-t", name, f"cat >> {self.raw}")
        self.tmux("set-option", "-t", name, "escape-time", "0")
        self.tmux("set-option", "-t", name, "status", "off")
        self.tmux("resize-window", "-t", name, "-x", str(w), "-y", str(h))

    def tmux(self, *args):
        r = subprocess.run(["tmux", "-L", SOCKET, *args], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f"tmux {args}: {r.stderr}")
        return r.stdout

    def heard(self):
        """The notices and copied texts that it gave the terminal, and what programs beside it were told."""
        with open(self.raw, encoding="utf-8", errors="replace") as f:
            raw = f.read()
        out = [m[0] for m in re.finditer(r"\x1b(?:Ptmux;\x1b)*\]+(?:9|52|99|777);[^\x07\x1b]*", raw)]
        try:
            with open(os.path.join(self.env["HOME"], "heard")) as f:
                out += f.read().split("\n")
        except FileNotFoundError:
            pass
        # Copied text is told in Base64, and may be the id of the session.
        plain = lambda m: "52;c;" + base64.b64decode(m[1]).decode(errors="replace")
        out = [re.sub(r"52;c;([\w+/=]+)$", plain, t) for t in out]
        out = [t.replace(self.world_name, ".tmp......") for t in out]
        for p in OWN:
            out = [p.sub("0", t) for t in out]
        return out

    def start(self, args=""):
        self.keys(f"clear; {self.all['HOME']}/bin/bloodcode {args}{ENTER}")

    def keys(self, s):
        b = s.encode()
        for i in range(0, len(b), 400):
            self.tmux("send-keys", "-t", self.name, "-H", *[f"{c:02x}" for c in b[i : i + 400]])

    def rows(self):
        style, out = {}, []
        for l in self.tmux("capture-pane", "-p", "-e", "-N", "-t", self.name).split("\n")[:-1]:
            text, styles = cells(l, style)
            # Nobody sees whether a cell at the end was ever written.
            while text.endswith(" ") and not styles[len(text) - 1]:
                text = text[:-1]
            for a, b in ((self.world_name, ".tmp......"),):
                text = text.replace(a, b)
            text, styles = with_room(*without_space(text, styles))
            if m := SESSION.search(text):
                self.last = m[0]
            for p in (*OWN, SESSION, CLOCK, SECONDS):
                text = p.sub(lambda m: "0" * len(m[0]), text)
            out.append((text, styles[: len(text)]))
        return out

    def state(self):
        at = self.tmux("display-message", "-p", "-t", self.name, "#{cursor_flag} #{cursor_x} #{cursor_y} #{cursor_shape} #{alternate_on} #{mouse_any_flag} | #{pane_title}").strip().replace(self.world_name, ".tmp......")
        at = re.sub(r"(?<=localhost:)\d+", "0", at)
        # Nobody sees where a caret is that is hidden.
        return "hidden" + re.sub(r"^0 \d+ \d+", "", at) if at.startswith("0 ") else at, self.rows()

    def wait_for(self, text, most, there=True):
        end = time.time() + most
        while time.time() < end:
            if any(text in r for r, _ in self.rows()) == there:
                return
            time.sleep(0.05)
        raise Missing(f"{self.name}: {text!r} {'never came' if there else 'stays'}\n" + "\n".join(r for r, _ in self.rows()))

    def end(self):
        self.tmux("kill-session", "-t", self.name)
        far = os.path.join(self.env["HOME"], "far")
        if os.path.exists(far):
            subprocess.run([os.path.join(far, ".local/bin/bloodcode"), "stop"], env={"HOME": far, "PATH": self.all["PATH"]}, capture_output=True)
        self.world.stdin.close()
        self.world.wait()


def settled(a, b, most=6.0):
    """What both show once that is the same, or once neither changes any more."""
    end = time.time() + most
    still, was = 0, None
    while True:
        now = (a.state(), b.state())
        if now[0] == now[1]:
            # It has to stay so for a moment.
            time.sleep(0.12)
            again = (a.state(), b.state())
            if again[0] == again[1]:
                return again
        still = still + 1 if now == was else 0
        was = now
        if still > 12 or time.time() > end:
            return now
        time.sleep(0.06)


def differs(a, b):
    out = []
    if a[0] != b[0]:
        out.append(f"  caret, modes and title: {a[0]!r}\n                    ours: {b[0]!r}")
    for y in range(max(len(a[1]), len(b[1]))):
        (s, p), (t, q) = (x[1][y] if y < len(x[1]) else ("", []) for x in (a, b))
        if s != t:
            out.append(f"  row {y}: {s.rstrip()!r}\n     ours: {t.rstrip()!r}")
        elif p != q:
            x = next(i for i in range(len(p)) if p[i] != q[i])
            out.append(f"  row {y}, letter {x} ({s[x]!r} in {s.strip()[:60]!r}): {dict(p[x])}\n     ours: {dict(q[x])}")
    return out


# ------------------------------------------------------------ what is done

OFF = [ESC, ESC, ctrl("u")]


def command(line, *more):
    """Types a command, does what is given, and closes all that it opened."""
    return [line, ENTER, *more, ESC, ESC, ctrl("u")]


READY = until("scripted")
ASKS = until("Enter answers")
# A question takes no key before it was in view for a moment.
WAIT = Do("a moment", lambda t: time.sleep(0.7))
TASK = ["Fix the coupon", ENTER, ASKS, WAIT]
DONE = [*TASK, ENTER, until("Change files"), WAIT, ENTER, until("sh test.sh  asks"), WAIT, ENTER, until("overflow"), gone("Esc stops"), QUIET]

SCENES = {
    "start": [READY, "?", "?", "/", ESC, BACK, "@", "ca", TAB, ctrl("u"), "!", "ls", ctrl("u"), BTAB, BTAB, BTAB, ctrl("p"), ctrl("p"), ctrl("p"), ctrl("p")],
    "typing": [
        READY, "one two three", LEFT, LEFT, alt("b"), alt("f"), ctrl("a"), ctrl("e"), ctrl("w"), ctrl("y"), ctrl("_"), HOME, DEL, END, BACK, ctrl("u"), ctrl("y"), f"{ESC}[13;2u", "a second line",
        UP, "x", DOWN, "\\" + ENTER, "a third", ctrl("k"), ctrl("s"), "another", ctrl("s"), ctrl("s"), ctrl("u"), "Größe 日本語 👩‍💻 é", LEFT, LEFT, LEFT, BACK, ctrl("c"), UP, ctrl("c"),
        "word " * 60, UP, UP, HOME, DOWN, ctrl("u"), ctrl("c"),
    ],
    "pasting": [
        READY, paste("one line"), paste("two\nlines"), ctrl("u"), ctrl("c"), "See ", paste("".join(f"line {i} of a log\n" for i in range(60))), " and tell", LEFT, LEFT, TAB, DOWN, PGDN, PGDN, ESC, ctrl("c"),
        paste("/tmp/a\\ shot.png "), paste("/tmp/b.png"), BACK, BACK, ctrl("c"), ctrl("r"), DOWN, UP, "log", ESC, ctrl("c"),
    ],
    "task": [READY, *DONE, TAB, TAB, ENTER, ENTER, BTAB, ENTER, ESC, ctrl("o"), PGUP, PGUP, PGDN, END, ctrl("o"), ctrl("t"), ctrl("t"), press_on("Read src/cart.rs"), press_on("Read src/cart.rs"), ctrl("y"),
             "/diff", ENTER, PGUP, END, "/find coupon", ENTER, ctrl("f"), ctrl("f"), ESC, "/copy", ENTER, ESC, "/undo", ENTER, ESC, "/usage", ENTER, "/context", ENTER, "/links", ENTER, ESC,
             "/rename A coupon", ENTER, "/tasks", ENTER, ESC, "/rewind", ENTER, DOWN, ESC, "/fork", ENTER, ESC, "/session checkpoints", ENTER, ESC, "/export /tmp/x.md", ENTER, "/status", ENTER],
    "no": [READY, *TASK, DOWN, UP, "3", "not that way", ENTER, ASKS, WAIT, TAB, "and more", ESC, TAB, "and this", ENTER, until("sh test.sh  asks"), WAIT, ctrl("c"), "/retry", ENTER, ctrl("u")],
    "stop": [READY, *TASK, ESC, "more", ENTER, ASKS, WAIT, ctrl("d")],
    "question": [READY, "which database", ENTER, until("Postgres"), WAIT, DOWN, DOWN, "My own", UP, ENTER, until("Good, I'll use that.")],
    "questions": [READY, "ask me about the shop", ENTER, until("Where are the orders kept?"), WAIT, DOWN, ENTER, " ", DOWN, " ", ENTER, BTAB, BTAB, TAB, TAB, "Corner shop", ENTER, until("Good, I'll begin")],
    "numbers": [READY, "a number from 1", ENTER, until("Pick a number"), WAIT, DOWN, "4", until("Good, I'll go by that")],
    "help": [READY, *command("/help", PGDN, PGDN, PGUP, "search", BACK)],
    "models": [READY, *command("/model", DOWN, DOWN, RIGHT, "q", BACK), *command("/effort"), *command("/mode", DOWN), *command("/permissions", DOWN, DOWN), "/plan", ENTER, "/autopilot", ENTER, "/mode chat", ENTER, "/yolo", ENTER, "/yolo off", ENTER,
               *command("/allow"), "/allow npm test", ENTER, "/ask rm", ENTER, "/deny curl", ENTER, *command("/permissions")],
    "settings": [READY, "/settings", ENTER, QUIET, *[DOWN] * 6, PGDN, PGDN, HOME, END, "theme", ENTER, DOWN, DOWN, ENTER, ESC, ESC, "/settings theme light", ENTER, "/settings background terminal", ENTER, "/settings colorblind true", ENTER, "/settings background bloodcode", ENTER,
                 "/settings theme dark", ENTER, "/settings colorblind false", ENTER, "/settings details all", ENTER, "/settings goal_turns 7", ENTER, "/settings goal_turns x", ENTER, "/settings nope 1", ENTER, "/settings status_command echo hello", ENTER, until("hello"), "/settings status_command", ENTER, ESC, ESC],
    "lists": [READY, *command("/resume", TAB, RIGHT, RIGHT, DOWN, "x"), *command("/archived"), *command("/skills", DOWN), *command("/agents", DOWN), *command("/profile", DOWN, DOWN), *command("/kinds", DOWN, ENTER, DOWN), *command("/plugins"), *command("/mcp"), *command("/queue"),
              *command("/schedules"), *command("/reviews"), *command("/machine"), *command("/tasks"), *command("/links"), *command("/go"), *command("/session")],
    "commands": [READY, *[k for l in ("/goal", "/goal the tests pass", "/goal off", "/intent", "/intent pin What: it works", "/intent unpin", "/intent clear", "/new", "/cd ~/none", "/cd", "/move", "/rewind", "/retry", "/undo", "/fork", "/diff", "/pr", "/btw", "/compact", "/uncompact",
                          "/context", "/usage", "/status", "/copy", "/find", "/find nothing", "/unread", "/rename", "/export", "/every", "/every 10m look", "/schedules", "/after 1h look", "/add-dir /tmp", "/trust", "/nonsense", "/skills add", "/mcp on x", "/queue", "/inbox", "/session") for k in command(l, *([ASKS, WAIT] if "tests" in l else []))]],
    "tree": [READY, "/intents", ENTER, "?", "?", "a", "Gift cards", ENTER, ESC, ESC, "a", "Under it", TAB, ENTER, ASKS, WAIT, ESC, QUIET, ESC, UP, DOWN, "e", "What: cards\nDone when: they work".replace("\n", f"{ESC}[13;2u"), ENTER, "r", "d", "+", "-", "t", "!", ENTER, "/", "gift", ESC, LEFT, RIGHT, "x", ESC, ESC,
             "/intents", ENTER, "/intents", ESC, "/inbox", ENTER, ESC],
    "laying out": [READY, "/intents Codes", ENTER, "lay out", ENTER, until("everybody, or only"), gone("Ctrl-C stops"), "only customers", ENTER, until("Is that it?"), gone("Ctrl-C stops"), ESC, ESC, "/intents", ENTER, DOWN, ENTER, size(140, 40), size(60, 30), ESC, ESC],
    "side": [READY, "/side", ENTER, until("scripted"), "Why?", ENTER, until("in the last line."), size(140, 36), ctrl("x") + "o", "more", ctrl("x") + "o", ctrl("u"), ctrl("x") + "s", ctrl("u"), ctrl("x") + "o", ESC, "/pair", ENTER, "/pair", ENTER, size(100, 32)],
    "agents": [READY, "look around", ENTER, until("Only src/cart.rs."), gone("Esc stops"), TAB, ENTER, ctrl("o"), ctrl("o"), "/tasks", ENTER, ESC, ESC],
    "at work": [READY, "try the shop out", ENTER, until("asks", 20), WAIT, ENTER, WAIT, "/tasks", ENTER, DOWN, DOWN, ENTER, ESC, ESC, "wait for me", ENTER, "and this too", ENTER, UP, ctrl("u"), alt("m"), ESC, ESC],
    "review": [READY, "/allow all", ENTER, "send me a review", ENTER, until("a test for it", 60), gone("Esc stops"), "/reviews", ENTER, ENTER, PGDN, PGDN, DOWN, END, ESC, "/diff", ENTER, PGUP, "/inbox", ENTER, ENTER, ESC, WAIT, QUIET, ESC, "/intents", ENTER, ESC],
    "keys": [READY, *DONE, f"{ESC}[1;3A", f"{ESC}[1;3A", f"{ESC}[1;3B", f"{ESC}[1;5H", f"{ESC}[1;5F", ctrl("p"), BTAB, alt("p"), DOWN, ESC, ctrl("x") + "g", ESC, ctrl("x") + "l", ctrl("x") + "h", "text", "\n", "and more", f"{ESC}[1;5D", f"{ESC}[1;5C", f"{ESC}[1;3D", f"{ESC}[1;3C", alt(BACK), f"{ESC}[13;5u", QUIET,
             ESC, QUIET, "a word", ctrl("q"), QUIET, ctrl("g"), QUIET, ctrl("c"), ctrl("r"), "word", ENTER, ctrl("c"), "!echo hi", ENTER, until("hi"), QUIET, "!!echo ho", ENTER, QUIET, ctrl("o"), ctrl("o"), "@README.md", TAB, " ", ctrl("u"), "µ", BACK, "π", BACK, ctrl("v"), QUIET, f"{ESC}[I", f"{ESC}[O"],
    "background": [READY, "!sleep 30", ENTER, until("sleep 30"), ctrl("b"), QUIET, "/tasks", ENTER, "x", ESC, ESC],
    "tables": [READY, *DONE, "/new", ENTER, QUIET, "/resume", ENTER, QUIET, LEFT, RIGHT, TAB, TAB, "Fix", ctrl("u"), ctrl("y"), DOWN, ENTER, QUIET, "/resume", ENTER, QUIET, ESC, "/go", ENTER, ESC, "/archive", ENTER, QUIET, "/archived", ENTER, QUIET, ENTER, QUIET, "/delete", ENTER, QUIET, ESC, ESC],
    "tree keys": [READY, "/intents Gift cards", ENTER, QUIET, ESC, QUIET, WAIT, "e", "What: cards", "\n", "Done when: they work", ENTER, "r", "d", "R", "s", QUIET, "s", QUIET, "o", "Be brief", ENTER, "p", "p", "a", "One", ENTER, QUIET, ESC, WAIT, "a", "Two", ENTER, QUIET, ESC, WAIT, f"{ESC}[1;2A", f"{ESC}[1;2C", f"{ESC}[1;2D", f"{ESC}[1;2B", TAB,
                  ENTER, ctrl("x") + "o", ctrl("x") + "o", ESC, WAIT, "i", "u", "y", "n", "c", ctrl("l"), HOME, END, PGUP, PGDN, press_on("Gift cards"), press_on("Gift cards"), QUIET, ESC, WAIT, "/", "two", ENTER, WAIT, "x", WAIT, "x", WAIT, "x", QUIET, ctrl("c")],
    "inbox": [READY, "/intents Say when a code ran out", ENTER, QUIET, ESC, WAIT, "e", "What: Codes that end", "\n", "Done when: an old one takes nothing off", ENTER, "r", WAIT, "p", until("How long should", 40), QUIET, "i", WAIT, "1", QUIET, until("says it's done", 40), QUIET, "i", WAIT, ENTER, QUIET, ESC, WAIT, "y", QUIET, ESC, WAIT, ENTER, QUIET, "o", ESC, ESC],
    "allowing": [READY, *TASK, RIGHT, LEFT, DOWN, RIGHT, RIGHT, ENTER, QUIET, BTAB, QUIET, until("overflow"), gone("Esc stops"), "/permissions", ENTER, ESC],
    "a gone terminal": [READY, "text", Do("the terminal goes", lambda t: (t.keys(ctrl("z")), time.sleep(0.5), t.keys("kill -HUP %1; fg" + ENTER))), QUIET],
    "ended from outside": [READY, *TASK, Do("SIGTERM", lambda t: subprocess.run(["pkill", "-TERM", "-t", t.tmux("display-message", "-p", "-t", t.name, "#{pane_tty}").strip().removeprefix("/dev/"), "-x", "bloodcode|window.*"])), until("To go on with"), QUIET],
    "sizes": [READY, *DONE, size(60, 24), size(40, 16), size(20, 10), size(9, 5), size(3, 2), size(200, 50), size(100, 12), size(100, 32), PGUP, size(70, 32), size(130, 40), END],
    "mouse": [READY, *DONE, *[mouse("wheel up", 5, 5)] * 4, mouse("wheel down", 5, 5), drag("The coupon was", "is fixed in", 0, 9), mouse("up", 40, 12), press_on("coupon", 1, 2), press_on("coupon", 1, 3), press_on("sh test.sh", 2), press_on("sh test.sh", 2),
              WAIT, END, gone("Sent to the terminal", 15), press_on("Asks first"), press_on("scripted"), ESC, ESC, "some words here", press_on("words", 2), "x"],
    "vim": [READY, "/settings editor_mode vim", ENTER, "one two three", ESC, "b", "b", "x", "dw", "u", "0", "D", "u", "yyp", "i", "new", ESC, "gg", "G", "dd", "p", "A", " end", ESC, "ggdG", "iafter", ESC, "ciwbefore", ESC, "r", "X", "o", "below", ESC, "k", "J", "$", "dd", "dd"],
    "aside": [READY, "a message", ctrl("x") + ctrl("e"), until("a line of the editor"), ctrl("c"), ctrl("z"), until("Stopped"), "fg" + ENTER, READY, "still here", ctrl("l"), ctrl("c")],
    "leaving": [READY, *TASK, "1", until("sed -i"), ESC, ESC, gone("Enter answers"), ctrl("c"), ctrl("c"), until("To go on with"), Do("again", again), until("scripted"), ctrl("d"), until("To go on with")],
}


SKILL = "---\nname: %s\ndescription: %s\n---\nDo it.\n"
# What came with 95e387d.
SCENES |= {
    "way back": [READY, "/settings", ENTER, QUIET, "side_model", ENTER, QUIET, ESC, QUIET, ESC, "/settings credit", ENTER, DOWN, ENTER, ESC, ESC, ESC, "/settings zebra", ENTER, "/settings compact", ENTER, ESC, ESC, "/kinds", ENTER, QUIET, DOWN, DOWN, ENTER, "Tools", UP, ESC, QUIET, ESC, QUIET, DOWN, ENTER, DOWN, ENTER, QUIET, DOWN, " ", ENTER, QUIET, ESC, QUIET, ESC, QUIET,
                 ESC, QUIET, "/kinds ask", ENTER, QUIET, ENTER, QUIET, ESC, QUIET, "x", ctrl("u"), "/permissions", ENTER, END, UP, ENTER, QUIET, ESC, ESC, ESC, "/model", ENTER, "zzz", BACK, BACK, BACK, BACK, QUIET, "/skills", ENTER, QUIET, ENTER, QUIET, ESC, ESC, "/machine", ENTER, ESC],
    "around the box": [READY, *DONE, press_on("Asks first", 1, 2, True), press_on("Asks first", 1, 3, True), WAIT, press_on("scripted", 2, 2, True), gone("Sent to the terminal", 15), QUIET, press_on("work", 1, 1, True), ESC, "one two three four five six seven", press_on("three", 2, 2, True), press_on("three", 2, 3, True), QUIET, drag("two", "five", 0, 2), mouse("up", 20, 28), QUIET, "x", ctrl("c"),
                       "/", QUIET, press_on("/help", 1, 2, True), QUIET, ESC, ctrl("u"), "word " * 80, press_on("word word", 1, 2, True), UP, UP, UP, press_on("word", 1, 1, True), ctrl("c"), "/model", ENTER, QUIET, press_on("closes", 1, 2, True), QUIET, ESC, ESC, gone("Sent to the terminal", 15), END, QUIET],
    "marked while it works": [READY, *TASK, press_on("Read src/cart.rs", 1, 1), press_on("Enter answers", 1, 2, True), QUIET, press_on("Yes", 1, 2, True), QUIET, ESC, QUIET],
    "scrolling past": [READY, *DONE, "/compact", ENTER, until("Compaction completed", 60), QUIET, *[mouse("wheel up", 5, 5)] * 12, QUIET, PGUP, PGUP, QUIET, END, press_on("Compaction completed"), press_on("Compaction completed"), QUIET, "/context", ENTER, QUIET, "/usage", ENTER, QUIET, ctrl("d"), until("To go on with"), Do("again", again), until("scripted"), QUIET,
                       *[mouse("wheel up", 5, 5)] * 3, QUIET, *[mouse("wheel up", 5, 5)] * 9, QUIET, PGUP, PGUP, QUIET, "/uncompact", ENTER, QUIET, "/session checkpoints", ENTER, QUIET, ESC],
    "skills": [READY, file("home/skills/tidy/SKILL.md", SKILL % ("tidy", "Puts things in their place")), file("home/skills/ship/SKILL.md", SKILL % ("ship", "Sends a release")), "/new", ENTER, QUIET, "please /ti", TAB, "the shop", QUIET, ctrl("u"), "use /", DOWN, DOWN, UP, ENTER, "and", QUIET, ctrl("u"), "see /usr/bin", ENTER, QUIET, ESC, ESC, "look at @ca and more", *[LEFT] * 9, " ", BACK, TAB,
               ctrl("u"), "with /shi in it", *[LEFT] * 6, " ", BACK, ENTER, QUIET, ctrl("u"), "/tidy the shop", ENTER, QUIET, ESC, QUIET],
    "going on": [READY, *TASK, "/sub", ENTER, QUIET, ctrl("u"), ESC, "/go -", ENTER, QUIET, ctrl("u"), ESC, QUIET, "/sub", ENTER, READY, QUIET, "/go -", ENTER, QUIET, "/go -", ENTER, QUIET, "/fork", ENTER, QUIET, ENTER, QUIET, "/go -", ENTER, QUIET, "/cd src", ENTER, QUIET, "/new", ENTER, QUIET, "/tree", ENTER, QUIET, ESC, "/tasks", ENTER, QUIET],
    "fork at work": [READY, "try the shop out", ENTER, until("asks", 20), WAIT, ENTER, QUIET, "/fork", ENTER, QUIET, DOWN, UP, ENTER, QUIET, "/tasks", ENTER, QUIET, ESC, "/go -", ENTER, QUIET, ESC, ESC],
    "names": [READY, "/rename", ENTER, "/rename The parser", ENTER, QUIET, "/rename", ENTER, " of it", ENTER, QUIET, "/status", ENTER, "/doctor", ENTER, QUIET, WAIT, QUIET, size(130, 32), size(60, 32), size(46, 24), size(30, 20), "/resume", ENTER, QUIET, size(46, 24), size(100, 32), ctrl("y"), QUIET, ESC],
    "servers": [READY, "/mcp", ENTER, told("mcp", "add", "db", os.path.join(os.path.dirname(os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")), "sums")), "/mcp", ENTER, QUIET, "/clear", ENTER, QUIET, "/mcp", ENTER, QUIET, ENTER, QUIET, ESC, QUIET, ESC, "/deny db", ENTER, QUIET, "/allow db/add", ENTER, QUIET, "/permissions", ENTER, END, ENTER, QUIET, DOWN, ENTER, ESC, ESC, ESC, "/context", ENTER, QUIET, "/mcp off db", ENTER, QUIET, "/mcp", ENTER, QUIET, ESC],
    # Only of the whole programs, as the window by itself doesn't ask before it opens.
    "no runtime": [until("[Y/n]"), "n", ENTER, until("isn't here yet"), QUIET, ESC, "hello", ENTER, until("isn't here yet"), DOWN, "x", ctrl("u"), "again", ENTER, until("isn't here yet"), QUIET, ENTER, QUIET, WAIT, QUIET],
}
KIT = [file("src/kit/plugin.json", '{"name": "kit", "version": "1.2", "description": "Tools of the shop"}'), file("src/kit/skills/count/SKILL.md", SKILL % ("count", "Counts the stock")), file("src/kit/commands/deploy.md", "---\ndescription: Sends it out\n---\nDeploy $1 to $2: $ARGUMENTS.\n"),
       file("src/kit/agents/clerk.md", "---\nname: clerk\ndescription: Knows the stock\n---\nSay what is there.\n")]
# Every slash command with what can stand behind it, against the real server.
SCENES |= {
    "going there": [READY, "/plan plan the change", ENTER, until("The plan is ready"), QUIET, UP, DOWN, DOWN, DOWN, ENTER, QUIET, "/plan", ENTER, QUIET, "/autopilot", ENTER, QUIET, "/mode chat", ENTER, "/goal", ENTER, QUIET, "/goal the tests pass", ENTER, until("goal paused"), QUIET, "/goal", ENTER, QUIET, "/goal resume", ENTER, QUIET, ESC, QUIET, "/goal off", ENTER, QUIET, "/retry", ENTER, QUIET, ESC, QUIET, ESC, ESC, ctrl("u"),
                    "/btw Why did it do that?", ENTER, QUIET, WAIT, QUIET, ESC, QUIET, "@side Which places use it?", ENTER, QUIET, WAIT, QUIET, ESC, QUIET, "@ask Is it so?", ENTER, QUIET, WAIT, QUIET, ESC, QUIET, "@nobody hm", QUIET, ctrl("u")],
    "prompts": [READY, "/init", ENTER, until("Enter answers"), WAIT, ESC, QUIET, ctrl("u"), "/review the cart", ENTER, QUIET, WAIT, ESC, QUIET, ctrl("u"), "/send-review", ENTER, QUIET, WAIT, ESC, QUIET, ctrl("u"), "/lay-out", ENTER, QUIET, WAIT, ESC, QUIET, ctrl("u"), "/search-sessions coupon", ENTER, QUIET, WAIT, ESC, QUIET, ctrl("u"), "/app", ENTER, QUIET, "/app look", ENTER, QUIET, ESC],
    "compacting": [READY, *DONE, "look around", ENTER, until("Only src/cart.rs."), gone("Esc stops"), QUIET, "/compact with It is so.", ENTER, QUIET, "/uncompact", ENTER, QUIET, "/compact show", ENTER, QUIET, WAIT, QUIET, ctrl("u"), "/compact part", ENTER, QUIET, ENTER, QUIET, ENTER, QUIET, WAIT, QUIET, ESC, ESC, "/session checkpoints", ENTER, QUIET, ENTER, QUIET, "/session checkpoints 1", ENTER, QUIET, "/session checkpoints 9", ENTER, QUIET,
                   "/uncompact", ENTER, QUIET, "/uncompact", ENTER, QUIET, "/context", ENTER, QUIET, "/usage", ENTER, QUIET],
    "copying": [READY, *DONE, "/copy", ENTER, QUIET, "/copy code", ENTER, QUIET, "/copy output", ENTER, QUIET, "/copy command", ENTER, QUIET, "/copy id", ENTER, QUIET, "/copy 2", ENTER, QUIET, "/copy 9", ENTER, QUIET, "/copy what", ENTER, QUIET, "/export", ENTER, QUIET, "/export out.md", ENTER, QUIET, "/export /none/x.md", ENTER, QUIET, "/diff", ENTER, QUIET, "/undo", ENTER, QUIET, ENTER, QUIET, "/undo", ENTER, QUIET, ESC,
                "/rewind", ENTER, QUIET, ENTER, QUIET, DOWN, ENTER, QUIET, ctrl("u"), "/rewind", ENTER, QUIET, ESC, ESC],
    "pull request": [READY, "/pr", ENTER, QUIET, ESC, "/pr look", ENTER, QUIET, "/pr nothing", ENTER, QUIET, "/pr acme/shop#142", ENTER, QUIET, WAIT, QUIET, "/pr", ENTER, QUIET, ESC, QUIET, "/pr look", ENTER, QUIET, "/pr update", ENTER, QUIET, "/pr diff", ENTER, QUIET, ESC, QUIET, "is this change safe", ENTER, QUIET, WAIT, gone("Esc stops"), QUIET, "/pr comment It is safe", ENTER, QUIET, "/pr post", ENTER, QUIET, ESC, ESC, "/pull", ENTER, QUIET, ESC, ESC],
    "plugins": [READY, "/plugins", ENTER, QUIET, "/plugins add ~/src/kit", ENTER, QUIET, WAIT, QUIET, "/plugins", ENTER, QUIET, ENTER, QUIET, DOWN, ESC, QUIET, ESC, "/plugins off kit", ENTER, QUIET, "/plugins on kit", ENTER, QUIET, "/plugins reload", ENTER, QUIET, "/kit", QUIET, ESC, ctrl("u"), "/kit:count now", ENTER, QUIET, WAIT, ESC, QUIET, ctrl("u"), "/kit:deploy shop box", ENTER, QUIET, WAIT, ESC, QUIET, ctrl("u"), "/reload-plugins", ENTER, QUIET, "/reload-skills", ENTER, QUIET,
                "/skills", ENTER, QUIET, "count", ENTER, QUIET, ESC, QUIET, ESC, ESC, "/skills off kit:count", ENTER, QUIET, "/skills on kit:count", ENTER, QUIET, "/skills add ~/src/kit/skills/count", ENTER, QUIET, "/skills update", ENTER, QUIET, "/plugins update", ENTER, QUIET, "/plugins update kit", ENTER, QUIET, "/plugins remove kit", ENTER, QUIET, "/plugins", ENTER, QUIET, ESC, ESC, "/agents", ENTER, QUIET, "/agents tester", ENTER, QUIET, "/agents nobody", ENTER, QUIET],
    "kinds": [READY, "/kinds", ENTER, QUIET, *[DOWN] * 4, ENTER, QUIET, ESC, ESC, "/kinds add clerk of ask", ENTER, QUIET, DOWN, ENTER, QUIET, "read", ESC, QUIET, ESC, ESC, "/kinds clerk model scripted", ENTER, QUIET, ESC, ESC, "/kinds clerk effort high", ENTER, QUIET, ESC, ESC, "/kinds clerk tools read, bash", ENTER, QUIET, ESC, ESC, "/kinds clerk offered both", ENTER, QUIET, ESC, ESC, "/kinds clerk for gpt-5*", ENTER, QUIET, ESC, ESC, "/kinds", ENTER, QUIET, ESC, ESC,
              "/kinds clerk model default", ENTER, QUIET, "See all", ESC, ESC, ESC, "/kinds clerk what x", ENTER, QUIET, ESC, ESC, "@clerk", QUIET, ctrl("u"), "@clerk why?", ENTER, QUIET, WAIT, QUIET, ESC, QUIET, "/kinds remove clerk", ENTER, QUIET, ESC, ESC, "/kinds remove ask", ENTER, QUIET, ESC, ESC, "/kinds nobody", ENTER, QUIET, "/kinds clerk prompt", ENTER, QUIET, ESC, ESC],
    "rules": [READY, "/allow project npm test", ENTER, QUIET, "/allow everywhere make", ENTER, QUIET, "/allow tool db", ENTER, QUIET, "/allow project edits", ENTER, QUIET, "/deny rm -rf", ENTER, QUIET, "/ask git push", ENTER, QUIET, "/allow a && b", ENTER, QUIET, "/permissions", ENTER, QUIET, END, ENTER, QUIET, ENTER, QUIET, DOWN, ENTER, QUIET, ESC, QUIET, ESC, ESC, "/allow edits", ENTER, QUIET, "/allow auto", ENTER, QUIET, "/allow all", ENTER, QUIET, "/allow off", ENTER, QUIET, "/permissions nev", QUIET, ENTER, QUIET, "/permissions ask", ENTER, QUIET,
              "/mode ", QUIET, "pl", ENTER, QUIET, "/mode chat", ENTER, "/effort ", QUIET, ESC, ctrl("u"), "/effort high", ENTER, QUIET, "/model quick", ENTER, QUIET, "/model scripted", ENTER, QUIET, "/model nope", ENTER, QUIET, ESC, ESC],
    "tree by words": [READY, "/intents Codes", ENTER, QUIET, ESC, WAIT, ESC, QUIET, "/intents edit What: Codes for all", ENTER, QUIET, "/intents instructions Be brief", ENTER, QUIET, "/intents ready", ENTER, QUIET, "/intents draft", ENTER, QUIET, "/intents pause", ENTER, QUIET, "/intents run", ENTER, QUIET, "/intents 2", ENTER, QUIET, "/intents undo", ENTER, QUIET, "/intents stop", ENTER, QUIET, "/intents done", ENTER, QUIET, "/intents archive", ENTER, QUIET, "/intents run 1", ENTER, QUIET, "/intents", ENTER, QUIET, ESC, ESC],
    "later": [READY, "/every 10m look", ENTER, QUIET, "/after 1h look", ENTER, QUIET, "/after 2s which database", ENTER, until("Postgres", 40), WAIT, ENTER, until("Good, I'll use that."), QUIET, "/schedules", ENTER, QUIET, ENTER, QUIET, ENTER, QUIET, "/schedules", ENTER, QUIET, ESC, ESC, "/every 0m x", ENTER, QUIET, "/every", ENTER, QUIET, ctrl("u"), "/new", ENTER, QUIET, *TASK, "/compact", ENTER, "and then this", ctrl("q"), "/model quick", ENTER, QUIET, "/queue", ENTER, QUIET, DOWN, ENTER, QUIET, "/tasks", ENTER, QUIET, ESC, ESC, UP, QUIET, ctrl("u"), ctrl("c"), QUIET],
    "put away": [READY, "which database", ENTER, until("Postgres"), WAIT, ENTER, until("Good, I'll use that."), QUIET, "/unread", ENTER, QUIET, "/links", ENTER, QUIET, "/add-dir /tmp", ENTER, QUIET, "/add-dir /none", ENTER, QUIET, "/trust", ENTER, QUIET, "/archive", ENTER, QUIET, WAIT, "/archived", ENTER, QUIET, ENTER, QUIET, "/resume database", ENTER, QUIET, ESC, ESC, "/delete", ENTER, QUIET, DOWN, ENTER, QUIET, "/resume", ENTER, QUIET, ESC, ESC, "/move", ENTER, QUIET, ESC, "/settings move_sessions true", ENTER, QUIET, "/move", ENTER, QUIET, ESC, "/move nowhere", ENTER, QUIET, ESC, "/move here", ENTER, QUIET, ESC, "/move stop", ENTER, QUIET,
                 "/machine", ENTER, QUIET, ESC, ESC, "/machine rm nobody", ENTER, QUIET, ESC, ESC, "/profile", ENTER, QUIET, "/profile small", ENTER, QUIET, "/profile nobody", ENTER, QUIET],
    "leaving it": [READY, *TASK, "/detach", ENTER, until("To go on with"), Do("again", again), ASKS, WAIT, ENTER, until("sed -i"), WAIT, ESC, QUIET, "/bg", ENTER, until("To go on with"), Do("again", again), READY, QUIET, "/quit", ENTER, until("To go on with"), Do("again", again), READY, QUIET, "/q", ENTER, until("To go on with")],
    "other names": [READY, *[k for l in ("/reset", "/continue", "/sessions", "/history", "/unarchive", "/child", "/config", "/models", "/cost", "/stats", "/credits", "/tokens", "/search the", "/bashes", "/jobs", "/agent", "/profiles", "/kind", "/output-style", "/cwd", "/machines", "/remote", "/plugin", "/subagents", "/schedule", "/version", "/env", "/tree", "/todo", "/todos",
                                         "/reasoning", "/approvals", "/allowed-tools", "/memory", "/instructions", "/name X", "/title Y", "/keys", "/shortcuts", "/keybindings", "/commands", "/theme", "/sandbox", "/autocompact", "/statusline", "/footer", "/notifications", "/vim", "/branch", "/checkpoint", "/compress", "/share", "/pull", "/pr-comments", "/loop", "/diagnose", "/allow-all", "/yolo off") for k in command(l, QUIET)]],
}
PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360f8cf50000003010100c9fe92ef0000000049454e44ae426082")
ASKS_WORDS = """#!/bin/sh
echo "$*" | tr ' ' '\\n' | grep box >> "$HOME/heard"
said=$("$SSH_ASKPASS" "me@box's password: ") || { echo "me@box: Permission denied (password)." >&2; exit 255; }
echo "[$said]" >> "$HOME/heard"
echo "Permission denied, please try again." >&2
exit 255
"""


def script(name, text):
    """A program of this name that stands before all others."""

    def f(t):
        path = os.path.join(t.env["HOME"], "bin", name)
        with open(path, "w") as out:
            out.write(text)
        os.chmod(path, 0o755)

    return Do(f"program {name}", f)


def picture(path):
    def f(t):
        with open(os.path.join(t.env["HOME"], path), "wb") as out:
            out.write(PNG)

    return Do(f"picture {path}", f)


# In place of ssh to another machine: what is to run there runs here, in another home.
FAR_SSH = """#!/bin/sh
for last; do :; done
exec env -i HOME="$HOME/far" SHELL=/bin/sh USER=me LANG="$LANG" SCRIPTED_KEY="$SCRIPTED_KEY" sh -c "$last"
"""


def far_machine(t):
    """Another home with a program, settings and a folder of its own."""
    far = os.path.join(t.env["HOME"], "far")
    os.makedirs(os.path.join(far, ".local/bin"))
    shutil.copy(t.program, os.path.join(far, ".local/bin/bloodcode"))
    os.makedirs(os.path.join(far, ".bloodcode"))
    with open(os.path.join(t.env["BLOODCODE_HOME"], "config.json")) as f:
        now = json.load(f)
    now["trusted"] = [os.path.join(far, "work"), far]
    now["move_sessions"] = True
    with open(os.path.join(far, ".bloodcode/config.json"), "w") as f:
        json.dump(now, f)
    config(move_sessions=True).f(t)


AWAY, BACK_AGAIN = f"{ESC}[O", f"{ESC}[I"
TOLD = [READY, "/settings notify_on done, question, error", ENTER, QUIET, AWAY, "which database", ENTER, until("Postgres"), QUIET, WAIT, BACK_AGAIN, ENTER, until("Good, I'll use that."), gone("Esc stops"), QUIET, "/settings notify always", ENTER, QUIET, "which database", ENTER, QUIET, WAIT, AWAY, ESC, QUIET, "/settings notify off", ENTER, "which database", ENTER, QUIET, BACK_AGAIN]
SCENES |= {
    "told": TOLD, "told by kitty": TOLD, "told by ghostty": TOLD, "told by cmux": TOLD, "told by tmux": TOLD,
    "told by a command": [READY, "/settings notify_command echo \"$BLOODCODE_EVENT|$BLOODCODE_TITLE|$BLOODCODE_BODY\" >> ~/heard", ENTER, QUIET, *TOLD[1:]],
    "pictures": [READY, ctrl("v"), QUIET, " what is it", QUIET, ENTER, until("Enter answers"), WAIT, ESC, QUIET, ctrl("c"), "look at @pi", TAB, "please", QUIET, ENTER, QUIET, WAIT, ESC, QUIET, ctrl("c"), '@"a b', QUIET, ctrl("c"), "see @a", QUIET, TAB, "too", ENTER, QUIET, WAIT, ESC, QUIET, ctrl("c")],
    "no pictures": [READY, ctrl("v"), QUIET, ESC],
    "an open paste": [READY, paste("".join(f"line {i} of a log\n" for i in range(90))), QUIET, TAB, DOWN, DOWN, UP, PGDN, PGDN, PGUP, END, HOME, QUIET, DEL, QUIET, paste("".join(f"line {i} of a log\n" for i in range(30))), TAB, QUIET, ENTER, QUIET, UP, ctrl("c"), paste("".join(f"line {i} of a log\n" for i in range(30))), press_on("Pasted"), QUIET, press_on("Pasted"), QUIET, " and", TAB, ESC, QUIET, ENTER, until("Enter answers"), WAIT, ESC, QUIET, press_on("Pasted"), QUIET, ctrl("c")],
    "a Mac": [READY, "?", "?", "word", "\u03c0", QUIET, ESC, "\u00b5", QUIET, ctrl("c"), *TASK, "more", "\u00b5", QUIET, ESC, QUIET, ctrl("c"), "/help", ENTER, QUIET, ESC, ESC, "/queue", ENTER, QUIET],
    "going by keys": [READY, "send me a review", ENTER, until("Enter answers"), WAIT, ENTER, QUIET, WAIT, ENTER, until("a test for it", 60), gone("Esc stops"), QUIET, "/new", ENTER, QUIET, ctrl("x") + "g", QUIET, ENTER, QUIET, ESC, QUIET, ctrl("x") + "l", QUIET, ctrl("x") + "l", QUIET, "/go review", ENTER, QUIET, ESC, ESC],
    "pairing": [READY, size(140, 36), "/pair", ENTER, QUIET, *DONE, ctrl("x") + "p", QUIET, ctrl("x") + "p", QUIET, ctrl("x") + "f", *[mouse("wheel up", 120, 5)] * 2, QUIET, ctrl("x") + "f", QUIET, size(100, 32), QUIET],
    "tree and back": [READY, "/intents Codes", ENTER, QUIET, "lay out", ENTER, until("everybody, or only"), gone("Ctrl-C stops"), "only customers", ENTER, until("Is that it?"), gone("Ctrl-C stops"), "yes", ENTER, until("Should I make these drafts?", 60), gone("Ctrl-C stops"), "yes", ENTER, until("is next. Can a code", 60), gone("Ctrl-C stops"), QUIET, ESC, WAIT, QUIET, "u", QUIET, "u", QUIET, ctrl("l"), QUIET, ctrl("z"), until("Stopped"), "fg" + ENTER, QUIET, HOME, END, ESC, ESC],
    "what waits": [READY, "/intents Say when a code ran out", ENTER, QUIET, ESC, WAIT, "e", "What: Codes that end", "\n", "Done when: an old one takes nothing off", ENTER, "r", WAIT, "p", until("How long should", 40), QUIET, "i", WAIT, "c", QUIET, WAIT, ESC, WAIT, QUIET, ctrl("l"), QUIET, "n", QUIET, ESC, ESC],
    "another machine": [READY, "which database", ENTER, until("Postgres"), WAIT, ENTER, until("Good, I'll use that."), QUIET, "/machine", ENTER, QUIET, ESC, "/machine me@box", ENTER, until("box is connected"), QUIET, "/machine", ENTER, QUIET, ENTER, QUIET, ESC, QUIET, ESC, ESC, "/move", ENTER, QUIET, ENTER, QUIET, WAIT, QUIET, DOWN, DOWN, UP, UP, ENTER, QUIET, WAIT, QUIET, WAIT, QUIET, "look around", ENTER, QUIET, WAIT, QUIET, "/status", ENTER, QUIET, "/resume", ENTER, QUIET, "/new", ENTER, QUIET, "/tasks", ENTER, QUIET, "/go -", ENTER, QUIET, WAIT, QUIET,
                        "/move here", ENTER, QUIET, WAIT, QUIET, ENTER, QUIET, WAIT, QUIET, WAIT, QUIET, "/resume", ENTER, QUIET, ESC, ESC, "and now here", ENTER, QUIET, WAIT, QUIET, "/machine rm me@box", ENTER, QUIET, "/machine", ENTER, QUIET, ESC, ESC],
    "ssh asks": [READY, "/machine me@box", ENTER, until("password"), QUIET, "secret", BACK, "t", QUIET, ctrl("u"), "again", ENTER, QUIET, WAIT, QUIET, ESC, QUIET, "/machine", ENTER, QUIET, ENTER, QUIET, ENTER, QUIET, WAIT, ESC, QUIET, ESC, ESC, "/machine rm me@box", ENTER, QUIET, "/machine", ENTER, QUIET, ESC],
}
ENV_MORE = {"told by kitty": {"TERM": "xterm-kitty"}, "told by ghostty": {"TERM_PROGRAM": "ghostty"}, "told by cmux": {"CMUX_SURFACE_ID": "1"}, "told by tmux": {"TMUX": "/none,1,0"}, "pictures": {"WAYLAND_DISPLAY": "w"}, "a Mac": {"TERM_PROGRAM": "iTerm.app"}}
# What is done before the window opens.
BEFORE = {
    "plugins": KIT,
    "no runtime": [config(runtime="")],
    "told by cmux": [script("cmux", '#!/bin/sh\nfor a in "$@"; do echo "$a" >> "$HOME/heard"; done\n')],
    "pictures": [picture("work/pic.png"), file("work/a b.txt", "a\n"), picture("clip.png"), script("wl-paste", '#!/bin/sh\ncase "$*" in *image/png*) cat "$HOME/clip.png";; *) exit 1;; esac\n')],
    "ssh asks": [script("ssh", ASKS_WORDS)],
    "another machine": [script("ssh", FAR_SSH), Do("another machine", far_machine)],
}

def far_server(*more):
    """A server in the other home, to which the window is told the way."""

    def f(t):
        far = os.path.join(t.env["HOME"], "far")
        env = {"HOME": far, "PATH": t.all["PATH"], "SCRIPTED_KEY": t.env.get("SCRIPTED_KEY", ""), "SHELL": "/bin/sh"}
        out = open(os.path.join(far, "served"), "w")
        subprocess.Popen([os.path.join(far, ".local/bin/bloodcode"), "serve", *more], env=env, cwd=far, stdin=subprocess.DEVNULL, stdout=out, stderr=out, start_new_session=True)
        end = time.time() + 20
        while time.time() < end and not (os.path.exists(os.path.join(far, ".bloodcode/server.sock")) and (not more or os.path.exists(os.path.join(far, ".bloodcode/token")))):
            time.sleep(0.05)

    return Do("a server elsewhere", f)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def by_port(token):
    """The port and the token that go with it, given by hand."""

    def f(t):
        port = free_port()
        far_server("--port", str(port)).f(t)
        with open(os.path.join(t.env["HOME"], "far/.bloodcode/token")) as was:
            says = was.read().strip()
        t.keys(f"clear; BLOODCODE_TOKEN={says if token else 'wrong'} {t.all['HOME']}/bin/bloodcode --connect {port}{ENTER}")

    return Do("bloodcode --connect PORT", f)


FAR = [Do("another machine", far_machine)]
THERE = [READY, "which database", ENTER, until("Postgres"), WAIT, ENTER, until("Good, I'll use that."), QUIET, "!pwd", ENTER, QUIET, "/status", ENTER, QUIET, "/machine", ENTER, QUIET, ESC, ESC, "/resume", ENTER, QUIET, ESC, ESC, "/new", ENTER, QUIET, ctrl("d"), QUIET]
FIXED = [*TASK, ENTER, until("Change files"), WAIT, ENTER, until("Run this command?"), WAIT, ENTER, until("overflow"), gone("Esc stops"), QUIET]
SEEN = [READY, *FIXED, "/side", ENTER, QUIET, "Why?", ENTER, QUIET, ctrl("x") + "o", ESC, QUIET, paste("one\ntwo\nthree\nfour"), QUIET, ESC, QUIET, ctrl("c"), "/status", ENTER, QUIET]
SCENES |= {
    "the other editor": [READY, "a word", ctrl("g"), QUIET, ctrl("c")],
    # Each option that says where, or how it begins.
    "by a host": THERE, "by a host's folder": THERE, "by a host that isn't there": [QUIET, WAIT, QUIET], "by a socket": THERE, "by a socket that isn't there": [QUIET, WAIT, QUIET],
    "by a port": [by_port(True), *THERE], "by a port with a wrong token": [by_port(False), QUIET, WAIT, QUIET],
    "with a message": [until("Postgres"), WAIT, ENTER, until("Good, I'll use that."), QUIET, ctrl("d"), QUIET, "bloodcode --resume" + ENTER, QUIET, WAIT, DOWN, ENTER, QUIET, ctrl("d"), QUIET, "bloodcode -c" + ENTER, QUIET, ctrl("d"), QUIET],
    "with options": [until("Edits run"), QUIET, "/status", ENTER, QUIET, "/permissions", ENTER, QUIET, ESC, ESC, "/profile", ENTER, QUIET, ESC, ESC, ctrl("d"), QUIET, "bloodcode --autopilot --yolo --goal 'the tests pass'" + ENTER, QUIET, "/goal", ENTER, QUIET, ESC, ESC, ctrl("d"), QUIET],
    "whether to trust": [QUIET, WAIT, DOWN, ENTER, QUIET, "/skills", ENTER, QUIET, ESC, ESC, "/trust", ENTER, QUIET, "/skills", ENTER, QUIET, ESC, ESC, ctrl("d"), QUIET, "bloodcode" + ENTER, QUIET, "/status", ENTER, QUIET],
    "whether to trust, yes": [QUIET, WAIT, ENTER, QUIET, "/skills", ENTER, QUIET, ESC, ESC, "/status", ENTER, QUIET],
    # The settings of the window as it finds them in the file.
    "set light": SEEN, "set for others": SEEN, "set to show all": SEEN, "set to pair": SEEN,
}
ARGS = {
    "by a host": "--host me@box", "by a host's folder": "--host me@box:work", "by a host that isn't there": "--host me@nowhere", "by a socket": '--connect "$HOME/far/.bloodcode/server.sock"', "by a socket that isn't there": "--connect /tmp/none/server.sock",
    "with a message": "-i 'which database'", "with options": "--model other --effort high --plan --permissions edits --profile lean --allow 'bash(npm test:*)' --deny 'bash(rm:*)' --add-dir /tmp",
}
TYPED = {"by a port", "by a port with a wrong token"}
BRINGS = [config(trusted=[]), file("work/AGENTS.md", "Be kind.\n"), file("work/.claude/skills/own/SKILL.md", "---\nname: own\ndescription: Of the project\n---\nDo it.\n")]
BEFORE |= {
    "by a host": [script("my-ssh", FAR_SSH), *FAR], "by a host's folder": [script("my-ssh", FAR_SSH), *FAR, file("far/work/a.txt", "a\n")], "by a host that isn't there": [script("my-ssh", "#!/bin/sh\necho 'ssh: Could not resolve hostname nowhere: Name or service not known' >&2\nexit 255\n")],
    "by a socket": [*FAR, far_server()], "by a port": FAR, "by a port with a wrong token": FAR, "whether to trust": BRINGS, "whether to trust, yes": BRINGS,
    "set light": [config(theme="light", background="terminal", show_credits=False, side_model="other high", paste_pill=2)],
    "set for others": [config(theme="dark", colorblind=True, editor_mode="vim", details="some", paste_pill=0, status_command="echo a line of my own")],
    "set to show all": [config(details="all", notify="always", notify_on=["question"], notify_command='echo "$BLOODCODE_EVENT $BLOODCODE_TITLE $BLOODCODE_CWD $BLOODCODE_HOST" >> ~/heard')],
    "set to pair": [config(pair=True, paste_pill=4)],
}
ENV_MORE["the other editor"] = {"VISUAL": "ed-too"}
BEFORE["the other editor"] = [script("ed-too", '#!/bin/sh\necho "seen by the other" >> "$1"\n')]
ENV_MORE |= {n: {"BLOODCODE_SSH": "my-ssh -o BatchMode=no"} for n in SCENES if n.startswith("by a host")}

LOOK = [READY, "?", "?", *DONE, TAB, ENTER, ESC, ctrl("o"), ctrl("o"), "/", DOWN, *OFF, "/model", ENTER, ESC, "/intents", ENTER, ESC, "!ls", ctrl("u"), BTAB, BTAB, drag("The coupon", "twice"), mouse("up", 30, 12), "/side", ENTER, size(140, 40), ESC]
SCENES |= {"no colors": LOOK, "few colors": LOOK, "light": LOOK}
# What of its environment a scene has otherwise.
ENV = {"no colors": {"NO_COLOR": "1"}, "few colors": {"COLORTERM": ""}, "light": {"COLORTERM": "", "COLORFGBG": "0;15"}} | ENV_MORE


# What goes wrong around a window: programs that are killed, folders and settings that go away.
def procs(t, word):
    """The programs of a window, by a word of their command lines."""
    for p in glob.glob("/proc/[0-9]*/environ"):
        try:
            if ("BLOODCODE_HOME=" + t.env["BLOODCODE_HOME"]).encode() in open(p, "rb").read() and word in open(p.replace("environ", "cmdline"), "rb").read().replace(b"\0", b" "): yield int(p.split("/")[2])
        except OSError: pass
def kill(word, sig=9): return Do("kill " + word.decode(), lambda t: [os.kill(p, sig) for p in procs(t, word)])
def sh(cmd): return Do(cmd, lambda t: subprocess.run(cmd, shell=True, env=t.all, cwd=t.cwd, capture_output=True))
SCENES |= {
 "trust": [READY, QUIET, "/trust", ENTER, QUIET, "/skills", ENTER, QUIET, ESC, ESC],
 "trust, no": [READY, QUIET, ESC, QUIET, "/mcp", ENTER, QUIET, ESC, ESC, "/status", ENTER, QUIET],
 "server killed": [READY, *DONE, kill(b" serve"), QUIET, "still there?", ENTER, QUIET, WAIT, QUIET, "/status", ENTER, QUIET, "/usage", ENTER, QUIET],
 "server killed at work": [READY, "look around", ENTER, kill(b" serve"), QUIET, WAIT, QUIET, "/retry", ENTER, QUIET, WAIT, QUIET],
 "server stopped": [READY, *DONE, told("stop"), QUIET, "still there?", ENTER, QUIET, WAIT, QUIET],
 "runtime killed": [READY, *DONE, kill(b"copilot-runtime"), QUIET, "still there?", ENTER, QUIET, WAIT, QUIET],
 "runtime killed at work": [READY, "look around", ENTER, until("Only"), kill(b"copilot-runtime"), QUIET, "more", ENTER, QUIET, WAIT, QUIET],
 "folder gone": [READY, sh("rm -rf \"$HOME/work\""), "!ls", ENTER, QUIET, "look around", ENTER, QUIET, WAIT, QUIET, "@a", QUIET, ctrl("u"), "/diff", ENTER, QUIET, "/new", ENTER, QUIET, "hello", ENTER, QUIET, WAIT, QUIET],
 "home gone": [READY, *DONE, sh("rm -rf \"$BLOODCODE_HOME/sessions\""), "more", ENTER, QUIET, WAIT, QUIET, "/resume", ENTER, QUIET, ESC, ESC, "/settings paste_pill 5", ENTER, QUIET, "/usage", ENTER, QUIET],
 "config breaks": [READY, sh("echo '{' > \"$BLOODCODE_HOME/config.json\""), QUIET, "/settings", ENTER, QUIET, ESC, ESC, "/settings paste_pill 5", ENTER, QUIET, "/new", ENTER, QUIET, "/model", ENTER, QUIET, ESC, ESC],
 "long lines": [READY, "!head -c 300000 /dev/zero | tr '\\0' x", ENTER, QUIET, TAB, ENTER, QUIET, *[mouse("wheel up", 5, 5)] * 5, QUIET, ESC, ESC, "!seq 1 50000", ENTER, QUIET, TAB, ENTER, QUIET, PGUP, PGUP, QUIET, ESC, ESC, "!printf 'a\\tb\\r\\nc\\rd\\033[31mred\\033[0m\\007\\b\\302\\205\\342\\200\\256x\\n\\377\\376\\n'", ENTER, QUIET, TAB, ENTER, QUIET, ESC, ESC, "!yes '日本語 ' | head -500 | tr -d '\\n'", ENTER, QUIET, TAB, ENTER, QUIET],
 "many lines typed": [READY, "word " * 700, QUIET, UP, UP, HOME, END, ctrl("a"), ctrl("k"), QUIET, ctrl("y"), QUIET, ENTER, QUIET, WAIT, QUIET, UP, QUIET, ctrl("c")],
 "clock": [READY, *DONE, "/status", ENTER, QUIET, "/resume", ENTER, QUIET, ESC, ESC],
 "a deep folder": [READY, "/cd " + "d/" * 60, ENTER, QUIET, "/cd ..", ENTER, QUIET, "/cd ~/nowhere/x", ENTER, QUIET, "/cd ~", ENTER, QUIET, "/cd \"a b\"", ENTER, QUIET],
 "two windows": [READY, *DONE, told("sessions", "remove", "--older", "0"), QUIET, "more", ENTER, QUIET, WAIT, QUIET, told("sessions", "remove", "x"), sh("$HOME/bin/bloodcode -p other -c < /dev/null"), QUIET, "/go", ENTER, QUIET, ESC, ESC],
}
BRINGS = [file("work/AGENTS.md", "Be kind.\n"), file("work/.mcp.json", '{"mcpServers": {"m": {"command": "true"}}}'), file("work/.bloodcode/skills/s/SKILL.md", "---\nname: s\ndescription: Does\n---\nx\n"), sh("rm -f \"$BLOODCODE_HOME/trust.json\"; git add -A; git -c user.name=a -c user.email=a@a commit -qm x")]
BEFORE |= {"trust": BRINGS, "trust, no": BRINGS}


def by_chance(seed, n=200):
    """Keys, clicks, commands and sizes in any order. The model is asked nothing, but for seeds from 1000
    on, which begin once a task is done."""
    r = random.Random(seed)
    keys = [UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN, ENTER, TAB, BTAB, BACK, DEL, ESC, " "] * 3
    keys += [ctrl(c) for c in "abefgknopqrstuwy"] + [alt(c) for c in "bfdmp"] + ["\x1f", ctrl("x") + "o", ctrl("x") + "s", ctrl("x") + "h"]
    texts = ["/", "@", "@c", "a", "word word", "日本", "👩‍💻", "?", "!ls", "x\\", "1", "/mo", "/se", "/re"]
    lines = "/help /model /settings /resume /mode /permissions /intents /inbox /side /kinds /profile /skills /context /status /usage /tasks /links /pair".split()
    out = [READY, *DONE] if seed >= 1000 else [READY]
    while len(out) < n:
        k = r.randrange(20)
        if k < 10:
            out.append(r.choice(keys))
            # It may have been a message.
            if out[-1] in (ENTER, alt("m")):
                out.append(QUIET)
        elif k < 13:
            out.append(r.choice(texts))
        elif k < 15:
            out += [ESC, ESC, ctrl("u"), r.choice(lines), ENTER, QUIET]
        elif k < 16:
            out.append(paste(r.choice(["one", "two\nlines", "long\n" * 40, "/tmp/a.png"])))
        elif k < 19:
            x, y = r.randrange(100), r.randrange(32)
            out.append(r.choice([click(x, y), click(x, y), mouse("wheel up", x, y), mouse("wheel down", x, y), mouse("down", x, y) + mouse("drag", r.randrange(100), r.randrange(32)) + mouse("up", x, y)]))
        else:
            out.append(size(r.choice([20, 60, 100, 100, 130]), r.choice([8, 20, 32, 32])))
    return out


def run(name, demo, rust, ours):
    show, keep = os.environ.get("SHOW"), os.environ.get("KEEP")
    steps_of = by_chance(int(name)) if name.isdigit() else SCENES[name]
    env = ENV.get(name, {})
    a = Terminal("rust", demo, rust, 100, 32, env)
    # The window alone is told whose server to use, the whole program has its own.
    b = Terminal("ours", demo, f"{ours} {rust}" if os.path.basename(ours).startswith("window") else ours, 100, 32, env)
    bad = steps = 0
    try:
        for t in (a, b):
            for d in BEFORE.get(name, []):
                d.f(t)
            if name not in TYPED:
                # To the Rust app plain words are the message.
                t.start(ARGS.get(name, "").replace("-i ", "" if t is a else "-i "))
        for i, s in enumerate(steps_of):
            if isinstance(s, Do):
                for t in (a, b):
                    s.f(t)
            else:
                for t in (a, b):
                    t.keys(s)
            x, y = settled(a, b)
            steps += 1
            label = s.name if isinstance(s, Do) else repr(s if len(s) < 40 else s[:40] + "..")
            if show:
                print(f"--- {name} {i}: {label}\n" + "\n".join(r.rstrip() for r, _ in y[1]))
            if d := differs(x, y):
                bad += 1
                print(f"{name}, step {i}, {label}:\n" + "\n".join(d[:12]), flush=True)
                if not keep:
                    break
        x, y = a.heard(), b.heard()
        if x != y:
            bad += 1
            n = next((n for n, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
            print(f"{name}: told {len(x)} and {len(y)} things, the first that differs is {n}\n  {x[n:n + 2]!r}\n  ours: {y[n:n + 2]!r}", flush=True)
        elif show:
            print("\n".join(map(repr, y)))
    except Missing as e:
        bad += 1
        print(f"{name}, step {i}: {e}", flush=True)
    finally:
        a.end(), b.end()
    print(f"{name}: {steps} steps of {len(steps_of)}, {bad} differ", flush=True)
    return bad


def main():
    demo, rust, ours, *names = sys.argv[1:]
    rust, ours = os.path.abspath(rust), os.path.abspath(ours)
    bad = sum(run(n, demo, rust, ours) for n in names or SCENES)
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
