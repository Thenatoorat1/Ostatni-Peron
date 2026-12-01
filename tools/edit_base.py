"""Base layout changes on top of the built base (build_base.py output kept in assets/baza/zrodlo/):
- the metro car goes all the way into the tunnel mouth, the generator stands next to it,
- a sleeping corner on the east side closed off by personal lockers, three bunks inside,
- the gate's energy field is its own layer (switched on and off by the game, never glass),
- a steel landing platform with a step in front of the gate.
Run from the repo root: python3 tools/edit_base.py"""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
from worldkit import *

SRC = 'assets/baza/zrodlo/'; OUT = 'assets/baza/'
if not os.path.exists(SRC + 'world.json'):
    os.makedirs(SRC)
    for f in ('world.json', 'world_color.png', 'world_geo.png', 'world_mat.png', 'ground.png'): shutil.copy(OUT + f, SRC + f)
w = World.load(SRC)
rng = np.random.default_rng(3)

def move_to(o, x0, y0):
    f = o['fp']; w.translate(o, x0 - f[0], y0 - f[1]); return o

# metro car: pushed back so its rear disappears in the tunnel mouth (the arch is painted on the north wall at y=0)
w.translate(w.find('Wagon metra'), 0, -22)
# generator right next to the car, against the north wall on the platform edge
move_to(w.find('Generator'), 70, 3)

# sleeping corner: lockers as partitions, bunks inside
lock = w.find('Szafki'); bunk1 = w.find('Prycza', 0); bunk2 = w.find('Prycza', 1)
move_to(bunk1, 273.9, 158); move_to(bunk2, 273.9, 184)
b3 = w.clone(bunk2); move_to(b3, 273.9, 210); w.objects.append(b3)
def locker(x0, y0, along_x):
    o = w.clone(lock); o['name'] = 'Szafka osobista'
    if along_x:
        w.mirror(o)
    move_to(o, x0, y0); w.objects.append(o); return o
fl = lock['fp']; lw, ld = fl[2] - fl[0], fl[3] - fl[1]       # 6 x 27
for i in range(2): locker(244 + i * ld, 146, True)          # back wall of the corner, doors facing south
for i in range(2): locker(238, 152 + i * ld, False)         # side wall, doors facing east; gap to the south is the way in

# gate: the energy field becomes a separate layer that never breaks
g = w.find('Brama'); ly = g['layers'][0]; mt = ly['mt']; col = ly['col']
glass = (mt == 7) & (col[..., 3] > 0)
lab, n = ndimage.label(glass); sizes = ndimage.sum(glass, lab, range(1, n + 1)); disc = lab == (np.argmax(sizes) + 1)
disc = ndimage.binary_closing(disc, iterations=2) & (col[..., 3] > 0)
c = col[..., :3].astype(int); blueish = (c[..., 2] > c[..., 0] + 25)
disc = disc | (ndimage.binary_dilation(disc, iterations=2) & blueish)
energy = np.zeros_like(col); energy[disc] = col[disc]
col[disc] = 0; mt[glass] = 8
g['layers'].append(dict(col=energy, dep=ly['dep'].copy(), zh=ly['zh'].copy(), mt=np.full(mt.shape, 8, np.uint8)))
g['lflags'] = [{}, {'energy': 1}]
print('energy px', int(disc.sum()))

# walls for the other two sides, used when the camera is turned (the game shows only the two walls at the back).
# Each is the opposite wall moved so that after a half turn it lands where the original was; the station name plates
# and the tunnel arch are painted over with the tiles next to them (they belong to the north wall only).
def opposite(o, name, clean=False):
    c = w.clone(o); c['name'] = name; f = c['fp']; cx, cy = (f[0] + f[2]) / 2, (f[1] + f[3]) / 2
    if clean:
        ly = c['layers'][0]; col = ly['col']; h, ww = col.shape[:2]
        yy, xx = np.mgrid[0:h, 0:ww]; sx = xx + c['x0'] + .5; sy = yy + c['y0'] + .5
        a = (sx - w.OX) / 2; z = (a - (sy - w.OY)) / 2
        face = (col[..., 3] > 0) & (z < 79)
        bad = face & ((((a >= 93) & (a <= 167)) | ((a >= 203) & (a <= 277))) & (z >= 42) & (z <= 56) | ((a >= 4) & (a <= 66) & (z < 60)))
        out = col.copy(); left = bad.copy()
        for s in (34, -34, 68, -68, 102, -102, 136, -136, 170, 204, 238):
            ys, xs = np.nonzero(left)
            if not len(ys): break
            u2 = xs + 2 * s; v2 = ys + s
            ok = (u2 >= 0) & (u2 < ww) & (v2 >= 0) & (v2 < h)
            ok[ok] = face[v2[ok], u2[ok]] & ~bad[v2[ok], u2[ok]]
            out[ys[ok], xs[ok]] = col[v2[ok], u2[ok]]; left[ys[ok], xs[ok]] = False
        ly['col'] = out
    w.translate(c, w.W - 2 * cx, w.D - 2 * cy); w.objects.append(c); return c
