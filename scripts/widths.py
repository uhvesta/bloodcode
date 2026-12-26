#!/usr/bin/env python3
"""Writes term/width_table.blood from the sources of the Rust crate unicode-width 0.2.3, so that text
takes as many columns here as it does in the Rust app.

    scripts/widths.py PATH/TO/unicode-width-0.2.3/src/gen/tables.rs > term/width_table.blood
"""
import re
import sys

src = open(sys.argv[1]).read()
# The crate's tables for East Asian terminals come first where both are there.


def part(name):
    at = re.search(r"static %s\b[^=]*= " % name, src)
    end = src.index(";\n", at.end())
    return src[at.end():end]


def numbers(text):
    text = re.sub(r"//.*", "", text)
    return [int(x, 0) for x in re.findall(r"0x[0-9A-Fa-f]+|\b\d+\b", re.sub(r"Align\d+", "", text))]


root = numbers(part("WIDTH_ROOT"))
middle = numbers(part("WIDTH_MIDDLE"))
leaves = numbers(part("WIDTH_LEAVES"))


def packed(cp):
    block = middle[root[cp >> 13] * 64 + (cp >> 7 & 0x3F)]
    return leaves[block * 32 + (cp >> 2 & 0x1F)] >> (2 * (cp & 3)) & 3


# Everything up to here is looked up; the few planes behind it are told by a rule.
END = 0x20000
blocks, index = [], []
for at in range(0, END, 64):
    b = tuple(sum(packed(at + i + k) << (2 * k) for k in range(4)) for i in range(0, 64, 4))
    if b not in blocks:
        blocks.append(b)
    index.append(blocks.index(b))
assert len(blocks) < 256
runs = []
for cp in range(END, 0x110000):
    w = packed(cp)
    if not runs or runs[-1][2] != w:
        runs.append([cp, cp, w])
    runs[-1][1] = cp


def triples(name):
    n = numbers(part(name))
    n = [n[i] | n[i + 1] << 8 | n[i + 2] << 16 for i in range(0, len(n), 3)]
    return list(zip(n[::2], n[1::2]))


def leaf(name, tops):
    out = []
    for i, top in enumerate(tops):
        n = numbers(part("%s_%d" % (name, i)))
        out += [(top << 8 | a, top << 8 | b) for a, b in zip(n[::2], n[1::2])]
    return out


def array(name, kind, values, about, form="%d"):
    print("\n/// %s" % about)
    print("priv const %s: [%s; %d] = [" % (name, kind, len(values)))
    line = "   "
    for v in values:
        t = " " + form % v + ","
        if len(line) + len(t) > 100:
            print(line)
            line = "   "
        line += t
    print(line)
    print("]")


def ranges(name, all, about):
    array(name, "u32", [x for r in all for x in r], about, "0x%x")


print("/// What the Rust crate unicode-width 0.2.3 knows of characters, made by scripts/widths.py.")
print("/// Copyright 2012-2026 The Rust Project Developers, under the MIT license.")
print("namespace term")
array("WIDTH_BLOCKS", "u8", index, "The block of [[WIDTH_LEAVES]] for each 64 characters below U+20000.")
array("WIDTH_LEAVES", "u8", [x for b in blocks for x in b],
      "Two bits a character: 0, 1 or 2 columns, or 3 for one that needs a closer look.")
ranges("WIDE_PLANES", [(a, b) for a, b, w in runs if w == 2], "What has two columns from U+20000 on.")
ranges("EMPTY_PLANES", [(a, b) for a, b, w in runs if w == 0], "What has none there.")
assert all(w < 3 for _, _, w in runs)
array("EMOJI_STARTS", "u8", numbers(part("EMOJI_PRESENTATION_LEAVES")),
      "A bit for each character that U+FE0F makes an emoji, in seven parts of 1024.")
ranges("OPAQUE", triples("NON_TRANSPARENT_ZERO_WIDTHS"), "What has no width and still ends an Arabic ligature.")
ranges("TEXT_STARTS", leaf("TEXT_PRESENTATION_LEAF", [0x23, 0x25, 0x26, 0x27, 0x2B, 0x1F0, 0x1F3, 0x1F4, 0x1F5, 0x1F6]),
       "What U+FE0E makes one column wide.")
ranges("MODIFIED", leaf("EMOJI_MODIFIER_LEAF", [0x26, 0x27, 0x1F3, 0x1F4, 0x1F5, 0x1F6, 0x1F9, 0x1FA]),
       "What takes the color of a skin.")
