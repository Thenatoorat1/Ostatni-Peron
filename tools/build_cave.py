"""Cave map 'Głębia' for Ostatni Peron: writes assets/jaskinia/cave.png (floor height + material + flags per cell) and cave.json
(boxes, lights, enemies, containers, story points). 1 cell = 1 unit = ~9 cm.  Axes as in the engine: +x right-down, +y left-down, camera sees from +x+y.
cave.png: R,G = (floor height+8)*64 ; B = material | 32 open | 64 pit."""
import json, math, numpy as np
from PIL import Image
from scipy import ndimage
N = 256
rng = np.random.default_rng(7)
Y, X = np.mgrid[0:N, 0:N].astype(np.float64)

def fbm(scale, seed, o=3):
    r = np.random.default_rng(seed); out = np.zeros((N, N)); a = 1.0; tot = 0
    for i in range(o):
        s = max(2, int(N / scale * (2 ** i))); g = r.random((s + 2, s + 2))
        z = ndimage.zoom(g, N / s, order=3)[:N, :N]
        out += a * z; tot += a; a *= .5
    out /= tot
    return (out - out.mean()) / (out.std() + 1e-9)
n1, n2, n3 = fbm(14, 1), fbm(30, 2), fbm(6, 3)

open_ = np.zeros((N, N), bool); pit = np.zeros((N, N), bool)
fh = np.full((N, N), np.nan); mat = np.full((N, N), 1, np.uint8); prio = np.zeros((N, N), int)
flat = np.zeros((N, N), bool)
def put(mask, z, m=None, p=1, isflat=False):
    sel = mask & (prio <= p)
    open_[sel] = True; fh[sel] = z(X[sel], Y[sel]) if callable(z) else z; prio[sel] = p
    if m is not None: mat[sel] = m
    if isflat: flat[sel] = True
def blob(cx, cy, rx, ry, wob=.22):
    d = np.hypot((X - cx) / rx, (Y - cy) / ry)
    return d + wob * (n1 * .6 + n3 * .25) < 1
def path(pts, w, zs, wob=.18):
    """corridor along a polyline, floor height interpolated along its length; returns mask and height function"""
    P = np.array(pts, float); seg = np.hypot(*(P[1:] - P[:-1]).T); L = np.concatenate([[0], np.cumsum(seg)])
    best = np.full((N, N), 1e9); tt = np.zeros((N, N))
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]; d = b - a; l2 = (d ** 2).sum()
        t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / l2, 0, 1)
        dist = np.hypot(X - (a[0] + t * d[0]), Y - (a[1] + t * d[1]))
        upd = dist < best; best[upd] = dist[upd]; tt[upd] = L[i] + t[upd] * seg[i]
    mask = best + (n1 * .5 + n3 * .25) * w * wob * 1.1 < w / 2
    zz = np.interp(tt, L * (1 if len(zs) == len(P) else 1), np.interp(np.arange(len(P)), np.linspace(0, len(P) - 1, len(zs)), zs) if len(zs) != len(P) else zs) if False else None
    zs = np.array(zs, float)
    zf = np.interp(tt, L, np.interp(np.arange(len(P)), np.linspace(0, len(P) - 1, len(zs)), zs))
    return mask, zf

boxes, lights, enemies, conts, objs = [], [], [], [], []
def L(x, y, z, col, rad, kind='glow', fl=0): lights.append(dict(x=x, y=y, z=z, col=col, rad=rad, kind=kind, fl=fl))
def box(x0, y0, x1, y1, z0, z1, m, solid=True, **k): boxes.append(dict(x0=x0, y0=y0, x1=x1, y1=y1, z0=z0, z1=z1, m=m, solid=solid, **k))

