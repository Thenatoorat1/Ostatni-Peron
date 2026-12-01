"""Adds the mechanical tick (render_tick.py output) to the character atlas: its tiles go below the existing ones.
The atlas without the tick is kept in assets/chars_base/ so the script can be run again.
Run from the repo root: python3 tools/pack_tick.py <render dir>"""
import json, os, sys, shutil, numpy as np
from PIL import Image
SRC = sys.argv[1]; A_ = 'assets/'; BASE = A_ + 'chars_base/'
if not os.path.exists(BASE + 'chars.json'):
    os.makedirs(BASE)
    for f in ('chars.json', 'chars_color.png', 'chars_geo.png'): shutil.copy(A_ + f, BASE + f)
cj = json.load(open(BASE + 'chars.json'))
C0 = np.asarray(Image.open(BASE + 'chars_color.png').convert('RGBA')); G0 = np.asarray(Image.open(BASE + 'chars_geo.png').convert('RGBA'))
AX, AY = 64, 100
def srgb2lin(v): return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
def load(path):
    a = np.asarray(Image.open(path)); return a.astype(np.float64) / (65535.0 if a.dtype == np.uint16 else 255.0)
tiles = []
def add_tile(c, g, m, ss):   # same as pack_chars3.add_tile (2x render, downsampled)
    if not m.any(): return None
    gl = srgb2lin(g[..., :3]); dep = gl[..., 0] * 128 - 64; zh = gl[..., 1] * 64
    h, w = m.shape; H, W_ = h // ss, w // ss
    def blk(a): return a[:H * ss, :W_ * ss].reshape(H, ss, W_, ss, *a.shape[2:])
    al = blk(c[..., 3]).mean(axis=(1, 3))
    pre = blk(c[..., :3] * c[..., 3:4]).sum(axis=(1, 3)); asum = blk(c[..., 3]).sum(axis=(1, 3))
    rgb = pre / np.maximum(asum, 1e-6)[..., None]
    mv = blk(m.astype(float)); cnt = mv.sum(axis=(1, 3))
    dd = (blk(dep) * mv).sum(axis=(1, 3)) / np.maximum(cnt, 1); zz = (blk(zh) * mv).sum(axis=(1, 3)) / np.maximum(cnt, 1)
    mm = (al >= 0.5) & (cnt > 0)
    yy = np.arange(H)[:, None] + 0.5
    dd = np.where(mm, dd, 0); zz = np.where(mm, zz, 0)
    err = np.abs(dd - 3 * zz + AY - yy)[mm].mean() if mm.any() else 0
    if err > 2: dd = np.where(mm, yy - AY + 3 * zz, 0)
    m, dep, zh = mm, dd, zz
    if not m.any(): return None
    ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    col = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    col[..., :3] = (np.clip(rgb[y0:y1, x0:x1], 0, 1) * 255 + .5).astype(np.uint8); col[..., 3] = np.where(m[y0:y1, x0:x1], 255, 0)
    geo = np.zeros_like(col)
    geo[..., 0] = np.clip(np.round((dep[y0:y1, x0:x1] + 64) * 2), 0, 255); geo[..., 1] = np.clip(np.round(zh[y0:y1, x0:x1] * 4), 0, 255)
    geo[..., 2] = 255; geo[..., 3] = col[..., 3]
    tiles.append((col, geo)); return [len(tiles) - 1, int(x0 - AX), int(y0 - AY)]
meta = json.load(open(f'{SRC}/meta.json')); parts = meta['parts']; NP = len(meta['poseNames']); frames = []
for d in range(8):
    for pose in range(NP):
        fr = []
        for p in parts:
            c = load(f'{SRC}/c_{pose}_{d}_{p}.png'); g = load(f'{SRC}/p_{pose}_{d}_{p}.png')
            fr.append(add_tile(c, g, (c[..., 3] > .5) & (g[..., 3] > .5), 2))
        frames.append(fr)
# shelf pack below the existing atlas
W = C0.shape[1]; top = C0.shape[0] + 1; x = 0; y = top; rowh = 0; pos = {}
for i in sorted(range(len(tiles)), key=lambda i: -tiles[i][0].shape[0]):
    h, w = tiles[i][0].shape[:2]
    if x + w > W: x = 0; y += rowh + 1; rowh = 0
    pos[i] = (x, y); x += w + 1; rowh = max(rowh, h)
H = y + rowh + 1
A = np.zeros((H, W, 4), np.uint8); B = np.zeros((H, W, 4), np.uint8); A[:C0.shape[0]] = C0; B[:G0.shape[0]] = G0
for i, (c, g) in enumerate(tiles):
    px, py = pos[i]; h, w = c.shape[:2]; A[py:py + h, px:px + w] = c; B[py:py + h, px:px + w] = g
n0 = len(cj['rects'])
cj['rects'] += [[pos[i][0], pos[i][1], tiles[i][0].shape[1], tiles[i][0].shape[0]] for i in range(len(tiles))]
for fr in frames:
    for e in fr:
        if e: e[0] += n0
cj['types']['tik'] = {'parts': parts, 'frames': frames, 'joints': [meta['poses'][str(i)]['joints'] for i in range(NP)], 'poseNames': meta['poseNames']}
Image.fromarray(A).save(A_ + 'chars_color.png', optimize=True); Image.fromarray(B).save(A_ + 'chars_geo.png', optimize=True)
json.dump(cj, open(A_ + 'chars.json', 'w'), separators=(',', ':'))
print('tick tiles', len(tiles), 'atlas', W, H)
