#!/usr/bin/env python3
"""Refuses tests whose results Blood can't keep, unless docs/slow-tests.txt says why they can't be otherwise.

    scripts/fast_tests.py [BASE]     looks at all tests, and runs those that are new or other since BASE
                                     (origin/main) twice: the second time nothing may run
    scripts/fast_tests.py --no-run   only looks
    scripts/fast_tests.py --write    writes the numbers of docs/slow-tests.txt anew, and keeps its reasons

Blood keeps what came of a test if nothing that it can reach touches the machine: files, programs, the
network, the clock, the environment, or memory in the raw. All that it can reach counts, also what it
never does. One line in a helper, such as `std.text.clear`, can take a thousand tests out of that. So
this looks at every test, and not only at those that are new.

Those that hold our recordings to the real Copilot runtime are known by their names, see CONTRACT in
scripts/test.py. Three lists hold the others that need the machine. scripts/runtime_tests.txt has those
that need that runtime besides. scripts/real_tests.txt has those that hold recordings to the real machine, one a line
with ` | ` and the reason. Any other one stands with a reason in docs/slow-tests.txt, by its file, or has the reason
itself:

    test "a thing of the machine" {
        // slow: the kernel decides it
"""
import json
import os
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / 'scripts'))
sys.dont_write_bytecode = True
import test as runner  # noqa: E402

LEDGER = HERE / 'docs' / 'slow-tests.txt'
LINE = re.compile(r'^(\S+\.blood) +(\d+) +(\S.*)$')
START = re.compile(r'^test "((?:[^"\\]|\\.)+)"', re.M)
# Said of a new test where its tier says only that something is wrong.
CAUSES = [
    (r'TempDir|\bFs\.|rt\.(write|make_dirs|read)', 'uses files: give it their texts, or hold them in `rt.Holds`, see rt/held.blood'),
    (r'rt\.Real|sys\.Host|SystemFs', 'is given the whole machine: provide `rt.Still` and `rt.Holds`, or nothing at all'),
    (r'Clock\.(Live|now)|\bsleep\(', 'asks for the time: provide `std.sys.Clock.Fixed`'),
    (r'MemFs|Env\.Fixed|Tasks\.Deterministic', 'uses a stand-in with a state, which Blood takes for the machine: give it values'),
    (r'heap_allocs|std\.perf', 'counts memory: have `@budget(max_heap_allocs: ..)` on a function that the test calls, or `max_steps` for time'),
]


def git(*a):
    return subprocess.run(['git', *a], cwd=HERE, text=True, capture_output=True, check=True).stdout


def tests_of(text):
    """The text of each test of a file, by its full name."""
    space = re.search(r'^namespace ([\w.#]+)', text, re.M)
    marks = [*START.finditer(text)]
    ends = [*(m.start() for m in marks[1:]), len(text)]
    return {f'{space[1]}.{m[1]}': text[m.start():end].split('\n}', 1)[0] for m, end in zip(marks, ends)} if space else {}


def ledger():
    """How many tests of a file may be slow, and why."""
    out = {}
    for n, line in enumerate(LEDGER.read_text().splitlines() if LEDGER.exists() else [], 1):
        if line and not line.startswith('#'):
            m = LINE.match(line)
            if not m:
                sys.exit(f'docs/slow-tests.txt:{n}: not a file, a number and a reason')
            out[m[1]] = (int(m[2]), m[3])
    return out


def write(slow, said):
    head = [l for l in (LEDGER.read_text().splitlines() if LEDGER.exists() else []) if l.startswith('#')]
    wide = max(map(len, slow), default=0)
    rows = [f'{f:{wide}} {n:3} {said.get(f, (0, "TODO"))[1]}' for f, n in sorted(slow.items())]
    LEDGER.write_text('\n'.join([*head, *rows, '']))


def blood(names):
    """Runs them in the parts and build slots of scripts/test.py, so that what it just compiled and kept is there."""
    parts = {}
    for n in names:
        parts.setdefault(runner.part_of(n), []).append(n)

    def run(part):
        args = [runner.BLOOD, 'test', *sorted({n.split('.')[0] + '/' for n in parts[part]}), '--all-reaching', '--json', '--exact', '--slot', f'test-native-{part}']
        return subprocess.run([*args, *(x for n in parts[part] for x in ('-k', n))], cwd=HERE, text=True, capture_output=True)

    all = {'failed': 0, 'refused': 0, 'picked': 0, 'executed': 0, 'choices': []}
    with ThreadPoolExecutor(2) as pool:
        for r in pool.map(run, parts):
            try:
                told = json.loads(r.stdout)
            except ValueError:
                sys.exit((r.stdout + r.stderr).strip())
            for k in all:
                all[k] += told[k]
    return all


