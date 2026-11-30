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
w.save(OUT)
shutil.copy(SRC + 'ground.png', OUT + 'ground.png')
