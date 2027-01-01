#!/usr/bin/env python3
"""Runs the tests that can have changed, and as many at once as the machine has room for.

    scripts/test.py                  all but easel, which needs clang and a Vulkan
    scripts/test.py term/ agent/     those of some packages
    scripts/test.py --all            also what passed before and hasn't changed since
    scripts/test.py --list           says what would run, and runs nothing
    scripts/test.py --full cli/      measures speed and memory at full size, with the limits of a quiet machine
    scripts/test.py --runtime        only those that need the Copilot runtime, see scripts/runtime_tests.txt
    scripts/test.py --real           also the few that hold recordings to the machine, see scripts/real_tests.txt

`blood test` remembers a test only if nothing that it reaches can touch the machine: the native ones.
For them nothing counts but their code, so Blood's own memory is used, and they all go into one run.
`rt.Still` and `rt.Holds` give a test a machine and files that are code too, see rt/held.blood.
docs/slow-tests.txt says why the others can't be so.

What git, a shell or the disk answered is recorded, and the native tests go by that. Those in
scripts/real_tests.txt ask the real ones whether they still answer so. They run with --real and with
--all, as at GitHub. Otherwise it is only said how many are due since something they reach has changed.

For the others all the code of the package and of those under it counts, or only what the test reaches
where Blood's list tells a hash of that. So this keeps that hash
of what passed, with that of whatever else such a test can tell: the files that its package and those under it
have or name, the programs it starts, the Copilot runtime, the variables it is given, and what is
installed. A test runs again as soon as one of them is another. What fails is never kept. Not seen are
files elsewhere on the machine and the time of day, so --all runs all of these, as the checks at
GitHub do.

Each run of `blood test` in a slot of its own checks all code anew, which takes longer than most tests.
So there is one for all tests that start the same programs, and not one for each package. Most of these
tests wait for a program or a clock, so more of them run at once than there are processors.
"""
import argparse
import concurrent.futures
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
KEPT = HERE / 'build' / 'passed-tests.json'
BUILT = HERE / 'build' / 'for-tests'
# Goes up when what is kept, or what goes into a hash, changes.
VERSION = 6
# So many of what a test passed with are kept, so that nothing runs again when a change is taken back.
KEEP = 8
BLOOD = shutil.which('blood') or os.path.expanduser('~/.blood/bin/blood')
TIMES = '--times' in sys.argv
# These measure what the program takes.
MEASURES = ('cli.real.speed.',)
# What a test starts, by how it gets that: the whole program, the one without a window, or a helper in
# testkit/. It counts if the test says so, or what it calls in its own file. The others are told of a
# program that isn't there, so a test that starts one all the same fails, and none is skipped for a
# change that it depends on.
WHOLE, HEADLESS, HELPER = 'whole', 'headless', 'helper'
STARTS = {
    WHOLE: re.compile(r'\bcli\.(pty\.|kit\.(whole|released)\()'),
    HEADLESS: re.compile(r'\bcli\.kit\.(program|bloodcode|shell)\('),
    HELPER: re.compile(r'\b(program\("|with_sums\(|noting\()'),
}
GIVES = {WHOLE: 'BLOODCODE_TEST_PROGRAM', HEADLESS: 'BLOODCODE_TEST_HEADLESS', HELPER: 'BLOODCODE_TEST_PROGRAMS'}
NONE = '/this/test/is/not/said/to/start/a/program'
# No tests need `pictures`, and easel's need clang 19 with scripts/cc.
WITHOUT = {'easel'}
# The variables that tests are given. They see no others, so a run can't hang on one that nobody knows of.
GIVEN = re.compile(
    r'^(PATH|HOME|USER|LOGNAME|SHELL|TMPDIR|TERM|COLORTERM|LANG|LC_\w+|TZ|DISPLAY|WAYLAND_DISPLAY|XDG_\w+|SSL_\w+|\w+_PROXY|\w+_proxy|CI|CC|CXX'
    r'|BLOOD_\w+|BLOODCODE_\w+|UPDATE_\w+|SHOW|FIRST|SLOWER|TURNS|ROUNDS|SESSIONS)$'
)
# What a test says that can't do here what it is for, see `untested` in testkit/world.blood.
UNTESTED = re.compile(r'^Not tested: (.+)$', re.M)
# These stand for programs whose own hash counts, or say only where numbers go.
COUNTED = ('BLOODCODE_TEST_PROGRAM', 'BLOODCODE_TEST_HEADLESS', 'BLOODCODE_TEST_PROGRAMS', 'BLOODCODE_TEST_NUMBERS', 'SLOWER')
# What the programs that tests start read of a user.
READ = ('~/.gitconfig', '~/.config/git/config', '~/.config/git/ignore', '~/.ssh/config', '/etc/gitconfig', '/etc/ssh/ssh_config')
# The tiers of tests whose results Blood keeps.
KEPT_BY_BLOOD = {'Pure', 'TargetPure', 'Sandboxed'}
# The tests that do nothing without the Copilot runtime. One that isn't in it fails where there is none,
# so that it can't be forgotten: then it would run nowhere at GitHub.
WITH_RUNTIME = HERE / 'scripts' / 'runtime_tests.txt'
# Those that hold what the native ones go by to the real machine, each with its reason.
REAL = HERE / 'scripts' / 'real_tests.txt'
# Those that hold our recordings to the real runtime. scripts/tape.py runs testkit/contract*_tests.blood
# whole, and scripts/commands.py cli/real_record_tests.blood: they also look at what was said there. So
# none of them runs here, with the runtime or without.
CONTRACT = ('testkit.taped: ', 'testkit.the runtime: ', 'cli.real.record.')
LEDGER = HERE / 'docs' / 'slow-tests.txt'
# The tier of each test that ran, for scripts/fast_tests.py where the list doesn't tell it.
TIERS = HERE / 'build' / 'tiers.json'
NO_RUNTIME = "$BLOODCODE_TEST_RUNTIME doesn't name"
# The native ones go in parts, each with a build slot of its own that it always has: `blood test` compiles
# what it runs in one process, most of it one after the other, which leaves most processors idle.
PARTS = {'term': 'term', 'desktop': 'desktop', 'view': 'term', 'agent': 'agent',
         **dict.fromkeys(('server', 'testkit', 'cli', 'client', 'names', 'review'), 'server')}
