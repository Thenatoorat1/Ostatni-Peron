"""Bigger street map: the old 30 m square sits inside a 48 m square of wasteland.
North-east: rocks with a cave, barbed wire, a burn barrel (scrappers' camp). South-east: wreck of a big drone and a robot.
Forest backdrop on the north and west edges, scattered dead trees, boulders, barrels and crates.
Run from the repo root:  python3 tools/expand_street.py   (reads assets/ as built by build_world.py, writes assets/)
Keep a copy of the 30 m build in assets/ulica30/ so this script can be re-run."""
import os, math, json, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
from worldkit import *

SRC = 'assets/ulica30/'; OUT = 'assets/'; MAG = 'mag/'
if not os.path.exists(SRC + 'world.json'):
    os.makedirs(SRC)
    for f in ('world.json', 'world_color.png', 'world_geo.png', 'world_mat.png', 'ground.png'): shutil.copy(OUT + f, SRC + f)
rng = np.random.default_rng(5)
NW = 680; DX, DY = 190, 190          # old block (house, shop, street) in the middle of the new map

w = World.load(SRC)
# detailed interiors: Magnific repaints of the cutaway storeys (assets/wnetrza/<b>_s<storey>_v<view>.png, same size as the layer)
for bi, bn in ((0, 'kam'), (1, 'paw')):
    o = w.objects[bi]
    for li, f in enumerate(o.get('lflags') or []):
        if not f or 'cut' not in f: continue
        p = f"assets/wnetrza/{bn}_s{f['cut']}_v{f['v']}.png"
        if not os.path.exists(p): continue
        ly = o['layers'][li]; c = ly['col']; m = c[..., 3] > 0
        im = np.asarray(Image.open(p).convert('RGB'))
        orig = c.copy()
        c[m, :3] = im[m]
        # the repaint does not know about the stairwell: the game itself ray-marched every upper-storey pixel that looks into
        # the stair hole (assets/wnetrza/kam_s1_schody.json: pixel, kind, height*10, riser) and here the steps are painted in
        SP = 'assets/wnetrza/%s_s%d_schody.json' % (bn, f['cut'])
        if os.path.exists(SP):
            sd = json.load(open(SP)).get(str(f['v']))
            if sd:
                a = np.array(sd, np.int64).reshape(-1, 4); flat = c.reshape(-1, 4); FZ = 51.0
                for kind, col_fn in ((1, None), (2, None), (3, None), (4, None)):
                    sel = a[a[:, 1] == kind]
                    if not len(sel): continue
                    k_ = sel[:, 0]; hz = sel[:, 2] / 10.0; dk = np.clip(hz / FZ, 0, 1)[:, None]
                    if kind == 1: flat[k_, :3] = (flat[k_, :3] * .45).astype(np.uint8)
                    elif kind == 2:
                        stp = ((np.floor(hz / (FZ / 12)) % 2) == 0)[:, None]
                        flat[k_, :3] = np.clip(np.array([74, 64, 54]) * (.18 + .55 * dk ** 1.6) * np.where(stp, 1.0, .86), 0, 255).astype(np.uint8)
                    elif kind == 3:
                        riser = (sel[:, 3] == 1)[:, None]
                        flat[k_, :3] = np.clip(np.where(riser, np.array([70, 48, 30]), np.array([124, 86, 54])) * (.45 + .55 * dk), 0, 255).astype(np.uint8)
                    else: flat[k_, :3] = np.array([20, 18, 16], np.uint8)
                print('stairwell', bn, f, len(a))
# old trees that grow right against the house and the shop would cover the interiors when the camera zooms in
_B = [o['bld']['fp'] for o in w.objects if o.get('bld')]
def _near(f, r=24): return any(b[0] - r < (f[0] + f[2]) / 2 < b[2] + r and b[1] - r < (f[1] + f[3]) / 2 < b[3] + r for b in _B)
_n0 = len(w.objects)
w.objects = [o for o in w.objects if not (o['name'] in ('Sosna', 'Brzoza', 'Drzewo', 'Świerk') and o.get('fp') and _near(o['fp']))]
print('trees removed near buildings', _n0 - len(w.objects))
old_objs = list(w.objects)
w.resize(NW, NW)
for o in w.objects: w.translate(o, DX, DY)
from car_views import add_car_views
add_car_views(w, 'mag/sklep_src/wrak_auta_4.png')   # wrak samochodu: 4 sprite'y, po jednym na widok kamery

