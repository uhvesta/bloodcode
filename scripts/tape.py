#!/usr/bin/env python3
"""Writes down what the real Copilot runtime says in the tests of testkit/contract_tests.blood. The tests in
agent/core/ play that to our core from memory, and look that their mock of the runtime says the same.

    scripts/tape.py            writes agent/core/tapes_tests.blood anew
    scripts/tape.py --check    says where the runtime talks otherwise by now

$BLOODCODE_TEST_RUNTIME names the runtime. Names and times are made alike in each recording.
scripts/honest.py checks these and the recordings of scripts/commands.py at once.
"""
import json, os, pathlib, re, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent.parent
# Each file of scenes, with the file that its recordings go into.
SUITES = [(HERE / 'testkit' / f'{a}.blood', HERE / 'agent' / 'core' / f'{b}.blood') for a, b in (('contract_tests', 'tapes_tests'), ('contract_hooks_tests', 'tapes_hooks_tests'), ('contract_elsewhere_tests', 'tapes_elsewhere_tests'))]
# The engine and its client say these by themselves, and the core knows nothing of them.
ENGINES = {'connect', 'session.create', 'session.resume', 'session.options.update', 'session.detach'}
# The core reads none of these, so they are left out. Any other is kept, also one that is new.
UNREAD = {
    'ui.ephemeral_query', 'session.indexed_search', 'capabilities.changed', 'agent.interrupted', 'assistant.idle', 'assistant.message_start', 'assistant.streaming_delta',
    'assistant.tool_call_delta', 'assistant.turn_end', 'external_tool.completed', 'hook.end', 'hook.start', 'model.call_final_result',
    'model.call_finished', 'model.call_start', 'model.model_call_started', 'pending_messages.modified',
    'session.background_tasks_changed', 'session.custom_agents_updated', 'session.mcp_servers_loaded', 'session.skills_loaded',
    'session.start', 'session.tools_updated', 'session.usage_checkpoint', 'system.message',
}
UUID = re.compile(r'\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b')
TIME = re.compile(r'\b20\d\d-\d\d-\d\dT[\d:.]+(?:Z|[-+]\d\d:\d\d)')
FOLDER = re.compile(r'(?:/private)?/(?:tmp|var/folders)/[^"\s]*?blood-tmp-[\w-]+')
# What a server's session says that our core gets to hear.
SERVERS = {'permission.requested', 'permission.completed', 'elicitation.requested', 'elicitation.completed', 'session.mcp_server_status_changed'}
# What such a session is asked.
SERVING = ('session.mcp.', 'session.tools.execute', 'session.tools.getCurrentMetadata', 'session.tools.initialize', 'session.detach', 'session.delete')
# Of a text that nothing here looks at, such as the prompt, so much is kept.
LONG = 400
# Tools of the runtime's own. The mock offers them as recorded, whole, since their size is counted.
OWN = ('web_fetch', 'grep', 'glob', 'run_program')

# What the system message of another program says, whose session is gone on with.
THEIRS = 'You are another program.'


def spoken(log):
    """The messages of a log of scripts/wiretap.py, each with who said it, by when they were whole."""
    rest, out = {'>': '', '<': ''}, []
    for line in log.read_text().splitlines():
        _, who, piece = line.split(' ', 2)
        if '\ufffd' in piece:
            sys.exit(f'{log}: a letter was cut in two, record it again')
        rest[who] += piece
        while m := re.match(r'Content-Length: (\d+)\\n\\n', rest[who]):
            try:
                said, end = json.JSONDecoder().raw_decode(rest[who], m.end())
            except ValueError:
                break
            out.append((who, said))
            rest[who] = rest[who][end:]
    return out


def plain(v, key=''):
    """What is another one each time is always the same."""
    if isinstance(v, dict):
        return {UUID.sub('ID', k): plain(x, k) for k, x in v.items()}
    if isinstance(v, list):
        return [plain(x, key) for x in v]
    if isinstance(v, (int, float)) and not isinstance(v, bool) and re.search(r'(Ms|[dD]uration|[lL]atency|[tT]ime|At)$', key):
        return 1
    if isinstance(v, str):
        v = re.sub(r'(127\.0\.0\.1|localhost):\d+', r'\1:1', FOLDER.sub('/w', TIME.sub('2026-01-01T00:00:00.000Z', v)))
        v = re.sub(r'wait time: [\d.]+ seconds', 'wait time: 1.00 seconds', v)
        v = re.sub(r'(\{\{compacted:|/pills/)[0-9a-f]{6}', r'\1PILL', re.sub(r'/sessions/[^/\s]+/pills/', '/sessions/ID/pills/', v))
        return v if len(v) <= LONG else v[:LONG] + '…'
    return v