# So many tests that wait for something run at once in one lane.
WAITING = max(8, 2 * (os.cpu_count() or 4))
# Blood compares the code with how it was when a slot was made. The more has changed since, the longer
# the list takes: 3 s on the first day, 50 s after a day's work. So there are two slots for it, and once
# it takes this many seconds the other one is made new in the background, for the runs after that.
SLOW = 12
SLOT = HERE / 'build' / 'list-slot'
# Says which grammars there are, which scripts/colors.sh builds. The tests of `dye` read code with them.
GRAMMARS = HERE / 'build' / 'grammars' / 'made'


def blood(*args, **more):
    return subprocess.run([BLOOD, *args], cwd=HERE, text=True, capture_output=True, **more)


def must(*args):
    from_ = time.monotonic()
    r = blood(*args)
    if TIMES:
        print(f'{time.monotonic() - from_:7.1f} s  blood {" ".join(args)[:90]}', file=sys.stderr)
    if r.returncode:
        sys.exit((r.stdout + r.stderr).strip())
    return r.stdout


def packages():
    files = subprocess.run(['git', 'ls-files', '-co', '--exclude-standard', '*_tests.blood'], cwd=HERE, text=True, capture_output=True, check=True)
    return sorted({f.split('/')[0] for f in files.stdout.split()} - WITHOUT)


def hash_of(*parts):
    h = hashlib.sha256()
    for p in parts:
        p = p if isinstance(p, bytes) else str(p).encode()
        h.update(len(p).to_bytes(8, 'big') + p)
    return h.hexdigest()


def file_hash(at):
    try:
        with open(at, 'rb') as f:
            return hashlib.file_digest(f, 'sha256').hexdigest()
    except OSError:
        return '-'


def stands_on(package):
    """It and all packages that it or its tests stand on."""
    todo, seen = [package], set()
    while todo:
        one = todo.pop()
        if one in seen:
            continue
        seen.add(one)
        todo += [d for d in re.findall(r'name: "([a-z]+)"', (HERE / one / 'package.blood').read_text()) if (HERE / d).is_dir()]
    return seen


