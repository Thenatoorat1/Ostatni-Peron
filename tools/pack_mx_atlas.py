# pack_mx_atlas.py: pakuje części ciała z render_rig.py (PARTS=1) do atlasu silnika (osobny od chars.*, format jak 'ty')
# użycie: python3 tools/pack_mx_atlas.py OUT_PREFIX SET=RENDER_DIR[:POSY_START] ...  np. assets/chars_mx walk=/tmp/pw
import sys, os, json, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from pack_mx import load, tile, PN
SS = 3; PARTS = list(PN) + ['cap_armL', 'cap_armR', 'cap_legL', 'cap_legR', 'cap_head']
tiles = []
def add(c, g):
    rgb, m, dep, zh = tile(c, g, SS)
    if not m.any(): return None
    ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    col = np.zeros((y1 - y0, x1 - x0, 4), np.uint8); col[..., :3] = (np.clip(rgb[y0:y1, x0:x1], 0, 1) * 255 + .5).astype(np.uint8); col[..., 3] = np.where(m[y0:y1, x0:x1], 255, 0)
    geo = np.zeros_like(col); geo[..., 0] = np.clip(np.round((dep[y0:y1, x0:x1] + 64) * 2), 0, 255); geo[..., 1] = np.clip(np.round(zh[y0:y1, x0:x1] * 4), 0, 255); geo[..., 2] = 255; geo[..., 3] = col[..., 3]
    tiles.append((col, geo)); return [len(tiles) - 1, int(x0 - 64), int(y0 - 100)]
out = {'parts': PARTS, 'sets': {}}
for a in sys.argv[2:]:
    name, R = a.split('=')
    n = len([f for f in os.listdir(R) if f.startswith('prev_mx') and f.endswith('_0.png')])
    J = json.load(open(f'{R}/joints.json')); frames = [None] * (8 * n)
    for d in range(8):
        for i in range(n):
            rd = (6 - d) % 8; frames[d * n + i] = [add(load(f'{R}/part_{i}_{rd}_{k}.png'), load(f'{R}/partz_{i}_{rd}_{k}.png')) if os.path.exists(f'{R}/part_{i}_{rd}_{k}.png') else None for k in PARTS]
    out['sets'][name] = {'n': n, 'frames': frames, 'joints': [J[str(i)] for i in range(n)]}
W = 2048; x = y = rowh = 0; pos = {}
for i in sorted(range(len(tiles)), key=lambda i: -tiles[i][0].shape[0]):
    h, w = tiles[i][0].shape[:2]
    if x + w > W: x = 0; y += rowh + 1; rowh = 0
    pos[i] = (x, y); x += w + 1; rowh = max(rowh, h)
H = y + rowh + 1; C = np.zeros((H, W, 4), np.uint8); G = np.zeros((H, W, 4), np.uint8)
for i, (c, g) in enumerate(tiles):
    px, py = pos[i]; h, w = c.shape[:2]; C[py:py + h, px:px + w] = c; G[py:py + h, px:px + w] = g
for s in out['sets'].values():
    s['frames'] = [[None if t is None else [pos[t[0]][0], pos[t[0]][1], tiles[t[0]][0].shape[1], tiles[t[0]][0].shape[0], t[1], t[2]] for t in fr] for fr in s['frames']]
P = sys.argv[1]; Image.fromarray(C).save(P + '_color.png', optimize=True); Image.fromarray(G).save(P + '_geo.png', optimize=True); json.dump(out, open(P + '.json', 'w'), separators=(',', ':'))
print('tiles', len(tiles), 'atlas', W, H)
