#!/usr/bin/env python3
"""Réduit une image (fond sombre uni) en grille de couleurs : src/portrait.json.

    pip install pillow numpy
    python tools/portrait.py image.png x y taille
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

N = 54
path, x, y, size = sys.argv[1], *map(int, sys.argv[2:5])
im = Image.open(path).convert("RGB")
flood = im.copy()
for corner in ((0, 0), (im.width - 1, 0)):
    ImageDraw.floodfill(flood, corner, (255, 0, 255), thresh=34)
box = (x, y, x + size, y + size)
bg = (np.array(flood.crop(box)) == (255, 0, 255)).all(-1)
px = np.array(im.crop(box)).astype(float)
edges = np.linspace(0, size, N + 1).astype(int)
cells = np.zeros((N, N, 3))
mask = np.zeros((N, N), bool)
for r in range(N):
    for q in range(N):
        s = np.s_[edges[r]:edges[r + 1], edges[q]:edges[q + 1]]
        mask[r, q] = bg[s].mean() > .55
        keep = px[s][~bg[s]] if not mask[r, q] else px[s].reshape(-1, 3)
        cells[r, q] = .8 * np.median(keep, 0) + .2 * keep.mean(0)
pal = Image.fromarray(cells.clip(0, 255).astype("uint8")).quantize(72, method=Image.Quantize.MAXCOVERAGE, kmeans=8, dither=0)
colors = np.array(pal.getpalette()[:216]).reshape(-1, 3)
idx = np.array(pal)
out = {"palette": ["#%02X%02X%02X" % tuple(c) for c in colors],
       "rows": [[-1 if mask[r, q] else int(idx[r, q]) for q in range(N)] for r in range(N)]}
dest = Path(__file__).resolve().parent.parent / "src/portrait.json"
dest.write_text(json.dumps(out, separators=(",", ":")))
