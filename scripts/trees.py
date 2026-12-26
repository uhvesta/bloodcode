#!/usr/bin/env python3
"""Holds the trees that the package `trees` makes of code against those of the C library tree-sitter.

    blood build testkit.parse.main --release -o build/parse
    scripts/trees.py CRATES build/parse LANGUAGE PATH...

CRATES is the folder with the crates that the Rust app uses, as cargo unpacks them; LANGUAGE is one of
go, rust, python, typescript and tsx. Every node has to be the same: what it is, to which field of its
parent it belongs, and where it begins and ends. Files that aren't UTF-8 are left out, as no app reads
their names.
"""
import re, subprocess, sys, tempfile
from pathlib import Path

import grammars

ENDS = {"go": (".go",), "rust": (".rs",), "python": (".py", ".pyi"), "typescript": (".ts", ".mts", ".cts"), "tsx": (".tsx", ".js", ".jsx", ".mjs", ".cjs")}


def files(paths, lang):
    for p in map(Path, paths):
        for f in sorted(p.rglob("*")) if p.is_dir() else [p]:
            if f.name.endswith(ENDS[lang]) and f.is_file() and f.stat().st_size <= 2 << 20:
                try:
                    f.read_text(encoding="utf-8", newline="")
                    yield str(f)
                except UnicodeDecodeError:
                    pass


def trees(told):
    out = {}
    for line in told.splitlines():
        if line[0].isdigit():
            nodes.append(line)
        else:
            nodes = out[line.removesuffix(" bad")] = [line.endswith(" bad")]
    return out


def main():
    crates, ours, lang, *paths = sys.argv[1:]
    library, grammar = Path(crates) / "tree-sitter-0.27.3", Path(crates) / grammars.GRAMMARS[lang]
    consts = dict(re.findall(r"^pub const (\w+): u16 = (\d+)", (grammars.OUT / "kinds.blood").read_text(), re.M))
    fields = dict(re.findall(r"^pub const (\w+): u8 = (\d+)", (grammars.OUT / "kinds.blood").read_text(), re.M))
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        sources = [grammars.HERE / "trees.c", library / "src/lib.c", grammar / "src/parser.c", *grammar.glob("src/scanner.c")]
        subprocess.run(["cc", "-O2", "-w", "-D_GNU_SOURCE", f"-DLANG=tree_sitter_{lang}", f"-I{library}/include", f"-I{library}/src", f"-I{grammar}/src", "-o", t / "theirs", *sources], check=True)
        known = []
        for line in subprocess.run([t / "theirs"], check=True, capture_output=True, text=True).stdout.splitlines():
            what, id, *w = line.split(" ")
            to = fields[w[0].upper()] if what == "field" else consts.get(grammars.named((w[0] == "1", w[1] == "1", " ".join(w[2:]))) or "", "0")
            known.append(f"{what} {id} {to}\n")
        (t / "known").write_text("".join(known))
        all = list(files(paths, lang))
        (t / "files").write_text("".join(f + "\n" for f in all))
        a = subprocess.run([t / "theirs", t / "known", t / "files"], check=True, capture_output=True, text=True)
        b = subprocess.run([ours, lang, t / "files"], check=True, capture_output=True, text=True)
    x, y = trees(a.stdout), trees(b.stdout)
    other = [f for f in x if x[f] != y.get(f)]
    print(f"{lang}: {len(x)} files, {sum(len(v) - 1 for v in x.values())} nodes, {sum(v[0] for v in x.values())} files with mistakes; the C library took {a.stderr.strip()} ms, ours {b.stderr.strip()} ms")
    print("All trees are the same" if not other else f"{len(other)} trees differ: {other[:5]}")
    return bool(other)


sys.exit(main())