class Beside:
    """What isn't code: what tests compare with, or read as a user's files, and how things are built. A
    package can tell those files that are in it or in one that it stands on, and those that the code of
    these names, by themselves or by a folder that they are in."""
    # A path of more than one part, one that goes on with what a variable holds, and a name alone that is
    # opened right there. Many a made up project has a README.md too.
    PATH = re.compile(r'[\w.-]+(?:/[\w.-]+)+|[\w.-]+(?=/\$)')
    OPENED = re.compile(r'\b(?:read|list|open|stat|exists|resolve|text_of_file|canonical|is_dir|is_file)\w*\("([\w.-]+)/?"')

    def __init__(self):
        out = subprocess.run(['git', 'ls-files', '-coz', '--exclude-standard'], cwd=HERE, capture_output=True, check=True).stdout
        names = sorted(n for n in out.decode().split('\0') if n and (HERE / n).is_file())
        self.files = [n for n in names if not n.endswith('.blood') and not n.startswith('.github/')]
        self.hashes, self.said, self.code = {}, {}, {}
        for n in names:
            if n.endswith('.blood') and '/' in n:
                text = (HERE / n).read_text()
                self.code.setdefault(n.split('/')[0], []).extend((n, text))
                # Of most lines one look tells that there is no path. On them all the patterns take seconds.
                lines = [l for l in text.splitlines() if ('/' in l or '("' in l) and not l.lstrip().startswith('//')]
                self.said.setdefault(n.split('/')[0], set()).update(
                    self.PATH.findall('\n'.join(l for l in lines if '/' in l)), self.OPENED.findall('\n'.join(l for l in lines if '("' in l)))

    def hash(self, name):
        if name not in self.hashes:
            self.hashes[name] = file_hash(HERE / name)
        return self.hashes[name]

    def names_of(self, package):
        under = stands_on(package)
        said = set().union(*(self.said.get(p, ()) for p in under))
        # The first ones say how all is built.
        out = ['workspace.blood', 'package.lock', *(f'{p}/package.blood' for p in sorted(under))]
        for n in self.files:
            parts = n.split('/')
            if parts[0] in under or any('/'.join(parts[:i]) in said for i in range(1, len(parts) + 1)):
                out.append(n)
        return out

    def code_of(self, package):
        """In place of a cone."""
        return hash_of(*(x for p in sorted(stands_on(package)) for x in self.code.get(p, [])))

    def of(self, package):
        return hash_of(*(x for n in self.names_of(package) for x in (n, self.hash(n))))


def told_by_files():
    """What the file of a test says of it: which tests there are, which read code as text, a hash of all
    code, and what each test starts."""
    known, readers, starts, code = set(), set(), {}, []
    for at in sorted(HERE.glob('*/**/*.blood')):
        text = at.read_text()
        code += [str(at.relative_to(HERE)), text]
        if not at.name.endswith('_tests.blood'):
            continue
        space = re.search(r'^namespace ([\w.#]+)', text, re.M)[1]
        # The parts of the file: tests, and what they may call.
        tests, others = {}, {}
        for part in re.split(r'^(?=(?:pub |priv )?fn |test ")', text, flags=re.M)[1:]:
            t = re.match(r'test "((?:[^"\\]|\\.)+)"', part)
            if t:
                tests[f'{space}.{t[1]}'] = part
            else:
                others.setdefault(re.match(r'(?:pub |priv )?fn (?:\w+\.)?(\w+)', part)[1], []).append(part)
        direct = {n: {of for of, how in STARTS.items() if any(how.search(p) for p in ps)} for n, ps in others.items()}
        calls = {n: {w for p in ps for w in re.findall(r'\w+', p.split('\n', 1)[-1] if '\n' in p else p)} & others.keys() for n, ps in others.items()}
        for name, part in tests.items():
            has, todo, seen = {of for of, how in STARTS.items() if how.search(part)}, set(re.findall(r'\w+', part)) & others.keys(), set()
            while todo:
                n = todo.pop()
                seen.add(n)
                has |= direct[n]
                todo |= calls[n] - seen
            starts[name] = has
        known |= tests.keys()
        if re.search(r'\bFs\.\w+\("[^"]*\.blood"|"[^"]*\$[^"]*\.blood"', text):
            readers |= tests.keys()
    return known, readers, hash_of(*code), starts


