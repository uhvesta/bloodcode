#!/usr/bin/env python3
"""Holds docs/checklist.md against the code, so that nothing that a user can see is forgotten.

    scripts/checklist.py            fails when a name in our code isn't in the list. CI runs it.
    scripts/checklist.py rust DIR   the same for the sources of the Rust app
    scripts/checklist.py tests DIR  the tests of the Rust app without one of the same title here
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
FILES = re.compile(r'\.(json|jsonl|md|lock|log|sock|txt|toml)$')
METHOD = re.compile(r'"((?:server|file|folder|settings|kinds|shell|plugin|skill|intents|link|move|session|about|pull|review|code|notes)\.[a-z_]+)"')
# Those for tests alone aren't in the list one by one.
VARIABLE = re.compile(r'BLOODCODE_(?!TEST_)[A-Z_]*[A-Z]')


def snake(name):
    return re.sub(r'(?<!^)(?=[A-Z])', '_', name).lower()


def between(text, start, end):
    """What stands from `start` to the next `end`, or nothing where there is no `start`."""
    at = text.find(start)
    if at < 0:
        return ''
    to = text.find(end, at + len(start))
    return text[at:to if to >= 0 else len(text)]


def variants(text, name):
    """Those of an enum, as they are written on the wire."""
    return [snake(v) for v in re.findall(r'\n    ([A-Z]\w*)\b', between(text, f'pub enum {name} {{', '\n}\n'))]


def keys(text):
    """The keys of a help, each by itself."""
    return [one for k in re.findall(r'\(\s*"((?:[^"\\]|\\.)+)",\s*"', text) for one in (k.split(', ') if k != 'Ctrl-,' else [k])]


class Code:
    """What a program has, by the parts of the list."""

    def __init__(self, root, ending):
        self.root, self.ending, self.found = root, ending, {}

    def read(self, path):
        at = self.root / path
        return at.read_text() if at.is_file() else ''

    def files(self, *dirs):
        for d in dirs:
            for f in sorted((self.root / d).rglob(f'*{self.ending}')):
                if not re.search(r'_?tests?(/|\.)', str(f.relative_to(self.root))):
                    yield f

    def has(self, part, names):
        self.found.setdefault(part, {}).update((n, None) for n in names)

    def wire(self, command, event, about, intents, notes):
        self.has('The server: methods', [f'session.{v}' for v in variants(command, 'Command')])
        self.has('The server: events', variants(event, 'Event'))
        change = 'The server: what a change can be'
        self.has(change, [f'about.change: {v}' for v in variants(about, 'AboutChange')])
        self.has(change, [f'intents.change: {v}' for v in variants(intents, 'IntentChange')])
        self.has(change, [f'notes.change: {v}' for v in variants(notes, 'NoteChange')])

    def methods(self, *dirs):
        for f in self.files(*dirs):
            self.has('The server: methods', [n for n in METHOD.findall(f.read_text()) if not FILES.search(n)])

    def screens(self, folder):
        for f in (self.root / folder).rglob('*screens*.txt'):
            self.has('Screens in the terminal', re.findall(r'^=== (.*)$', f.read_text(), re.M))

    def environment(self, *dirs):
        for f in self.files(*dirs):
            self.has('Environment and files', VARIABLE.findall(f.read_text()))


def ours():
    c = Code(HERE, '.blood')
    c.wire(*(c.read(f'protocol/{n}.blood') for n in ('command', 'event', 'about', 'intents', 'notes')))
    c.methods('server', 'client', 'view', 'desktop', 'term', 'commands', 'cli')
    c.environment('agent', 'server', 'client', 'view', 'desktop', 'term', 'commands', 'cli', 'names', 'copilot', 'testkit')
    c.has('Settings', re.findall(r'Setting \{ key: "(\w+)"', c.read('agent/settings.blood')))
    slash = c.read('view/commands.blood')
    c.has('Slash commands', [f'/{n}' for n in re.findall(r'Builtin \{ name: "([^"]+)"', slash)])
    other = between(slash, 'const ALIASES', '\n]') + between(slash, 'const SETTINGS', '\n]')
    c.has('Slash commands: other names', [f'/{n}' for n in re.findall(r'\("([^"]+)", "', other)])
    c.has('Keys in the terminal', keys(between(c.read('term/keys.blood'), 'fn all_keys()', '\n}\n')))
    c.has('Keys in the terminal', keys(between(c.read('term/below.blood'), 'const KEYS', '\n]') or between(c.read('term/below.blood'), 'const KEYS', '\n    ]')))
    c.has('Keys in the terminal', re.findall(r'(?:key|seldom)\([^"\n]*(?:\'"\'\))?"([^"]+)",', c.read('term/tree/foot.blood')))
    c.has('Keys in the desktop app', keys(c.read('desktop/keys.blood').split('\npub fn')[0]))
    c.has('Pages of the settings', re.findall(r'Group \{ name: "([^"]+)"', c.read('view/settings.blood')))
    c.screens('term')
    args = c.read('commands/args.blood')
    c.has('Command line', [f'--{n}' for n in re.findall(r'\b(?:opt|flag)\("\w?", "([a-z-]+)"', args) + re.findall(r'\brule\("([a-z-]+)"', args)])
    for of, start in (('sessions ', 'fn sessions()'), ('mcp ', 'fn servers()'), ('', 'fn changes('), ('', 'pub fn command(')):
        # The first is the command that the others belong to.
        verbs = re.findall(r'\bverb\("([a-z]+)"', between(args, start, '\n}\n'))
        c.has('Command line', [of + v for v in verbs[1:]] + verbs[:1] if of else ['intents lay' if v == 'lay' else v for v in verbs])
    return c


def rust(root):
    c = Code(Path(root), '.rs')
    c.wire(*(c.read(f'crates/protocol/src/{n}.rs') for n in ('command', 'event', 'about', 'intents', 'notes')))
    c.methods('crates/server/src', 'crates/client/src', 'crates/view/src', 'crates/desktop/src', 'crates/cli/src')
    c.environment('crates')
    c.has('Settings', re.findall(r'\n    setting\("(\w+)"', c.read('crates/core/src/settings.rs')))
    slash = c.read('crates/view/src/commands.rs')
    c.has('Slash commands', [f'/{n}' for n in re.findall(r'\n    c\("([^"]+)"', slash)])
    other = between(slash, 'const ALIASES', '\n];') + between(slash, 'const SETTINGS', '\n];')
    c.has('Slash commands: other names', [f'/{n}' for n in re.findall(r'\("([^"]+)", "', other)])
    c.has('Keys in the terminal', keys(between(c.read('crates/tui/src/keys.rs'), 'const HELP', '\n];')))
    c.has('Keys in the terminal', keys(between(c.read('crates/tui/src/below.rs'), 'const KEYS', '\n    ];')))
    c.has('Keys in the terminal', re.findall(r'(?:key|seldom)\([^"\n]*"([^"]+)",', c.read('crates/tui/src/tree/foot.rs')))
    c.has('Keys in the desktop app', keys(between(c.read('crates/desktop/src/keys.rs'), 'pub const KEYS', '\n];')))
    c.has('Pages of the settings', re.findall(r'\n    \(\n        "([^"]+)",\n        &\[', c.read('crates/view/src/settings.rs')))
    c.has('Pages and parts of the desktop app', [f'The box for `{v}`' for v in re.findall(r'\n    ([A-Z]\w*),', between(c.read('crates/desktop/src/aside.rs'), 'pub enum Purpose {', '\n}\n'))])
    c.screens('crates/tui/src')
    args = c.read('crates/cli/src/args.rs').split('#[cfg(test)]')[0]
    for how, name in re.findall(r'#\[arg\(([^\]]*?)\)\]\s*(?:pub )?(\w+):', args):
        if long := re.search(r'\blong(?: = "([^"]+)")?', how):
            c.has('Command line', ['--' + (long.group(1) or name.replace('_', '-'))])
    for e in ('Verb', 'SessionsChange', 'McpChange', 'PluginChange', 'OfIntents'):
        body = between(args, f'enum {e} {{', '\n}\n')
        of = {'Verb': '', 'SessionsChange': 'sessions ', 'McpChange': 'mcp ', 'PluginChange': '', 'OfIntents': 'intents '}[e]
        c.has('Command line', [of + v for v in (snake(x) for x in re.findall(r'\n    ([A-Z]\w*)\b', body))])
    return c


def the_list():
    """What each line is about and what stands in backticks in it, under its heading and under what
    that begins with."""
    parts, part = {}, ''
    for line in (HERE / 'docs/checklist.md').read_text().split('\n'):
        if line.startswith('## '):
            part = line[3:]
        elif line.startswith('| '):
            line = line.replace('\\|', '|')
            said = [a or b for a, b in re.findall(r'`` (.+?) ``|`([^`]+)`', line)]
            said.append(line[2:].split(' | ')[0].split(' · ')[0])
            for p in {part, part.split(': ')[0]}:
                parts.setdefault(p, set()).update(said)
    return parts


def stands(name, said):
    """`/model` is there by `/model [NAME]`, and `--leave` by `serve --leave`."""
    return name in said or any(s.startswith(f'{name} ') or name.startswith('--') and name in s.split() for s in said)


def check(code):
    parts, missing, count = the_list(), 0, 0
    for part, names in code.found.items():
        for n in names:
            count += 1
            if not stands(n, parts.get(part, set())):
                missing += 1
                print(f'{part}: `{n}` is not in docs/checklist.md')
    print(f'{count} names, {missing} missing')
    return missing


def titles(text):
    return re.sub(r'[^a-z0-9]', '', re.sub(r', part \d+$', '', text.lower()))


def tests(root):
    here = {titles(t) for f in HERE.rglob('*.blood') for t in re.findall(r'^test "([^"\n]+)"', f.read_text(), re.M)}
    all_, left = 0, 0
    for f in sorted((Path(root) / 'crates').rglob('*.rs')):
        names = re.findall(r'#\[(?:tokio::test|test)[^\]]*\]\s*(?:#\[[^\]]*\]\s*)*(?:async )?fn (\w+)', f.read_text())
        gone = [n for n in names if titles(n) not in here]
        all_, left = all_ + len(names), left + len(gone)
        if names:
            print(f'{f.relative_to(root)}: {len(names) - len(gone)} of {len(names)}')
        for n in gone:
            print(f'    {n}')
    print(f'{all_ - left} of {all_} tests of the Rust app have one here')
    return 0


def main(argv):
    if len(argv) == 1:
        return 1 if check(ours()) else 0
    if len(argv) == 3 and argv[1] == 'rust':
        return 1 if check(rust(argv[2])) else 0
    if len(argv) == 3 and argv[1] == 'tests':
        return tests(argv[2])
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
