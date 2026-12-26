#!/usr/bin/env python3
"""Runs the Rust app's window and ours in two terminals of the same size, gives both the same keys and
mouse, each with a project and a scripted model of its own, and compares what stands in each cell, its
colors, the caret and the title after every step.

    blood build term.alone.main -o build/window
    export CHEAPHAND_TEST_RUNTIME=...the Copilot runtime
    scripts/windows.py DEMO RUST build/window [NAME...]

DEMO is the program of that name in the reference's testkit, RUST its `cheaphand`, whose server both
windows talk to. In place of build/window it can be the whole program (`blood build cli.main -o
build/cheaphand`), which then talks to a server of its own. Without names it goes through all of SCENES. A number is the seed of a scene made up by chance. The terminals are tmux's (3.4 was used).
With KEEP=1 a scene goes on after a difference, and with SHOW=1 it prints what each step shows.
"""
import json, os, random, re, subprocess, sys, tempfile, time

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
    return Do("cheaphand " + " ".join(args), lambda t: subprocess.run([t.program, *args], env=t.all, cwd=t.cwd, capture_output=True, stdin=subprocess.DEVNULL))


def config(**k):
    """Changes the settings in their file."""

    def f(t):
        path = os.path.join(t.env["CHEAPHAND_HOME"], "config.json")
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
OWN = [re.compile(r"^  +[0-9a-f-]{8,}$"), re.compile(r"\b\d+(?= of( 128k | *$| *│))"), re.compile(r"(?<=• )[0-9a-f]{7}(?= )"), re.compile(r"(?<=output-)\d+"), re.compile(r"(?<=system prompt  ) *\d+"), re.compile(r"(?<=conversation  ) *\d+(?=  )"), re.compile(r"\b[\d.k]+(?=/\d+k\b)"), re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f-]{22}\b"), re.compile(r"(?<=127\.0\.0\.1:)\d+")]
SESSION = re.compile(r"(?<=cheaphand -r )[0-9a-f]{8}")
CLOCK = re.compile(r"\b\d\d:\d\d(:\d\d)?\b")
SECONDS = re.compile(r"\b\d+(\.\d)?(?= ?(s|ms|min)\b)")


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
            raise SystemExit("The demo doesn't run. Is $CHEAPHAND_TEST_RUNTIME set?")
        # What is different in every world: the name of its folder.
        self.world_name = os.path.basename(self.env["HOME"])
        e = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "CHEAPHAND_TEST_RUNTIME", "TMUX_TMPDIR", "TMPDIR")}
        e |= self.env
        e |= {"PS1": "$ ", "EDITOR": "ed-it", "SHELL": "/bin/sh", "HISTFILE": "", "BASH_SILENCE_DEPRECATION_WARNING": "1"}
        # An editor for the message: it adds a line.
        bin = os.path.join(self.env["HOME"], "bin")
        os.makedirs(bin, exist_ok=True)
        with open(os.path.join(bin, "ed-it"), "w") as f:
            f.write('#!/bin/sh\necho "and a line of the editor" >> "$1"\n')
        # Both under one name. Our window alone takes no options, only a session.
        with open(os.path.join(bin, "cheaphand"), "w") as f:
            f.write(f'#!/bin/sh\n[ "$1" = -r ] && set -- "$(ls "$CHEAPHAND_HOME/sessions" | grep "^$2")"\nexec {program} "$@"\n' if " " in program else f'#!/bin/sh\nexec {program} "$@"\n')
        for n in ("ed-it", "cheaphand"):
            os.chmod(os.path.join(bin, n), 0o755)
        e["PATH"] = bin + ":" + e["PATH"]
        self.all = e | {"TERM": "xterm-256color", "COLORTERM": "truecolor"} | more
        self.tmux("-f", "/dev/null", "new-session", "-d", "-s", name, "-x", str(w), "-y", str(h), "-c", self.cwd, "env", "-i",
                  *[f"{k}={v}" for k, v in self.all.items()], "bash", "--norc", "--noprofile", "-i")
        self.tmux("set-option", "-t", name, "escape-time", "0")
        self.tmux("set-option", "-t", name, "status", "off")
        self.tmux("resize-window", "-t", name, "-x", str(w), "-y", str(h))

    def tmux(self, *args):
        r = subprocess.run(["tmux", "-L", SOCKET, *args], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f"tmux {args}: {r.stderr}")
        return r.stdout

    def start(self, args=""):
        self.keys(f"clear; {self.all['HOME']}/bin/cheaphand {args}{ENTER}")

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
            if m := SESSION.search(text):
                self.last = m[0]
            for p in (*OWN, SESSION, CLOCK, SECONDS):
                text = p.sub(lambda m: "0" * len(m[0]), text)
            out.append((text, styles[: len(text)]))
        return out

    def state(self):
        at = self.tmux("display-message", "-p", "-t", self.name, "#{cursor_flag} #{cursor_x} #{cursor_y} #{cursor_shape} #{alternate_on} #{mouse_any_flag} | #{pane_title}").strip().replace(self.world_name, ".tmp......")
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
    "settings": [READY, "/settings", ENTER, QUIET, *[DOWN] * 6, PGDN, PGDN, HOME, END, "theme", ENTER, DOWN, DOWN, ENTER, ESC, ESC, "/settings theme light", ENTER, "/settings background terminal", ENTER, "/settings colorblind true", ENTER, "/settings background cheaphand", ENTER,
                 "/settings theme dark", ENTER, "/settings colorblind false", ENTER, "/settings details all", ENTER, "/settings goal_turns 7", ENTER, "/settings goal_turns x", ENTER, "/settings nope 1", ENTER, "/settings status_command echo hello", ENTER, until("hello"), "/settings status_command", ENTER, ESC, ESC],
    "lists": [READY, *command("/resume", TAB, RIGHT, RIGHT, DOWN, "x"), *command("/archived"), *command("/skills", DOWN), *command("/agents", DOWN), *command("/profile", DOWN, DOWN), *command("/kinds", DOWN, ENTER, DOWN), *command("/plugins"), *command("/mcp"), *command("/queue"),
              *command("/schedules"), *command("/reviews"), *command("/machine"), *command("/tasks"), *command("/links"), *command("/go"), *command("/session")],
    "commands": [READY, *[k for l in ("/goal", "/goal the tests pass", "/goal off", "/intent", "/intent pin What: it works", "/intent unpin", "/intent clear", "/new", "/cd ~/none", "/cd", "/move", "/rewind", "/retry", "/undo", "/fork", "/diff", "/pr", "/btw", "/compact", "/uncompact",
                          "/context", "/usage", "/status", "/copy", "/find", "/find nothing", "/unread", "/rename", "/export", "/every", "/every 10m look", "/schedules", "/after 1h look", "/add-dir /tmp", "/trust", "/nonsense", "/skills add", "/mcp on x", "/queue", "/inbox", "/session") for k in command(l)]],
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
    "ended from outside": [READY, *TASK, Do("SIGTERM", lambda t: subprocess.run(["pkill", "-TERM", "-t", t.tmux("display-message", "-p", "-t", t.name, "#{pane_tty}").strip().removeprefix("/dev/"), "-x", "cheaphand|window.*"])), until("To go on with"), QUIET],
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
    "around the box": [READY, *DONE, press_on("Asks first", 1, 2, True), press_on("Asks first", 1, 3, True), WAIT, press_on("scripted", 2, 2, True), gone("Sent to the terminal", 15), QUIET, press_on("work", 1, 1, True), ESC, "one two three four five six seven", press_on("three", 2, 2, True), press_on("three", 2, 3, True), QUIET, drag("two", "five", 0, 2), mouse("up", 20, 28), QUIET, "x", ctrl("u"),
                       "/", QUIET, press_on("/clear", 1, 2, True), QUIET, ESC, ctrl("u"), "word " * 80, press_on("word word", 1, 2, True), UP, UP, UP, press_on("word", 1, 1, True), ctrl("u"), "/model", ENTER, QUIET, press_on("closes", 1, 2, True), QUIET, ESC, ESC, gone("Sent to the terminal", 15), END, QUIET],
    "marked while it works": [READY, *TASK, press_on("Read src/cart.rs", 1, 1), press_on("Enter answers", 1, 2, True), QUIET, press_on("Yes", 1, 2, True), QUIET, ESC, QUIET],
    "scrolling past": [READY, *DONE, "/compact", ENTER, until("Compaction completed", 60), QUIET, *[mouse("wheel up", 5, 5)] * 12, QUIET, PGUP, PGUP, QUIET, END, press_on("Compaction completed"), press_on("Compaction completed"), QUIET, "/context", ENTER, QUIET, "/usage", ENTER, QUIET, ctrl("d"), until("To go on with"), Do("again", again), until("scripted"), QUIET,
                       *[mouse("wheel up", 5, 5)] * 3, QUIET, *[mouse("wheel up", 5, 5)] * 9, QUIET, PGUP, PGUP, QUIET, "/uncompact", ENTER, QUIET, "/session checkpoints", ENTER, QUIET, ESC],
    "skills": [READY, file("home/skills/tidy/SKILL.md", SKILL % ("tidy", "Puts things in their place")), file("home/skills/ship/SKILL.md", SKILL % ("ship", "Sends a release")), "/new", ENTER, QUIET, "please /ti", TAB, "the shop", QUIET, ctrl("u"), "use /", DOWN, DOWN, UP, ENTER, "and", QUIET, ctrl("u"), "see /usr/bin", ENTER, QUIET, ESC, ESC, "look at @ca and more", *[LEFT] * 9, " ", BACK, TAB,
               ctrl("u"), "with /shi in it", *[LEFT] * 6, " ", BACK, ENTER, QUIET, ctrl("u"), "/tidy the shop", ENTER, QUIET, ESC, QUIET],
    "going on": [READY, *TASK, "/sub", ENTER, QUIET, ctrl("u"), ESC, "/go -", ENTER, QUIET, ctrl("u"), ESC, QUIET, "/sub", ENTER, READY, QUIET, "/go -", ENTER, QUIET, "/go -", ENTER, QUIET, "/fork", ENTER, QUIET, ENTER, QUIET, "/go -", ENTER, QUIET, "/cd /tmp", ENTER, QUIET, "/new", ENTER, QUIET, "/tree", ENTER, QUIET, ESC, "/tasks", ENTER, QUIET],
    "fork at work": [READY, "try the shop out", ENTER, until("asks", 20), WAIT, ENTER, QUIET, "/fork", ENTER, QUIET, DOWN, UP, ENTER, QUIET, "/tasks", ENTER, QUIET, ESC, "/go -", ENTER, QUIET, ESC, ESC],
    "names": [READY, "/rename", ENTER, "/rename The parser", ENTER, QUIET, "/rename", ENTER, " of it", ENTER, QUIET, "/status", ENTER, "/doctor", ENTER, QUIET, WAIT, QUIET, size(130, 32), size(60, 32), size(46, 24), size(30, 20), "/resume", ENTER, QUIET, size(46, 24), size(100, 32), ctrl("y"), QUIET, ESC],
    "servers": [READY, "/mcp", ENTER, told("mcp", "add", "db", os.path.join(os.path.dirname(os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")), "sums")), "/mcp", ENTER, QUIET, "/clear", ENTER, QUIET, "/mcp", ENTER, QUIET, ENTER, QUIET, ESC, QUIET, ESC, "/deny db", ENTER, QUIET, "/allow db/add", ENTER, QUIET, "/permissions", ENTER, END, ENTER, QUIET, DOWN, ENTER, ESC, ESC, ESC, "/context", ENTER, QUIET, "/mcp off db", ENTER, QUIET, "/mcp", ENTER, QUIET, ESC],
    # Only of the whole programs, as the window by itself doesn't ask before it opens.
    "no runtime": [until("[Y/n]"), "n", ENTER, until("isn't here yet"), QUIET, ESC, "hello", ENTER, until("isn't here yet"), DOWN, "x", ctrl("u"), "again", ENTER, until("isn't here yet"), QUIET, ENTER, QUIET, WAIT, QUIET],
}
# What is done before the window opens.
BEFORE = {"no runtime": [config(runtime="")]}

LOOK = [READY, "?", "?", *DONE, TAB, ENTER, ESC, ctrl("o"), ctrl("o"), "/", DOWN, *OFF, "/model", ENTER, ESC, "/intents", ENTER, ESC, "!ls", ctrl("u"), BTAB, BTAB, drag("The coupon", "twice"), mouse("up", 30, 12), "/side", ENTER, size(140, 40), ESC]
SCENES |= {"no colors": LOOK, "few colors": LOOK, "light": LOOK}
# What of its environment a scene has otherwise.
ENV = {"no colors": {"NO_COLOR": "1"}, "few colors": {"COLORTERM": ""}, "light": {"COLORTERM": "", "COLORFGBG": "0;15"}}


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
            if out[-1] == ENTER:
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
            t.start()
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