def code_of(package):
    """What a program of this package is made of: its code and that of all packages it stands on."""
    todo, seen, out = [package], set(), []
    while todo:
        one = todo.pop()
        if one in seen:
            continue
        seen.add(one)
        for at in sorted((HERE / one).rglob('*.blood')):
            if not at.name.endswith('_tests.blood'):
                out += [str(at.relative_to(HERE)), at.read_bytes()]
        says = (HERE / one / 'package.blood').read_text()
        deps = re.search(r'\bdeps: \[(.*?)(?:\btest_deps|\Z)', says, re.S)
        todo += [d for d in re.findall(r'name: "([a-z]+)"', deps[1] if deps else '') if (HERE / d).is_dir()]
    return out


def helpers():
    """The programs in testkit/ that tests start."""
    named = set()
    for at in HERE.glob('*/*_tests.blood'):
        named |= set(re.findall(r'\bprogram\("([a-z]+)"', at.read_text()))
    return sorted(named)


def build(which, at, made_of, dev=False):
    """Builds it, unless it is there already, and gives its hash. `made_of` says what it is made of now."""
    at.parent.mkdir(parents=True, exist_ok=True)
    mode = 'dev' if dev else 'release'
    of, now = at.with_name(at.name + '.of'), hash_of(VERSION, mode, *made_of())
    if not (at.exists() and of.exists() and of.read_text() == now):
        of.unlink(missing_ok=True)
        # In a slot of its own, or each would make the next one start over.
        slot = f'for-{which}-dev' if dev else f'for-{which}'
        extra = ['--dev'] if dev else []
        must('build', *extra, '--slot', slot, which, '-o', str(at))
        # Otherwise somebody wrote meanwhile, and nobody knows what is in it.
        if hash_of(VERSION, mode, *made_of()) == now:
            of.write_text(now)
    return file_hash(at)


class Programs:
    """Builds what tests start, once, before any of them runs, and says what came of it."""

    def __init__(self, wanted, compiler, dev=True):
        self.env, self.made, self.compiler, self.dev = variables(), {}, compiler, dev
        self.root = (BUILT / 'dev') if dev else BUILT
        self.also(wanted)

    def also(self, wanted):
        wanted, compiler, dev, root = wanted - self.made.keys(), self.compiler, self.dev, self.root
        pool = concurrent.futures.ThreadPoolExecutor()
        for of, main, name in ((WHOLE, 'cli.main', 'bloodcode'), (HEADLESS, 'cli.headless.main', 'headless/bloodcode')):
            if of in wanted:
                given = self.env.get(GIVES[of])
                self.made[of] = [pool.submit(file_hash, given) if given else pool.submit(build, main, root / name, lambda: [compiler, *code_of('cli')], dev)]
                self.env.setdefault(GIVES[of], str(root / name))
        if HELPER in wanted:
            given = self.env.get(GIVES[HELPER])
            if given:
                self.made[HELPER] = [pool.submit(file_hash, p) for p in sorted(Path(given).iterdir())]
            else:
                self.made[HELPER] = [pool.submit(build, f'testkit.{n}.main', root / 'helpers' / n, lambda: [compiler, *code_of('testkit')], dev) for n in helpers()]
                self.env[GIVES[HELPER]] = str(root / 'helpers')

    def wait(self):
        for some in self.made.values():
            concurrent.futures.wait(some)

    def of(self, test):
        return [x for of in sorted(test['starts']) for x in (of, *(p.result() for p in self.made[of]))]


def variables():
    out = {k: v for k, v in os.environ.items() if GIVEN.match(k)}
    # A shell in a shell often names the same folders again.
    out['PATH'] = ':'.join(dict.fromkeys(d for d in out.get('PATH', '').split(':') if d))
    return out


def seen(dir, all=False):
    """The programs of a folder, by their times and sizes: enough to tell that one is another."""
    parts = []
    try:
        for f in sorted(os.scandir(dir), key=lambda f: f.name):
            try:
                st = f.stat()
                if f.is_file() and (all or os.access(f, os.X_OK)):
                    parts += [f.name, st.st_mtime_ns, st.st_size]
            except OSError:
                pass
    except OSError:
        pass
    return hash_of(*parts)