# ---------------- the layout ----------------
ZA = 72
# 1 entrance hall (the mouth is the north-west corner, daylight comes in from there)
put(blob(30, 30, 22, 18), ZA, 1, 2, True)
m, zf = path([(30, 30), (62, 36), (92, 48)], 15, [ZA, 66, 62]); put(m, lambda x, y: zf[(y.astype(int), x.astype(int))], 2, 1)
# 2 fungus hall
put(blob(100, 54, 30, 25), 62, 9, 3, True)
# 3 winding passage with rubble
m, zf = path([(106, 66), (124, 84), (118, 100), (136, 114), (150, 124)], 17, [62, 58, 56, 52, 50], .1); put(m, lambda x, y: zf[(y.astype(int), x.astype(int))], 1, 1)
# 4 miners' camp
put(blob(160, 130, 16, 13), 49, 2, 3, True)
# 5 ramp down into the great cavern (north rim)
m, zf = path([(150, 136), (132, 150), (118, 160)], 13, [49, 46, 44]); put(m, lambda x, y: zf[(y.astype(int), x.astype(int))], 1, 1)
# 6 great cavern: rim ledge, acid lake, catwalk
put(blob(104, 192, 56, 44, .15), 44, 2, 3, True)
lake = blob(106, 194, 33, 26, .12); pit |= lake; open_ |= lake; fh[lake] = 22; mat[lake] = 4; prio[lake] = 4
# lower ledge (west) towards Bury's chamber
m, zf = path([(70, 196), (46, 206), (34, 214)], 14, [41, 39, 38]); put(m, lambda x, y: zf[(y.astype(int), x.astype(int))], 1, 5)
put(blob(30, 218, 17, 14), 38, 9, 5, True)
# catwalk across the lake (x runs along it, north-west to south-east)
cw = np.zeros((N, N), bool)
ang = math.atan2(1, 1)
u = (X - 84) * math.cos(.82) + (Y - 168) * math.sin(.82); v = -(X - 84) * math.sin(.82) + (Y - 168) * math.cos(.82)
cw = (np.abs(v) < 4.6) & (u > -4) & (u < 78)
put(cw & ~(np.hypot(X - 20, Y - 20) < 1), 44, 8, 8)
pit &= ~cw
# 7 east exit from the cavern into the service tunnel
m, zf = path([(150, 214), (172, 214), (200, 208), (214, 196)], 16, [44, 40, 32, 26]); put(m, lambda x, y: zf[(y.astype(int), x.astype(int))], 6, 6)
# 8 bunker 'Głębia': lobby, server room, reactor hall (concrete floors, lower)
put((X > 196) & (X < 236) & (Y > 150) & (Y < 192), 24, 6, 9, True)        # lobby
put((X > 205) & (X < 232) & (Y > 100) & (Y < 153), 24, 6, 9, True)         # hall north: server room
m, zf = path([(228, 184), (244, 194), (244, 224), (242, 236)], 11, [24, 20, 10, 6]); put(m, lambda x, y: zf[(y.astype(int), x.astype(int))], 6, 9)
put((X > 190) & (X < 248) & (Y > 226) & (Y < 252), 6, 6, 9, True)           # reactor hall

# smooth heights (keep halls flat), add small unevenness
h = np.where(open_ & ~np.isnan(fh), fh, 0.0); msk = (open_ & ~pit).astype(float)
hs = ndimage.gaussian_filter(h * msk, 2.2) / np.maximum(ndimage.gaussian_filter(msk, 2.2), 1e-3)
fh2 = np.where(flat, h, hs); fh2 = np.where(open_, fh2, 0)
fh2 = np.where(open_ & ~pit & (mat != 6) & (mat != 8), fh2 + n3 * .22 + n1 * .25, fh2)
fh2 = np.where(pit, 22 + n3 * .5, fh2)
# rubble: boulder piles in the passage and cavern (non-walkable rock islands)
def rock(cx, cy, r):
    d = np.hypot(X - cx, Y - cy) + n3 * 1.6; return d < r
