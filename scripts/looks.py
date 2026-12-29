#!/usr/bin/env python3
"""Holds the numbers of the window's look against what `desktop/look.blood` says there is: five sizes of
text, three round corners and five gaps.

    scripts/looks.py            says where another number stands
    scripts/looks.py --fix      puts the nearest one there

Two points are allowed inside a pill or a segment, and between lines that belong together, one between
the bars of a chart, and a gap of 0.
What is as wide as something else, such as an icon and the gap after it, is written as that sum.
"""
import os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHELL = os.path.join(ROOT, 'desktop', 'shell')
SIZES = {11.0: 'FACT', 12.0: 'SECOND', 13.0: 'LISTED', 14.0: 'SAID', 18.0: 'TITLE', 26.0: 'FIGURE'}
ROUNDS = {6.0: 'INSIDE', 8.0: 'PRESSED', 12.0: 'CARD', 9999.0: 'PILL'}
GAPS = [0.0, 1.0, 2.0, 4.0, 8.0, 12.0, 16.0, 24.0]
GAP = r'gap|gap_y|p|px|py|pt|pr|pb|pl|mt|mr|mb|ml'


def size(n, line):
    if n in SIZES: return n
    if n < 11.5: return 11.0
    if n == 11.5: return 11.0
    if n == 12.5: return 13.0 if 'MONO' in line or 'Hand' in line or 'input' in line else 12.0
    if n < 14.0: return 13.0
    if n < 15.5: return 14.0
    return 18.0


def corner(n, line):
    if n in ROUNDS: return n
    if n < 3.0: return 9999.0
    if n < 6.5: return 6.0
    if n < 9.5: return 8.0
    return 12.0


def gap(n):
    if n in GAPS: return n
    if n > 24.0: return n
    # In the middle it goes to the smaller one, as what stands close belongs together.
    return min(GAPS[2:] if n < 4.0 else GAPS[3:], key=lambda g: (abs(g - n), g))


def lead_of(n, was):
    """A line is as high as its letters need, on the same steps."""
    return {11.0: 16.0, 12.0: 18.0, 13.0: 20.0, 14.0: 22.0, 18.0: 24.0, 26.0: 32.0}[n] if was else None


def files():
    return sorted(os.path.join(SHELL, f) for f in os.listdir(SHELL) if f.endswith('.blood') and not f.endswith('_tests.blood'))


def styles(line):
    """The parts of a line that are one style each, so that a size and its line height go together."""
    return re.split(r'(boxes\.St \{|\.\{|\{)', line)


def of_kind(key, n, line):
    """The number that has to stand there for a size, a corner or a gap."""
    if key == 'size': return SIZES[size(n, line)]
    if key == 'round': return '0.0' if n == 0.0 else ROUNDS[corner(n, line)]
    return str(gap(n))


BRACED = r'\{ (R \+ )?([0-9]+\.[0-9]+) \}'


def chosen(line):
    """What is one of several numbers (`px: if small { 8.0 } else { 12.0 }`), or is put into a style later on."""
    line = re.sub(rf'\b(size|round|{GAP}): (if [^{{}}]*\{{[^{{}}]*\}}(?: else if [^{{}}]*\{{[^{{}}]*\}})*(?: else \{{[^{{}}]*\}})?)',
                  lambda m: f'{m[1]}: ' + re.sub(BRACED, lambda k: f'{{ {k[1] or ""}{"0.0" if float(k[2]) == 0.0 else of_kind(m[1], float(k[2]), line)} }}', m[2]), line)
    return re.sub(rf'\bst\.(size|round|{GAP}) = (R \+ )?([0-9]+\.[0-9]+)\b', lambda m: f'st.{m[1]} = {m[2] or ""}{of_kind(m[1], float(m[3]), line)}', line)


def mended(line):
    line = chosen(line)
    out = []
    for part in styles(line):
        m = re.search(r'\bsize: ([0-9]+\.[0-9]+)\b', part)
        if m:
            n = size(float(m[1]), part)
            part = part.replace(m[0], f'size: {SIZES[n]}', 1)
            part = re.sub(r'\blead: ([0-9]+\.[0-9]+)\b', lambda k: f'lead: {lead_of(n, k[1])}', part, count=1)
        part = re.sub(r'\bround(_t[lr]|_b[lr])?: ([0-9]+\.[0-9]+)\b', lambda k: k[0] if k[1] or float(k[2]) == 0.0 else f'round: {ROUNDS[corner(float(k[2]), part)]}', part)
        part = re.sub(r'\bround: 6\.0 / k', 'round: INSIDE / k', part)
        part = re.sub(rf'\b({GAP}): (-?)(R \+ )?([0-9]+\.[0-9]+)\b(?! [-+*/])', lambda k: f'{k[1]}: {k[2]}{k[3] or ""}{gap(float(k[4]))}', part)
        out.append(part)
    line = ''.join(out)
    # The ring around something is as round as that.
    def ring(m):
        return f'{m[1]}{ROUNDS[corner(float(m[2]), line)]}{m[3]}'
    line = re.sub(r'(v\.(?:reach|reach_on|takes|alone_on)\(mut p, .*?, )([1-9][0-9]*\.[0-9]+)(\)|, )', ring, line)
    return line


def main():
    fix = '--fix' in sys.argv
    wrong = 0
    for path in files():
        with open(path) as f: was = f.read().split('\n')
        now = [mended(l) if not l.lstrip().startswith('//') else l for l in was]
        for i, (a, b) in enumerate(zip(was, now)):
            if a != b:
                wrong += 1
                if not fix: print(f'{os.path.relpath(path, ROOT)}:{i + 1}: {a.strip()[:150]}')
        if fix and now != was:
            with open(path, 'w') as f: f.write('\n'.join(now))
    if not fix:
        print(f'{wrong} lines have a size, a corner or a gap of their own' if wrong else 'every size, corner and gap is one of those in desktop/look.blood')
        return 1 if wrong else 0
    return 0


if __name__ == '__main__':
    sys.exit(main())
