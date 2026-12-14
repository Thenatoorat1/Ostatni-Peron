# build_hr_legacy.py: atlas hi-res 3x dla starych typów postaci z assets/chars.json (klucz kafla "L:<indeks rect>").
# python3 tools/build_hr_legacy.py TYP RENDER_DIR [maxerr]  — render: c_<poza>_<kierunek>_<część>.png (HR_SS=3), kadr = kafel 1x * 3
import json, sys, numpy as np
from PIL import Image
from scipy import ndimage
S = 3; AX, AY = 64, 100
key, R = sys.argv[1], sys.argv[2]; maxerr = float(sys.argv[3]) if len(sys.argv) > 3 else .03
cj = json.load(open('assets/chars.json')); t = cj['types'][key]; parts = t['parts']; NP = len(t['poseNames'])
C0 = np.asarray(Image.open('assets/chars_color.png').convert('RGBA'))
tiles = {}; errs = []; bad = 0
cache = {}
def img(p, d, n):
    k = (p, d, n)
    if k not in cache: cache[k] = np.asarray(Image.open(f'{R}/c_{p}_{d}_{n}.png').convert('RGBA'))
    return cache[k]
for d in range(8):
    for pose in range(NP):
        fr = t['frames'][d * NP + pose]
        for pi, e in enumerate(fr):
            if not e or e[0] in tiles: continue
            x, y, w, h = cj['rects'][e[0]]; ox, oy = e[1], e[2]
            try: src = img(pose, d, parts[pi])
            except FileNotFoundError:   # poza-alias: użyj renderu poz aliasowych nie istnieje -> pomiń
                continue
            x0, y0 = (ox + AX) * S, (oy + AY) * S
            tile = src[y0:y0 + h * S, x0:x0 + w * S]
            if tile.shape[:2] != (h * S, w * S): bad += 1; continue
            a = tile[..., 3:4].astype(np.float64) / 255
            pre = (tile[..., :3] * a).reshape(h, S, w, S, 3).sum((1, 3)) / (S * S); al = a.reshape(h, S, w, S).mean((1, 3))
            lo = pre / np.maximum(al, 1e-6)[..., None]
            ref = C0[y:y + h, x:x + w]; m = (ref[..., 3] > 0) & (al > .5)
            if not m.any(): continue
            e1 = np.abs(lo[m] / 255 - ref[..., :3][m] / 255).mean(); errs.append(e1)
            tiles[e[0]] = (tile, e1)
print(key, 'kafli', len(tiles), 'bad', bad, 'blad sr', round(float(np.mean(errs)), 4) if errs else None, 'max', round(float(np.max(errs)), 4) if errs else None)
if not errs or np.mean(errs) > maxerr: print('ODRZUCONY'); sys.exit(1)
AW = 4096; P = 4; x = y = rowh = 0; pos = {}
for i in sorted(tiles, key=lambda i: -tiles[i][0].shape[0]):
    h, w = tiles[i][0].shape[:2]
    if x + w + 2 * P > AW: x = 0; y += rowh; rowh = 0
    pos[i] = (x + P, y + P); x += w + 2 * P; rowh = max(rowh, h + 2 * P)
H = y + rowh; A = np.zeros((H, AW, 4), np.uint8)
for i in pos:
    px, py = pos[i]; h, w = tiles[i][0].shape[:2]; A[py:py + h, px:px + w] = tiles[i][0]
m = A[..., 3] > 0; idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
rgb = A[..., :3][idx[0], idx[1]]; out = np.concatenate([np.where(m[..., None], A[..., :3], rgb), A[..., 3:]], -1)
fn = 'lg_' + key
Image.fromarray(out, 'RGBA').save(f'assets/hr/chars_{fn}.webp', quality=88, alpha_quality=100, method=6)
json.dump({'S': S, 'w': AW, 'h': H, 'k': {f'L:{i}': [pos[i][0], pos[i][1], tiles[i][0].shape[1], tiles[i][0].shape[0]] for i in pos}}, open(f'assets/hr/chars_{fn}.json', 'w'), separators=(',', ':'))
print('atlas', AW, H, fn)