rub = np.zeros((N, N), bool)
for cx, cy, r in [(123, 83, 3.0), (113, 96, 3.0), (128, 106, 3.0), (126, 90, 2.6), (144, 119, 2.8), (96, 48, 3.2), (112, 60, 3), (84, 60, 3), (104, 66, 2.8), (146, 202, 3), (160, 218, 3.5),
                  (74, 186, 3.3), (80, 205, 3), (126, 150, 3.2), (136, 156, 3)]:
    rub |= rock(cx, cy, r)
open_ &= ~(rub & ~cw)
# material patches
mat = np.where(open_ & (mat == 1) & (n2 > .5), 2, mat)
mat = np.where(open_ & (mat == 2) & (n1 < -.8), 1, mat)
shore = ndimage.binary_dilation(pit, iterations=5) & open_ & ~pit
mat = np.where(shore & (mat != 8) & (mat != 6), 9, mat)
pud = open_ & ~pit & (fbm(9, 11) > 1.35) & (mat != 6) & (mat != 8); mat = np.where(pud, 3, mat)
fh2 = np.where(pud, fh2 - .35, fh2)
# ---------------- set pieces ----------------
def fz(x, y): return float(fh2[int(y), int(x)])
# the mouth
objs.append(dict(kind='cexit', x=15, y=17, z=ZA))
L(13, 14, ZA + 14, [255, 235, 190], 120, 'sun')
# fungus hall lights
for x, y in [(86, 40), (112, 44), (96, 66), (118, 62), (78, 58)]: L(x, y, 63 + 4, [90, 255, 170], 46, 'fungus', 1)
# miners' camp
for (x0, y0, x1, y1, m_, hh) in [(168, 120, 174, 126, 'crate', 7), (170, 134, 176, 139, 'crate', 6), (160, 140, 166, 144, 'crate', 5)]:
    box(x0, y0, x1, y1, fz(x0, y0), fz(x0, y0) + hh, m_)
L(160, 131, 53, [255, 160, 80], 70, 'fire', 1); box(158, 129, 162, 133, fz(158, 129), fz(158, 129) + 2.5, 'fire')
conts.append(dict(name='Skrzynia górnicza', x=170, y=127, w=6, h=4, loot=['tools', 'military'], n=3, fixed='c1'))
conts.append(dict(name='Zapasy górników', x=162, y=139, w=6, h=4, loot=['kitchen', 'med'], n=3, fixed='c2'))
# great cavern lights: acid glow, rim lamps
for x, y in [(100, 190), (118, 196), (92, 204), (110, 178), (126, 206)]: L(x, y, 26, [120, 255, 90], 70, 'acid', 1)
for x, y in [(64, 172), (96, 150), (140, 178)]: L(x, y, 49, [255, 190, 120], 52, 'lamp', 1)
# Bury's chamber
objs.append(dict(kind='bury', x=30, y=219, z=fz(30, 219)))
L(26, 214, 41, [255, 170, 90], 48, 'fire', 1); L(34, 224, 41, [90, 255, 170], 34, 'fungus', 1)
conts.append(dict(name='Obóz Burego', x=22, y=222, w=7, h=5, loot=['personal', 'tools'], n=3, fixed='c3'))
# service tunnel: concrete walls both sides are provided by the rock, add pipes and lamps
for x, y in [(160, 214), (184, 212), (204, 202)]: L(x, y, 44, [255, 120, 80], 50, 'lamp_bad', 1)
# bunker: lobby door (keycard) at the end of the tunnel
objs.append(dict(kind='cdoor', x=214, y=190, z=24))
box(209, 189, 219, 192, 24, 40, 'door', solid=True, tag='door')
# lobby: desks, lockers, ruined walls (front walls low, back walls high)
box(196, 150, 212, 152, 24, 40, 'conc'); box(226, 150, 236, 152, 24, 40, 'conc'); box(196, 150, 198, 192, 24, 40, 'conc'); box(234, 150, 236, 176, 24, 34, 'conc')
box(196, 190, 209, 192, 24, 30, 'conc'); box(219, 190, 236, 192, 24, 27, 'conc')
box(206, 156, 224, 160, 24, 30, 'desk'); box(200, 170, 205, 176, 24, 31, 'locker'); box(200, 178, 205, 184, 24, 31, 'locker')
conts.append(dict(name='Szafka ochrony', x=202, y=173, w=3, h=6, loot=['military', 'med'], n=3, fixed='c4'))
conts.append(dict(name='Biurko recepcji', x=215, y=158, w=14, h=4, loot=['tools', 'personal'], n=3, fixed='c5'))
objs.append(dict(kind='cterm', x=228, y=160, z=24))
box(226, 156, 232, 162, 24, 33, 'console')
L(214, 170, 36, [255, 60, 50], 60, 'alarm', 1); L(230, 184, 34, [110, 190, 255], 46, 'screen', 1)
# server room (north)
for k in range(4):
    box(209, 104 + k * 10, 213, 110 + k * 10, 22, 36, 'server'); box(226, 104 + k * 10, 230, 110 + k * 10, 22, 36, 'server')
