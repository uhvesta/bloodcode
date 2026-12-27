#!/usr/bin/env python3
"""Runs the tests that can have changed, and as many at once as the machine has room for.

    scripts/test.py                  all but easel, which needs clang and a Vulkan
    scripts/test.py term/ agent/     those of some packages
    scripts/test.py --all            also what passed before and hasn't changed since
    scripts/test.py --list           says what would run, and runs nothing
    scripts/test.py --full cli/      measures speed and memory at full size, with the limits of a quiet machine

`blood test` remembers a test only if nothing that it reaches can touch the machine, which is a
quarter of ours. But for each test it tells a hash of all the code that the test reaches. So this
keeps the hash of what passed, with that of whatever else such a test can tell: the files beside the
code, the programs it starts, the Copilot runtime, the variables it is given, and what is installed.
A test runs again as soon as one of them is another. What fails is never kept. Not seen are files
elsewhere on the machine and the time of day, so --all runs everything, as the checks at GitHub do.

`blood test` also goes through one package after another, with as many tests at once as there are
processors. Most of ours wait for a program or a clock, so here packages run side by side.
"""
import argparse
import concurrent.futures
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
VERSION = 3
# So many of what a test passed with are kept, so that nothing runs again when a change is taken back.
KEEP = 8
BLOOD = shutil.which('blood') or os.path.expanduser('~/.blood/bin/blood')
TIMES = '--times' in sys.argv
# These measure what the program takes.
MEASURES = ('cli.speed.tests.', 'cli.many.tests.')
# The files whose tests start the program itself, and those whose tests start one of the helpers in
# testkit/, by how they get them. The others are told of a program that isn't there, so a test that
# starts one all the same fails, and none is skipped for a change that it depends on.
PROGRAM, HELPER = 'program', 'helper'
STARTS = {PROGRAM: re.compile(r'\bcli\.(kit|pty)\.'), HELPER: re.compile(r'\b(program\("|with_sums\(|noting\()')}
NONE = '/this/test/is/not/said/to/start/a/program'
# No tests need `pictures`, and easel's need clang 19 with scripts/cc.
WITHOUT = {'easel'}
# The variables that tests are given. They see no others, so a run can't hang on one that nobody knows of.
GIVEN = re.compile(
    r'^(PATH|HOME|USER|LOGNAME|SHELL|TMPDIR|TERM|COLORTERM|LANG|LC_\w+|TZ|DISPLAY|WAYLAND_DISPLAY|XDG_\w+|SSL_\w+|\w+_PROXY|\w+_proxy|CI|CC|CXX'
    r'|BLOOD_\w+|CHEAPHAND_\w+|SIMILAR_GOLD|UPDATE_\w+|SHOW|FIRST|SLOWER|TURNS|ROUNDS|SESSIONS)$'
)
# These stand for programs whose own hash counts, or say only where numbers go.
COUNTED = ('CHEAPHAND_TEST_PROGRAM', 'CHEAPHAND_TEST_PROGRAMS', 'CHEAPHAND_TEST_NUMBERS', 'SLOWER')
# What the programs that tests start read of a user.
READ = ('~/.gitconfig', '~/.config/git/config', '~/.config/git/ignore', '~/.ssh/config', '/etc/gitconfig', '/etc/ssh/ssh_config')
# One `blood test` runs as many tests at once as there are processors. These packages mostly wait for
# other programs, so they are split. A test always is in the same part, whose code is compiled already.
PARTS = {'testkit': 3, 'server': 2, 'cli program': 2}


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


def beside_the_code():
    """All that isn't code: what tests compare with, or read as a user's files, and how things are built."""
    out = subprocess.run(['git', 'ls-files', '-coz', '--exclude-standard'], cwd=HERE, capture_output=True, check=True).stdout
    names = sorted(n for n in out.decode().split('\0') if n and (not n.endswith('.blood') or n.endswith(('package.blood', 'workspace.blood'))) and not n.startswith('.github/'))
    return hash_of(*(x for n in names for x in (n, file_hash(HERE / n))))


def told_by_files():
    """What the file of a test says of it, by what the test is called: the tests of those files that read
    code as text and a hash of all code, and those of the files that start a program."""
    known, readers, starts, code = set(), set(), {of: set() for of in STARTS}, []
    for at in sorted(HERE.glob('*/**/*.blood')):
        text = at.read_text()
        code += [str(at.relative_to(HERE)), text]
        if not at.name.endswith('_tests.blood'):
            continue
        space = re.search(r'^namespace ([\w.#]+)', text, re.M)[1]
        called = {f'{space}.{n}' for n in re.findall(r'^test "((?:[^"\\]|\\.)+)"', text, re.M)}
        known |= called
        if re.search(r'\bFs\.\w+\("[^"]*\.blood"|"[^"]*\$[^"]*\.blood"', text):
            readers |= called
        for of, how in STARTS.items():
            if how.search(text):
                starts[of] |= called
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
        deps = re.search(r'\bdeps: \[(.*?)\]\s*(?:,\s*test_deps|,?\s*\})', says, re.S)
        todo += [d for d in re.findall(r'name: "([a-z]+)"', deps[1] if deps else '') if (HERE / d).is_dir()]
    return out


