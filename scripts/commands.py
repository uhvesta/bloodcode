#!/usr/bin/env python3
"""Records what the commands do on the real server and Copilot runtime, in the tests of
cli/real_record_tests.blood, and writes it down as Blood source. The kept tests play one side of it each:

    testkit/commands_tape_tests.blood       what the chat asked of the server, and what it heard
    server/commands_tape_tests.blood        what came to the hub, and what it said and ordered
    agent/core/commands_tape_tests.blood    what the engine was ordered, and what it told

    scripts/commands.py             writes them anew
    scripts/commands.py --check     says where the real thing does otherwise by now

$BLOODCODE_TEST_RUNTIME names the runtime. `--from DIR` takes what was recorded there before, and
`--keep DIR` leaves what is recorded now in it. scripts/honest.py checks these and the recordings of
scripts/tape.py at once.
"""
import argparse, difflib, os, pathlib, re, sys, tempfile
import tape as scenes

HERE = pathlib.Path(__file__).resolve().parent.parent
REAL = 'cli/real_record_tests.blood'
UUID = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')
PILL = re.compile(r'"event":"pill","id":"([0-9a-f]{6})"')
# The run of each test of testkit/commands.blood, by the name of its constant there.
RUNS = ['new', 'after_two_turns', 'while_it_works', 'while_it_asks', 'while_it_is_summarized', 'forked', 'rewound', 'side', 'intent', 'helper',
        'waits_works', 'waits_works_side', 'waits_works_intent', 'waits_summary', 'waits_summary_side', 'waits_summary_intent',
        'kind_side', 'kind_intent', 'kind_helper', 'setup', 'plugins', 'begin_or_leave', 'put_away']


def load(folder, name):
    """The two logs of a run, with what is another one each time made the same."""
    ops = (folder / f'{name}.ops').read_text().split('\n')
    _, world, path = ops[0].split('\t')
    ops = [l for l in ops[1:] if l]
    trace = [l for l in (folder / f'{name}.trace').read_text().split('\n') if l]
    ids, pills, starts = {}, {}, 0
    for l in trace:
        # A session is called as the played hub calls it: by when it was started.
        kind, who, what = (l.split('\t', 2) + [''])[:3]
        if kind == 'start':
            # It counts those that are taken up again too.
            starts += 1
            if not what:
                ids.setdefault(who, f'session-{starts}')
        for m in PILL.finditer(l):
            pills.setdefault(m[1], f'{len(pills) + 1:06x}')
    others = {}

    def plain(t):
        t = t.replace(path, '/w/bin').replace(world, '/w')
        t = UUID.sub(lambda m: ids.get(m[0]) or others.setdefault(m[0], f'id-{len(others) + 1}'), t)
        for was, now in pills.items():
            t = re.sub(rf'(?<![0-9a-f]){was}(?![0-9a-f])', now, t)
        t = re.sub(r'\b1[789]\d{11}\b', '1800000000000', t)
        t = re.sub(r'("(?:ms|duration_ms|elapsed|took)":)\d+', r'\g<1>1', t)
        t = re.sub(r'(127\.0\.0\.1|localhost):\d+', r'\1:1', t)
        return re.sub(r'(\\?"(?:ago|context)\\?":)\d+', r'\g<1>1000', t)

    # The trace comes first: the names are numbered in the order in which the server made them.
    trace = [plain(l) for l in trace]
    return [plain(l) for l in ops], trace


def sums(line):
    """A diff names its files by a sum of what is in them, which holds the names of folders, and a file
    that the chat wrote of itself holds what came when it did."""
    if '"event":"wrote"' in line or '"event":"altered"' in line:
        line = re.sub(r'"diff":"(\\.|[^"\\])*"', '"diff":""', line)
    return re.sub(r'index [0-9a-f]{7}\.\.[0-9a-f]{7}', 'index 1..2', line)