for k in range(3): L(220, 108 + k * 12, 30, [90, 210, 255], 40, 'screen', 1)
conts.append(dict(name='Rack z modułami', x=219, y=118, w=5, h=5, loot=['military'], n=2, fixed='c6', extra=[['target_mod', 1], ['energy_cell', 4]]))
# connect lobby north to server room: removing the wall part
box(205, 98, 232, 100, 22, 36, 'conc'); box(203, 100, 205, 150, 22, 36, 'conc'); box(232, 100, 234, 150, 22, 33, 'conc')
# reactor hall
box(190, 226, 192, 252, 6, 34, 'conc'); box(246, 234, 248, 252, 6, 14, 'conc'); box(190, 250, 248, 252, 6, 12, 'conc')
box(190, 226, 236, 228, 6, 30, 'conc')
box(214, 236, 226, 246, 6, 20, 'reactor', solid=True)
L(220, 241, 24, [90, 255, 255], 110, 'reactor', 1); L(204, 232, 20, [255, 70, 60], 50, 'alarm', 1); L(234, 246, 20, [255, 70, 60], 50, 'alarm', 1)
conts.append(dict(name='Skrzynia „Głębia”', x=196, y=246, w=6, h=4, loot=['military'], n=3, fixed='c7', extra=[['drone_core', 1], ['servos', 1], ['energy_cell', 6], ['ammo_762', 30]]))
conts.append(dict(name='Sejf kierownika', x=242, y=232, w=4, h=4, loot=['safe'], n=2, fixed='c8', extra=[['ogniwo_zapas', 1]]))
# crates/barrels sprinkled in the cavern and service tunnel
for (x, y, w_, h_) in [(76, 176, 5, 5), (150, 184, 5, 4), (176, 213, 4, 4)]:
    box(x, y, x + w_, y + h_, fz(x, y), fz(x, y) + 5, 'crate')
# catwalk rails
def rail(side):
    for t in np.linspace(0, 74, 25):
        cx = 84 + math.cos(.82) * t - math.sin(.82) * side * 4.4; cy = 168 + math.sin(.82) * t + math.cos(.82) * side * 4.4
        box(cx - .7, cy - .7, cx + .7, cy + .7, 44, 48.5, 'rail', solid=False, post=True)
rail(1); rail(-1)

# ---------------- decor: crystals, mushrooms, bones, barrels ----------------
rr = np.random.default_rng(21)
dist_rock = ndimage.distance_transform_edt(open_ & ~pit)
free = open_ & ~pit & (mat != 8)
for b in boxes:
    if b['solid']: free[int(b['y0']) - 3:int(np.ceil(b['y1'])) + 3, int(b['x0']) - 3:int(np.ceil(b['x1'])) + 3] = False