def around():
    """What tests can tell of the machine: their variables, the programs they may start, and the runtime."""
    env = {k: v for k, v in variables().items() if k not in COUNTED}
    programs = [seen(d) for d in env['PATH'].split(':')]
    runtime = env.get('BLOODCODE_TEST_RUNTIME', '')
    beside = seen(os.path.dirname(runtime), all=True) if runtime else ''
    read = [file_hash(os.path.expanduser(f)) for f in READ]
    return hash_of(json.dumps(env, sort_keys=True), HERE, *programs, *read, file_hash(runtime), beside, file_hash(GRAMMARS), *os.uname())


def state():
    """Another one after anything was written here, also if it is as before again."""
    out = subprocess.run(['git', 'ls-files', '-coz', '--exclude-standard'], cwd=HERE, capture_output=True, check=True).stdout
    parts = []
    for n in sorted(set(out.decode().split('\0'))):
        try:
            st = os.stat(HERE / n, follow_symlinks=False)
            parts += [n, st.st_mtime_ns, st.st_size, st.st_ino]
        except OSError:
            parts.append(n)
    return hash_of(*parts)


def package_of(test):
    return test['name'].split('.')[0]


class Memory:
    def __init__(self):
        try:
            kept = json.loads(KEPT.read_text())
        except (OSError, ValueError):
            kept = {}
        self.tests = kept.get('tests', {}) if kept.get('version') == VERSION else {}
        self.lock = threading.Lock()

    def passed(self, name, key):
        return key in self.tests.get(name, {}).get('keys', [])

    def took(self, name):
        return self.tests.get(name, {}).get('ms', 1000)

    def why_not(self, name, key):
        """Why it did nothing, if that is what came of it with this."""
        return self.tests.get(name, {}).get('nothing', {}).get(key)

    def keep(self, name, key, ms, nothing=None, tier=None):
        with self.lock:
            was = self.tests.get(name, {})
            keys = [key, *(k for k in was.get('keys', []) if k != key)][:KEEP]
            tiers = {k: t for k, t in {**was.get('tiers', {}), key: tier}.items() if t and k in keys}
            self.tests[name] = {'keys': keys, 'ms': ms, **({'tiers': tiers} if tiers else {}), **({'nothing': {key: nothing}} if nothing else {})}

    def tier_of(self, name, key):
        """The tier that it ran in with this, if it did."""
        return self.tests.get(name, {}).get('tiers', {}).get(key)

    def forget(self, name, key, ms):
        with self.lock:
            had = [k for k in self.tests.get(name, {}).get('keys', []) if k != key]
            self.tests[name] = {'keys': had, 'ms': ms}

    def write(self):
        KEPT.parent.mkdir(parents=True, exist_ok=True)
        with self.lock, tempfile.NamedTemporaryFile('w', dir=KEPT.parent, delete=False) as f:
            json.dump({'version': VERSION, 'tests': self.tests}, f)
        os.replace(f.name, KEPT)


def kept_tiers(of):
    """The tiers of the tests that ran with this compiler and this code."""
    try:
        kept = json.loads(TIERS.read_text())
    except (OSError, ValueError):
        return {}
    return kept['tiers'] if kept.get('of') == of else {}


def keep_tiers(of, tiers):
    TIERS.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=TIERS.parent, delete=False) as f:
        json.dump({'of': of, 'tiers': {**kept_tiers(of), **tiers}}, f)
    os.replace(f.name, TIERS)


def listed(slot, known):
    return must('test', '--list', '--json', '--all-reaching', '--slot', slot, *(x + '/' for x in known))


def list_slot():
    try:
        return SLOT.read_text()
    except OSError:
        return 'test-list'