def grade_dry(r):  # warm, slightly desaturated like the rest of the street sprites
    g = r.mean(2, keepdims=True); return np.clip(g + (r - g) * 0.85, 0, 255) * np.array([1.0, 0.97, 0.92])

def sprite_of(o):
    c = o['layers'][0]['col']; return c[..., :3].astype(np.float32), (c[..., 3] > 0).astype(np.float32)

occupied = []  # footprints of new things, to keep scatter away
def free(x, y, r):
    if not (6 < x < NW - 6 and 6 < y < NW - 6): return False
    for o in w.objects:
        f = o.get('fp')
        if f and o.get('blocks', True) and f[0] - r < x < f[2] + r and f[1] - r < y < f[3] + r: return False
        b = o.get('bld')
        if b:
            f = b['fp']
            if f[0] - r - 6 < x < f[2] + r + 6 and f[1] - r - 6 < y < f[3] + r + 6: return False
    for (a, b_, c, d) in occupied:
        if a - r < x < c + r and b_ - r < y < d + r: return False
    return True
def reserve(f): occupied.append(f)

ROAD = (DY + 120, DY + 176)          # y-range of the asphalt, it runs across the whole map
EXIT = [NW - 34, (ROAD[0] + ROAD[1]) / 2]
reserve([0, ROAD[0] - 6, NW, ROAD[1] + 6])
reserve([DX + 180, DY + 236, DX + 250, DY + 300])   # player spawn
reserve([EXIT[0] - 20, EXIT[1] - 30, NW, EXIT[1] + 30])
# ---------------- the cave and the scrappers' camp (right side of the map) ----------------
cave = key_bg(MAG + 'jaskinia.png')
o = place_box(w, cave, None, 460, 'Skały z jaskinią', 4, NW - 18, 170, grade=grade_dry,
              mtfun=lambda r, m: np.full(m.shape, 4, np.uint8))