opposite(w.find('Ściana stacji'), 'Ściana stacji (płd.)', clean=True)
opposite(w.find('Ściana tunelu'), 'Ściana tunelu (wsch.)')

# landing platform: steel deck with diamond plate on top, hazard stripes on the step edge
def plate(face, a, b, z):
    n = len(a); base = np.array([96, 98, 100], np.float32)
    if face == 't':
        d = ((np.floor(a * 1.2) + np.floor(b * 1.2)) % 2) * 10 + ((np.floor(a * 2.4) + np.floor(b * 2.4)) % 2) * 6
        out = base[None] * 0.95 + d[:, None] - 4
        edge = (b > 223.2) | (b < 214.6) | (a < 12.8) | (a > 53.2)
        out[edge] = out[edge] * 0.7
        rust = rng.random(n) < 0.06; out[rust] = out[rust] * 0.7 + np.array([120, 70, 40]) * 0.3
        return out
    sh = 0.62 if face == 'x' else 0.78
    out = base[None] * sh + (rng.random((n, 1)) - .5) * 8
    return out
def step_paint(face, a, b, z):
    out = plate(face, a, b, z)
    if face == 'y':
        st = ((np.floor((a + z) / 2.2)) % 2) == 0
        out[st] = np.array([190, 150, 40]) * 0.8
    return out
w.box_proc('Podest bramy', 12, 214.2, 54, 224, 3, plate, mat=8, blocks=False)
w.box_proc('Stopień podestu', 12, 224, 54, 229, 1.5, step_paint, mat=8, blocks=False)

# ---- workshop corner: the workbench stands back to back with the radio terminal ----
move_to(w.find('Warsztat'), 174.9, 12.2)
# supplies next to the quartermaster's field table
move_to(w.find('Skrzynie z zaopatrzeniem'), 139.5, 131.0)

# ---- rainwater barrel next to a pillar; a downpipe runs up the pillar to a gutter under the vault ----
move_to(w.find('Filtr wody'), 161.5, 173.5)
def rusty(face, a, b, zz):
    n = len(a); base = np.array([150, 136, 118], np.float32); sh = {'x': .7, 'y': .9, 't': 1.0}[face]
    out = base[None] * sh + (rng.random((n, 1)) - .5) * 10
    rs = rng.random(n) < .18; out[rs] = out[rs] * .6 + np.array([128, 66, 32]) * .4
    band = (np.abs((zz % 14) - 1) < .6) & (face != 't'); out[band] *= .65
    return out
w.box_proc('Rynna', 160.0, 178.4, 162.4, 180.8, 79.0, rusty, mat=8, blocks=False, z0=11.0)
w.box_proc('Rynna (lej)', 160.0, 176.6, 163.6, 182.6, 79.0, rusty, mat=8, blocks=False, z0=74.0)
w.box_proc('Rynna (kolano)', 160.0, 178.6, 166.0, 180.6, 12.6, rusty, mat=8, blocks=False, z0=11.0)

# ---- fuel store next to the generator: a pallet with a rack of jerrycans ----
def pallet(face, a, b, zz):
    n = len(a); base = np.array([116, 88, 58], np.float32); sh = {'x': .6, 'y': .78, 't': 1.0}[face]
    out = base[None] * sh + (rng.random((n, 1)) - .5) * 12
    if face == 't':
        gap = (np.floor(a * 1.4) % 3) == 0; out[gap] *= .45
    return out
def rack(face, a, b, zz):
    n = len(a); out = np.array([70, 74, 70], np.float32)[None] * {'x': .6, 'y': .8, 't': 1.0}[face] + (rng.random((n, 1)) - .5) * 8
    return out
def jerry(col):
    def paint(face, a, b, zz):
        n = len(a); sh = {'x': .62, 'y': .82, 't': 1.0}[face]
        out = np.array(col, np.float32)[None] * sh + (rng.random((n, 1)) - .5) * 10
        if face != 't':
            u = a if face == 'y' else b
            fx = (u % 3.4); xx_ = (np.abs(fx - zz * .5 % 3.4) < .35) | (np.abs(fx - (3.4 - zz * .5 % 3.4)) < .35)
            out[xx_ & (zz < 4.2)] *= .72
        else:
            cap = (a % 3.4 > 2.2) & (b % 1.8 > .9); out[cap] = np.array([40, 40, 40])
        sc = rng.random(n) < .1; out[sc] = out[sc] * .6 + np.array([90, 70, 50]) * .4
        return out
    return paint