def lines_of(said, first=0):
    """What the core of the first session hears, and what it asked for, with `first` added to the numbers."""
    session, asked, out, servers = None, {}, [], {}
    for who, m in said:
        method, params = m.get('method'), m.get('params') or {}
        if who == '>':
            if method in ('session.create', 'session.resume') and not session:
                session = params['sessionId']
            # A session that runs a server asks about its calls, which our core hears of as its own.
            if method and method.startswith(SERVING) and params.get('sessionId') != session:
                servers[m['id']] = method
                out.append(['>s', method, {k: v for k, v in params.items() if k != 'sessionId'}])
            if method is None or params.get('sessionId') not in (session, None):
                continue
            asked[m['id']] = method
            if method not in ENGINES:
                out.append(['>', first + m['id'], method, {k: v for k, v in params.items() if k != 'sessionId'}])
        elif method == 'session.event' and params['sessionId'] == session and params['event']['type'] not in UNREAD:
            e = params['event']
            out.append(['<', e['type'], e.get('id', ''), e.get('data')] + (['ephemeral'] if e.get('ephemeral') else []))
        elif method == 'session.event' and params['event']['type'] in SERVERS:
            out.append(['<s', params['event']['type'], params['event'].get('data')])
        elif method is None and m.get('id') in servers:
            how = servers.pop(m['id'])
            out.append(['!s', how, m['error'].get('message', '')] if 'error' in m else ['=s', how, m.get('result')])
        elif method is None and m.get('id') in asked:
            if asked[m['id']] == 'session.options.update':
                out.append(['opened'])
            elif asked[m['id']] in ('session.create', 'session.resume') and 'error' in m:
                out.append(['!!', asked[m['id']], m['error'].get('message', '')])
            elif asked[m['id']] not in ENGINES:
                out.append(['!', first + m['id'], m['error'].get('message', '')] if 'error' in m else ['=', first + m['id'], m['result']])
    # It counts at times after a summary, and at times not.
    said = [l[1] if l[0] == '<' else '' for l in out]
    return [l for i, l in enumerate(out) if said[i] != 'session.shutdown' and not (said[i] == 'session.usage_info' and 'session.compaction_complete' in said[max(i - 2, 0):i])]


def named(lines):
    """With the names that it makes up numbered in the order in which they come."""
    names = {}
    return [UUID.sub(lambda m: names.setdefault(m[0], f'u{len(names) + 1}'), json.dumps(l, ensure_ascii=False, separators=(',', ':'))) for l in lines]


def asked_by(file):
    """What the model was asked, but for the prompt and the tools, which are ours: how many messages are
    the same as in the request before, and the rest."""
    out, was, before = [], [], None
    for r in json.loads(file.read_text()):
        now = [m for m in r['messages'] if m['role'] != 'system']
        same = next((i for i, (a, b) in enumerate(zip(was, now)) if a != b), min(len(was), len(now)))
        # Whether the prompt is that of the request before, and whether the tools are.
        head = [[m for m in r['messages'] if m['role'] == 'system'], r.get('tools')]
        # With the effort, where one is asked for.
        model = ' '.join(filter(None, [r['model'], r.get('reasoning_effort')]))
        out.append(['?', model, same, now[same:], [a == b for a, b in zip(head, before or [None, None])]])
        was, before = now, head
    return out


def own_of(file):
    """How the runtime offers those of its own, where a request has them."""
    found = {}
    for r in json.loads(file.read_text()):
        for t in r.get('tools') or []:
            if t['function']['name'] in OWN:
                found.setdefault(t['function']['name'], t)
    return [['own', n, found[n]] for n in OWN if n in found]


def theirs_in(file):
    """Whether the model was sent a word of the system message that the other program had."""
    return [['theirs', any(THEIRS in json.dumps(r['messages']) for r in json.loads(file.read_text()))]] if file.name == 'ELSEWHERE.asked' else []


def runtime():
    return os.environ.get('BLOODCODE_TEST_RUNTIME') or sys.exit("$BLOODCODE_TEST_RUNTIME doesn't name the Copilot runtime")


def tapped(folder):
    """The variables with which the scenes are written down into `folder`."""
    tap, logs = folder / 'tap.sh', folder / 'logs'
    tap.write_text(f"#!/bin/sh\nexport WIRETAP_LOGS='{logs}' WIRETAP_RUNTIME='{runtime()}'\nexec '{sys.executable}' '{HERE}/scripts/wiretap.py' \"$@\"\n")
    tap.chmod(0o755)
    logs.mkdir()
    return {'WIRETAP': str(tap), 'WIRETAP_LOGS': str(logs)}


def tests(folder, targets, slot, env):
    """Runs them in one build slot. No more worlds are at once than testkit has seats for, among all that run
    with the same folder."""
    seats = folder / 'seats'
    seats.mkdir(exist_ok=True)
    # These tests wait for a runtime or a clock. Without this, all that Blood runs on a machine shares as
    # many places as there are processors, and one test waits for the other. The seats say how many run.
    env = {'BLOOD_JOBSERVER': 'off', 'BLOOD_JOBS': os.environ.get('BLOOD_JOBS', '12'), 'BLOODCODE_TEST_SEATS': str(seats), **env}
    ran = subprocess.run([os.environ.get('BLOOD', 'blood'), 'test', *targets, '--slot', slot], cwd=HERE, capture_output=True, text=True,
                         env={**os.environ, **env})
    if ran.returncode:
        sys.exit('The tests fail on the real thing.\n' + (ran.stdout + ran.stderr)[-6000:])