CAVE_FP = o['fp']; reserve([CAVE_FP[0] - 4, CAVE_FP[1], CAVE_FP[2], CAVE_FP[3] + 4])
col = o['layers'][0]['col']; m = col[..., 3] > 0; v = col[..., :3].mean(2)
hh, ww = m.shape; dark = m & (v < 40); dark[:hh // 3] = False; dark[:, ww // 2:] = False
ys, xs = np.nonzero(dark)
msx = xs.mean() + o['x0'] + .5
Y1 = CAVE_FP[3]; x_ = ((msx - w.OX) / 2 + Y1); MOUTH = [round(float(x_), 1), Y1 + 2]
print('cave mouth', MOUTH, 'fp', CAVE_FP)

wire = key_bg(MAG + 'zasieki.png')
wb = comps(wire[1], 3, rowh=2000)
def zasiek(i, X1, Y1, wpx):
    o = place_box(w, wire, wb[i], wpx, 'Zasieki', 8, X1, Y1, mtfun=lambda r, m: np.full(m.shape, 8, np.uint8))
    reserve(o['fp']); return o
mx, my = MOUTH
zasiek(0, mx - 14, my + 24, 70)
zasiek(1, mx + 30, my + 30, 56)
zasiek(2, mx + 40, my + 8, 74)
zasiek(0, mx - 44, my + 10, 66)
zasiek(1, mx - 70, my + 40, 56)

props = key_bg(MAG + 'rekwizyty_pustkowie.png')
pb = comps(props[1], 6, rowh=900)  # burn barrel, boulders, dead tree, tyres, concrete slab, dry bush
burn = place_cyl(w, props, pb[0], 30, 'Beczka z ogniskiem', 8, mx + 4, my + 50, 3.2,
                 mtfun=lambda r, m: np.full(m.shape, 8, np.uint8))
BURN = [mx + 4, my + 50]; reserve([BURN[0] - 6, BURN[1] - 6, BURN[0] + 6, BURN[1] + 6])
crates = w.find('Skrzynie'); barrel = w.find('Beczka'); sand = w.find('Worki z piaskiem')
def put_clone(src, cx, cy):
    o = w.clone(src); f = o['fp']; ocx, ocy = (f[0] + f[2]) / 2, (f[1] + f[3]) / 2
    w.translate(o, cx - ocx, cy - ocy); w.objects.append(o); reserve(o['fp']); return o
put_clone(crates, mx - 34, my + 30); put_clone(crates, mx - 26, my + 40)
put_clone(barrel, mx + 30, my + 52); put_clone(sand, mx + 34, my + 66)

# ---------------- battle site (left side): drone wreck and a robot ----------------
drone = key_bg(MAG + 'wrak_drona.png', 'flood', tol=34)
o = place_box(w, drone, None, 330, 'Wrak drona bojowego', 8, 150, 640,
              mtfun=lambda r, m: np.where((r[..., 1] > r[..., 0] + 8) & (r[..., 1] > r[..., 2] + 8), 10, 8).astype(np.uint8))
DRONE = [(o['fp'][0] + o['fp'][2]) / 2, (o['fp'][1] + o['fp'][3]) / 2]; reserve(o['fp']); print('drone fp', o['fp'])
robot = key_bg(MAG + 'wrak_robota.png', 'flood', tol=34)
o = place_cyl(w, robot, None, 74, 'Wrak robota', 8, o['fp'][2] + 30, o['fp'][1] + 20, 9,
              mtfun=lambda r, m: np.where((r[..., 1] > r[..., 0] + 8) & (r[..., 1] > r[..., 2] + 8), 10, 8).astype(np.uint8))
reserve(o['fp']); print('robot fp', o['fp'])
for (i, cx, cy, h) in [(3, DRONE[0] + 70, DRONE[1] - 40, 34), (4, DRONE[0] + 40, DRONE[1] - 80, 26), (1, DRONE[0] - 10, DRONE[1] - 90, 34)]:
    if free(cx, cy, 8): o = place_cyl(w, props, pb[i], h, ['', 'Głazy', 'Martwe drzewo', 'Opony', 'Płyta betonowa', 'Suchy krzak'][i], [0, 4, 6, 8, 2, 10][i], cx, cy, 7); reserve(o['fp'])

# ---------------- vegetation, rocks, junk ----------------
pines = [o for o in old_objs if o['name'] == 'Sosna']; birches = [o for o in old_objs if o['name'] == 'Brzoza']
bush = [o for o in old_objs if o['name'] == 'Krzak']; grass = [o for o in old_objs if o['name'] == 'Trawa']
def tree(cx, cy, kind, h):
    src = pines[rng.integers(len(pines))] if kind == 'pine' else birches[rng.integers(len(birches))]
    o = place_cyl(w, sprite_of(src), None, h, 'Sosna' if kind == 'pine' else 'Brzoza', 5, cx, cy, 2.2 if kind == 'pine' else 1.6,
                  flip=bool(rng.integers(2)), mtfun=lambda r, m: np.where((r[..., 1] > r[..., 0] - 4) & (r[..., 1] > r[..., 2] + 10), 10, 6).astype(np.uint8))
    o['topple'] = True; return o
def scatter(n, region, fn, r):
    x0, y0, x1, y1 = region; k = 0; tries = 0
    while k < n and tries < 5000:
        tries += 1; x = rng.uniform(x0, x1); y = rng.uniform(y0, y1)
        if not free(x, y, r): continue
        fn(x, y); k += 1
        reserve([x - r * .6, y - r * .6, x + r * .6, y + r * .6])
# forest on the north and west edges, small groves in the wasteland
scatter(24, (8, 8, NW - 140, 110), lambda x, y: tree(x, y, 'pine' if rng.random() < .8 else 'birch', rng.uniform(230, 320)), 16)
scatter(12, (6, 110, 60, NW - 120), lambda x, y: tree(x, y, 'pine' if rng.random() < .6 else 'birch', rng.uniform(200, 300)), 14)
scatter(6, (80, 130, 180, 290), lambda x, y: tree(x, y, 'pine' if rng.random() < .5 else 'birch', rng.uniform(200, 290)), 14)
scatter(5, (500, 420, 660, 520), lambda x, y: tree(x, y, 'birch' if rng.random() < .6 else 'pine', rng.uniform(180, 260)), 14)
def junk(i, h, R):
    def f(x, y):
        name = ['', 'Głazy', 'Martwe drzewo', 'Opony', 'Płyta betonowa', 'Suchy krzak'][i]
        mt = [0, 4, 6, 8, 2, 10][i]
        o = place_cyl(w, props, pb[i], h * rng.uniform(.85, 1.15), name, mt, x, y, R, flip=bool(rng.integers(2)), blocks=i not in (5,))
        if i == 2: o['topple'] = True
    return f
ALL = (10, 10, NW - 10, NW - 10)
scatter(14, ALL, junk(5, 22, 4), 8)
scatter(10, ALL, junk(2, 120, 2), 14)
scatter(12, ALL, junk(1, 30, 6), 10)
scatter(6, ALL, junk(3, 30, 6), 10)
scatter(5, ALL, junk(4, 26, 7), 10)
for g in range(60):
    src = grass[g % len(grass)] if g % 3 else bush[g % len(bush)]
    x, y = rng.uniform(8, NW - 8), rng.uniform(8, NW - 8)
    if DX < x < DX + 300 and DY < y < DY + 300: continue
    if not free(x, y, 4) or ROAD[0] - 4 < y < ROAD[1] + 4: continue
    o = w.clone(src); f = o['fp']; w.translate(o, x - (f[0] + f[2]) / 2, y - (f[1] + f[3]) / 2); w.objects.append(o)
# barrels and crates: small dumps around the wasteland
dumps = 0
for t in range(400):
    if dumps >= 12: break
    x, y = rng.uniform(30, NW - 30), rng.uniform(30, NW - 30)
    if DX - 10 < x < DX + 310 and DY - 10 < y < DY + 310: continue
    if not free(x, y, 16): continue
    put_clone(crates, x, y)
    if free(x + 10, y + 4, 4): put_clone(barrel, x + 10, y + 4)
    if rng.random() < .5 and free(x - 4, y + 12, 4): put_clone(barrel, x - 4, y + 12)
    dumps += 1
_B = [o['bld']['fp'] for o in w.objects if o.get('bld')]
w.objects = [o for o in w.objects if not (o['name'] in ('Sosna', 'Brzoza') and o.get('fp') and _near(o['fp'], 60))]
w.save(OUT)

# ---------------- ground ----------------
BW, BH, OX, OY = w.BW, w.BH, w.OX, w.OY
old = np.asarray(Image.open(SRC + 'ground.png').convert('RGBA')).astype(np.float32)
oBW, oBH, oOX, oOY = (300 + 300) * 2 + 8, 300 + 300 + 2 * 180 + 8, 600, 360
yy, xx = np.mgrid[0:BH, 0:BW]
sxp = xx + 0.5; syp = yy + 0.5
gx = ((sxp - OX) / 2 + (syp - OY)) / 2; gy = ((syp - OY) - (sxp - OX) / 2) / 2
inside = (gx >= 0) & (gy >= 0) & (gx < NW) & (gy < NW)
def vnoise(scale, seed):
    r = np.random.default_rng(seed).random((int(NW / scale) + 3, int(NW / scale) + 3))
    return ndimage.map_coordinates(r, [np.clip(gx / scale, 0, r.shape[0] - 2), np.clip(gy / scale, 0, r.shape[1] - 2)], order=3, mode='nearest')
def sample_old(ox_, oy_):  # old ground at old world coordinates (ground plane)
    sx = np.clip((ox_ - oy_) * 2 + oOX, 0, oBW - 1.001); sy = np.clip(ox_ + oy_ + oOY, 0, oBH - 1.001)
    return np.dstack([ndimage.map_coordinates(old[..., c], [sy, sx], order=1) for c in range(3)])
_zp = MAG + 'tex_src/ziemia.png'   # nowa tekstura ziemi (ChatGPT); jasność dopasowana do dawnej tekstury pustkowia
if os.path.exists(_zp):
    from PIL import ImageFilter
    T = np.asarray(Image.open(_zp).convert('RGB').resize((300, 300), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.4, 110, 2))).astype(np.float32)
    T = (T - T.mean((0, 1))) * 1.15 + np.array([170, 130, 93], np.float32)