X0, Y0 = 97.5, 3.5
w.box_proc('Składzik paliwa', X0, Y0, X0 + 14.5, Y0 + 12.5, 1.4, pallet, mat=6, blocks=True)
w.box_proc('Regał składziku', X0, Y0, X0 + 14.5, Y0 + 1.0, 13.0, rack, mat=8, blocks=False, z0=1.4)
cols = [[150, 36, 28], [128, 34, 26], [96, 104, 52], [150, 36, 28], [140, 40, 30], [96, 104, 52]]
k = 0
for row, (yy0, zz0) in enumerate(((Y0 + 1.2, 1.4), (Y0 + 1.2, 7.2))):
    for i in range(4):
        x0 = X0 + .6 + i * 3.5
        if row == 1 and i == 3: continue
        w.box_proc('Kanister (składzik)', x0, yy0, x0 + 3.3, yy0 + 1.9, zz0 + 4.8, jerry(cols[k % 6]), mat=8, blocks=False, z0=zz0); k += 1
w.box_proc('Półka składziku', X0, Y0, X0 + 14.5, Y0 + 3.6, 7.2, rack, mat=8, blocks=False, z0=6.4)
for i in range(3):
    x0 = X0 + 1.0 + i * 4.3
    w.box_proc('Kanister (składzik)', x0, Y0 + 5.5, x0 + 3.3, Y0 + 7.4, 6.2, jerry(cols[(k + i) % 6]), mat=8, blocks=False, z0=1.4)

# ---- the radio desk seen from behind (Magnific repaint, mag/baza_tyl/terminal_tyl.png): shown when the camera turns
# so the desk's back faces us (rotations 2 and 3); the front stays for rotations 0 and 1. A flat billboard through the
# desk's centre carries the depth.
def back_of(name, src, show_front, show_back, scale_fix=1.0):
    fo = w.find(name); fl = fo['layers'][0]
    im = Image.open(src).convert('RGB').transpose(Image.FLIP_LEFT_RIGHT); a = np.asarray(im).astype(int)
    bgm = (a.min(2) > 225) | ((a[..., 0] > 200) & (a[..., 2] > 200) & (a[..., 1] < 90))
    lab, _ = ndimage.label(bgm); edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    al = ~np.isin(lab, list(edge)) & ~((a[..., 0] > 150) & (a[..., 2] > 150) & (a[..., 1] < 110)); ys, xs = np.nonzero(al)
    crop = Image.fromarray(np.dstack([a, al * 255]).astype(np.uint8)).crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    m0 = fl['col'][..., 3] > 0; ys0, xs0 = np.nonzero(m0); bw = (xs0.max() - xs0.min() + 1) * scale_fix
    k = bw / crop.width; crop = crop.resize((max(1, int(round(crop.width * k))), max(1, int(round(crop.height * k)))), Image.LANCZOS)
    c = np.asarray(crop).astype(np.float32); c[..., :3] *= .62; c[..., 3] = np.where(c[..., 3] > 110, 255, 0)
    H_, W_ = c.shape[:2]; x0 = int(fo['x0'] + xs0.min()); y0 = int(fo['y0'] + ys0.max() + 1 - H_)
    f = fo['fp']; cx, cy = (f[0] + f[2]) / 2, (f[1] + f[3]) / 2
    yy, xx = np.mgrid[0:H_, 0:W_]; sy = yy + y0 + .5
    z = np.clip((cx + cy + w.OY - sy) / 2, 0, 200); dep = cx + cy + 3 * z
    o = dict(name=name + ' (tył)', mat=8, ex=False, x0=x0, y0=y0, w=W_, h=H_, thick=5, fp=list(f), blocks=False, topple=False,
             c=list(fo['c']), rotShow=show_back,
             layers=[dict(col=c.astype(np.uint8), dep=dep, zh=z, mt=np.full((H_, W_), 8, np.uint8))])
    fo['rotShow'] = show_front; w.objects.append(o)
back_of('Terminal radiowy', 'mag/baza_tyl/terminal_tyl.png', [0, 1], [2, 3])