def renew(known):
    """Makes the slot that isn't used new, and has the next runs use it."""
    with open(SLOT.with_name('list-slot.lock'), 'w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return
        other = 'test-list-b' if list_slot() == 'test-list' else 'test-list'
        must('load', '.', '--slot', other)
        # The first one after it still takes long.
        listed(other, known)
        with tempfile.NamedTemporaryFile('w', dir=SLOT.parent, delete=False) as f:
            f.write(other)
        os.replace(f.name, SLOT)


def slow_files():
    """The files of docs/slow-tests.txt."""
    return {l.split()[0] for l in LEDGER.read_text().splitlines() if l and l[0] != '#'} if LEDGER.exists() else set()


def real_tests():
    """The names in scripts/real_tests.txt."""
    return {l.split(' | ')[0].strip() for l in REAL.read_text().splitlines() if l.strip()} if REAL.exists() else set()


def is_native(test):
    return test['tier'] in KEPT_BY_BLOOD and not test['starts']


def part_of(name):
    return PARTS.get(name.split('.')[0], 'desktop')


def lane_of(test):
    if is_native(test):
        return f'native {part_of(test["name"])}'
    return ' '.join(['measures' if test['name'].startswith(MEASURES) else 'waits', *sorted(test['starts'])])


def lanes(tests, memory):
    """What goes into one `blood test` each, that which takes longest first."""
    groups = {}
    for t in tests:
        groups.setdefault(lane_of(t), []).append(t)
    return sorted(groups.items(), key=lambda l: -sum(memory.took(t['name']) for t in l[1]))


def run(lane, tests, env):
    """Gives what came of each test: whether it passed, what it said, and how long it took. One that did
    nothing here has `None` in place of whether it passed, and why."""
    native = lane.startswith('native')
    # All of a lane start the same.
    env = dict(env)
    env.update({name: NONE for of, name in GIVES.items() if of not in tests[0]['starts']})
    if lane.startswith('waits'):
        env.setdefault('BLOOD_JOBS', str(WAITING))
    # With what a test says Blood neither uses nor keeps a result. So a native one says it only once it failed.
    out = went(lane, tests, env, [] if native else ['--show-output'])
    bad = [t for t in tests if not out[t['name']][0]] if native else []
    if bad:
        for name, (good, why, ms) in went(lane, bad, env, ['--show-output']).items():
            out[name] = (False, f'{why}\nIt passed when it ran once more: it depends on something that it must not.' if good else why, ms)
    return out


def went(lane, tests, env, how):
    args = [BLOOD, 'test', *sorted({package_of(t) + '/' for t in tests}), *how, '--all-reaching', '--slot', f'test-{lane}'.replace(' ', '-'), '--json', '--exact', '--slowest', str(len(tests))]
    for t in tests:
        args += ['-k', t['name']]
    r = subprocess.run(args, cwd=HERE, text=True, capture_output=True, env=env)
    try:
        told = json.loads(r.stdout)
    except ValueError:
        return {t['name']: (False, (r.stdout + r.stderr).strip(), 0) for t in tests}
    took = {s['name']: s['elapsed_ms'] for s in told.get('slowest', [])}
    by_name = {c['name']: c for c in told.get('choices', [])}
    out = {}
    for t in tests:
        c = by_name.get(t['name'])
        if c and c.get('tier'):
            t['ran_as'] = c['tier']
        if c is None:
            out[t['name']] = (False, 'it never ran: ' + (told.get('text') or json.dumps(told.get('refusals')) or r.stderr).strip(), 0)
            continue
        seen = c.get('observation') or {}
        good = c.get('cached') or seen.get('stop') == 'Complete'
        why = '\n'.join(x for x in (c.get('refusal'), seen.get('detail'), seen.get('stdout'), seen.get('stderr')) if x)
        if good and (nothing := UNTESTED.search(seen.get('stderr') or '')):
            out[t['name']] = (None, nothing[1], 0)
            continue
        out[t['name']] = (bool(good), why or seen.get('stop', ''), took.get(t['name'], 0))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('packages', nargs='*')
    p.add_argument('--all', action='store_true')
    p.add_argument('--list', action='store_true')
    p.add_argument('--full', action='store_true')
    p.add_argument('--fast', action='store_true', help='skip separate blood check for fast inner-loop iteration')
    p.add_argument('--times', action='store_true', help='says when each part is through')
    p.add_argument('--runtime', action='store_true', help='only those that need the Copilot runtime')
    p.add_argument('--real', action='store_true', help='also those that hold recordings to the real machine')
    p.add_argument('--no-measures', action='store_true', help='without those that measure speed and memory')
    p.add_argument('--renew', action='store_true', help=argparse.SUPPRESS)
    p.add_argument('--lanes', type=int, default=int(os.environ.get('LANES', 0)) or max(2, (os.cpu_count() or 4) // 3))
    a = p.parse_args()
    # Beside others a test takes longer, and what measures does so with fewer sessions.
    slower = os.environ.get('SLOWER', '3')
    began = time.monotonic()
    known = packages()
    if a.renew:
        return renew(known)
    scoped = bool(a.packages)
    chosen = [x.strip('/') for x in a.packages] or known
    if 'dye' in chosen:
        subprocess.run([HERE / 'scripts' / 'colors.sh'], check=True, stdout=sys.stderr)
    for x in chosen:
        if x not in known:
            sys.exit(f'No tests in {x}')

    compiler = must('-V')
    # What is run has to be what was listed, and with programs of the same code, which are built meanwhile.
    while True:
        now = state()
        found, readers, code, starts = told_by_files()
        programs = Programs({of for name, has in starts.items() if name.split('.')[0] in chosen for of in has}, compiler, dev=not a.full)
        from_ = time.monotonic()
        told = json.loads(listed(list_slot(), chosen if scoped else known))
        slow = time.monotonic() - from_ > SLOW
        if state() == now:
            break
        programs.wait()
    tests = [t for t in told['choices'] if package_of(t) in chosen]
    runtime = os.environ.get('BLOODCODE_TEST_RUNTIME')
    needs_it = set(WITH_RUNTIME.read_text().splitlines()) if WITH_RUNTIME.exists() else set()
    if a.runtime and not runtime:
        sys.exit("$BLOODCODE_TEST_RUNTIME doesn't name the Copilot runtime")
    real = real_tests()
    for at, names in (WITH_RUNTIME, needs_it), (REAL, real):
        if gone := sorted(n for n in names - {t['name'] for t in tests} if n.split('.')[0] in chosen):
            sys.exit('\n'.join([f'{at.relative_to(HERE)} has tests that are no more:', *gone]))
    tests = [t for t in tests if not t['name'].startswith(CONTRACT)]
    left_out = [t for t in tests if t['name'] in needs_it] if not runtime else []
    tests = [t for t in tests if (t['name'] in needs_it if a.runtime else runtime or t['name'] not in needs_it)]
    for t in tests:
        # In doubt it starts and reads whatever there is.
        doubt = t['name'] not in found
        t['starts'] = set(STARTS) if doubt else starts[t['name']]
        t['reads'] = doubt or t['name'] in readers
    if a.no_measures:
        tests = [t for t in tests if not t['name'].startswith(MEASURES)]
    memory = Memory()
    by_code = (VERSION, told['compiler_hash'], told['target'])
    beside, machine = Beside(), around()
    if not all(t['tier'] and t['cone'] for t in tests):
        slow_ones, codes = slow_files(), {p: beside.code_of(p) for p in {package_of(t) for t in tests}}
        for t in tests:
            t['tier'] = 'HostEffectful' if t['path'] in slow_ones else 'Pure'
            t['cone'] = codes[package_of(t)]
    files = {p: beside.of(p) for p in {package_of(t) for t in tests if not is_native(t)}}
    programs.also({of for t in tests for of in t['starts']})
    keys, todo, bad, skipped = {}, [], [], {}

    def slower_of(test):
        return '1' if a.full and lane_of(test).startswith('measures') else slower if package_of(test) == 'cli' else ''

    def choose(some):
        """Those that are to run, of tests whose programs are there."""
        for t in some:
            # Nothing but its code can make a native one come out otherwise.
            more = () if is_native(t) else (files[package_of(t)], machine, slower_of(t), code if t['reads'] else '', *programs.of(t))
            keys[t['name']] = hash_of(*by_code, t['cone'], *more)
            if not a.all and (why := memory.why_not(t['name'], keys[t['name']])):
                skipped.setdefault(why, []).append(t['name'])
        some = [t for t in some if a.all or not memory.passed(t['name'], keys[t['name']])]
        todo.extend(some)
        return some

    due = 0
    if not (a.all or a.real):
        # Their keys tell it, and they aren't in `todo`.
        apart = [t for t in tests if t['name'] in real]
        tests = [t for t in tests if t['name'] not in real]
        due = len(choose(apart))
        todo.clear()
    measures = [t for t in tests if lane_of(t).startswith('measures')] if a.full else []
    # What starts nothing goes first, then what starts one that is built sooner.
    kinds = [[], [], [], []]
    for t in tests:
        if t not in measures:
            kinds[3 if WHOLE in t['starts'] else 2 if HEADLESS in t['starts'] else 1 if t['starts'] else 0].append(t)
    if a.list:
        choose(tests)
        if due:
            print(f'{due} of {REAL.relative_to(HERE)} are due, which --real runs')
        print(f'{len(todo)} of {len(tests)} tests to run', *sorted(t['name'] for t in todo), sep='\n')
        return 0
    with concurrent.futures.ThreadPoolExecutor(a.lanes) as pool:
        # Of the code that no test reaches. After it the list would take ten times as long, so that comes first.
        check_args = ('check', *(x + '/' for x in chosen)) if scoped else ('check',)
        checked = None if a.fast else pool.submit(blood, *check_args)

        def begin(some):
            # Otherwise all that Blood runs on a machine shares as many places as there are processors, and
            # one group waits for the other although most of the tests only wait themselves.
            env = {**programs.env, 'BLOOD_JOBSERVER': 'off', 'SLOWER': '1' if a.full and some is measures else slower}
            return {pool.submit(run, lane, all, env): (lane, all) for lane, all in lanes(some, memory)}

        def take(jobs):
            for job in concurrent.futures.as_completed(jobs):
                lane, some = jobs[job]
                if a.times:
                    print(f'{time.monotonic() - began:7.1f} s: {lane} is through, {len(some)} tests', flush=True)
                same, ran_as = state() == now, {t['name']: t.get('ran_as') for t in some}
                for name, (good, why, ms) in job.result().items():
                    if good is None and why.startswith(NO_RUNTIME):
                        bad.append(name)
                        print(f'\nFAILED {name}\nIt needs the Copilot runtime, so it has to be in {WITH_RUNTIME.relative_to(HERE)}', flush=True)
                    elif good is None:
                        skipped.setdefault(why, []).append(name)
                        if same:
                            memory.keep(name, keys[name], ms, why, tier=ran_as.get(name))
                    elif good and same:
                        memory.keep(name, keys[name], ms, tier=ran_as.get(name))
                    elif not good:
                        memory.forget(name, keys[name], ms)
                        bad.append(name)
                        print(f'\nFAILED {name}\n{why}', flush=True)
                memory.write()

        jobs = {}
        for some in kinds:
            jobs |= begin(choose(some))
        if a.times:
            print(f'{time.monotonic() - began:7.1f} s: listed and built, {len(todo)} of {len(tests)} tests to run', flush=True)
        take(jobs)
        measures = choose(measures)
        take(begin(measures))
        if checked is not None and checked.result().returncode:
            bad.append('blood check')
            print(f'\nFAILED blood check\n{(checked.result().stdout + checked.result().stderr).strip()}', flush=True)
    keep_tiers(hash_of(told['compiler_hash'], now), {n: tier for n, tier in ((n, memory.tier_of(n, k)) for n, k in keys.items()) if tier} | {t['name']: t['ran_as'] for t in tests if 'ran_as' in t})
    nothing, ran = {n for all in skipped.values() for n in all}, {t['name'] for t in todo}
    print(f'\n{len(ran - nothing - set(bad))} passed, {len(bad)} failed, {len(nothing)} skipped, {len(tests) - len(ran | nothing)} unchanged since they passed, in {time.monotonic() - began:.1f} s')
    if left_out:
        print(f'{len(left_out)} tests need the Copilot runtime, which $BLOODCODE_TEST_RUNTIME names')
    if due:
        print(f'{due} tests that hold recordings to the real machine are due: scripts/test.py --real')
    for name in sorted(bad):
        print('  blood check' if name == 'blood check' else f"  blood test '{name}' --engine native")
    for why, names in sorted(skipped.items()):
        print(f'{len(names)} {"test" if len(names) == 1 else "tests"} did nothing: {why}')
    if slow and not scoped and 'CI' not in os.environ:
        # Only now: beside the tests it would have them wait for the processors.
        subprocess.Popen(['nice', '-n', '19', sys.executable, __file__, '--renew'], cwd=HERE, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