else:
    T = np.asarray(Image.open(MAG + 'tekstura_pustkowie.png').convert('RGB').resize((256, 256), Image.LANCZOS)).astype(np.float32)
T = grade_dry(T) * 0.86   # darker and less orange to sit with the street textures
def sampT(T, u, v, size):
    n = T.shape[0]; uu = (u / size * n) % n; vv = (v / size * n) % n
    u0 = np.floor(uu).astype(int) % n; v0 = np.floor(vv).astype(int) % n; fu = (uu - np.floor(uu))[..., None]; fv = (vv - np.floor(vv))[..., None]
    u1 = (u0 + 1) % n; v1 = (v0 + 1) % n
    return T[v0, u0] * (1 - fu) * (1 - fv) + T[v0, u1] * fu * (1 - fv) + T[v1, u0] * (1 - fu) * fv + T[v1, u1] * fu * fv
n1 = vnoise(26, 11); n2 = vnoise(7, 12); n3 = vnoise(60, 13)
T_hp = T - ndimage.gaussian_filter(T, (3, 3, 0), mode='wrap'); T_hp = np.repeat(T_hp.mean(2, keepdims=True), 3, 2)
dirt = (sampT(T, gx, gy, 130) + .45 * sampT(T_hp, gx, gy, 48))  * (0.82 + 0.3 * n1)[..., None]
# grass from the old map (old x 0..30, y 190..300 is plain grass) tiled in world space, mixed in by noise
grs = sample_old(2 + (gx % 26), 262 + (gy % 30))
gw = np.clip((n3 - .45) * 3, 0, 1) * np.clip((n2 - .3) * 2, 0, 1)
col = dirt * (1 - gw[..., None]) + grs * gw[..., None]
# the old block, faded out at its edges with a ragged border
ox_ = gx - DX; oy_ = gy - DY
inner = np.minimum.reduce([ox_, oy_, 300 - ox_, 300 - oy_])
ow = np.clip((inner - 4 + (n2 - .5) * 16) / 18, 0, 1)
oldc = sample_old(np.clip(ox_, 0, 299.9), np.clip(oy_, 0, 299.9))
col = col * (1 - ow[..., None]) + oldc * ow[..., None]
# the road continues to both map edges (old asphalt band re-sampled with a period)
road = (gy >= ROAD[0] - 4) & (gy < ROAD[1] + 4) & ((ox_ < 4) | (ox_ > 296))
per = np.where(ox_ < 4, 30 + (ox_ % 120), 150 + (ox_ % 120))
rc = sample_old(per, gy - DY)
edge_fade = np.clip(np.minimum(gx, NW - gx) / 30 + (n2 - .5) * .8, 0, 1)
rw = road * edge_fade * np.clip(1 - (np.abs(gy - (ROAD[0] + ROAD[1]) / 2) - 28) / 6, 0, 1)
crack = (n2 > .72) & road; rw = rw * np.where(crack, .4, 1)
col = col * (1 - rw[..., None]) + rc * rw[..., None]
# a trodden path from the road to the camp and the cave
px_, py_ = MOUTH
path = np.abs(gx - (px_ + 8 + (gy - py_) * .12)) < 5 + (n2 - .5) * 4
path &= (gy > py_) & (gy < ROAD[0])
col[path] = col[path] * 0.6 + sampT(T, gx[path] * 1.7, gy[path] * 1.7, 50) * 0.42
# the acid zone around the crashed combat drone: burnt, yellowed ground and puddles of acid (the game draws the cloud)
_a = next(o for o in w.objects if o['name'] == 'Wrak drona bojowego')['fp']; _r = next(o for o in w.objects if o['name'] == 'Wrak robota')['fp']
ZC = [((_a[0] + _a[2]) + (_r[0] + _r[2]) / 2) / 3, ((_a[1] + _a[3]) + (_r[1] + _r[3]) / 2) / 3]; ZR = 84
dz = np.hypot(gx - ZC[0], gy - ZC[1]) / ZR
aw = np.clip((1.2 - dz + (n1 - .5) * .35) / .35, 0, 1)
g_ = col.mean(2, keepdims=True); sick = (g_ + (col - g_) * .5) * np.array([1.0, .98, .62]) + np.array([26, 30, 0])
col = col * (1 - aw[..., None]) + sick * aw[..., None]
n4 = vnoise(9, 21)
pud = (n4 > .70) & (dz < .9); rim = (n4 > .66) & (n4 <= .70) & (dz < .92)
col[rim] = col[rim] * .45 + np.array([40, 44, 12]) * .55
col[pud] = np.array([112, 128, 40]) * (0.85 + 0.3 * n2[pud])[..., None] + (n2[pud] > .8)[..., None] * np.array([40, 40, 10])
# ambient darkening near the map edge
ed = np.clip(np.minimum.reduce([gx, gy, NW - gx, NW - gy]) / 25, 0, 1)
col *= (0.78 + 0.22 * ed)[..., None]
col = col + .35 * (col - ndimage.gaussian_filter(col, (.9, .9, 0)))   # wyostrzenie końcowe
out = np.zeros((BH, BW, 4), np.uint8)
out[..., :3] = np.clip(col, 0, 255); out[..., 3] = np.where(inside, 255, 0)
for side in range(1, 14):
    sh = np.zeros_like(inside); sh[side:] = inside[:-side]
    e = sh & ~inside & (out[..., 3] == 0); shade = 70 - side * 2
    out[e, :3] = [shade + 10, shade, shade - 12]; out[e, 3] = 255