def spots(mask, n, mind=6):
    ys, xs = np.nonzero(mask); out = []
    for i in rr.permutation(len(xs)):
        x, y = xs[i] + .5, ys[i] + .5
        if all(math.hypot(x - a, y - b_) > mind for a, b_ in out): out.append((x, y))
        if len(out) >= n: break
    return out
edge = free & (dist_rock > 1.5) & (dist_rock < 4) & (X < 160)
for k, (x, y) in enumerate(spots(edge, 80, 6)):
    hh = rr.uniform(3, 7); z = fz(x, y)
    box(x - .8, y - .8, x + .8, y + .8, z - .5, z + hh, 'crystal', solid=False)
    if k % 3 == 0: L(x, y, z + hh * .6, [110, 200, 255] if k % 2 else [190, 120, 255], 36, 'fungus', 1)
for k, (x, y) in enumerate(spots(free & (mat == 9), 90, 3.5)):
    hh = rr.uniform(1.6, 4); z = fz(x, y)
    box(x - .7, y - .7, x + .7, y + .7, z - .4, z + hh, 'shroom', solid=False)
    if k % 6 == 0: L(x, y, z + hh, [90, 255, 190], 26, 'fungus', 1)
for (x, y) in [(150, 134), (156, 118), (164, 143), (172, 131), (160, 214), (180, 206), (196, 202), (208, 160), (226, 172), (204, 236), (238, 244)]:
    xi, yi = int(x), int(y)
    if free[yi, xi]:
        z = fz(x, y); box(x - 1.6, y - 1.6, x + 1.6, y + 1.6, z, z + 5.2, 'barrel', solid=True)
for (x, y) in [(158, 140), (36, 224), (26, 228), (150, 212), (120, 180), (208, 176), (214, 244), (200, 232)]:
    z = fz(x, y); box(x - 1.4, y - .6, x + 1.4, y + .6, z, z + 1.2, 'bones', solid=False)
z = fz(24, 224); box(20, 224, 28, 227, z, z + 1.6, 'bag', solid=False)

# ---------------- enemies ----------------
E = lambda t, x, y, **k: enemies.append(dict(t=t, x=x, y=y, **k))
E('pajak', 96, 54); E('pajak', 108, 44); E('pajak', 84, 62)
E('zdroid', 126, 96); E('zdroid', 138, 112)
E('cpies', 158, 132); E('cpies', 168, 138)
E('cpies', 96, 150); E('cpies', 70, 190)
E('zdroid', 160, 214); E('zdroid', 186, 212)
E('zdroid', 210, 170); E('zdroid', 222, 120); E('zdroid', 216, 134)
E('strazn', 220, 246)
E('pajak', 30, 214)
for (x, y) in [(70, 40), (120, 76), (132, 108), (150, 126), (170, 150), (60, 170), (90, 120), (196, 202), (176, 218)]: E('szczur', x, y)
for (x, y) in [(120, 150), (84, 200), (150, 200), (190, 210), (210, 180)]: E('zuk', x, y)
E('zdroid', 70, 56); E('cpies', 52, 40); E('zdroid', 126, 128); E('pajak', 140, 190)

# ---------------- scale the whole layout up (rooms/corridors bigger relative to characters) ----------------
SC = 2.6; N0 = N; N = int(round(N0 * SC)); SC = N / N0
def up(a, order=1): return ndimage.zoom(a.astype(np.float64), SC, order=order)[:N, :N]
nn = ndimage.distance_transform_edt(~(open_ | pit), return_indices=True)[1]
fh2f = fh2[nn[0], nn[1]]
fh2 = up(fh2f)
open_ = ndimage.gaussian_filter(up(open_.astype(float)), 1.2) > .5
pit = ndimage.gaussian_filter(up(pit.astype(float)), 1.2) > .5
pit &= open_
mat = up(mat, 0).astype(np.uint8)
Y, X = np.mgrid[0:N, 0:N].astype(np.float64)
def sc_dim(a0, a1):
    c = (a0 + a1) / 2 * SC; d = a1 - a0
    d2 = d * SC if d > 4.5 else d
    return c - d2 / 2, c + d2 / 2
