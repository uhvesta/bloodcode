#!/usr/bin/env python3
"""Makes trees/tables/*.blood and trees/kinds.blood of the grammars that the Rust app reads code by.

    scripts/grammars.py CRATES    # the folder with tree-sitter-go-0.25.0 and so on, as cargo unpacks them

A grammar's parser.c is tables and two lexers, written as code. grammars.c prints all of it, and here
it is packed: numbers of 7 bits a byte, zlib, and letters that can stand in a text.
"""
import bisect, re, subprocess, sys, tempfile, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "trees"
GRAMMARS = {
    "go": "tree-sitter-go-0.25.0",
    "rust": "tree-sitter-rust-0.24.2",
    "python": "tree-sitter-python-0.25.0",
    "typescript": "tree-sitter-typescript-0.23.2/typescript",
    "tsx": "tree-sitter-typescript-0.23.2/tsx",
}
# The names of marks. Those that no reader asks for have none.
MARKS = {
    "(": "OPEN", ")": "CLOSE", "[": "OPEN_LIST", "]": "CLOSE_LIST", "{": "OPEN_BLOCK", "}": "CLOSE_BLOCK", ",": "COMMA", ":": "COLON",
    "::": "PATH", ":=": "DECLARE", ";": "SEMICOLON", ".": "DOT", "=": "ASSIGN", "=>": "ARROW", "->": "GIVES", "|": "BAR", "||": "OR", "&&": "AND",
    "??": "ELSE", "?": "ASK", "!": "NOT", "*": "STAR", "**": "STARS", "&": "REF", "+": "PLUS", "-": "MINUS", "/": "SLASH", "//": "SLASHES", "%": "PERCENT",
    "<-": "TAKE", "<": "LESS", ">": "MORE", "<=": "AT_MOST", ">=": "AT_LEAST", "==": "SAME", "!=": "OTHER_THAN", "@": "AT", "#": "HASH", "..": "RANGE",
    "...": "REST", "..=": "RANGE_TO", "'": "QUOTE", '"': "QUOTES", "`": "TICK", "$": "DOLLAR", "_": "BLANK", "macro_rules!": "MACRO_RULES", "not in": "NOT_IN",
    "is not": "IS_NOT", "<<": "LEFT", ">>": "RIGHT", "^": "CARET", "~": "TILDE",
}


def read(folder, tmp):
    """What a grammar holds, as grammars.c prints it."""
    code = (folder / "src/parser.c").read_text()
    # A lexer has one case for each state.
    states = []
    for name in ("ts_lex", "ts_lex_keywords"):
        at = code.find(f"static bool {name}(TSLexer")
        states.append(0 if at < 0 else 1 + max(map(int, re.findall(r"^    case (\d+):$", code[at : code.index("\n}\n", at)], re.M))))
    name = {"typescript": "typescript", "tsx": "tsx"}.get(folder.name) or folder.name.split("-")[2]
    flags = [f'-DPARSER="{folder}/src/parser.c"', f"-DLANG=tree_sitter_{name}", f"-I{folder}/src"]
    flags.append("-DMODE_SET(m)=" + ("(m).reserved_word_set_id" if "TSLexerMode ts_lex_modes" in code else "0"))
    flags += ["-DRESERVED"] * ("ts_reserved_words[" in code) + ["-DEXTERNAL"] * ("ts_external_scanner_states" in code)
    scanner = [folder / "src/scanner.c"] if (folder / "src/scanner.c").exists() else []
    subprocess.run(["cc", "-O2", "-w", *flags, "-o", tmp / "dump", HERE / "grammars.c", *scanner], check=True)
    told = subprocess.run([tmp / "dump", *map(str, states)], check=True, capture_output=True, text=True).stdout

    d = {k: [] for k in ("symbol", "field", "row", "mode", "actions", "fields", "alias", "ext", "reserved", "lex", "word")}
    numbers = lambda w: [tuple(map(int, x.split(":"))) for x in w]
    for line in told.splitlines():
        key, *w = line.split(" ")
        match key:
            case "counts" | "extsym":
                d[key] = list(map(int, w))
            case "symbol":
                d[key].append((w[0] == "1", w[1] == "1", " ".join(w[2:])))
            case "field":
                d[key].append(w[0])
            case "row":
                d[key].append(numbers(w[1:]))
            case "fields":
                d[key].append(numbers(w))
            case "actions":
                d[key].append((int(w[0]), int(w[1]), [x.split(":") for x in w[2:]]))
            case "lex" | "word":
                runs = numbers(w[3:])
                d[key].append((int(w[1]), int(w[2]), ([] if runs and runs[0][0] == 0 else [(0, -1)]) + runs))
            case _:
                d[key].append(list(map(int, w)))
    return d


