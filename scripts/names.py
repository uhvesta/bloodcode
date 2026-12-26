#!/usr/bin/env python3
"""Asks two programs where the names in the code of a folder lead, and says how often they agree.

    scripts/names.py RUST OURS FOLDER [-v]

Every answer should be the same, but for what docs/differences.md tells of; `-v` shows those that aren't.
FOLDER is copied, and is a checkout of its own there. Files that only one of the two reads name by name
(Java and Starlark) aren't asked about.
"""
import collections, json, os, shutil, subprocess, sys, tempfile, time


def ask(program, root, asks):
    env = {"HOME": root + "/..", "CHEAPHAND_HOME": root + "/../home", "PATH": "/usr/bin:/bin"}
    p = subprocess.Popen([program, "names"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env, cwd=root)
    out = []
    for a in asks:
        began = time.time()
        p.stdin.write(json.dumps(a) + "\n")
        p.stdin.flush()
        out.append((json.loads(p.stdout.readline()), time.time() - began))
    p.stdin.close()
    p.wait()
    return out


def leads(v):
    """What each name leads to: `(path, line, col)` and the places, and how that is known."""
    out = {}
    for path, rows in v.get("files", {}).items():
        for line, col, _, how, to, *_ in rows:
            out[path, line, col] = (how, sorted((v["places"][t][0], v["places"][t][1]) for t in to))
    return out


def main():
    rust, ours, folder = map(os.path.abspath, sys.argv[1:4])
    with tempfile.TemporaryDirectory(dir="/tmp") as t:
        root = t + "/code"
        shutil.copytree(folder, root, symlinks=True, ignore=shutil.ignore_patterns(".git", "target", "node_modules"))
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        paths = [os.path.relpath(os.path.join(d, f), root) for d, dirs, fs in os.walk(root) if "/.git" not in d for f in fs]
        paths = sorted(p for p in paths if p.rsplit(".", 1)[-1] in ("rs", "go", "py", "ts", "js", "tsx", "jsx", "mts", "cts", "mjs", "cjs", "pyi"))
        asks = [{"root": root, "get": "names", "paths": paths[:1]}, {"root": root, "get": "names", "paths": paths}, {"root": root, "get": "symbols"}]
        (_, fa), (a, ta), (sa, _) = ask(rust, root, asks)
        (_, fb), (b, tb), (sb, _) = ask(ours, root, asks)
        x, y = leads(a), leads(b)
        both = [k for k in x if k in y]
        same = [k for k in both if x[k][1] == y[k][1]]
        print(f"{len(paths)} files. The first names came after {fa:.2f}s in Rust, {fb:.2f}s in ours. All: Rust {len(x)} in {ta:.2f}s, ours {len(y)} in {tb:.2f}s")
        print(f"{len(both)} names are known to both, {len(same)} of them ({100 * len(same) / max(len(both), 1):.1f}%) lead to the same places")
        some = [k for k in both if x[k][1] and y[k][1]]
        hit = [k for k in some if set(x[k][1]) & set(y[k][1])]
        print(f"{len(some)} lead somewhere in both, {len(hit)} of them ({100 * len(hit) / max(len(some), 1):.1f}%) to at least one place that is the same")
        of = lambda s: collections.Counter((d["file"], d["line"], d["name"]) for d in s["symbols"])
        da, db = of(sa), of(sb)
        print(f"Definitions by name: Rust {sum(da.values())}, ours {sum(db.values())}, in both {sum((da & db).values())}")
        print("The answers are", "the same" if a == b else "not the same", "and the definitions", "the same" if sa == sb else "not the same")
        if "-v" in sys.argv:
            known = set(same)
            for k in [k for k in both if k not in known][:40]:
                print(k, "Rust", x[k], "ours", y[k])
            for name, one, other in (("Rust", x, y), ("ours", y, x)):
                print("names only", name, [(k, one[k]) for k in one if k not in other][:8])
            print("only Rust", list((da - db))[:15], "\nonly ours", list((db - da))[:15])


main()