out[out[..., 3] == 0] = 0
Image.fromarray(out).save(OUT + 'ground.png', optimize=True)
json.dump(dict(W=NW, off=[DX, DY], mouth=MOUTH, burn=BURN, camp=[BURN[0] + 1, BURN[1] - 8], exit=EXIT, caveFp=CAVE_FP, drone=DRONE), open(OUT + 'ulica_meta.json', 'w'), default=float)
print('ground', BW, BH, 'meta', MOUTH, BURN)

# quick composite preview (painter by depth)
prev = out.astype(np.float32).copy(); zb = np.full((BH, BW), -1e9)
zb[:] = np.where(inside, (np.arange(BH)[:, None] - OY) + 0 * xx, -1e9)
for o in w.objects:
    ly = o['layers'][0]
    if o.get('v') not in (None, 0): continue
    if o['name'] == 'Drzwi': continue
    c = ly['col']; m = c[..., 3] > 0; ys_, xs_ = np.nonzero(m)
    Y = ys_ + o['y0']; X = xs_ + o['x0']; ok = (Y >= 0) & (Y < BH) & (X >= 0) & (X < BW)
    Y, X, a, b = Y[ok], X[ok], ys_[ok], xs_[ok]
    d = ly['dep'][a, b]; win = d > zb[Y, X]
    zb[Y[win], X[win]] = d[win]; prev[Y[win], X[win], :3] = c[a[win], b[win], :3]; prev[Y[win], X[win], 3] = 255
Image.fromarray(np.clip(prev, 0, 255).astype(np.uint8)).convert('RGB').save('/tmp/street_preview.jpg', quality=88)