def helpers():
    """The programs in testkit/ that tests start."""
    named = set()
    for at in HERE.glob('*/*_tests.blood'):
        named |= set(re.findall(r'\bprogram\("([a-z]+)"', at.read_text()))
    return sorted(named)


def build(which, at, made_of):
    """Builds it, unless it is there already, and gives its hash."""
    at.parent.mkdir(parents=True, exist_ok=True)
    of, now = at.with_name(at.name + '.of'), hash_of(VERSION, *made_of)
    if not (at.exists() and of.exists() and of.read_text() == now):
        of.unlink(missing_ok=True)
        # In a slot of its own, or each would make the next one start over.
        must('build', '--slot', f'for-{which}', which, '-o', str(at))
        of.write_text(now)
    return file_hash(at)


class Programs:
    """Builds what tests start, once, before any of them runs, and says what came of it."""

    def __init__(self, program_wanted, helpers_wanted, compiler):
        self.env = variables()
        given, helped = self.env.get('CHEAPHAND_TEST_PROGRAM'), self.env.get('CHEAPHAND_TEST_PROGRAMS')
        pool, program, some = concurrent.futures.ThreadPoolExecutor(), None, []
        if program_wanted:
            program = pool.submit(file_hash, given) if given else pool.submit(build, 'cli.main', BUILT / 'cheaphand', [compiler, *code_of('cli')])
            self.env.setdefault('CHEAPHAND_TEST_PROGRAM', str(BUILT / 'cheaphand'))
        if helpers_wanted and helped:
            some = [pool.submit(file_hash, p) for p in sorted(Path(helped).iterdir())]
        elif helpers_wanted:
            of = [compiler, *code_of('testkit')]
            some = [pool.submit(build, f'testkit.{n}.main', BUILT / 'helpers' / n, of) for n in helpers()]
            self.env['CHEAPHAND_TEST_PROGRAMS'] = str(BUILT / 'helpers')
        self.program = program
        self.helpers = some

    def of(self, test):
        return (
            hash_of(*(h.result() for h in self.helpers)) if test['starts'] & {HELPER} else '',
            self.program.result() if test['starts'] & {PROGRAM} else '',
        )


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
    runtime = env.get('CHEAPHAND_TEST_RUNTIME', '')
    beside = seen(os.path.dirname(runtime), all=True) if runtime else ''
    read = [file_hash(os.path.expanduser(f)) for f in READ]
    return hash_of(json.dumps(env, sort_keys=True), HERE, *programs, *read, file_hash(runtime), beside, *os.uname())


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

    def keep(self, name, key, ms):
        with self.lock:
            had = [k for k in self.tests.get(name, {}).get('keys', []) if k != key]
            self.tests[name] = {'keys': [key, *had][:KEEP], 'ms': ms}

    def forget(self, name, key, ms):
        with self.lock:
            had = [k for k in self.tests.get(name, {}).get('keys', []) if k != key]
            self.tests[name] = {'keys': had, 'ms': ms}

    def write(self):
        KEPT.parent.mkdir(parents=True, exist_ok=True)
        with self.lock, tempfile.NamedTemporaryFile('w', dir=KEPT.parent, delete=False) as f:
            json.dump({'version': VERSION, 'tests': self.tests}, f)
        os.replace(f.name, KEPT)


def lane_of(test):
    if test['name'].startswith(MEASURES):
        return 'measures'
    lane = ' '.join([package_of(test), *sorted(test['starts'])])
    n = PARTS.get(lane, 1)
    return lane if n == 1 else f'{lane} {int(hash_of(test["name"])[:8], 16) % n}'


def lanes(tests, memory):
    """What goes into one `blood test` each, that which takes longest first."""
    groups = {}
    for t in tests:
        groups.setdefault(lane_of(t), []).append(t)
    return sorted(groups.items(), key=lambda l: -sum(memory.took(t['name']) for t in l[1]))


