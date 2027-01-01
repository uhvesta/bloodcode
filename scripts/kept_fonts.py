#!/usr/bin/env python3
"""Writes boxes/kept.blood: how wide the letters of boxes/fonts are, for tests that read no file.

    scripts/kept_fonts.py            writes it
    scripts/kept_fonts.py --check    says whether it is as it would be written

A test that reads the fonts from disk runs every time, as Blood can't tell whether they are still the
same. So this keeps, as fonts of their own that only have widths, every letter that stands anywhere in
our code and how close each two of them stand. `boxes/real_tests.blood` holds them against the files.
"""
import base64
import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'boxes' / 'kept.blood'
# As `FILES` in boxes/font.blood has them.
FILES = re.findall(r'"([\w-]+\.[ot]tf)"', re.search(r'pub const FILES.*', (ROOT / 'boxes/font.blood').read_text())[0])


class Font:
    """What boxes/font.blood reads of a font, read the same way."""

    def __init__(self, at):
        d = self.d = at.read_bytes()
        self.t = {}
        for i in range(self.u16(4)):
            tag, _, o, l = struct.unpack('>4sIII', d[12 + 16 * i:28 + 16 * i])
            self.t[tag.decode()] = (o, l)
        self.glyphs = self.letters()
        self.subs = self.kerning()
        self.wide = self.u16(self.t['hhea'][0] + 34)
        self.seen = {}

    def u16(self, at): return struct.unpack_from('>H', self.d, at)[0]
    def i16(self, at): return struct.unpack_from('>h', self.d, at)[0]
    def u32(self, at): return struct.unpack_from('>I', self.d, at)[0]
    def table(self, tag): o, l = self.t[tag]; return self.d[o:o + l]
    def advance(self, g): return self.u16(self.t['hmtx'][0] + min(g, self.wide - 1) * 4)

    def letters(self):
        cmap, out, subs = self.t['cmap'][0], {}, {}
        for i in range(self.u16(cmap + 2)):
            sub = cmap + self.u32(cmap + 4 + i * 8 + 4)
            subs[self.u16(sub)] = sub
        if 12 in subs:
            for i in range(self.u32(subs[12] + 12)):
                a, b, g = struct.unpack_from('>III', self.d, subs[12] + 16 + i * 12)
                for c in range(a, b + 1): out[c] = g + c - a
            return out
        sub = subs[4]
        twice = self.u16(sub + 6)
        for i in range(twice // 2):
            at = sub + 14 + i * 2
            last, first, delta, far = self.u16(at), self.u16(at + twice + 2), self.u16(at + twice * 2 + 2), at + twice * 3 + 2
            if last == 65535: continue
            for c in range(first, last + 1):
                g = c if self.u16(far) == 0 else self.u16(far + self.u16(far) + (c - first) * 2)
                if g or self.u16(far) == 0: out[c] = (g + delta) % 65536
        return out

    def kerning(self):
        if 'GPOS' not in self.t: return []
        gpos = self.t['GPOS'][0]
        features, lookups, of = gpos + self.u16(gpos + 6), gpos + self.u16(gpos + 8), set()
        for i in range(self.u16(features)):
            at = features + 2 + i * 6
            if self.d[at:at + 4] != b'kern': continue
            f = features + self.u16(at + 4)
            of |= {self.u16(f + 4 + k * 2) for k in range(self.u16(f + 2))}
        out = []
        for l in sorted(of):
            lookup, subs = lookups + self.u16(lookups + 2 + l * 2), []
            for k in range(self.u16(lookup + 4)):
                sub, kind = lookup + self.u16(lookup + 6 + k * 2), self.u16(lookup)
                if kind == 9: kind, sub = self.u16(sub + 2), sub + self.u32(sub + 4)
                if kind == 2: subs.append(self.pairs_of(sub))
            out.append([s for s in subs if s])
        return out

    def cover(self, at):
        n = self.u16(at + 2)
        if self.u16(at) == 1: return {self.u16(at + 4 + i * 2): i for i in range(n)}
        out = {}
        for i in range(n):
            a, b, s = struct.unpack_from('>HHH', self.d, at + 4 + i * 6)
            for g in range(a, b + 1): out[g] = s + g - a
        return out

    def classes(self, at):
        if self.u16(at) == 1:
            first = self.u16(at + 2)
            return {first + i: self.u16(at + 6 + i * 2) for i in range(self.u16(at + 4))}
        out = {}
        for i in range(self.u16(at + 2)):
            a, b, c = struct.unpack_from('>HHH', self.d, at + 4 + i * 6)
            for g in range(a, b + 1): out[g] = c
        return out

    def pairs_of(self, sub):
        first, second = self.u16(sub + 4), self.u16(sub + 6)
        if not first & 4: return None
        skip, size = bin(first & 3).count('1') * 2, (bin(first & 255).count('1') + bin(second & 255).count('1')) * 2
        cover = self.cover(sub + self.u16(sub + 2))
        if self.u16(sub) == 1:
            sets = {}
            for g, i in cover.items():
                s = sub + self.u16(sub + 10 + i * 2)
                sets[g] = {self.u16(s + 2 + k * (2 + size)): self.i16(s + 4 + k * (2 + size) + skip) for k in range(self.u16(s))}
            return lambda a, b: sets[a].get(b) if a in sets else None
        one, two, n = self.classes(sub + self.u16(sub + 8)), self.classes(sub + self.u16(sub + 10)), self.u16(sub + 14)
        return lambda a, b: self.i16(sub + 16 + (one.get(a, 0) * n + two.get(b, 0)) * size + skip) if a in cover else None

    def kern(self, a, b):
        return sum(next((v for s in subs if (v := s(a, b)) is not None), 0) for subs in self.subs)


def small(f, letters):
    """The same font with these letters only, and no shapes."""
    has = sorted(c for c in letters if f.glyphs.get(c, 0))
    # Letters that share a glyph go on sharing it.
    new = {g: i + 1 for i, g in enumerate(sorted({f.glyphs[c] for c in has}))}
    old = sorted(new, key=new.get)
    runs = []
    for c in has:
        g = new[f.glyphs[c]]
        if runs and runs[-1][1] == c - 1 and runs[-1][2] + c - runs[-1][0] == g: runs[-1][1] = c
        else: runs.append([c, c, g])
    cmap = struct.pack('>HHHHIHHIII', 0, 1, 3, 10, 12, 12, 0, 16 + 12 * len(runs), 0, len(runs)) + b''.join(struct.pack('>III', *r) for r in runs)
    hmtx = b''.join(struct.pack('>HH', f.advance(g), 0) for g in [0, *old])
    hhea = bytearray(f.table('hhea')); hhea[34:36] = struct.pack('>H', len(old) + 1)
    tables = {'cmap': cmap, 'head': f.table('head'), 'hhea': bytes(hhea), 'hmtx': hmtx, 'post': f.table('post')[:32]}
    sets = []
    for a in old if f.subs else []:
        near = [(new[b], v) for b in old if (v := f.kern(a, b))]
        if near: sets.append((new[a], near))
    # One subtable for so many letters, as its places are of two bytes.
    parts, part, size = [], [], 0
    for s in sets:
        if size + 4 + 4 * len(s[1]) > 50000: parts.append(part); part, size = [], 0
        part.append(s); size += 4 + 4 * len(s[1])
    if part: parts.append(part)
    if parts:
        subs = []
        for part in parts:
            at, body, places = 10 + 2 * len(part), b'', []
            for _, near in part:
                places.append(at + len(body))
                body += struct.pack('>H', len(near)) + b''.join(struct.pack('>Hh', *n) for n in near)
            cover = struct.pack('>HH', 1, len(part)) + b''.join(struct.pack('>H', g) for g, _ in part)
            subs.append(struct.pack('>HHHHH', 1, at + len(body), 4, 0, len(part)) + b''.join(struct.pack('>H', p) for p in places) + body + cover)
        # Each behind a subtable of kind 9, whose places are of four bytes.
        n = len(subs)
        lookup, far = struct.pack('>HHH', 9, 0, n) + b''.join(struct.pack('>H', 6 + 2 * n + 8 * i) for i in range(n)), 8 * n
        for i, s in enumerate(subs):
            lookup += struct.pack('>HHI', 1, 2, far - 8 * i); far += len(s)
        lookup += b''.join(subs)
        features = struct.pack('>H4sH', 1, b'kern', 8) + struct.pack('>HHH', 0, 1, 0)
        tables['GPOS'] = struct.pack('>HHHHH', 1, 0, 0, 10, 10 + len(features)) + features + struct.pack('>HH', 1, 4) + lookup
    out, body = struct.pack('>4sHHHH', f.d[:4], len(tables), 0, 0, 0), b''
    at = 12 + 16 * len(tables)
    for tag, t in sorted(tables.items()):
        out += struct.pack('>4sIII', tag.encode(), 0, at + len(body), len(t)); body += t
    return out + body


def letters():
    """All that stand in our code, by themselves or by their number, and those of Western Europe."""
    had = set(range(32, 127)) | set(range(160, 256))
    names = subprocess.run(['git', 'ls-files', '-co', '--exclude-standard', '*.blood'], cwd=ROOT, text=True, capture_output=True, check=True).stdout.split()
    for n in names:
        if ROOT / n == OUT or not (ROOT / n).exists(): continue
        t = (ROOT / n).read_text()
        had |= {ord(c) for c in t} | {int(x, 16) for x in re.findall(r'\\u\{([0-9A-Fa-f]+)\}', t)}
    return {c for c in had if c >= 32}


def written():
    want, icons = letters(), set(range(0xE000, 0xF900))
    out = ['/// Written by scripts/kept_fonts.py from the files in boxes/fonts: letters without shapes, for tests.', 'namespace boxes.kept', '',
           '/// As `boxes.FILES` has them.', f'pub const FONTS: [str; {len(FILES)}] = [']
    for n in FILES:
        out.append(f'    // {n}')
        out.append(f'    "{base64.b64encode(small(Font(ROOT / "boxes/fonts" / n), icons if n.startswith("Icons") else want)).decode()}"')
    return '\n'.join([*out, ']', ''])


if __name__ == '__main__':
    now = written()
    if '--check' in sys.argv:
        if not OUT.exists() or OUT.read_text() != now: sys.exit('boxes/kept.blood lacks letters that are in our code: run scripts/kept_fonts.py')
    else:
        OUT.write_text(now)
        print(f'{len(now) // 1024} KB')
