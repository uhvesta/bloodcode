#!/usr/bin/env python3
"""Runs both programs where things are odd, and says where they do otherwise.

    scripts/odd.py RUST OURS --runtime COPILOT-RUNTIME [WORD...]
    scripts/odd.py RUST OURS --runtime COPILOT-RUNTIME --requests SEED...
    scripts/odd.py RUST OURS --runtime COPILOT-RUNTIME --kills FROM TO

The first goes through scripts for a shell: homes that aren't there, are files, can't be written or
read; folders that are gone; settings that are nonsense; a full disk (as root, on a small tmpfs); closed
output; limits; long lines; a clock that jumps (`LD_PRELOAD`, with a C compiler); a home that goes away
while a task runs; and every example of the README and the docs. Each runs for both programs in the same
folder made anew, as nobody where root runs this, and all that is printed is compared. `-v` prints it.

The second sends the server requests by chance, with odd values, and compares the answers. The third
kills the server, or its runtime, at a moment by chance while it works, starts it again, looks whether
the session is there, goes on and whether anything was left behind, and counts what came of it.
"""

import collections, glob, json, os, random, re, shutil, signal, subprocess, sys, tempfile, time

args = sys.argv[1:]
RT = os.path.abspath(args[args.index("--runtime") + 1]) if "--runtime" in args else sys.exit(__doc__)
del args[args.index("--runtime") : args.index("--runtime") + 2]
RUST, OURS, *REST = [a if a.startswith("--") or i > 1 else os.path.abspath(a) for i, a in enumerate(args)]
os.environ["CHEAPHAND_TEST_RUNTIME"] = RT
sys.argv = sys.argv[:1]
import cli, wire
from cli import bash, say

wire.RUNTIME = RT
wire.PATIENCE = 60
TOP = tempfile.mkdtemp(prefix="odd-", dir="/tmp")
os.chmod(TOP, 0o755)
ROOT = TOP + "/root"
# Both under one name, since a program says what it is called.
for who, at in (("rust", RUST), ("ours", OURS)):
    os.makedirs(f"{TOP}/{who}")
    shutil.copy(at, f"{TOP}/{who}/cheaphand")
    os.chmod(f"{TOP}/{who}/cheaphand", 0o755)
RUST, OURS = f"{TOP}/rust/cheaphand", f"{TOP}/ours/cheaphand"
CASES = []

# ---------------------------------------------------------------- scripts for a shell


def case(name, script, model=None, limit=90, mount=None):
    CASES.append(dict(name=name, script=script, model=model, limit=limit, mount=mount))


CLOCK = r"""#define _GNU_SOURCE
#include <time.h>
#include <sys/time.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <fcntl.h>
/* The wall clock is ahead by as many seconds as the file $CLOCK says. */
static long ahead(void) {
  const char *p = getenv("CLOCK"); if (!p) return 0;
  int fd = syscall(SYS_openat, AT_FDCWD, p, O_RDONLY); if (fd < 0) return 0;
  char b[32] = {0}; long n = syscall(SYS_read, fd, b, 31); syscall(SYS_close, fd); return n > 0 ? atol(b) : 0;
}
int clock_gettime(clockid_t c, struct timespec *t) { int r = syscall(SYS_clock_gettime, c, t); if (c == CLOCK_REALTIME || c == CLOCK_REALTIME_COARSE) t->tv_sec += ahead(); return r; }
int gettimeofday(struct timeval *t, void *z) { struct timespec s; clock_gettime(CLOCK_REALTIME, &s); t->tv_sec = s.tv_sec; t->tv_usec = s.tv_nsec / 1000; return 0; }
time_t time(time_t *t) { struct timespec s; clock_gettime(CLOCK_REALTIME, &s); if (t) *t = s.tv_sec; return s.tv_sec; }
"""


