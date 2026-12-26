#!/usr/bin/env python3
"""Makes text/cmark_table.blood from the sources of the Rust crate pulldown-cmark:

    scripts/cmark.py .../pulldown-cmark-0.13.6 > text/cmark_table.blood
"""
import re
import sys


def numbers(source, name):
    body = re.sub(r"//.*", "", re.search(r"const %s: \[u16; \d+\] = \[(.*?)\];" % name, source, re.S).group(1))
    return [int(x, 16) if x.startswith("0x") else int(x) for x in re.findall(r"0x[0-9a-fA-F]+|\d+", body)]


def rows(items, width=100):
    line = "   "
    for x in items:
        if len(line) + len(x) + 2 > width:
            yield line
            line = "   "
        line += " " + x + ","
    yield line


def table(about, name, kind, items):
    print("\n/// %s" % about)
    print("const %s: [%s; %d] = [" % (name, kind, len(items)))
    print("\n".join(rows(items)))
    print("]")


def main():
    cmark = sys.argv[1]
    punct = open(cmark + "/src/puncttable.rs").read()
    entities = open(cmark + "/src/entities.rs").read()
    print("""/// What the Rust crate pulldown-cmark 0.13.6 knows by tables, made by scripts/cmark.py.
/// Copyright 2015 Google Inc., under the MIT license.
namespace text.cmark""")
    table("Which sixteen characters have punctuation among them, by their number without its last digit.",
          "PUNCT_BLOCKS", "u16", [str(n) for n in numbers(punct, "PUNCT_TAB")])
    table("Which of them are.", "PUNCT_MASKS", "u16", [str(n) for n in numbers(punct, "PUNCT_MASKS")])
    known = re.findall(r'\(b"(\w+)", "((?:\\u\{[0-9A-Fa-f]+\})+)"\)', entities)
    assert len(known) == 2125, len(known)
    assert known == sorted(known)
    table("The names of characters, in order.", "ENTITY_NAMES", "str", ['"%s"' % k for k, _ in known])
    table("What they stand for.", "ENTITIES", "str", ['"%s"' % v for _, v in known])
    many = [(c, chr(c).casefold()) for c in range(128, 0x110000) if len(chr(c).casefold()) > 1]
    # Newer than what Python knows.
    many = sorted(set(many) | {(0x1DF95, "ss")})
    table("The characters that are several without their case, in order.",
          "FOLDED", "u32", [str(c) for c, _ in many])
    table("What they are then.", "FOLDS", "str", ['"%s"' % "".join("\\u{%x}" % ord(x) for x in f) for _, f in many])


main()