def canon(lines, left):
    """What of the chat's side is the same in every run: what comes by itself comes when it does."""
    lines = [sums(l) for l in lines]
    # Where the runtime is on the machine.
    lines = [re.sub(r'("key":"runtime","kind":"text","value":")[^"]*/copilot-runtime"', r'\1/w/copilot-runtime"', l) for l in lines]
    # What the agent is told of the machine it is on.
    lines = [re.sub(r'(\\+nSystem: )(macOS|Linux)(?=\\+n)', r'\1here', l) for l in lines]
    # How long the parts of a context are, which hang on how long the names of folders are.
    lines = [re.sub(r'(\\*",)\d+\]', r'\g<1>1]', l) for l in lines]
    lines = [re.sub(r'"(input|output|cached|input_tokens|output_tokens|tokens|before|after|chars|size)":\d+', r'"\1":1', l) for l in lines]
    lines = [l for l in lines if not (l.startswith('e\t') and l.split('\t', 2)[1] in left)]
    asks = [l for l in lines if l.startswith('?\t')]
    answers = sorted((l for l in lines if l.startswith('a\t')), key=lambda l: int(l.split('\t')[1]))
    return asks + answers + sorted(set(l for l in lines if l.startswith('e\t'))) + [l for l in lines if l[:1] in '=w']


def hasty(trace):
    """The sessions that are left as soon as they were given something: how much such a one still says
    is a matter of chance."""
    asked = [l for l in trace if l.startswith('<\t')]
    return {m[1] for a, b in zip(asked, asked[1:]) if '"method":"session.prompt"' in a and '"method":"session.leave"' in b
            for m in [re.search(r'"session":"([^"]*)"', b)] if m}


def canon_trace(lines):
    """The same of the engines' side: what each was ordered, in order, and what any told."""
    lines = [l for l in lines if l.split('\t', 2)[1] not in hasty(lines)]
    mine = [l for l in lines if l.startswith('give\t') and '\tstir ' not in l and '\ttake_back ' not in l]
    told = [re.sub(r'"(input|output|cached|context|tokens|before|after|turn)":("[^"]*"|\d+)', r'"\1":1', re.sub(r'(\\*",)\d+\]', r'\g<1>1]', l))
            for l in lines if l.startswith('e\t') and '"event":"usage"' not in l and '"event":"delta"' not in l]
    return sorted(mine) + sorted(set(sums(l) for l in told))


def raw(text):
    marks = '#'
    while '"' + marks in text:
        marks += '#'
    return f'r{marks}"{text}"{marks}'


def tape(namespace, what, runs):
    """A module with these runs of lines. A line is made of pieces, which the runs share."""
    pieces, where, out = [], {}, []
    for name, lines in runs.items():
        of = []
        for line in lines:
            for piece in re.split(r'(?<=\},)', line):
                if not piece:
                    continue
                if piece not in where:
                    pieces.append(piece)
                    where[piece] = len(pieces)
                of.append(where[piece])
            of.append(0)
        rows = [' '.join(f'{n},' for n in of[i:i + 24]) for i in range(0, len(of), 24)]
        out.append(f'\npub const {name.upper()}: [u16; {len(of)}] = [\n    ' + '\n    '.join(rows) + '\n]\n')
    head = f'/// Written by scripts/commands.py, never by hand: {what}.\nnamespace {namespace}\n\n'
    table = f'pub const PIECES: [str; {len(pieces)}] = [\n' + ''.join(f'    {raw(p)}\n' for p in pieces) + ']\n'
    return head + table + ''.join(out)


def starts(runs):
    """What each start of a session gave, by the number of the run and of the start in it."""
    arms = []
    for run, name in enumerate(RUNS):
        n = 0
        for line in runs[name]:
            kind, _, what = line.split('\t', 2)
            if kind == 'started':
                n += 1
                arms.append(f'        ({run}, {n}) => {raw(what)}\n')
    return ('\npub fn started(run: u64, n: u64) -> str {\n    match (run, n) {\n' + ''.join(arms)
            + '        _ => "{}"\n    }\n}\n')


def engine(logs):
    """Of each run what concerns its engines, and what its model was found to have been given."""
    runs = {}
    for name, (ops, trace) in logs.items():
        of = [l for l in trace if l.split('\t', 1)[0] in ('started', 'give', 'order', 'leave') or l.startswith('e\t') and '"event":"delta"' not in l and '"event":"usage"' not in l]
        runs[name] = of + [l for l in ops if l.startswith('=\t')]
    return runs