def run(program, c):
    root = os.getuid() == 0
    subprocess.run(["umount", "-l", ROOT + "/small"], stderr=subprocess.DEVNULL)
    if os.path.exists(ROOT):
        subprocess.run(["chmod", "-R", "u+rwX", ROOT])
    model = cli.Model(list(c["model"])) if c["model"] is not None else None
    runner = None
    if model:
        runner = {"model": "scripted", "runtime": RT, "provider": {"type": "openai", "base_url": model.url, "wire_api": "completions", "api_key_env": "SCRIPTED_KEY"}}
    env = cli.prepare(ROOT, cli.Case(c["name"], []), runner)
    env |= {"P": program, "R": ROOT, "PATH": "/usr/bin:/bin", "CHEAPHAND_RUNTIME": RT, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z", "CLOCK_SO": TOP + "/clock.so"}
    if c["mount"]:
        os.makedirs(ROOT + "/small")
        subprocess.run(["mount", "-t", "tmpfs", "-o", c["mount"], "tmpfs", ROOT + "/small"], check=True)
        if "ro" not in c["mount"].split(","):
            os.chmod(ROOT + "/small", 0o777)
    pre = []
    if root:
        subprocess.run(["chown", "-R", "65534:65534", ROOT])
        pre = ["setpriv", "--reuid=65534", "--regid=65534", "--clear-groups"]
    p = subprocess.Popen(pre + ["bash", "-c", c["script"]], env=env, cwd=ROOT + "/work", stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        out, _ = p.communicate(timeout=c["limit"])
        code = p.returncode
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        out, _ = p.communicate()
        code = "too long"
    subprocess.run(pre + [program, "stop"], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    if model:
        model.close()
    text = cli.even(out.decode("utf-8", "replace"), ROOT).replace(TOP + "/rust/", TOP + "/").replace(TOP + "/ours/", TOP + "/")
    text = re.sub(r"/proc/\d+", "/proc/<n>", text)
    text = re.sub(r"\b[0-9a-f]{8}(?=#\d| --all| -p|\n)", "<id>", text)
    text = re.sub(r"line \d+: +\d+ ", "line <n>: <pid> ", text)
    if model:
        text += "\nasked %d" % len(model.asked)
    subprocess.run(["umount", "-l", ROOT + "/small"], stderr=subprocess.DEVNULL)
    return "code %s\n%s" % (code, text)


W = 'w() { echo "== $*"; "$@"; echo "-- $?"; }\n'
ALL = 'for a in "config" "config model x" "sessions" "sessions --all" "sessions find x" "skills" "mcp" "mcp add x echo" "profiles" "prompt" "intents" "stop" "doctor" "config theme dark"; do echo "== $a"; $P $a; echo "-- $?"; done\n'

# --- homes
case("fresh home, everything", W + ALL + "find $HOME | sort")
case("no HOME", W + "unset HOME; " + ALL)
case("empty HOME", W + "export HOME=; " + ALL)
case("HOME that is not there", W + "export HOME=$R/none/deep; " + ALL + "find $R/none | sort")
case("HOME is a file", W + "touch $R/file; export HOME=$R/file; " + ALL)
case("a relative HOME", W + "mkdir h; export HOME=h; " + ALL + "find h | sort")
case("a relative CHEAPHAND_HOME", W + "export CHEAPHAND_HOME=h; " + ALL + "find h | sort")
case("CHEAPHAND_HOME with a space and ü", W + 'export CHEAPHAND_HOME="$R/a ü b"; ' + ALL + 'find "$R/a ü b" | sort')
case("empty CHEAPHAND_HOME", W + "export CHEAPHAND_HOME=; " + ALL + "find $HOME . | sort")
case("a home without rights to write", W + "mkdir $HOME/.cheaphand; chmod 555 $HOME/.cheaphand; " + ALL)
case("a home without any rights", W + "mkdir $HOME/.cheaphand; chmod 0 $HOME/.cheaphand; " + ALL)
case("a HOME without rights to write", W + "chmod 555 $HOME; " + ALL)
case("a home that is a link to nothing", W + "ln -s $R/nowhere $HOME/.cheaphand; " + ALL)
case("a home that is a link in a circle", W + "ln -s .cheaphand $HOME/.cheaphand; " + ALL)
case("a home that is a file", W + "echo > $HOME/.cheaphand; " + ALL)
for f in [
    "config.json",
    "sessions",
    "trust.json",
    "intents.json",
    "token",
    "server.lock",
    "server.sock",
    "logs",
    "profiles",
    "skills",
    "cache.toml",
    "about.json",
    "plugins",
    "AGENTS.md",
    "tools",
    "agents",
    "kinds",
    "usage.json",
]:
    case(f"{f} is a folder", W + f"mkdir -p $HOME/.cheaphand/{f}; " + ALL)
    case(f"{f} can't be read", W + f"mkdir -p $HOME/.cheaphand; echo x > $HOME/.cheaphand/{f}; chmod 0 $HOME/.cheaphand/{f}; " + ALL)
    case(f"{f} is nonsense", W + f"mkdir -p $HOME/.cheaphand; printf '\\377\\000{{[' > $HOME/.cheaphand/{f}; " + ALL)
    case(f"{f} is empty", W + f"mkdir -p $HOME/.cheaphand; : > $HOME/.cheaphand/{f}; " + ALL)
    case(f"{f} is a link to nothing", W + f"mkdir -p $HOME/.cheaphand; ln -s $R/nowhere $HOME/.cheaphand/{f}; " + ALL)
# --- where one stands
case("the folder is gone", W + "mkdir x; cd x; rmdir ../x; " + ALL)
case("the folder has no rights", W + "mkdir x; cd x; chmod 0 .; " + ALL + "chmod 755 $R/work/x")
case("the folder is /", W + "cd /; " + ALL)
case("the folder has a name that is no text", W + "mkdir $'b\\377d'; cd $'b\\377d'; " + ALL)
case("the folder has a line break in it", W + "mkdir $'a\\nb'; cd $'a\\nb'; " + ALL)
case("a PWD that lies", W + "export PWD=$R/nowhere; " + ALL)
case("a very deep folder", W + "for i in $(seq 1 30); do mkdir ddddddddddddddddddddddddddddddddddddddddddddddddd; cd ddddddddddddddddddddddddddddddddddddddddddddddddd; done; " + ALL)
case("a home whose path is too long for a socket", W + "export CHEAPHAND_HOME=$R/$(printf 'x%.0s' $(seq 1 150)); " + ALL + 'timeout 3 $P serve; echo "-- $?"')
# --- where it writes
case("standard output is full", 'for a in config sessions skills mcp profiles prompt intents doctor "completions bash" --help --version; do echo "== $a"; $P $a > /dev/full; echo "-- $?"; done')
case("standard output is closed", 'for a in config sessions skills mcp profiles prompt intents doctor "completions bash" --help --version; do echo "== $a"; $P $a >&-; echo "-- $?"; done')
case("standard error is closed", 'for a in "config nope" "sessions read x" "nope --x" "doctor"; do echo "== $a"; $P $a 2>&-; echo "-- $?"; done')
case("nobody reads", 'for a in "completions bash" "profiles full" config --help; do echo "== $a"; $P $a | head -c 10; echo "-- ${PIPESTATUS[*]}"; done')
case("standard input is closed", W + 'for a in config prompt "intents lay -" "-p -"; do echo "== $a"; $P $a <&-; echo "-- $?"; done')
case("standard input is a folder", W + 'for a in "intents lay -" "-p -" "-p x"; do echo "== $a"; $P $a < /tmp; echo "-- $?"; done')
# --- disk full
for size in ["4k", "8k", "16k", "64k"]:
    case(f"a disk of {size}", W + "export CHEAPHAND_HOME=$R/small/h; " + ALL + "find $R/small | sort", mount=f"size={size}")
case("a disk that fills up", W + "export CHEAPHAND_HOME=$R/small/h; $P config model a; cat /dev/zero > $R/small/fill 2>/dev/null; " + ALL + "cat $R/small/h/config.json", mount="size=256k")
case("a disk that can only be read", W + "export CHEAPHAND_HOME=$R/small/h; " + ALL, mount="ro,size=64k")
case("a disk without room for names", W + "export CHEAPHAND_HOME=$R/small/h; " + ALL + "find $R/small | sort", mount="nr_inodes=4,size=1m")
# --- lines
case(
    "a very long word",
    W + "x=$(head -c 100000 /dev/zero | tr '\\0' x); w $P config model $x | tail -c 300; w $P config model | wc -c; w $P sessions find $x | tail -c 200; w $P $x --nope | tail -c 300",
)
case(
    "a very long config",
    W
    + "mkdir $HOME/.cheaphand; (printf '{\"allow\": ['; for i in $(seq 1 20000); do printf '\"bash(x%d:*)\",' $i; done; printf '\"x\"]}') > $HOME/.cheaphand/config.json; $P config allow | md5sum; w $P config model y; md5sum $HOME/.cheaphand/config.json; w $P prompt",
)
case("a config that is nested deep", W + "mkdir $HOME/.cheaphand; (head -c 100000 /dev/zero | tr '\\0' '['; ) > $HOME/.cheaphand/config.json; " + ALL)
case("a config with a BOM", W + 'mkdir $HOME/.cheaphand; printf \'\\357\\273\\277{"model":"x"}\' > $HOME/.cheaphand/config.json; ' + ALL)
case("a config with CRLF and comments", W + 'mkdir $HOME/.cheaphand; printf \'{\\r\\n// a\\r\\n"model":"x",\\r\\n}\' > $HOME/.cheaphand/config.json; ' + ALL)
case("limits", W + "ulimit -n 12; " + ALL)
case("few files", W + "ulimit -n 6; " + ALL)
case("small files", W + "ulimit -f 1; " + ALL)
case("a umask", W + "umask 777; " + ALL + "find $HOME -printf '%p %m\\n' | sort")
case("a umask of nothing", W + "umask 0; " + ALL + "find $HOME -printf '%p %m\\n' | sort")
for n in [
    "LANG=C",
    "LC_ALL=xx",
    "LANG=",
    "TZ=nonsense",
    "TZ=America/New_York",
    "TMPDIR=$R/nowhere",
    "TMPDIR=",
    "PATH=",
    "COLUMNS=1",
    "COLUMNS=x",
    "NO_COLOR=",
    "CLICOLOR_FORCE=1",
    "COPILOT_HOME=/dev/null",
    "CLAUDE_CONFIG_DIR=/dev/null",
    "XDG_CONFIG_HOME=/dev/null",
    "USER=",
    "SHELL=/bin/false",
]:
    case("with " + n, W + f"export {n}; " + ALL.replace("$P", "$P"))
case("odd bytes in the environment", W + "export X=$'a\\377'; export EDITOR=$'\\377'; " + ALL)

# ---------------------------------------------------------------- tasks

two = lambda: [bash("echo one; echo two >&2"), say("It is done.", tokens=2000, cost=340)]


def t(name, script, model=None, **k):
    case(name, script, model=two() if model is None else model, **k)


LS = "find $CHEAPHAND_HOME ${CHEAPHAND_HOME:-$HOME/.cheaphand} -not -path '*/logs/*' -not -path '*/session-state/*' -not -path '*/snapshots/*' -not -path '*/own/*' 2>/dev/null | sort -u"
t("the plain one", "$P -p 'do it' --yolo; echo \"-- $?\"; " + LS)
t("a read-only folder", "touch a; chmod 555 .; $P -p 'do it' --yolo; echo \"-- $?\"; chmod 755 .", model=[bash("touch b; echo $?"), say("Done.")])
t("a git repository that is broken", "mkdir .git; echo x > .git/HEAD; $P -p 'do it' --yolo; echo \"-- $?\"")
t("a git repository of somebody else", "git init -q .; $P -p 'do it' --yolo; echo \"-- $?\"")
t("a file that can't be read", "echo x > a; chmod 0 a; git init -q .; $P -p 'do it' --yolo; echo \"-- $?\"", model=[bash("cat a"), say("Done.")])
t("files with odd names", "touch $'b\\377' $'a\\nb' ' x' -- '-n'; $P -p 'do it' --yolo; echo \"-- $?\"", model=[bash("ls -b"), say("Done.")])
t("a folder in a circle", "ln -s . loop; ln -s $R/nowhere no; $P -p 'do it' --yolo; echo \"-- $?\"")
t("a fifo in the project", "mkfifo pipe; $P -p 'do it' --yolo; echo \"-- $?\"")
t("AGENTS.md is a fifo", "mkfifo AGENTS.md; $P -p 'do it' --yolo --trust; echo \"-- $?\"", limit=40)
t("AGENTS.md is a folder", "mkdir AGENTS.md; $P -p 'do it' --yolo --trust; echo \"-- $?\"")
t("AGENTS.md is no text", "printf '\\377\\376' > AGENTS.md; $P -p 'do it' --yolo --trust; echo \"-- $?\"")
t("AGENTS.md is huge", "head -c 3000000 /dev/zero | tr '\\0' 'a' > AGENTS.md; $P -p 'do it' --yolo --trust; echo \"-- $?\"")
t("the folder goes away while it works", "mkdir x; cd x; $P -p 'do it' --yolo; echo \"-- $?\"", model=[bash("rm -rf ../x; echo gone"), bash("ls"), say("Done.")])
t("the home goes away while it works", "$P -p 'do it' --yolo; echo \"-- $?\"", model=[bash("rm -rf $HOME/.cheaphand; echo gone"), bash("ls"), say("Done.")])
t("the home loses its rights", "$P -p 'do it' --yolo; echo \"-- $?\"; chmod -R u+rwX $HOME/.cheaphand", model=[bash("chmod -R a-w $HOME/.cheaphand; echo gone"), bash("ls"), say("Done.")])
t("the config breaks while it works", '$P -p \'do it\' --yolo; echo "-- $?"; $P -p more -c; echo "-- $?"', model=[bash("echo x > $HOME/.cheaphand/config.json"), bash("ls"), say("Done.")])
for size in ["100k", "400k", "2m"]:
    t(f"a disk of {size}", "export CHEAPHAND_HOME=$R/small/h; mkdir $R/small/h; cp $HOME/.cheaphand/config.json $R/small/h; $P -p 'do it' --yolo; echo \"-- $?\"", mount=f"size={size}")
t(
    "the disk fills up while it works",
    'export CHEAPHAND_HOME=$R/small/h; mkdir $R/small/h; cp $HOME/.cheaphand/config.json $R/small/h; $P -p \'do it\' --yolo; echo "-- $?"; rm $R/small/fill; $P -p more -c; echo "-- $?"; $P sessions',
    model=[bash("cat /dev/zero > ../small/fill; echo full"), bash("ls"), say("Done."), say("More.")],
    mount="size=20m",
)
t(
    "the disk of the project fills up",
    "cd $R/small; mkdir w; cd w; $P -p 'do it' --yolo; echo \"-- $?\"",
    model=[bash("cat /dev/zero > fill; echo full"), say("", ("write", {"path": "b.txt", "content": "b" * 5000})), say("Done.")],
    mount="size=1m",
)
t("a command with a very long line", "$P -p 'do it' --yolo --output stream | cut -c1-300; echo \"-- $?\"", model=[bash("head -c 5000000 /dev/zero | tr '\\0' x"), say("Done.")])
t("a command with many lines", "$P -p 'do it' --yolo --output json; echo \"-- $?\"", model=[bash("seq 1 300000"), say("Done.")])
t("a command with odd bytes", "$P -p 'do it' --yolo --output stream; echo \"-- $?\"", model=[bash("printf '\\377\\000\\033[31mred\\r\\rx\\b\\b'; head -c 3000 /dev/urandom | wc -c"), say("Done.")])
t("a very long command", "$P -p 'do it' --yolo; echo \"-- $?\"", model=[bash("echo " + "y" * 200000 + " | wc -c"), say("Done.")])
t("an answer of one long word", "$P -p 'do it' --yolo | md5sum; echo \"-- $?\"", model=[say("z" * 300000)])
t("an answer with odd signs", "$P -p 'do it' --yolo; echo \"-- $?\"", model=[say("a\x1b[31mred\x07\x00 \u202e abc \U0001f600 e\u0301 \r\n\ttab")])
t("a message of 3 MB", "head -c 3000000 /dev/zero | tr '\\0' a | $P -p 'do it' --yolo; echo \"-- $?\"")
t("a message with a NUL", "printf 'a\\0b' | $P -p 'do it' --yolo; echo \"-- $?\"")
t("a command that nobody ends", "$P -p 'do it' --yolo; echo \"-- $?\"", model=[bash("sleep 1000 & disown; setsid sleep 1000 & echo started"), say("Done.")])
t("a command that closes its output", "$P -p 'do it' --yolo; echo \"-- $?\"", model=[bash("exec >&- 2>&-; sleep 1"), say("Done.")])
t("a command that kills its shell", "$P -p 'do it' --yolo; echo \"-- $?\"", model=[bash("kill -9 $$"), say("Done.")])
t("a command that kills all it can", "$P -p 'do it' --yolo; echo \"-- $?\"", model=[bash("kill -TERM 0; sleep 1; echo x"), say("Done.")])
t("no bash", "mkdir $R/b; ln -s /usr/bin/env $R/b/env; PATH=$R/b $P -p 'do it' --yolo; echo \"-- $?\"")
t("a runtime that isn't there", "export CHEAPHAND_RUNTIME=$R/nowhere; $P -p 'do it' --yolo; echo \"-- $?\"")
t("a runtime that isn't one", "export CHEAPHAND_RUNTIME=/bin/true; $P -p 'do it' --yolo; echo \"-- $?\"", limit=60)
t("a runtime that says nothing", "printf '#!/bin/sh\\nsleep 100' > $R/tmp/r; chmod +x $R/tmp/r; export CHEAPHAND_RUNTIME=$R/tmp/r; timeout 50 $P -p 'do it' --yolo; echo \"-- $?\"")
t(
    "a runtime that talks nonsense",
    "printf '#!/bin/sh\\necho hello; echo bad >&2; sleep 2' > $R/tmp/r; chmod +x $R/tmp/r; export CHEAPHAND_RUNTIME=$R/tmp/r; timeout 50 $P -p 'do it' --yolo; echo \"-- $?\"",
)
t("a runtime that is a folder", "export CHEAPHAND_RUNTIME=/tmp; $P -p 'do it' --yolo; echo \"-- $?\"")
t("few files open", "ulimit -n 40; $P -p 'do it' --yolo; echo \"-- $?\"")
t("a model that isn't there", "sed -i 's/127.0.0.1:[0-9]*/127.0.0.1:1/' $HOME/.cheaphand/config.json; $P -p 'do it' --yolo; echo \"-- $?\"", limit=120)
t(
    "two at once in one home",
    "($P -p 'do it' --yolo > $R/tmp/a; echo \"-- $?\" >> $R/tmp/a) & $P -p 'do it' --yolo; echo \"-- $?\"; wait; cat $R/tmp/a; $P sessions | wc -l",
    model=[say("A."), say("A.")],
)
t("no HOME", "cp -r $HOME/.cheaphand $R/ch; export CHEAPHAND_HOME=$R/ch; unset HOME; $P -p 'do it' --yolo; echo \"-- $?\"")
t("a TMPDIR that isn't there", "export TMPDIR=$R/nowhere; $P -p 'do it' --yolo; echo \"-- $?\"")
t("standard output is full", "$P -p 'do it' --yolo > /dev/full; echo \"-- $?\"; $P -p 'do it' --yolo --output stream > /dev/full; echo \"-- $?\"", model=two() + two())
t("standard output is closed", "$P -p 'do it' --yolo >&-; echo \"-- $?\"")

# ---------------------------------------------------------------- a clock that jumps

PRE = "export LD_PRELOAD=$CLOCK_SO CLOCK=$R/tmp/clock; at() { echo $1 > $CLOCK; }; LS() { find $HOME/.cheaphand -not -path '*/logs/*' -not -path '*/session-state/*' -not -path '*/own/*' -not -path '*/hooks/*' -not -path '*/objects/*' | sort -u; }; git init -q .; echo a > a; "
Y = 31536000


def n(*a):
    return [say(x) if isinstance(x, str) else x for x in a]


for name, js in [
    ("a year ahead", [0, Y, Y]),
    ("back ten years", [0, -10 * Y, -10 * Y]),
    ("ahead and back", [Y * 5, 0, Y * 5]),
    ("before 1970", [0, -57 * Y, 0]),
    ("far ahead", [0, 200 * Y, 0]),
    ("an hour back", [0, -3600, -7200]),
]:
    s = PRE
    for i, j in enumerate(js):
        s += f"at {j}; echo {i} >> a; $P -p 'do {i}' {'-c' if i else ''} --yolo; echo \"-- $?\"; $P sessions; $P sessions --all; $P sessions find do; $P sessions remove --older 30; echo \"-- $?\"; "
    case("clock: " + name, s + "LS; $P intents; $P doctor", model=n(bash("echo b >> a"), "One.", bash("echo c >> a"), "Two.", bash("echo d >> a"), "Three."))
case(
    "clock: jumps while it works",
    PRE + "at 0; $P -p 'do it' --yolo --output json; echo \"-- $?\"; $P sessions; LS",
    model=n(bash("echo 90000000 > $CLOCK; echo b >> a"), bash("echo -90000000 > $CLOCK; echo c >> a; sleep 1"), "Three."),
)
case(
    "clock: jumps with a time limit",
    PRE + "at 0; $P -p 'do it' --yolo; echo \"-- $?\"",
    model=n(
        say("", ("bash", {"command": "echo 90000 > $CLOCK; sleep 2; echo there", "timeout": 5})), say("", ("bash", {"command": "echo -90000 > $CLOCK; sleep 8; echo never", "timeout": 3})), "Three."
    ),
)

# ---------------------------------------------------------------- the examples of the docs

E1 = 'e() { echo "== $*" | sed "s#$P#P#"; "$@"; echo "-- $?"; }\n'
PROF = r"""mkdir -p $HOME/.cheaphand/profiles $HOME/.cheaphand/tools
printf -- '---\nof: ask\nmodel: gpt-5-mini\neffort: low\n---\n' > $HOME/.cheaphand/profiles/ask.md
printf -- '---\nof: ask\ndescription: Looks for holes\noffered: both\n---\nYou look for ways to misuse the code under review.\n\nTools:\n{tools}\n' > $HOME/.cheaphand/profiles/holes.md
printf -- '---\nof: side\nmodels: gpt-*\ntools: [read, bash]\n---\n' > $HOME/.cheaphand/profiles/mine.md
printf -- '---\ndescription: Reads and comments, and changes nothing\nmodels: review-*\ntools: [read, grep, issues/*, lint]\n---\nYou review code. Look at what changed and say what is wrong with it, the worst first.\n\nTools:\n{tools}\n' > $HOME/.cheaphand/profiles/reviewer.md
cat > $HOME/.cheaphand/tools/deploy.json <<'X'
{
  "description": "Puts a branch on the test server and gives its address.",
  "parameters": {
    "properties": {"branch": {"type": "string"}, "fresh": {"type": "boolean", "description": "with an empty database"}},
    "required": ["branch"]
  },
  "command": "./scripts/deploy.sh \"$arg_branch\"",
  "timeout": 600
}
X
printf -- '---\ndescription: d\ntools: [bash, deploy]\n---\nHi.\n{tools}\n' > $HOME/.cheaphand/profiles/dep.md
mkdir scripts; printf '#!/bin/sh\necho "https://test/$1 $arg_branch $arg_fresh"; pwd; env | grep -i cheap | cut -d= -f1 | sort\n' > scripts/deploy.sh; chmod +x scripts/deploy.sh
"""
case(
    "docs: settings",
    E1
    + """e $P config compact_at 60%; e $P config compact_rules '>800k: 500k, small-*: 60%'; e $P config compact_keep 'the open points and every file path'; e $P config model NAME; e $P config effort default; e $P config profile lean; e $P config profile_rules 'local-*: lean, big-mini: full'; cat $HOME/.cheaphand/config.json; e $P config""",
)
case(
    "docs: the file with settings",
    E1 + """mkdir -p $HOME/.cheaphand; cat > $HOME/.cheaphand/config.json <<'X'
{
  "model": "NAME",
  "permissions": "edits",
  "allow": ["bash(npm test:*)", "docs/*"],
  "deny": ["bash(git push:*)"],
  "compact_at": "60%",
  "notify": "away",
  "mcp_servers": {
    "docs": {"url": "https://example.com/mcp", "headers": {"Authorization": "Bearer ${DOCS_TOKEN}"}},
    "db": {"command": "db-mcp", "args": ["--read-only"], "runs": "shared", "description": "The test database"}
  },
  "provider": {"type": "openai", "base_url": "https://example.com/v1", "wire_api": "completions", "api_key_env": "EXAMPLE_KEY"}
}
X
e $P config; e $P mcp; e $P prompt; e $P doctor; e $P mcp off db; e $P mcp off all; e $P mcp; cat $HOME/.cheaphand/config.json""",
)
case(
    "docs: profiles",
    E1
    + PROF
    + """e $P profiles; for p in ask holes mine reviewer dep lean; do e $P profiles $p; e $P prompt --profile $p; done; $P profiles lean > $HOME/.cheaphand/profiles/copy.md; e $P prompt --profile copy; for m in gpt-5 review-1 x; do e $P config model $m; e $P prompt; done""",
)
case(
    "docs: a tool of one's own",
    E1 + PROF + """e $P -p "deploy it" --profile dep --yolo; e $P -p "deploy it" --profile dep""",
    model=[say("", ("deploy", {"branch": "a b;$(id)", "fresh": True})), say("There."), say("", ("deploy", {"branch": "x"})), say("No.")],
)
case(
    "docs: tasks",
    E1
    + """echo 'all: ; @echo broken; exit 1' > Makefile; e $P -p "add a test for parse()" --permissions edits; make 2>&1 | e $P -p "explain this"; e $P -p "move to Postgres" --plan; e $P --goal "all tests pass" -p x --max-turns 1; e $P -p "why" -c; id=$($P sessions | head -1 | cut -c1-8); e $P -p again -r $id; e $P --resume $id -p more; e $P -p x -r nope""",
    model=[say("a%d" % i) for i in range(20)],
)
case(
    "docs: a branch",
    E1
    + """git init -q -b main .; git -c user.name=a -c user.email=a@a commit -q --allow-empty -m 1; echo .env > .gitignore; echo KEY > .env; echo .env > .worktreeinclude; e $P -w fix-tax -p "fix the tax"; ls -A ..; ls -A ../work*fix*; git worktree list; e $P -w fix-tax -p "again"; e $P sessions; e $P sessions --all""",
    model=[bash("pwd; ls -A"), say("One."), say("Two.")],
)
case(
    "docs: looking through sessions",
    E1
    + """$P -p "where is the deploy key" --yolo >/dev/null; $P -p "tap water" --yolo > /dev/null; e $P sessions find '"deploy key" in:work after:2w'; e $P sessions find '"deploy key" in:shop after:2w'; e $P sessions find 'tap -n 50' ; e $P sessions find tap -n 1 before:2w title:tap from:cheaphand; id=$($P sessions | tail -1 | cut -c1-8); e $P sessions read $id#2; e $P sessions read $id --all; e $P sessions read tap; e $P sessions read $id#17""",
    model=[bash("echo in the safe"), say("In the safe, the deploy key."), say("From the tap.")],
)
case(
    "docs: plugins",
    E1
    + """mkdir -p my-plugin/skills/hi my-plugin/.claude-plugin market/.claude-plugin market/kit/skills/k; echo '{"name":"my-plugin","description":"Mine","version":"1.0"}' > my-plugin/.claude-plugin/plugin.json; printf -- '---\\nname: hi\\ndescription: Says hi\\n---\\nHi\\n' > my-plugin/skills/hi/SKILL.md; echo '{"name":"m","plugins":[{"name":"kit","source":"./kit","description":"K"}]}' > market/.claude-plugin/marketplace.json; printf -- '---\\nname: k\\ndescription: Kay\\n---\\nK\\n' > market/kit/skills/k/SKILL.md; e $P plugin add ./my-plugin; e $P plugin; e $P plugin add kit@$PWD/market; e $P plugin add kit@./market; e $P plugin add nope@./market; e $P plugin add ./market; e $P plugin; e $P plugin off my-plugin; e $P plugin; e $P skills; e $P plugin on my-plugin; e $P plugin update; e $P skills; e $P prompt; e $P plugin remove my-plugin; e $P plugin remove my-plugin; e $P plugin; git init -q g; cp -r my-plugin g/p; (cd g; git add .; git -c user.name=a -c user.email=a@a commit -qm 1); e $P plugin add "file://$PWD/g:p"; e $P plugin add "$PWD/g:p"; e $P plugin""",
)
case(
    "docs: rpc",
    """$P serve > /dev/null 2>&1 & for i in $(seq 100); do [ -S $HOME/.cheaphand/server.sock ] && break; sleep 0.05; done; python3 - <<'X'
import socket,os,json,time
s=socket.socket(socket.AF_UNIX); s.connect(os.environ["HOME"]+"/.cheaphand/server.sock"); f=s.makefile("rw")
def w(l): f.write(l+"\\n"); f.flush()
w('{"jsonrpc":"2.0","id":1,"method":"session.open","params":{"cwd":"%s"}}'%os.getcwd())
sid=None; end=time.time()+20
while time.time()<end:
    l=json.loads(f.readline()); 
    if l.get("params",{}).get("event") in ("delta","usage","title","sessions","settings","intents"): continue
    print(json.dumps(l))
    if l.get("id")==1: sid=l["result"]["session"]; w(json.dumps({"jsonrpc":"2.0","id":2,"method":"session.prompt","params":{"session":sid,"text":"What is in this project?"}}))
    if l.get("params",{}).get("event")=="idle": break
X
$P stop""",
    model=[say("Nothing.")],
)
case(
    "docs: cache.toml",
    E1 + """cat > $HOME/.cheaphand/cache.toml <<'X'
before = "1m"        # how long before the end one goes out; else a fifth of the time, at most 2m
most = 20            # how many in a row; else until they cost what the cache is worth
min_tokens = 10000   # none for a smaller conversation; else 4096
background = "30m"   # for how long a command in the background counts

[models."claude-*"]  # * stands for any text, and the name that says most of the model wins
lasts = "5m"         # how long the provider keeps it
before = "75s"

[models."gemini-*"]  # nothing is known of these, so none goes out until you say how long
lasts = "10m"

[models."gpt-6-luna"]
on = false
X
e $P -p "do it"; e $P doctor; sed -i s/10000/x/ $HOME/.cheaphand/cache.toml; e $P -p "do it"; e $P doctor; e $P config""",
    model=[say("a"), say("b")],
)
case(
    "docs: completions and help",
    E1 + 'for s in bash zsh fish elvish powershell; do $P completions $s | md5sum; done; e $P completions; e $P completions x; bash -c "source <($P completions bash); complete -p | grep cheap"',
)


# ---------------------------------------------------------------- requests by chance

SKIP = {
    "server.stop",
    "server.info",
    "runtime.install",
    "session.login",
    "session.mcp_login",
    "pull.list",
    "pull.read",
    "pull.look",
    "pull.update",
    "pull.post",
    "link.begin",
    "link.end",
    "session.quota",
    "move.nothing",
    "notes.nothing",
    "intents.nothing",
}
table = {}
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../docs/rpc.md")):
    m = re.match(r"\| (`[a-z_.]+\.[a-z_]+`(?:, `[a-z_.]+`)*) \|(?: [ABa-z, ]+ \|)? ([^|]*)\|", l)
    if m:
        for name in re.findall(r"`([^`]+)`", m[1]):
            table[name] = re.findall(r"`([a-z_]+)`", m[2])
METHODS = [m for m in wire.METHODS if m not in SKIP]
BIG = [0, 1, -1, 2**31, 2**32, 2**53, 2**63 - 1, 2**63, 2**64 - 1, 2**64, 1e300, 0.5, -0.0]
TEXT = [
    "",
    " ",
    "a",
    "x" * 3000,
    "\u0000",
    "\n\n",
    "../..",
    "/",
    "~",
    ".",
    "ünï \U0001f600",
    "\u202e",
    "a\tb\r\nc",
    "%s$(x)`y`",
    "-",
    "--",
    "all",
    "default",
    "null",
    "0",
    "1",
    "-1",
    "99999999999999999999",
    "\ud7ff",
    "a,b",
    "[pill:1]",
    "@ask",
    "/clear",
    "$1",
]
NAMES = {
    "session": ["$S", "$S", "$S", "$S", "$T", "3a4088d6-0000-4000-8000-000000000000", "../x", ""],
    "sessions": [["$T"], [], ["x"], ["../../x"], ["$S", "$S"]],
    "cwd": ["$W", "$W", "$W/a", "$W/nowhere", "", ".", "$W/a.txt"],
    "root": ["$W", "$W/a", "", "$W/nowhere"],
    "path": ["a.txt", "a/b.txt", "../out", "$W/hostname", "", "a", "new\nline", "x" * 300, "$W/a.txt"],
    "mode": ["chat", "plan", "autopilot", "ask", "edits", "auto", "all", "never", "nope"],
    "decision": ["once", "always", "deny", "x"],
    "verdict": ["allow", "ask", "deny", "x"],
    "rule": ["bash(npm test:*)", "bash(", "x", "", "a/b", "bash(*)", "bash(rm:*)"],
    "keep": ["session", "project", "everywhere", "x"],
    "to": ["pin", "unpin", "clear", "back", "draft", 1, "x"],
    "key": ["model", "theme", "compact_at", "paste_pill", "nope", "", "prompt", "tools", "machines", "autopilot_turns", "bash_timeout", "output_limit", "agent_depth", "text_size", "allow"],
    "name": ["lean", "ask", "x", "../x", "", "a b", "own", "main"],
    "of": ["lean", "x", "full"],
    "id": ["1", 1, 2, "$S", "x", "b1"],
    "data": ["QUJD", "%%", "", "QQ"],
    "at": ["1", "x", "back", 0, 5, "2"],
    "get": ["names", "uses", "symbols", "x"],
    "text": TEXT,
    "seconds": BIG,
    "cols": BIG,
    "rows": BIG,
    "at_once": BIG,
    "most": BIG,
    "line": ["/usage", "/compact", "x", "/nope", 3, 0],
    "then": [[], [{"method": "rename", "params": {"title": "x"}}], [{"method": "nope"}], [{"method": "models"}], 5],
    "change": [
        {"do": d, **m}
        for d in [
            "title",
            "text",
            "ready",
            "draft",
            "move",
            "agree",
            "not_yet",
            "reopen",
            "stand",
            "pin",
            "unread",
            "tag",
            "link",
            "unlink",
            "attach",
            "detach",
            "add",
            "reply",
            "resolve",
            "remove",
            "prompt",
            "looked",
            "dealt",
            "x",
        ]
        for m in [
            {},
            {
                "text": "a",
                "on": True,
                "tag": "t",
                "id": 1,
                "standing": "done",
                "url": "http://x",
                "title": "T",
                "root": "",
                "at": {"file": "a.txt", "line": 1},
                "code": "x",
                "parent": "$T",
                "before": "x",
            },
            {"text": 5, "on": 5, "id": "x", "tag": ""},
        ]
    ],
    "env": [{}, {"A": "b"}, 5],
    "files": [True, False, [], ["a"]],
    "take": [{"session": "$S"}, {"session": "$T", "alone": True, "bare": True}, {}],
    "command": ["true", "echo hi", "exit 3", ""],
    "title": TEXT,
}


def value(r, name):
    if r.random() < 0.12:
        return r.choice(BIG + TEXT + [None, True, False, [], {}, [[]], {"a": 1}])
    if name in NAMES:
        return r.choice(NAMES[name])
    return r.choice([True, False, "x", 1, ""])


def plan(seed):
    r = random.Random(seed)
    out = []
    for _ in range(150):
        m = r.choice(METHODS)
        p = {}
        if m.startswith("session.") and m not in ("session.list", "session.find", "session.open", "session.delete", "session.losses"):
            p["session"] = r.choice(NAMES["session"])
        for f in table.get(m, []):
            if r.random() < 0.85:
                p[f] = value(r, f)
        if r.random() < 0.05:
            p[r.choice(list(NAMES))] = value(r, "x")
        if m == "session.open":
            p.pop("env", None)
        if m in ("session.delete", "session.archive", "session.close", "session.leave", "intents.change") and r.random() < 0.7:
            continue
        if m == "folder.worktree":
            continue
        out.append((m, p))
    return out


def own(text):
    """What is new in a folder has a number that nobody shares."""
    return re.sub(r"\.new-\d+-\d+", ".new-N", text)


def fill(v, names):
    if isinstance(v, str):
        for k, x in names.items():
            v = v.replace(k, x)
        return v
    if isinstance(v, list):
        return [fill(x, names) for x in v]
    if isinstance(v, dict):
        return {k: fill(x, names) for k, x in v.items()}
    return v


def go(s, steps, out):
    s.write("work/a.txt", "one\ntwo\n")
    s.write("work/a/b.txt", "b\n")
    s.run("rm -rf .git; git init -q -b main .; git add .; git commit -qm 1")
    c = s.client()
    try:
        S = c.new()
        s.moment()
        T = c.new()
        c.turn(S)
        names = {"$S": S, "$T": T, "$W": s.work}
        for i, (m, p) in enumerate(steps):
            c.last += 1
            c.raw(json.dumps({"jsonrpc": "2.0", "id": c.last, "method": m, "params": fill(p, names)}))
            v = c.answer(c.last, m)
            time.sleep(0.02)
            out.append((m, p, v))
        out.append(("alive", {}, {"result": s.watcher().ask("server.info")["result"]["protocol"]}))
    except (wire.Missing, OSError) as e:
        out.append(("BROKE", steps[len(out)] if len(out) < len(steps) else "", {"error": str(e)[:1500]}))


def requests(seeds):
    for seed in seeds:
        steps = plan(seed)
        outs = []
        for program in (RUST, OURS):
            s = wire.Side("ours" if program == OURS else "Rust", program, {})
            out = []
            go(s, steps, out)
            mask = wire.Mask(s)
            res = []
            for m, p, v in out:
                try:
                    res.append(json.dumps(json.loads(wire.masked(mask, json.dumps(v))), sort_keys=False))
                except Exception:
                    res.append(mask.text(json.dumps(v)))
            err = open(s.dir + "/errors").read()
            code = s.process.poll()
            for c in s.clients:
                c.close()
            left = s.end()
            outs.append((out, res, err, code, left))
        a, b = outs
        bad = 0
        for i in range(max(len(a[1]), len(b[1]))):
            x = a[1][i] if i < len(a[1]) else "none"
            y = b[1][i] if i < len(b[1]) else "none"
            # Which of two faults is named, see differences.md.
            if own(x) != own(y) and not ("-32602" in x and "-32602" in y):
                bad += 1
                if bad <= 12:
                    k = next((n for n in range(min(len(x), len(y))) if x[n] != y[n]), 0)
                    k = max(0, k - 60)
                    print("  ", i, a[0][i][0] if i < len(a[0]) else "", json.dumps(a[0][i][1] if i < len(a[0]) else "")[:200])
                    print("      Rust", x[k : k + 260])
                    print("      ours", y[k : k + 260])
        fell = [w for w, side in (("Rust", a), ("ours", b)) if side[3] is not None or side[4]]
        print("seed %d: %d answers, %d differ%s" % (seed, len(a[1]), bad, ", %s fell: %s %s" % (" and ".join(fell), a[2], b[2]) if fell else ""), flush=True)


# ---------------------------------------------------------------- killed at any moment


def ours_running(home):
    out = []
    for p in glob.glob("/proc/[0-9]*/environ"):
        try:
            if ("CHEAPHAND_HOME=" + home).encode() in open(p, "rb").read():
                out.append(open(p.replace("environ", "cmdline"), "rb").read().replace(b"\0", b" ").decode()[:80])
        except OSError:
            pass
    return out


def one(who, seed):
    r = random.Random(seed)
    s = wire.Side(who, {"rust": RUST, "ours": OURS}[who], {})
    notes = []
    try:
        s.write("work/a.txt", "one\n")
        s.run("rm -rf .git; git init -q -b main .; git add .; git commit -qm 1")
        c = s.client()
        S = c.new()
        c.turn(S, {"say": "First."})
        bash = lambda x: {"tool": "bash", "args": {"command": x}}
        c.say(S, wire.steps(bash("echo two >> a.txt; sleep 0.3"), {"say": "Now more. " * 5}, bash("sleep 0.2; echo three >> a.txt"), bash("seq 1 2000"), {"say": "Second."}))
        if r.random() < 0.5:
            c.send("session.prompt", session=S, text="and later", queue=True)
        what = r.choice(["server", "server", "runtime", "term", "group"])
        time.sleep(r.random() * 2.5)
        if what == "runtime":
            for p in glob.glob("/proc/[0-9]*/environ"):
                try:
                    if ("CHEAPHAND_HOME=" + s.home).encode() in open(p, "rb").read() and b"copilot-runtime" in open(p.replace("environ", "cmdline"), "rb").read():
                        os.kill(int(p.split("/")[2]), 9)
                except OSError:
                    pass
            time.sleep(0.5)
        elif what == "term":
            s.process.terminate()
            s.process.wait(30)
        else:
            s.process.kill()
            s.process.wait(30)
        if what != "runtime":
            if r.random() < 0.3:
                time.sleep(r.random())
            try:
                s.start()
            except SystemExit as e:
                return what, "doesn't start: " + str(e)
            for _ in range(500):
                try:
                    c = s.client()
                    break
                except OSError:
                    time.sleep(0.02)
        for p in glob.glob(s.home + "/**/*.json", recursive=True) + glob.glob(s.home + "/*.json"):
            try:
                json.loads(open(p).read() or "{}")
            except Exception:
                notes.append("broken " + os.path.relpath(p, s.home).split("/")[-1])
        l = c.ask("session.list")["result"]["sessions"]
        if not any(x["id"] == S for x in l):
            notes.append("not in the list")
        o = c.ask("session.open", resume=S)
        if "error" in o:
            notes.append("can't be opened: " + o["error"]["message"][:200])
        else:
            if what == "runtime":
                pass
            else:
                c.event("ready", S)
            time.sleep(0.5)
            c.ask("session.prompt", session=S, text="go " + json.dumps({"steps": [{"say": "Third."}]}))
            end = time.time() + 40
            while time.time() < end:
                with c.more:
                    got = [json.loads(x) for x in c.lines]
                if any(v.get("params", {}).get("event") == "answer" and v["params"].get("text") == "Third." for v in got):
                    break
                time.sleep(0.05)
            else:
                notes.append("no answer after")
            c.quiet(0.4)
            with c.more:
                got = [json.loads(x) for x in c.lines]
            ev = [v["params"] for v in got if v.get("method") == "event"]
            users = [e["text"][:10] for e in ev if e["event"] == "user"]
            if not users[:1] or not any(e["event"] == "answer" and e.get("text") == "First." for e in ev):
                notes.append("lost the first turn")
            for e in ev:
                if e["event"] == "error":
                    notes.append("error: " + e["text"][:120] if "text" in e else "error " + json.dumps(e)[:150])
        left = [x for x in ours_running(s.home) if "sleep" in x or "seq" in x]
        if left:
            notes.append("still runs: %s" % left)
    except (wire.Missing, OSError) as e:
        notes.append("MISSING " + str(e)[:300])
    finally:
        err = open(s.dir + "/errors").read()
        if "trap" in err or "panic" in err:
            notes.append("FELL: " + err[:800])
        for c in s.clients:
            c.close()
        x = s.end()
        if x:
            notes.append(x)
        t = time.time()
        left = ours_running(s.home)
        while left and time.time() - t < 3:
            time.sleep(0.1)
            left = ours_running(s.home)
        if left:
            notes.append("left behind: %s" % left)
    return what, "; ".join(sorted(set(notes))) or "fine"


def main():
    words = [a for a in REST if not a.startswith("-")]
    if "--requests" in REST:
        return requests([int(a) for a in words])
    if "--kills" in REST:
        for who in ("rust", "ours"):
            n = collections.Counter(one(who, seed) for seed in range(int(words[0]), int(words[1])))
            print(who)
            for k, v in sorted(n.items()):
                print("  ", v, *k)
        return
    with open(TOP + "/clock.c", "w") as f:
        f.write(CLOCK)
    can_jump = subprocess.run(["cc", "-shared", "-fPIC", "-o", TOP + "/clock.so", TOP + "/clock.c"]).returncode == 0
    n = bad = 0
    for c in CASES:
        if words and not any(w in c["name"] for w in words) or c["mount"] and os.getuid() or c["name"].startswith("clock") and not can_jump:
            continue
        a, b = run(RUST, c), run(OURS, c)
        n += 1
        bad += a != b
        print("the same" if a == b else "DIFFERS ", c["name"], flush=True)
        if a != b:
            print(cli.differ(a, b))
        elif "-v" in REST:
            print(a)
    print("%d cases, %d differ" % (n, bad))


try:
    main()
finally:
    subprocess.run(["chmod", "-R", "u+rwX", TOP])
    shutil.rmtree(TOP, ignore_errors=True)