def named(symbol):
    visible, name_of_its_own, text = symbol
    if not visible:
        return None
    if name_of_its_own:
        return text.upper()
    if text in MARKS:
        return "S_" + MARKS[text]
    return ("KW_" + text.upper() if re.fullmatch(r"[A-Za-z]\w*", text) else None)


class Out:
    def __init__(self):
        self.bytes = bytearray()

    def put(self, *all):
        for n in all:
            assert n >= 0, n
            while n >= 128:
                self.bytes.append(n & 127 | 128)
                n >>= 7
            self.bytes.append(n)

    def signed(self, n):
        self.put(n * 2 if n >= 0 else -n * 2 - 1)

    def many(self, rows):
        """Which row each has, and then every row that there is once."""
        known = {}
        for r in rows:
            self.put(0 if r not in known else len(known) - known[r])
            known.setdefault(r, len(known))
        return list(known)


def packed(d, kinds, fields):
    symbols, aliases, tokens, externals, states, _, prods, _, longest, word = d["counts"]
    o = Out()
    o.put(symbols, aliases, tokens, externals, states, prods, longest, word)
    for s in d["symbol"]:
        o.put(kinds.get(named(s), 0), s[0] + 2 * s[1])

    entry_of = {at: i for i, (at, _, _) in enumerate(d["actions"])}
    actions = [a for _, _, a in d["actions"]]
    # What a state does with a token, and where it goes after a rule.
    for low, high in ((0, tokens), (tokens, symbols)):
        rows = o.many(tuple(sorted((s - low, entry_of[v] if low == 0 else v) for s, v in r if low <= s < high)) for r in d["row"])
        o.put(len(rows))
        for r in rows:
            by = {}
            for s, v in r:
                by.setdefault(v, []).append(s)
            o.put(len(by))
            last = 0
            for v in sorted(by):
                o.put(v - last, len(by[v]))
                last, before = v, -1
                for s in by[v]:
                    o.put(s - before - 1)
                    before = s
    for m in d["mode"]:
        o.put((m[0] + 1) & 0xFFFF, m[1], m[2])
    o.put(len(actions))
    for (_, reusable, all) in d["actions"]:
        o.put(len(all) * 2 + reusable)
        for a in all:
            match a:
                case ["s", to, extra, repeats]:
                    o.put(0 + 4 * int(extra) + 8 * int(repeats), int(to))
                case ["r", symbol, count, prec, prod]:
                    o.put(1, int(symbol), int(count))
                    o.signed(int(prec))
                    o.put(int(prod))
                case ["a"]:
                    o.put(2)
                case ["e"]:
                    o.put(3)
    # What a state could do without knowing what comes, for getting over a mistake.
    lost = []
    for r in d["row"]:
        shifts, reduces = 0, {}
        for s, v in r:
            if 0 < s < tokens:
                for a in actions[entry_of[v]]:
                    if a[0] == "e" or a[0] == "s" and a[2] == a[3] == "0":
                        shifts = 1
                    elif a[0] == "r" and int(a[2]) > 0:
                        reduces.setdefault((int(a[1]), int(a[2])), (int(a[3]), int(a[4])))
        lost.append((shifts, tuple(sorted(((k, v) for k, v in reduces.items()), key=lambda r: -r[0][0]))))
    rows = o.many(lost)
    o.put(len(rows))
    for shifts, reduces in rows:
        o.put(len(reduces) * 2 + shifts)
        for (symbol, count), (prec, prod) in reduces:
            o.put(symbol, count)
            o.signed(prec)
            o.put(prod)
    for f, a in zip(d["fields"], d["alias"]):
        o.put(len(f))
        for (field, child, inherited) in f:
            o.put(fields[d["field"][field - 1]], child * 2 + inherited)
        while a and a[-1] == 0:
            a.pop()
        o.put(len(a), *a)
    o.put(len(d["ext"]))
    for row in d["ext"]:
        o.put(sum(b << i for i, b in enumerate(row)))
    o.put(*d.get("extsym", []))
    o.put(len(d["reserved"]))
    for row in d["reserved"]:
        row = [s for s in row if s]
        o.put(len(row), *row)

    # Letters beyond ASCII that no state tells apart are one class.
    lexers = d["lex"] + d["word"]
    cuts = sorted({128} | {s for _, _, runs in lexers for s, _ in runs if s > 128})
    to = lambda runs, c: runs[bisect.bisect_right(runs, (c, 1 << 30)) - 1][1]
    known = {}
    classes = [known.setdefault(tuple(to(runs, c) for _, _, runs in lexers), len(known)) for c in cuts]
    runs = [(c, k) for i, (c, k) in enumerate(zip(cuts, classes)) if i == 0 or classes[i - 1] != k]
    o.put(len(known), len(runs))
    last = 0
    for c, k in runs:
        o.put(c - last, k)
        last = c
    o.put(len(d["lex"]), len(d["word"]))
    for i, (took, end, runs) in enumerate(lexers):
        o.put(took + 1, end + 1)
        low = [r for r in runs if r[0] < 128] + [(128, 0)]
        o.put(len(low) - 1)
        for (a, act), (b, _) in zip(low, low[1:]):
            o.put(b - a, act + 1)
        o.put(*[k[i] + 1 for k in known])
    return bytes(o.bytes)