# ---- walls at odd camera turns: the engine mirrors every sprite on a turn, which would put the tunnel arch at the
# wrong end and the station names backwards. Each wall gets a twin with its texture reversed along the wall; the
# twin is shown on turns 1 and 3 (where the mirror flips it back the right way), the original on turns 0 and 2.
def wall_twin(o):
    t = w.clone(o); t['name'] = o['name'] + ' (odwr.)'; f = o['fp']; along_x = (f[2] - f[0]) > (f[3] - f[1])
    for ly in t['layers']:
        col = ly['col']; src = col.copy(); h_, w_ = col.shape[:2]; yy, xx = np.mgrid[0:h_, 0:w_]
        sx = xx + o['x0'] + .5; z = ly['zh']; s_ = ly['dep'] - z; df = (sx - w.OX) / 2
        X = (s_ + df) / 2; Y = (s_ - df) / 2
        if along_x: X = f[0] + f[2] - X
        else: Y = f[1] + f[3] - Y
        u = np.round((X - Y) * 2 + w.OX - .5 - o['x0']).astype(int); v = np.round(X + Y - 2 * z + w.OY - .5 - o['y0']).astype(int)
        ok = (col[..., 3] > 0) & (u >= 0) & (u < w_) & (v >= 0) & (v < h_)
        ok[ok] = src[v[ok], u[ok], 3] > 0
        col[ok] = src[v[ok], u[ok]]
    o['rotShow'] = [0, 2]; t['rotShow'] = [1, 3]; w.objects.append(t)
for nm in ('Ściana stacji', 'Ściana tunelu', 'Ściana stacji (płd.)', 'Ściana tunelu (wsch.)'):
    wall_twin(w.find(nm))

# ---- the track bed is 3 units below the platform: everything standing on it goes down with it ----
BED = [0, 0, 62, 300, -3.0]
def zshift(o, dz):
    o['y0'] = int(o['y0'] - 2 * dz)
    for ly in o['layers']:
        ly['dep'] = ly['dep'] + dz; ly['zh'] = ly['zh'] + dz
for nm in ('Wagon metra', 'Brama', 'Podest bramy', 'Stopień podestu'):
    zshift(w.find(nm), BED[4])

# ---- tunnel portal: the car comes out of a dark concrete mouth instead of being cut off by the wall ----
car = w.find('Wagon metra'); LY = 14.0
ly = car['layers'][0]; col = ly['col']; h_, w_ = col.shape[:2]
yy, xx = np.mgrid[0:h_, 0:w_]; sx = xx + car['x0'] + .5
d = ly['dep']; z = ly['zh']; wy = ((d - z) - (sx - w.OX) / 2) / 2
cut = (col[..., 3] > 0) & (wy < LY)
col[cut] = 0
top = float(z[(col[..., 3] > 0)].max()); HT = top + 7
print('car top after cut', top)
X0, X1 = 10.0, 58.0; OP0, OP1 = 15.0, 53.0
def portal(face, a, b, zz):
    n = len(a); base = np.array([118, 114, 106], np.float32)
    noise = (rng.random((n, 1)) - .5) * 14
    if face == 't':
        out = base[None] * .72 + noise; return out
    if face == 'y':   # front: concrete frame around a black opening
        inside = (a > OP0) & (a < OP1) & (zz < HT - 6)
        out = base[None] * .85 + noise
        seam = ((np.floor(zz / 9) % 2) == 0) & ~inside; out[seam] *= .93
        edge = ((np.abs(a - OP0) < 1.2) | (np.abs(a - OP1) < 1.2) | (np.abs(zz - (HT - 6)) < 1.2)) & ~inside
        out[edge] *= .7
        dk = np.clip((zz + 3) / (HT - 3), 0, 1)
        out[inside] = np.array([14, 13, 12])[None] * (0.8 + 0.6 * dk[inside, None])
        return out
    out = base[None] * .62 + noise                      # side
    st = (np.abs(zz - (HT - 6)) < 1.0); out[st] *= .75
    return out
w.box_proc('Portal tunelu', X0, 0, X1, LY, HT, portal, mat=2, blocks=True, z0=-3.0)
w.save(OUT)
import json
j = json.load(open(OUT + 'world.json')); j['bed'] = BED; json.dump(j, open(OUT + 'world.json', 'w'), separators=(',', ':'))
# ground: the strip next to the platform edge is now real track bed in shadow, not a painted drop
G = np.asarray(Image.open(SRC + 'ground.png').convert('RGBA')).copy()
gy_, gx_ = np.mgrid[0:G.shape[0], 0:G.shape[1]]
u = ((gx_ + .5 - w.OX) / 2 + (gy_ + .5 - w.OY)) / 2
band = (u >= 56) & (u < 62) & (G[..., 3] > 0)
k = np.clip((u - 56) / 6, 0, 1)
G[band, :3] = (G[band, :3] * 0.35 + np.array([74, 68, 60]) * 0.65 * (1 - .4 * k[band])[..., None]).astype(np.uint8)
Image.fromarray(G).save(OUT + 'ground.png', optimize=True)
