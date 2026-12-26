#!/usr/bin/env python3
"""shots.py OURS THEIRS [NAME..] [--out DIR]

Holds the pictures of the program `scenes` in the folder OURS against those of the Rust app with the
same names in THEIRS (crates/desktop/tests/pictures), and says for each how many of its pixels differ
by more than 12 of 255 in a color, and where most of them are. With --out it writes them side by side
there: theirs, ours, and what differs."""
import os, sys
import numpy as np
from PIL import Image

args = sys.argv[1:]
out = None
if '--out' in args:
    i = args.index('--out'); out = args[i + 1]; del args[i:i + 2]
ours, theirs, only = args[0], args[1], args[2:]
total = []
for name in sorted(os.listdir(ours)):
    if not name.endswith('.png') or only and not any(o in name for o in only): continue
    at = os.path.join(theirs, name)
    if not os.path.exists(at): print(f'{name[:-4]:32} no such picture there'); continue
    a, b = (np.asarray(Image.open(p).convert('RGB')).astype(int) for p in (at, os.path.join(ours, name)))
    if a.shape != b.shape: print(f'{name[:-4]:32} {a.shape[1]}x{a.shape[0]} there, {b.shape[1]}x{b.shape[0]} here'); continue
    off = (abs(a - b) > 12).any(axis=2)
    share = off.mean() * 100
    total.append(share)
    # The squares of 40 points that differ most say where to look.
    squares = [(off[y:y + 40, x:x + 40].mean(), x, y) for y in range(0, off.shape[0], 40) for x in range(0, off.shape[1], 40)]
    worst = ' '.join(f'{x},{y}:{int(s * 100)}%' for s, x, y in sorted(squares, reverse=True)[:4] if s > 0)
    print(f'{name[:-4]:32} {share:6.2f} %   {worst}')
    if out:
        os.makedirs(out, exist_ok=True)
        marked = b.copy(); marked[off] = [255, 0, 120]
        Image.fromarray(np.concatenate([a, b, marked], axis=1).astype('uint8')).save(os.path.join(out, name))
if total: print(f'{len(total)} pictures, {sum(total) / len(total):.2f} % on the average')