def read_tape(file):
    """The runs that are in a module that `tape` wrote."""
    text = file.read_text()
    table = text[text.index('pub const PIECES'):]
    pieces = [m[2] for m in re.finditer(r'^    r(#+)"(.*?)"\1$', table, re.M | re.S)]
    runs = {}
    for m in re.finditer(r'^pub const (\w+): \[u16; \d+\] = \[(.*?)\]', text, re.M | re.S):
        lines, now = [], ''
        for n in (int(x) for x in m[2].replace(',', ' ').split()):
            if n == 0:
                lines.append(now)
                now = ''
            else:
                now += pieces[n - 1]
        runs[m[1].lower()] = lines
    return runs


def recorded(folder):
    """The variables with which the tests write down into `folder` what they see."""
    scenes.runtime()
    folder.mkdir(parents=True, exist_ok=True)
    # A run adds to what is there.
    for old in [*folder.glob('*.trace'), *folder.glob('*.ops')]:
        old.unlink()
    return {'BLOODCODE_RECORD': str(folder)}


def read(folder):
    return {name: load(folder, name) for name in RUNS}


def checked(logs):
    """Says whether the runs in these logs went as the recordings have it. False where one didn't."""
    chat = {name: ops for name, (ops, _) in logs.items()}
    was, there, bad = read_tape(HERE / 'testkit' / 'commands_tape_tests.blood'), read_tape(HERE / 'server' / 'commands_tape_tests.blood'), 0
    for name in RUNS:
        left = hasty(there.get(name, [])) | hasty(logs[name][1])
        for side, a, b in [('the chat', canon(was.get(name, []), left), canon(chat[name], left)),
                           ('the engines', canon_trace(there.get(name, [])), canon_trace(logs[name][1]))]:
            if a == b:
                continue
            bad += 1
            print(f'== {name}, {side}: the real thing does otherwise by now')
            for line in list(difflib.unified_diff(a, b, 'recorded', 'real', n=0, lineterm=''))[:20]:
                print(line[:400])
            # Where in them, as one line may hold all settings.
            for x, y in zip(a, b):
                if x != y and len(x) > 400:
                    words = difflib.SequenceMatcher(None, x.split(' '), y.split(' '), autojunk=False).get_opcodes()
                    for how, i, j, k, l in [w for w in words if w[0] != 'equal'][:10]:
                        print(f"at word {i}: recorded {' '.join(x.split(' ')[max(0, i - 8):j + 8])[:400]!r}\n      real {' '.join(y.split(' ')[max(0, k - 8):l + 8])[:400]!r}")
                    break
    if bad:
        print('Record them anew with scripts/commands.py, and read what changed.', file=sys.stderr)
    else:
        print(f'The commands do as in the recordings of their {len(RUNS)} runs')
    return not bad


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument('--check', action='store_true')
    args.add_argument('--from', dest='source')
    args.add_argument('--keep')
    args = args.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        temp = pathlib.Path(temp)
        folder = pathlib.Path(args.source or args.keep or temp / 'record').resolve()
        if not args.source:
            scenes.tests(temp, [REAL], 'commands', recorded(folder))
        logs = read(folder)
    if args.check:
        sys.exit(0 if checked(logs) else 1)
    chat = {name: ops for name, (ops, _) in logs.items()}
    (HERE / 'testkit' / 'commands_tape_tests.blood').write_text(tape('testkit.commands.tape', 'what the chat of each test of testkit/commands.blood asked and heard', chat))
    hub = {name: trace for name, (_, trace) in logs.items()}
    (HERE / 'server' / 'commands_tape_tests.blood').write_text(tape('server.commands.tape', 'what came to the hub in each test of testkit/commands.blood, and what it said and ordered', hub) + starts(hub))
    (HERE / 'agent' / 'core' / 'commands_tape_tests.blood').write_text(tape('agent.commands.tape', 'what the engine of each test of testkit/commands.blood was ordered, and what it told', engine(logs)))
    for name, (_, trace) in logs.items():
        print(name, len(chat[name]), len(trace))


if __name__ == '__main__':
    main()