def run(lane, tests, env):
    """Gives what came of each test: whether it passed, what it said, and how long it took."""
    args = [BLOOD, 'test', package_of(tests[0]) + '/', '--all-reaching', '--slot', f'test-{lane}'.replace(' ', '-'), '--json', '--exact', '--slowest', str(len(tests))]
    for t in tests:
        args += ['-k', t['name']]
    # All of a lane start the same.
    env = dict(env)
    if PROGRAM not in tests[0]['starts']:
        env['CHEAPHAND_TEST_PROGRAM'] = NONE
    if HELPER not in tests[0]['starts']:
        env['CHEAPHAND_TEST_PROGRAMS'] = NONE
    r = subprocess.run(args, cwd=HERE, text=True, capture_output=True, env=env)
    try:
        must('check')
        told = json.loads(r.stdout)
    except ValueError:
        return {t['name']: (False, (r.stdout + r.stderr).strip(), 0) for t in tests}
    took = {s['name']: s['elapsed_ms'] for s in told.get('slowest', [])}
    by_name = {c['name']: c for c in told.get('choices', [])}
    out = {}
    for t in tests:
        c = by_name.get(t['name'])
        if c is None:
            out[t['name']] = (False, 'it never ran: ' + (told.get('text') or json.dumps(told.get('refusals')) or r.stderr).strip(), 0)
            continue
        seen = c.get('observation') or {}
        good = c.get('cached') or seen.get('stop') == 'Complete'
        why = '\n'.join(x for x in (c.get('refusal'), seen.get('detail'), seen.get('stdout'), seen.get('stderr')) if x)
        out[t['name']] = (bool(good), why or seen.get('stop', ''), took.get(t['name'], 0))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('packages', nargs='*')
    p.add_argument('--all', action='store_true')
    p.add_argument('--list', action='store_true')
    p.add_argument('--full', action='store_true')
    p.add_argument('--times', action='store_true', help='says when each part is through')
    p.add_argument('--lanes', type=int, default=int(os.environ.get('LANES', 0)) or max(2, os.cpu_count()))
    a = p.parse_args()
    # Beside others a test takes longer, and what measures does so with fewer sessions.
    slower = os.environ.get('SLOWER', '3')
    began = time.monotonic()
    known = packages()
    chosen = [x.strip('/') for x in a.packages] or known
    for x in chosen:
        if x not in known:
            sys.exit(f'No tests in {x}')

    # What is run has to be what was listed.
    while True:
        now = state()
        must('check')
        told = json.loads(must('test', '--list', '--json', '--all-reaching', '--slot', 'test-list', *(x + '/' for x in known)))
        found, readers, code, starts = told_by_files()
        if state() == now:
            break
    tests = [t for t in told['choices'] if package_of(t) in chosen]
    for t in tests:
        # In doubt it starts and reads whatever there is.
        doubt = t['name'] not in found
        t['starts'] = {of for of in STARTS if doubt or t['name'] in starts[of]}
        t['reads'] = doubt or t['name'] in readers
    memory = Memory()
    whole = (VERSION, told['compiler_hash'], told['target'], beside_the_code(), around())
    programs = Programs(any(PROGRAM in t['starts'] for t in tests), any(HELPER in t['starts'] for t in tests), told['compiler_hash'])
    keys, todo, bad = {}, [], []

    def slower_of(test):
        return '1' if a.full and lane_of(test) == 'measures' else slower if package_of(test) == 'cli' else ''

    def choose(some):
        """Those that are to run, of tests whose programs are there."""
        for t in some:
            keys[t['name']] = hash_of(*whole, t['cone'], slower_of(t), code if t['reads'] else '', *programs.of(t))
        some = [t for t in some if a.all or not memory.passed(t['name'], keys[t['name']])]
        todo.extend(some)
        return some

    measures = [t for t in tests if lane_of(t) == 'measures'] if a.full else []
    # What starts nothing, what starts helpers, and what starts the program, which takes longest to build.
    kinds = [[], [], []]
    for t in tests:
        if t not in measures:
            kinds[2 if PROGRAM in t['starts'] else 1 if t['starts'] else 0].append(t)
    if a.list:
        choose(tests)
        print(f'{len(todo)} of {len(tests)} tests to run', *sorted(t['name'] for t in todo), sep='\n')
        return 0
    with concurrent.futures.ThreadPoolExecutor(a.lanes) as pool:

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
                same = state() == now
                for name, (good, why, ms) in job.result().items():
                    if good and same:
                        memory.keep(name, keys[name], ms)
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
    print(f'\n{len(todo) - len(bad)} passed, {len(bad)} failed, {len(tests) - len(todo)} unchanged since they passed, in {time.monotonic() - began:.1f} s')
    for name in sorted(bad):
        print(f"  blood test '{name}' --engine native")
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