def main():
    argv = sys.argv[1:]
    base = next((a for a in argv if not a.startswith('--')), 'origin/main')
    now = {}
    for at in sorted(HERE.glob('*/**/*_tests.blood')):
        f = str(at.relative_to(HERE))
        now |= {n: (f, t) for n, t in tests_of(at.read_text()).items()}
    known = runner.packages()
    told = json.loads(runner.listed(runner.list_slot(), known))
    tier = {c['name']: c['tier'] for c in told['choices']}
    if not tier:
        sys.exit(f'Blood lists no tests: {json.dumps(told["refusals"])[:2000]}')
    # Those that hold our recordings to the real runtime, which scripts/test.py never runs.
    sessions = {n for n in tier if n.startswith(runner.CONTRACT)} | set(runner.WITH_RUNTIME.read_text().splitlines())
    if not all(tier.values()):
        # This compiler only tells it of a test that ran. Those for the runtime may not have.
        ran = runner.kept_tiers(runner.hash_of(told['compiler_hash'], runner.state()))
        tier |= dict.fromkeys(sessions, 'HostEffectful') | ran
        if unknown := [n for n, t in tier.items() if not t]:
            sys.exit(f'This Blood tells the tier of a test only once it ran: run scripts/test.py --all before. {len(unknown)} did not, such as {unknown[0]}')
    touches = {n for n, t in tier.items() if t not in runner.KEPT_BY_BLOOD}
    real = runner.real_tests()
    slow = touches - sessions - real
    excused = {n for n in slow if n in now and re.search(r'// slow: \S', now[n][1])}
    of_file = Counter(now[n][0] if n in now else '?' for n in slow - excused)
    said = ledger()
    if '--write' in argv:
        write(of_file, said)
        said = ledger()
    bad = [f'scripts/real_tests.txt gives no reason for {l.split(" | ")[0]}' for l in (runner.REAL.read_text().splitlines() if runner.REAL.exists() else []) if l.strip() and not l.partition(' | ')[2].strip()]
    bad += [f'scripts/real_tests.txt has {n}, which touches nothing of the machine or is no more' for n in sorted(real - touches)]
    # A checkout at GitHub has no history in which the two meet.
    met = subprocess.run(['git', 'merge-base', base, 'HEAD'], cwd=HERE, text=True, capture_output=True)
    fork = met.stdout.strip() or git('rev-parse', '--verify', f'{base}^{{commit}}').strip()
    before = {}
    for f in git('diff', '--name-only', '--diff-filter=AM', '--no-renames', fork, '--', '*_tests.blood').split():
        old = subprocess.run(['git', 'show', f'{fork}:{f}'], cwd=HERE, text=True, capture_output=True)
        before[f] = tests_of(old.stdout) if old.returncode == 0 else {}
    for f in git('ls-files', '-o', '--exclude-standard', '--', '*_tests.blood').split():
        before[f] = {}
    for f, n in sorted(of_file.items()):
        may, why = said.get(f, (0, ''))
        if n <= may:
            if why == 'TODO':
                bad.append(f'docs/slow-tests.txt gives no reason for {f}')
            continue
        # Those that are new or other are named first: one of them it will be.
        mine = sorted(x for x in slow - excused if x in now and now[x][0] == f)
        fresh = [x for x in mine if f in before and before[f].get(x) != now[x][1]] or mine
        lines = [f'{f}: {n} tests touch the machine, and docs/slow-tests.txt lets {may}. Of them:']
        for x in fresh[:12]:
            cause = next((w for rx, w in CAUSES if re.search(rx, now[x][1])), 'reaches something of the machine through what it calls')
            lines.append(f'    {x} ({tier[x]}) {cause}')
        if len(fresh) > 12:
            lines.append(f'    and {len(fresh) - 12} more')
        bad.append('\n'.join(lines))
    less = [f'{f} ({n} now {of_file.get(f, 0)})' for f, (n, _) in said.items() if of_file.get(f, 0) < n]
    new = sorted(n for n, (f, t) in now.items() if f in before and before[f].get(n) != t and n in tier and n not in touches)
    if new and not bad and '--no-run' not in argv:
        first = blood(new)
        if first['failed'] or first['refused'] or first['picked'] < len(new):
            fails = [c['name'] for c in first['choices'] if not c.get('cached') and (c.get('observation') or {}).get('stop') != 'Complete']
            bad.append(f'of the new tests {first["failed"]} failed, and {len(new) - first["picked"]} never ran: {", ".join(fails)[:1500]}')
        elif (again := blood(new))['executed']:
            bad.append('though nothing changed, these ran again: ' + ', '.join(c['name'] for c in again['choices'] if not c['cached'])[:1500])
    for b in bad:
        print('refused:', b)
    if less:
        print('Fewer are slow than docs/slow-tests.txt says. scripts/fast_tests.py --write lowers it:', ', '.join(less))
    keeps = len(tier) - len(touches)
    print(f'{len(tier)} tests: {keeps} touch nothing of the machine, {len(sessions & tier.keys())} need the Copilot runtime, {len(real)} hold recordings to the machine, '
          f'and {len(slow)} are in docs/slow-tests.txt; {len(new)} new or other ones of the first kind; {len(bad)} refused')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