def taken(folder, scenes):
    """What was written down of each scene of a file, by their names. A session that is opened again has a log for each time."""
    logs, out = folder / 'logs', {}
    for n in re.findall(r'taped\("(\w+)"', scenes.read_text()):
        found = sorted(logs.glob(f'{n}-*'))
        if not found:
            sys.exit(f'{n}: nothing was written down')
        lines = [l for i, log in enumerate(found) for l in lines_of(spoken(log), 1000 * i)]
        out[n] = [plain(l) for l in lines + asked_by(logs / f'{n}.asked')] + own_of(logs / f'{n}.asked') + theirs_in(logs / f'{n}.asked')
    return out


def paths(v, at=''):
    if isinstance(v, dict):
        return set().union({at}, *(paths(x, f'{at}.{k}') for k, x in v.items()))
    if isinstance(v, list):
        return set().union({at}, *(paths(x, at + '[]') for x in v))
    return {f'{at}:{type(v).__name__}'}


def shape(lines):
    """What has to be alike: what each message is made of, and which there are of those that last."""
    kinds, lasting = {}, {}
    for l in lines:
        what = l[2] if l[0] == '>' else l[1] if l[0] in ('<', '<s', '>s', '=s', '!s') else l[0]
        if l[0] == '?':
            what = ''
        if l[0] == 'theirs':
            what = str(l[1])
        # Whether and how often we ask if something is over depends on how long that takes.
        if what == 'session.metadata.isProcessing' or l[0] == '=' and isinstance(l[2], dict) and 'processing' in l[2]:
            continue
        kinds.setdefault(f'{l[0]} {what}', set()).update(paths(l[3] if l[0] in ('<', '>') else l[2:]))
        if l[0] == '<' and l[-1] != 'ephemeral':
            lasting[what] = lasting.get(what, 0) + 1
    return {k: sorted(v) for k, v in kinds.items()}, lasting


def kept(out):
    return {m[1]: [json.loads(l) for l in m[2].strip().splitlines()] for m in re.finditer(r'const (\w+): str = r##"(.*?)"##', out.read_text(), re.S)}


def differs(new, out_file):
    """Where the runtime talks otherwise than the recordings in this file."""
    old, bad = kept(out_file), []
    for n in new | old:
        (a, x), (b, y) = shape(old.get(n, [])), shape(new.get(n, []))
        for k in sorted(a.keys() | b.keys()):
            was, now = set(a.get(k, [])), set(b.get(k, []))
            if was != now:
                bad.append(f'{n}: {k}\n  no longer {sorted(was - now)}\n  new {sorted(now - was)}')
        bad += [f'{n}: {k} came {y.get(k, 0)} times and not {x.get(k, 0)}' for k in sorted(x.keys() | y.keys()) if x.get(k) != y.get(k)]
    return bad


def again(suites, first):
    """What is otherwise in a second run as well. What the runtime tells only while something is under way,
    such as a connection that is being made, is there in one run and not in the next; what it does
    otherwise by now is so in each."""
    with tempfile.TemporaryDirectory() as temp:
        folder = pathlib.Path(temp)
        tests(folder, [str(scenes.relative_to(HERE)) for scenes, _ in suites], 'tape', tapped(folder))
        second = [line for scenes, out in suites for line in differs(taken(folder, scenes), out)]
    was, now = ({line.split('\n')[0] for line in lines} for lines in (first, second))
    for line in first + second:
        if line.split('\n')[0] not in was & now:
            print(f'In one run of two: {line}')
    return [line for line in second if line.split('\n')[0] in was]


def checked(folder, suites):
    """Says of these scenes, once they ran, whether they are as they were. False where not."""
    news = [(taken(folder, scenes), out) for scenes, out in suites]
    found = [(suite, line) for suite, (new, out) in zip(suites, news) for line in differs(new, out)]
    bad = again([s for s in suites if any(s is suite for suite, _ in found)], [line for _, line in found]) if found else []
    if bad:
        print('\n'.join(['The runtime talks otherwise than in the recordings in agent/core/. If that is right, run scripts/tape.py', *bad]), file=sys.stderr)
    else:
        print(f'The runtime talks as in the {sum(len(new) for new, _ in news)} recordings')
    return not bad


def main():
    # With the names of files of scenes only those are looked at.
    suites = [x for x in SUITES if x[0].stem in sys.argv or not any(y[0].stem in sys.argv for y in SUITES)]
    with tempfile.TemporaryDirectory() as temp:
        folder = pathlib.Path(temp)
        tests(folder, [str(scenes.relative_to(HERE)) for scenes, _ in suites], 'tape', tapped(folder))
        if '--check' in sys.argv:
            sys.exit(0 if checked(folder, suites) else 1)
        for scenes, out_file in suites:
            out = f'/// Written by scripts/tape.py: what the real Copilot runtime said in testkit/{scenes.name}, and what it was told.\nnamespace agent.tapes\n'
            for n, lines in taken(folder, scenes).items():
                out += f'\npub const {n}: str = r##"\n' + '\n'.join(named(lines)) + '\n"##\n'
            out_file.write_text(out)


if __name__ == '__main__':
    main()
