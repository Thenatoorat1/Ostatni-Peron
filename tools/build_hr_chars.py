# build_hr_chars.py: atlas hi-res (3x) części ciała gracza dla chars_mx.json. Kafelek hi-res = ten sam wycinek co w atlasie 1x, razy 3.
# użycie: python3 tools/build_hr_chars.py RENDER_DIR   -> assets/hr_chars.webp + assets/hr_chars.json
import sys, os, json, numpy as np
from PIL import Image
from scipy import ndimage
R = sys.argv[1]; SS = 3; PAD = 4; AW = 4096
MAP = {'walk': 'rifle_walk', 'idle': 'rifle_idle', 'run': 'rifle_run', 'sneak': 'rifle_crouch_walk', 'fire': 'rifle_fire', 'reload': 'reload', 'death': 'rifle_death'}
j = json.load(open('assets/chars_mx.json')); C1 = np.asarray(Image.open('assets/chars_mx_color.png')).astype(np.float64)
parts = j['parts']; tiles = []; keys = {}; err = {}
def load(p):
    a = np.asarray(Image.open(p)); return a.astype(np.float64) / (65535.0 if a.dtype == np.uint16 else 255.0)
for name, s in j['sets'].items():
    rd0 = f'{R}/{MAP[name]}'; n = s['n']; E = []
    for d in range(8):
        for i in range(n):
            rd = (6 - d) % 8
            for k, e in enumerate(s['frames'][d * n + i]):
                if e is None or parts[k].startswith('cap_'): continue
                p = f'{rd0}/part_{i}_{rd}_{parts[k]}.png'
                if not os.path.exists(p): continue
                x, y, w, h, ox, oy = e; im = load(p)
                x0, y0 = (ox + 64) * SS, (oy + 100) * SS
                c = im[y0:y0 + h * SS, x0:x0 + w * SS]
                if c.shape[:2] != (h * SS, w * SS): print('crop?', name, d, i, parts[k], c.shape, (h, w)); continue
                # kontrola: po zmniejszeniu ma pasować do kafelka 1x
                a = c[..., 3].reshape(h, SS, w, SS).mean((1, 3)); pre = (c[..., :3] * c[..., 3:4]).reshape(h, SS, w, SS, 3).sum((1, 3)); rgb = pre / np.maximum(c[..., 3].reshape(h, SS, w, SS).sum((1, 3)), 1e-6)[..., None]
                ref = C1[y:y + h, x:x + w] / 255.0; m = (ref[..., 3] > .5) & (a > .5)
                if m.any(): E.append(np.abs(rgb[m] - ref[..., :3][m]).mean())
                tiles.append(((np.clip(c,0,1)*255+.5).astype(np.uint8), (name, x, y)))
    err[name] = (float(np.mean(E)), float(np.max(E)), len(E)) if E else None
print('blad zmniejszenia vs 1x (srednia,max,n):', err)
# pakowanie: półkami, wg wysokości; kolor pod przezroczystością rozlany (żeby mipmapy nie dawały obwódek)
order = sorted(range(len(tiles)), key=lambda i: -tiles[i][0].shape[0]); pos = {}; x = y = rowh = 0
for i in order:
    h, w = tiles[i][0].shape[:2]
    if x + w + 2 * PAD > AW: x = 0; y += rowh; rowh = 0
    pos[i] = (x + PAD, y + PAD); x += w + 2 * PAD; rowh = max(rowh, h + 2 * PAD)
H = y + rowh; H = (H + 15) // 16 * 16; print('atlas', AW, H, len(tiles))
A = np.zeros((H, AW, 4), np.uint8)
for i, (c, key) in enumerate(tiles):
    px, py = pos[i]; h, w = c.shape[:2]; c = c.astype(np.float64) / 255.0; al = c[..., 3] > .5
    rgb = c[..., :3]
    if (~al).any() and al.any():
        idx = ndimage.distance_transform_edt(~al, return_distances=False, return_indices=True)
        rgb = rgb[idx[0], idx[1]]
    t = np.zeros((h + 2 * PAD, w + 2 * PAD, 4)); 
    t[..., :3] = np.pad(rgb, ((PAD, PAD), (PAD, PAD), (0, 0)), mode='edge'); t[PAD:PAD + h, PAD:PAD + w, 3] = c[..., 3]
    A[py - PAD:py + h + PAD, px - PAD:px + w + PAD] = (t * 255 + .5).astype(np.uint8)
    keys[f'{key[0]}:{key[1]},{key[2]}'] = [px, py, w, h]
Image.fromarray(A, 'RGBA').save('assets/hr_chars.webp', quality=88, alpha_quality=100, method=4)
json.dump({'S': SS, 'w': AW, 'h': H, 'k': keys}, open('assets/hr_chars.json', 'w'), separators=(',', ':'))
print('ok', os.path.getsize('assets/hr_chars.webp') / 1e6, 'MB')