for b in boxes:
    b['x0'], b['x1'] = sc_dim(b['x0'], b['x1']); b['y0'], b['y1'] = sc_dim(b['y0'], b['y1'])
for l in lights: l['x'] *= SC; l['y'] *= SC; l['rad'] = l['rad'] * (1 + .45 * (SC - 1))
for d in enemies + objs + conts: d['x'] *= SC; d['y'] *= SC
ZSPAWN = [26 * SC, 24 * SC]
# --- furniture & walls: tall, bigger than a person (a person is ~20 units tall)
HT = dict(server=34, locker=30, console=17, desk=12, crate=13, barrel=13, reactor=44, door=52, rail=9, crystal=None, shroom=None)
for b in boxes:
    h = b['z1'] - b['z0']; m = b['m']
    if m == 'conc' and h >= 6: b['z1'] = b['z0'] + 54
    elif m in HT and HT[m]: b['z1'] = b['z0'] + HT[m]
    elif m in ('crystal', 'shroom'): b['z1'] = b['z0'] + h * 2.3
    if m == 'server':   # fatter racks: you can hide behind them
        for a0, a1 in (('x0', 'x1'), ('y0', 'y1')):
            c = (b[a0] + b[a1]) / 2; d = max(b[a1] - b[a0], 8) * 1.15; b[a0], b[a1] = c - d / 2, c + d / 2
    if m in ('crystal', 'shroom'):
        for a0, a1 in (('x0', 'x1'), ('y0', 'y1')):
            c = (b[a0] + b[a1]) / 2; d = (b[a1] - b[a0]) * 2; b[a0], b[a1] = c - d / 2, c + d / 2
# --- boulders (rock islands) and pebbles, like the old Fallout caves
rb = np.random.default_rng(5)
dr = ndimage.distance_transform_edt(open_ & ~pit)
keep = np.ones((N, N), bool)
for b in boxes:
    if b['solid']: keep[max(0, int(b['y0']) - 14):int(b['y1']) + 14, max(0, int(b['x0']) - 14):int(b['x1']) + 14] = False
for d in enemies + objs + conts: keep[max(0, int(d['y']) - 12):int(d['y']) + 12, max(0, int(d['x']) - 12):int(d['x']) + 12] = False
keep[:int(60*SC), :int(60*SC)] = False
cand = open_ & ~pit & keep & (mat != 8)
ys, xs = np.nonzero(cand); placed = []
for i in rb.permutation(len(xs)):
    x, y = xs[i], ys[i]; r = rb.uniform(2.6, 7.5)
    if dr[y, x] < r + 11: continue
    if any(math.hypot(x - a, y - b_) < r + r2 + 16 for a, b_, r2 in placed): continue
    placed.append((x, y, r))
    if len(placed) >= 70: break
boul = np.zeros((N, N), bool)
for x, y, r in placed:
    dk = np.hypot((X - x) / 1.0, (Y - y) / 1.15) < r
    open_[dk] = False; boul |= dk
# pebbles: small bumps on the floor
fl_ok = open_ & ~pit & (mat != 8)
for _ in range(int(N * N * .0035)):
    x, y = rb.integers(3, N - 3, 2)
    if not fl_ok[y, x]: continue
    r = rb.uniform(.9, 2.3); hgt = rb.uniform(.5, 1.5)
    sl = (slice(y - 3, y + 4), slice(x - 3, x + 4)); gy, gx = np.mgrid[-3:4, -3:4]
    fh2[sl] += np.where(fl_ok[sl], hgt * np.exp(-(gx ** 2 + gy ** 2) / (r * r)), 0)
print('boulders', len(placed), 'N', N)
def fz(x, y): return float(fh2[int(y), int(x)])

