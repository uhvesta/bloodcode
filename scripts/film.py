#!/usr/bin/env python3
"""Goes through all that is to work together, here and on other machines, in the real window with real
servers, and keeps a picture of every step. No screen is needed and no account.

    blood build window.film.main -o build/film
    blood build cli.main -o build/bloodcode-dev
    blood build testkit.demo.main -o build/demo
    python3 scripts/film.py OUT_DIR [NAME...]

It needs the Copilot runtime, which $BLOODCODE_TEST_RUNTIME names. Two folders stand in for the other
machines, and a script for ssh, as in `cli/real_remote_tests.blood`: what is to run there runs in a
home of its own. The model is scripted. ycode is a script that writes down what it was asked for.

    python3 scripts/film.py OUT_DIR --real MACHINE [--program BLOODCODE]

goes to that machine with your own ssh in place of those. It has to have bloodcode already, of the same
version as the program here. Only terminals, files and code are used there, in a new folder that is gone
afterwards, and no model is asked anything.
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# What opens the search.
FIND = "cmd-k" if sys.platform == "darwin" else "ctrl-k"
BUILD = os.path.join(ROOT, "build")

SSH = r"""#!/bin/sh
# ssh ... -- MACHINE LINE
here=${0%/*}
while [ $# -gt 0 ] && [ "$1" != "--" ]; do shift; done
m=$here/$2
[ -d "$m" ] || { echo "ssh: Could not resolve hostname $2: Name or service not known" >&2; exit 255; }
[ -e "$m/down" ] && { echo "ssh: connect to host $2 port 22: Connection refused" >&2; exit 255; }
echo $$ >> "$m/wires"
cd "$m" && exec env -i HOME="$m" BLOODCODE_HOME="$m/home" SCRIPTED_KEY=none SHELL=/bin/sh TERM="${TERM:-dumb}" PATH="$m/.local/bin:/usr/bin:/bin:/usr/sbin" sh -c "${3:-exec sh -i}"
"""

# The user's own commands. The one that adds a machine wants a login in a browser first.
LIST = """#!/bin/sh
for m in pod1 pod2; do [ -e "%(w)s/$m/home" ] && echo "$m running" || echo "$m off, added with a login"; done
"""
ADD = """#!/bin/sh
echo "Starting $BLOODCODE_MACHINE."
echo "To sign in, open https://login.example.com/device?code=WDJB-MJHT"
printf "and press Enter here once you have: "
read -r _
[ -e "%(w)s/refuses" ] && { echo "The login has run out." >&2; exit 1; }
mkdir -p "%(w)s/$BLOODCODE_MACHINE/home" "%(w)s/$BLOODCODE_MACHINE/code"
cp "%(w)s/work/../home/config.json" "%(w)s/$BLOODCODE_MACHINE/home/config.json"
echo "PS1='$BLOODCODE_MACHINE \\$ '" > "%(w)s/$BLOODCODE_MACHINE/.profile"
echo "Signed in."
"""
YCODE = """#!/bin/sh
echo "$*" >> "%(w)s/ycode.log"
"""

CART = '''from prices import total_of


def receipt(items, coupon):
    """What the customer reads."""
    return f"You pay {total_of(items, coupon)}"
'''
PRICES = '''def total_of(items, coupon):
    """What the customer pays. A coupon comes off once."""
    return max(sum(items) - coupon, 0)
'''


class Wrong(Exception):
    pass


class World:
    """The user's computer, with a scripted model, and the other machines beside it."""

    def __init__(self, out):
        self.out = out
        self.demo = subprocess.Popen([f"{BUILD}/demo"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.env = dict(os.environ)
        for name in list(self.env):
            if name.startswith("BLOODCODE_") or name in ("TMUX", "STY"):
                del self.env[name]
        self.work = ""
        for line in self.demo.stdout:
            if m := re.match(r"export (\w+)='(.*)'$", line.strip()):
                self.env[m[1]] = m[2]
            elif m := re.match(r"cd '(.*)'$", line.strip()):
                self.work = m[1]
            elif self.work and not line.strip():
                break
        if not self.work:
            raise SystemExit("The demo doesn't run. Is $BLOODCODE_TEST_RUNTIME set?")
        self.at = self.env["HOME"]
        self.home = self.env["BLOODCODE_HOME"]
        self.env.update(TERM="xterm-256color", SHELL="/bin/sh", PS1="here $ ", BLOODCODE_SSH=f"{self.at}/ssh", BLOODCODE_YCODE=f"{self.at}/ycode")
        self.env.pop("XDG_STATE_HOME", None)
        self.env.pop("XDG_CACHE_HOME", None)
        for name, text in {"ssh": SSH, "list": LIST, "add": ADD, "ycode": YCODE}.items():
            self.write(name, text if name == "ssh" else text % {"w": self.at}, 0o755)
        os.makedirs(f"{self.at}/bin")
        for name, built in {"bloodcode": "bloodcode-dev", "film": "film"}.items():
            shutil.copy(f"{BUILD}/{built}", f"{self.at}/bin/{name}")
        os.symlink(f"{ROOT}/boxes/fonts", f"{self.at}/bin/fonts")
        self.settings(machines_list_command=f"{self.at}/list", machines_add_command=f"{self.at}/add")
        self.write(".profile", "PS1='here $ '\n")
        self.windows = []

    def write(self, path, text, mode=0o644):
        path = os.path.join(self.at, path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        os.chmod(path, mode)

    def settings(self, **more):
        path = f"{self.home}/config.json"
        with open(path) as f:
            all_ = json.load(f)
        all_.update(more)
        with open(path, "w") as f:
            json.dump(all_, f)

    def machine(self, name):
        """One that is there and set up, with a project in which something changed."""
        self.write(f"{name}/home/config.json", "{}")
        self.write(f"{name}/.profile", f"PS1='{name} $ '\n")
        shutil.copy(f"{self.home}/config.json", f"{self.at}/{name}/home/config.json")
        os.makedirs(f"{self.at}/{name}/.local/bin")
        os.symlink(f"{self.at}/bin/bloodcode", f"{self.at}/{name}/.local/bin/bloodcode")
        self.project(f"{name}/code/shop")

    def project(self, at):
        self.write(f"{at}/cart.py", CART.replace("total_of(items, coupon)", "total_of(items, 0)"))
        self.write(f"{at}/prices.py", PRICES)
        for line in ("init -qb main", "add .", "commit -qm begin"):
            subprocess.run(["git", "-C", f"{self.at}/{at}", "-c", "user.name=demo", "-c", "user.email=demo@localhost", *line.split()], check=True)
        self.write(f"{at}/cart.py", CART)

    def asked_ycode(self):
        try:
            with open(f"{self.at}/ycode.log") as f:
                return f.read().splitlines()
        except FileNotFoundError:
            return []

    def pids(self, of):
        """The programs that run with this in their line."""
        ran = subprocess.run(["ps", "-axo", "pid=,args="], capture_output=True, text=True).stdout
        return [int(line.split()[0]) for line in ran.splitlines() if of in line and self.at in line and "film" not in line.split()[1]]

    def cut(self, name):
        """Breaks every connection to a machine."""
        with open(f"{self.at}/{name}/wires") as f:
            for pid in f.read().split():
                try:
                    os.kill(int(pid), signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def stop(self, home):
        env = dict(self.env, BLOODCODE_HOME=home, HOME=os.path.dirname(home))
        subprocess.run([f"{self.at}/bin/bloodcode", "stop"], env=env, capture_output=True)

    def end(self):
        for w in self.windows:
            w.close()
        for name in ("home", "pod1/home", "pod2/home"):
            if os.path.isdir(f"{self.at}/{name}"):
                self.stop(f"{self.at}/{name}")
        self.demo.stdin.close()
        self.demo.wait(20)


class Window:
    """The real window without a screen, see window/film.blood."""

    def __init__(self, world, *args, name=""):
        self.world, self.name, self.steps = world, name, 0
        self.p = subprocess.Popen([f"{world.at}/bin/film", world.out, *args], cwd=world.work, env=world.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        world.windows.append(self)

    def ask(self, line):
        self.p.stdin.write(line + "\n")
        self.p.stdin.flush()
        said = self.p.stdout.readline().rstrip("\n")
        if not said:
            raise Wrong(f"The window ended at: {line}\n{self.p.stderr.read()}")
        return "" if said == "ok" else json.loads(said[3:])

    def do(self, *lines):
        for line in lines:
            if why := self.ask(line):
                self.ask(f"shot {self.name}-wrong")
                raise Wrong(f"{self.name}: {line}\n--- it shows:\n{why}")

    def shot(self, what):
        self.steps += 1
        self.do(f"shot {self.name}-{self.steps}-{what}")

    def reads(self):
        return self.ask("reads")

    def close(self):
        if self.p.poll() is None:
            self.p.stdin.write("end\n")
            self.p.stdin.close()
            self.p.wait(20)


def holds(so, why):
    if not so:
        raise Wrong(why)


def until(so, why, long=20):
    end = time.time() + long
    while time.time() < end:
        if so():
            return
        time.sleep(0.05)
    raise Wrong(why)


# ------------------------------------------------------------ what is played


def on_pod(v, folder="~/code/shop", name="pod1"):
    """A new chat on another machine, in its project."""
    v.do("click one-new-chat", f"sees {name}", f"type {name}", "key enter", f"sees on {name}", "wait 300")
    v.do(f"type /cd {folder}", "key enter", f"sees {folder}", "wait 300")


def has_pod(v, name="pod1"):
    """Puts a machine on the list, as anybody would."""
    v.do("sees Chief of Staff", "click fleet-screen", "click fleet-add", f"sees {name}", f"type {name}", "wait 200", "key enter", f"sees Connected")


def types(v, line, sees):
    """Runs a line in the terminal in view."""
    v.do(f"type {line}", "key enter", f"sees {sees}")


def machines(w):
    """Machines come from the user's own commands, which ask for a login in a terminal of the window."""
    v = Window(w, name="machines")
    v.do("sees Chief of Staff", "click fleet-screen", "click fleet-add", "sees pod2", "wait 300")
    v.shot("found")
    w.write("refuses", "")
    v.do("type pod2", "wait 200", "press Start pod2", "sees press Enter here", "wait 200")
    v.shot("asks-for-a-login")
    v.do("link https")
    holds(v.ask("pages") == "https://login.example.com/device?code=WDJB-MJHT", "the link doesn't open")
    # One that fails stays to be read.
    v.do("key enter", "sees The login has run out.", "wait 200")
    v.shot("login-failed")
    os.remove(f"{w.at}/refuses")
    v.do("key enter", "gone The login has run out.", "click fleet-screen", "click fleet-start-pod2", "sees press Enter here", "key enter", "gone press Enter here")
    # It has no bloodcode yet, which is put there from here.
    v.do("click fleet-screen", "sees pod2", "wait 1500")
    if "Put Bloodcode There" in v.reads():
        v.shot("nothing-there-yet")
        v.do("press Put Bloodcode There")
    v.do("sees Connected")
    v.shot("connected")
    v.do("click fleet-new-1", "sees on pod2", "key ctrl-`", "sees pod2 $")
    types(v, "echo made-$((40+2))", "made-42")
    v.shot("terminal-on-the-new-one")


def terminals(w):
    """Terminals here and there go on without the window, without the server and without ssh."""
    w.machine("pod1")
    v = Window(w, name="terminals")
    has_pod(v)
    v.do("click one-new-chat", "sees This Mac", "wait 200", "key enter", "sees What should we work on", "key ctrl-`", "sees here $")
    types(v, "kept=here; echo $kept-$((40+2))", "here-42")
    v.shot("here")
    on_pod(v)
    v.do("key ctrl-`", "sees pod1 $")
    types(v, "kept=there; pwd; echo $kept-$((40+2))", "there-42")
    v.do("sees code/shop")
    types(v, "(sleep 3; echo went-on-$((1+1))) &", "pod1 $")
    v.shot("on-pod1")
    v.close()
    until(lambda: len(w.pids(" hold ")) == 2, "the terminals ended with the window")
    # The servers end as well, as they do for a new version.
    for pid in w.pids(" serve"):
        os.kill(pid, signal.SIGTERM)
    until(lambda: not w.pids(" serve"), "the servers didn't end")
    time.sleep(3)
    holds(len(w.pids(" hold ")) == 2, "the terminals ended with the servers")
    v = Window(w, name="terminals-again")
    v.do("sees Chief of Staff", "click fleet-screen", "sees Connected", f"key {FIND}", "type terminal", "sees on pod1", "wait 300")
    v.shot("found")
    v.do("press Terminal: shop", "sees went-on-2")
    types(v, "echo still-$kept", "still-there")
    v.shot("pod1-still-there")
    v.do(f"key {FIND}", "type terminal", "sees on pod1", "wait 200")
    v.do("press Terminal: ")
    # ssh breaks, and the machine is gone for a while.
    v.do(f"key {FIND}", "type shop", "press Terminal: shop", "sees still-there")
    types(v, "(sleep 2; echo while-away-$((1+1))) &", "pod1 $")
    w.write("pod1/down", "")
    w.cut("pod1")
    v.do("sees waits for pod1")
    v.shot("ssh-broke")
    time.sleep(2)
    os.remove(f"{w.at}/pod1/down")
    v.do("click fleet-screen", "sees pod1", "wait 500")
    if "Reconnect" in v.reads():
        v.do("press Reconnect")
    v.do("sees Connected", f"key {FIND}", "type shop", "press Terminal: shop", "sees while-away-2")
    types(v, "echo again-$kept", "again-there")
    v.shot("back-again")


def chats(w):
    """Chats here and on another machine stand in one window, and each works where it is."""
    w.machine("pod1")
    v = Window(w, name="chats")
    has_pod(v)
    on_pod(v)
    v.do("type which database should it have?", "key enter", "sees Which database should the shop use?", "wait 1200")
    v.shot("pod1-asks")
    v.do("press SQLite", "sees Good, I'll use that.")
    v.shot("pod1-answered")
    v.do("type !pwd", "key enter", "sees pod1/code/shop", "wait 300")
    v.shot("a-command-there")
    v.do("click one-new-chat", "sees pod1", "wait 200", "type This", "key enter", "wait 800", "type a number from 1", "key enter", "sees Pick a number from 1 to 5.", "wait 1200")
    v.shot("here-beside-it")
    v.do("press 3", "sees Good, I'll go by that.")
    v.close()
    v = Window(w, name="chats-again")
    v.do("sees Chief of Staff", "sees which database", "wait 500", "press which database", "sees Good, I'll use that.")
    v.shot("pod1-after-quitting")


def code(w):
    """Changes on another machine, with go to definition by langserve there, and ycode on it."""
    w.machine("pod1")
    v = Window(w, name="code")
    has_pod(v)
    on_pod(v)
    v.do("type /diff", "key enter", "sees cart.py", "wait 800")
    v.shot("changes-on-pod1")
    v.do("name total_of(items, c", "sees A coupon comes off once.", "wait 500")
    v.shot("definition-on-pod1")
    v.do("key ctrl--", "sees What the customer reads", "wait 300")
    v.shot("back")
    # One key opens the file in ycode at its line. ycode copies the project from there first.
    shop = f"{os.path.realpath(w.at)}/pod1/code/shop"
    v.do("type y")
    until(lambda: len(w.asked_ycode()) == 2, "ycode isn't started")
    v.do("wait 500")
    v.shot("opened-in-ycode")
    asked = w.asked_ycode()
    holds(asked[0] == f"pod1:{shop}" and re.search(rf"/\.cache/ycode/far/pod1{re.escape(shop)}/cart\.py:\d+:1$", asked[1]) and len(asked) == 2, f"ycode was asked for {asked}")
    # A chat here does the same with its own files, by its command.
    v.do("click one-new-chat", "sees This Mac", "type This", "key enter", "sees A new folder", "wait 300", f"type /cd {w.work}", "key enter", "gone A new folder", "wait 300")
    v.do("type /ycode src/cart.rs:3", "key enter")
    until(lambda: len(w.asked_ycode()) == 3, "ycode isn't started for a file here")
    holds(w.asked_ycode()[2].endswith("/work/src/cart.rs:3:1"), f"ycode was asked for {w.asked_ycode()}")


def real(w, name):
    """A machine of one's own, over the real ssh."""
    def there(line):
        return subprocess.run(["ssh", "-o", "BatchMode=yes", name, line], capture_output=True, text=True, timeout=30)

    w.env.pop("BLOODCODE_SSH")
    # Its server is ended on the way, so nobody else's may run there.
    holds(not there("pgrep -u $(id -u) -f '[b]loodcode (serve|hold)'").stdout.strip(), f"bloodcode is at work on {name}")
    folder = f"bloodcode-film-{os.getpid()}"
    made = there(f"""mkdir -p ~/{folder} && cd ~/{folder} && git init -qb main && cat > prices.py <<'EOF'
{PRICES}EOF
cat > cart.py <<'EOF'
{CART.replace("total_of(items, coupon)", "total_of(items, 0)")}EOF
git add . && git -c user.name=demo -c user.email=demo@localhost commit -qm begin && sed -i 's/items, 0/items, coupon/' cart.py && pwd""")
    holds(made.returncode == 0, made.stderr)
    shop = made.stdout.strip()
    try:
        v = Window(w, name=f"real-{name}")
        v.do("sees Chief of Staff", "click fleet-screen", "click fleet-add", "wait 1500", f"type {name}", "wait 200", "key enter", "sees Connected")
        v.shot("connected")
        on_pod(v, f"~/{folder}", name)
        v.do("key ctrl-`", "wait 1500")
        types(v, "kept=there; hostname; uname -s; echo $kept-$((40+2))", "there-42")
        v.shot("terminal")
        types(v, "(sleep 4; echo went-on-$((1+1))) &", "[1]")
        v.close()
        # Without a window, and with a new server there.
        holds(there("pkill -u $(id -u) -f '[b]loodcode serve'; sleep 1; pgrep -u $(id -u) -f '[b]loodcode hold'").stdout.strip(), "the terminal ended with its server")
        time.sleep(3)
        v = Window(w, name=f"real-{name}-again")
        v.do("sees Chief of Staff", "click fleet-screen", "sees Connected", f"key {FIND}", f"type {folder}", f"sees on {name}", "wait 300", f"press Terminal: {folder}", "sees went-on-2")
        types(v, "echo still-$kept", "still-there")
        v.shot("terminal-still-there")
        types(v, "exit", "exit")
        on_pod(v, f"~/{folder}", name)
        v.do("type /diff", "key enter", "sees cart.py", "wait 800")
        v.shot("changes")
        v.do("name total_of(items, c", "sees A coupon comes off once.", "wait 500")
        v.shot("definition")
        v.do("key ctrl--", "sees What the customer reads", "wait 300", "type y")
        until(lambda: len(w.asked_ycode()) == 2, "ycode isn't started")
        holds(w.asked_ycode()[0] == f"{name}:{shop}", f"ycode was asked for {w.asked_ycode()}")
        v.close()
    finally:
        there(f"rm -rf ~/{folder}")


PLAYED = [machines, terminals, chats, code]


def play(out, name, machine="", program=""):
    """One of them in a world of its own. Says why it went wrong."""
    w = World(out)
    try:
        if program:
            shutil.copy(program, f"{w.at}/bin/bloodcode")
        if machine:
            real(w, machine)
        else:
            next(p for p in PLAYED if p.__name__ == name)(w)
        return ""
    except (Wrong, OSError) as e:
        return str(e)
    finally:
        w.end()


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    out = os.path.abspath(args[0])
    os.makedirs(out, exist_ok=True)
    if args[1:] == ["-"]:
        # To find out how the window takes things: each line goes there, and its answer is printed.
        w = World(out)
        w.machine("pod1")
        try:
            v = Window(w, name="try")
            for line in sys.stdin:
                began = time.time()
                said = v.ask(line.rstrip("\n"))
                print(f"> {line.strip()}  ({time.time() - began:.1f} s)\n{said}", flush=True)
        finally:
            w.end()
    elif args[1:2] == ["--real"]:
        why = play(out, "", args[2], args[4] if args[3:4] == ["--program"] else "")
        print(f"{args[2]}: {why or 'ok'}")
        sys.exit(1 if why else 0)
    elif len(args) == 2:
        why = play(out, args[1])
        print(f"{args[1]}: {why or 'ok'}")
        sys.exit(1 if why else 0)
    else:
        # Each is in a world of its own, so they go on side by side.
        all_ = [subprocess.Popen([sys.executable, __file__, out, name]) for name in args[1:] or [p.__name__ for p in PLAYED]]
        sys.exit(max([p.wait() for p in all_]))