# Letters that mean nothing in a text of Blood.
LETTERS = [chr(c) for c in range(33, 127) if chr(c) not in '"$\\'][:85]


def text_of(b):
    """Four bytes in five letters."""
    b += bytes(-len(b) % 4)
    out = []
    for i in range(0, len(b), 4):
        n = int.from_bytes(b[i : i + 4], "little")
        for _ in range(5):
            out.append(LETTERS[n % 85])
            n //= 85
    return "".join(out)


def main():
    crates = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        all = {name: read(crates / folder, Path(tmp)) for name, folder in GRAMMARS.items()}
    names = sorted({n for d in all.values() for s in d["symbol"] if (n := named(s)) and n != "ERROR"})
    kinds = {n: i + 2 for i, n in enumerate(names)}
    fields = {n: i + 1 for i, n in enumerate(sorted({f for d in all.values() for f in d["field"]}))}
    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    with open(OUT / "kinds.blood", "w") as f:
        f.write("/// Written by scripts/grammars.py: what a node can be, in all grammars, and what it can be to the\n/// node that it is in. Words of a language that stand for themselves begin with `KW_`, signs with `S_`.\nnamespace trees.k\n\n")
        f.write("pub const OTHER: u16 = 0\npub const ERROR: u16 = 1\n")
        f.writelines(f"pub const {n}: u16 = {i}\n" for n, i in kinds.items())
        f.write("\nnamespace trees.f\n\n")
        f.writelines(f"pub const {n.upper()}: u8 = {i}\n" for n, i in fields.items())
    for name, d in all.items():
        plain = packed(d, kinds, fields)
        small = zlib.compress(plain, 9)[2:-4]
        with open(OUT / "tables" / f"{name}.blood", "w") as f:
            f.write(f"/// Written by scripts/grammars.py: the grammar {GRAMMARS[name].split('/')[0]}, packed. Its LICENSE is in THIRD-PARTY-NOTICES.md.\nnamespace trees.tables.{name}\n\n")
            f.write(f"pub const PACKED: u64 = {len(small)}\npub const PLAIN: u64 = {len(plain)}\npub const TEXT: str = \"{text_of(small)}\"\n")
        print(name, len(plain), "bytes,", len(small), "packed")


if __name__ == "__main__":
    main()