# ---------------- snap to walkable ground ----------------
walk0 = open_ & ~pit
for b in boxes:
    if b['solid']: walk0[int(b['y0']) - 1:int(np.ceil(b['y1'])) + 1, int(b['x0']) - 1:int(np.ceil(b['x1'])) + 1] = False
ero = ndimage.binary_erosion(walk0, iterations=2)
idx = ndimage.distance_transform_edt(~ero, return_indices=True)[1]
def snap(d):
    x, y = int(d['x']), int(d['y']); d['x'], d['y'] = float(idx[1][y, x]) + .5, float(idx[0][y, x]) + .5
for d in enemies + objs: 
    if d.get('kind') not in ('cdoor',): snap(d)
for d in conts:
    d['_x'], d['_y'] = d['x'], d['y']
# ---------------- write ----------------
H = np.where(open_ | pit, fh2, 0.0)
fill = ndimage.distance_transform_edt(~(open_ | pit), return_indices=True)[1]
Hx = H[fill[0], fill[1]]; Mx = mat[fill[0], fill[1]]
code = np.clip(np.round((Hx + 8) * 64), 0, 65535).astype(np.int64)
img = np.zeros((N, N, 4), np.uint8); img[..., 0] = code >> 8 & 255; img[..., 1] = code & 255
img[..., 2] = Mx | (open_.astype(np.uint8) * 32) | (pit.astype(np.uint8) * 64) | (boul.astype(np.uint8) * 128); img[..., 3] = 255
Image.fromarray(img, 'RGBA').save('/home/claude/ostatni-peron/assets/jaskinia/cave.png', optimize=True)
json.dump(dict(N=N, boxes=boxes, lights=lights, enemies=enemies, conts=conts, objs=objs, spawn=[ZSPAWN[0], ZSPAWN[1], ZA]), open('/home/claude/ostatni-peron/assets/jaskinia/cave.json', 'w'), separators=(',', ':'))
# --- debug: connectivity + preview
walk = open_ & ~pit
for b in boxes:
    if b['solid']: walk[int(b['y0']):int(np.ceil(b['y1'])), int(b['x0']):int(np.ceil(b['x1']))] = False
lab, nl = ndimage.label(walk)
def lb(x, y): return lab[int(y * SC), int(x * SC)]
print('components', nl, 'sizes', sorted(np.bincount(lab.ravel())[1:], reverse=True)[:6])
for nm, (x, y) in dict(spawn=(26, 24), fungus=(100, 54), camp=(160, 130), bury=(30, 219), tunnel=(184, 212), lobby=(216, 170), server=(220, 130), reactor=(200, 240), catwalkN=(90, 172), catwalkS=(138, 214)).items():
    print(nm, lb(x, y), 'open' if open_[int(y*SC), int(x*SC)] else 'ROCK')
vis = np.zeros((N, N, 3), np.uint8); vis[open_] = (90, 80, 60); vis[pit] = (60, 140, 40); vis[~open_] = (25, 25, 30)
for b in boxes: vis[int(b['y0']):int(np.ceil(b['y1'])), int(b['x0']):int(np.ceil(b['x1']))] = (160, 60, 60)
for e in enemies: vis[int(e['y']) - 1:int(e['y']) + 2, int(e['x']) - 1:int(e['x']) + 2] = (255, 255, 0)
Image.fromarray(vis).resize((768, 768), Image.NEAREST).save('/tmp/claude-0/-home-claude/1914e3c7-fbd2-5dfd-98f7-eb7c8a2b963c/scratchpad/cave_plan.png')
for nm, pts in dict(passage=[(112,70),(128,84),(118,100),(136,114),(150,124)], ramp=[(150,136),(132,150),(118,160)], bunker=[(228,184),(244,194),(244,224),(242,236),(222,240)], tun=[(150,214),(172,214),(200,208),(214,196)]).items():
    print(nm, [(p, lb(*p)) for p in pts])
