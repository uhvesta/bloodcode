#!/usr/bin/env python3
"""shots.py OURS THEIRS [NAME..] [--out DIR]

Holds the pictures of the program `scenes` in the folder OURS against those of the Rust app with the
same names in THEIRS (crates/desktop/tests/pictures), and says for each how many of its pixels differ
by more than 12 of 255 in a color, and where most of them are.

Letters have other edges in the two, since other programs draw them. That is a third or so of all
pixels where text stands, though every letter is at the same place. So a second number says how many
differ once each pixel is the mean of the 7 by 7 around it, by more than 16: what is left then
stands elsewhere, is of another weight or color, or isn't there. With --out it writes them side by side
there: theirs, ours, and what differs."""
import os, sys
import numpy as np
from PIL import Image

args = sys.argv[1:]
out = None
if '--out' in args:
    i = args.index('--out'); out = args[i + 1]; del args[i:i + 2]
ours, theirs, only = args[0], args[1], args[2:]
total, apart = [], []

def smooth(a, r=3):
    """The mean of the squares around each point."""
    p = np.pad(a.astype(float), ((r + 1, r), (r + 1, r), (0, 0)), 'edge').cumsum(0).cumsum(1)
    n = 2 * r + 1
    return (p[n:, n:] - p[:-n, n:] - p[n:, :-n] + p[:-n, :-n]) / (n * n)

for name in sorted(os.listdir(ours)):
    if not name.endswith('.png') or only and not any(o in name for o in only): continue
    at = os.path.join(theirs, name)
    if not os.path.exists(at): print(f'{name[:-4]:32} no such picture there'); continue
    a, b = (np.asarray(Image.open(p).convert('RGB')).astype(int) for p in (at, os.path.join(ours, name)))
    if a.shape != b.shape: print(f'{name[:-4]:32} {a.shape[1]}x{a.shape[0]} there, {b.shape[1]}x{b.shape[0]} here'); continue
    off = (abs(a - b) > 12).any(axis=2)
    share = off.mean() * 100
    total.append(share)
    moved = (abs(smooth(a) - smooth(b)) > 16).any(axis=2)
    apart.append(moved.mean() * 100)
    # The squares of 40 points that differ most say where to look.
    by = moved if moved.any() else off
    squares = [(by[y:y + 40, x:x + 40].mean(), x, y) for y in range(0, off.shape[0], 40) for x in range(0, off.shape[1], 40)]
    worst = ' '.join(f'{x},{y}:{int(s * 100)}%' for s, x, y in sorted(squares, reverse=True)[:4] if s > 0)
    print(f'{name[:-4]:32} {share:6.2f} %  {apart[-1]:6.2f} %   {worst}')
    if out:
        os.makedirs(out, exist_ok=True)
        marked = b.copy(); marked[off] = [255, 0, 120]
        Image.fromarray(np.concatenate([a, b, marked], axis=1).astype('uint8')).save(os.path.join(out, name))
if total: print(f'{len(total)} pictures, {sum(total) / len(total):.2f} % on the average, {sum(apart) / len(apart):.2f} % once smoothed')
