"""The first base: an abandoned metro station platform under 'Ostatni Peron'.
Reuses the street builder's helpers (projection, object placement, atlas packing) and writes real/assets/baza/.
Layout (world units, 10/m): tracks along y on the west strip, tunnel mouth in the north wall above them,
the platform with the camp east of the tracks. Easy to extend: add props in the PROPS list."""
import os
from PIL import ImageDraw, ImageFont
src = open('build_world.py').read()
exec(src[:src.index('# ---------------- layout ----------------')])
OUT = 'real/assets/baza/'; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(11)

# ---------------- textures (2x2 sheet) ----------------
TX = np.asarray(Image.open('mag8/tekstury_stacja.png').convert('RGB')).astype(np.float32)
q = TX.shape[0] // 2
def quad(i, px):
    y, x = divmod(i, 2); c = TX[y * q + 14:(y + 1) * q - 14, x * q + 14:(x + 1) * q - 14]
    return np.asarray(Image.fromarray(c.astype(np.uint8)).resize((px, px), Image.LANCZOS)).astype(np.float32)
T_TILE, T_GRAN, T_GRAV, T_CONC = quad(0, 220), quad(1, 160), quad(2, 160), quad(3, 220)
def sampT(T, u, v, size):
    n = T.shape[0]; uu = (u / size * n) % n; vv = (v / size * n) % n
    u0 = np.floor(uu).astype(int) % n; v0 = np.floor(vv).astype(int) % n; fu = (uu - np.floor(uu))[..., None]; fv = (vv - np.floor(vv))[..., None]
    u1 = (u0 + 1) % n; v1 = (v0 + 1) % n
    return T[v0, u0] * (1 - fu) * (1 - fv) + T[v0, u1] * fu * (1 - fv) + T[v1, u0] * (1 - fu) * fv + T[v1, u1] * fu * fv

# station name plate
def plate_img(text, w=600, h=90):
    im = Image.new('RGB', (w, h), (28, 52, 96)); d = ImageDraw.Draw(im)
    d.rectangle([3, 3, w - 4, h - 4], outline=(210, 214, 220), width=4)
    try: f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 50)
    except Exception: f = ImageFont.load_default()
    tw = d.textlength(text, font=f); d.text(((w - tw) / 2, 14), text, fill=(232, 234, 236), font=f)
    a = np.asarray(im).astype(np.float32)
    a *= (0.75 + 0.25 * rng.random((h, w, 1)))  # grime
    return a
PLATE = plate_img('OSTATNI PERON')

# ---------------- procedural walls and pillars (boxes painted with the textures) ----------------
def box_obj(name, x0, y0, x1, y1, Ht, paint, mat=2, blocks=True):
    """paint(face, a, b, z) -> rgb array ; face 'x' (east face x=x1, coords y,z), 'y' (south face y=y1, coords x,z), 't' top"""
    X1, Y1 = x1, y1
    cs = [((x - y) * 2 + OX, x + y - 2 * z + OY) for x in (x0, x1) for y in (y0, y1) for z in (0, Ht)]
    sx0 = int(math.floor(min(c[0] for c in cs))) - 1; sx1 = int(math.ceil(max(c[0] for c in cs))) + 1
    sy0 = int(math.floor(min(c[1] for c in cs))) - 1; sy1 = int(math.ceil(max(c[1] for c in cs))) + 1
    yy, xx = np.mgrid[sy0:sy1, sx0:sx1]
    sx = xx + .5; sy = yy + .5
    x0r = ((sx - OX) / 2 + (sy - OY)) / 2; y0r = ((sy - OY) - (sx - OX) / 2) / 2
    tx = X1 - x0r; ty = Y1 - y0r; t = np.minimum(np.minimum(tx, ty), Ht)
    px = x0r + t; py = y0r + t; pz = t
    eps = .02
    m = (t >= 0) & (px >= x0 - eps) & (px <= x1 + eps) & (py >= y0 - eps) & (py <= y1 + eps)
    face = np.where(t == Ht, 't', np.where(tx <= ty, 'x', 'y'))
    rgb = np.zeros(m.shape + (3,), np.float32)
    for f, (a, b) in (('x', (py, pz)), ('y', (px, pz)), ('t', (px, py))):
        sel = m & (face == f)
        if sel.any(): rgb[sel] = paint(f, a[sel], b[sel], pz[sel])
    dep = x0r + y0r + 3 * t; zh = t
    ys, xs = np.nonzero(m); y_0, y_1, x_0, x_1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    sl = (slice(y_0, y_1), slice(x_0, x_1))
    mt = np.full(m.shape, mat, np.uint8)
    objects.append(dict(name=name, mat=mat, ex=False, x0=int(sx0 + x_0), y0=int(sy0 + y_0), w=int(x_1 - x_0), h=int(y_1 - y_0),
                        layers=[(rgb[sl], m[sl], dep[sl], zh[sl], mt[sl])], thick=6, shape=('box', X1, Y1, x1 - x0, y1 - y0, Ht), blocks=blocks))

WALL_H = 80
def tiled_wall(face, a, b, z, plates=(), tunnel=None):
    col = sampT(T_TILE, a, z, 34)
    # dark skirting and grime towards the floor, soot towards the top
    col *= (0.62 + 0.38 * np.clip(z / 10, 0, 1))[:, None]
    col *= (1 - 0.35 * np.clip((z - 55) / 25, 0, 1))[:, None]
    col[z < 4] = col[z < 4] * 0.45 + np.array([40, 36, 32]) * 0.55
    for (p0, p1) in plates:
        s = (a >= p0) & (a <= p1) & (z >= 44) & (z <= 54)
        if s.any():
            u = ((a[s] - p0) / (p1 - p0) * (PLATE.shape[1] - 1)).astype(int); v = ((54 - z[s]) / 10 * (PLATE.shape[0] - 1)).astype(int)
            col[s] = PLATE[v, u] * 0.85
    if tunnel:
        c0, c1, top = tunnel; cx = (c0 + c1) / 2; r = (c1 - c0) / 2
        arch = (a > c0) & (a < c1) & ((z < top - r) | (((a - cx) / r) ** 2 + ((z - (top - r)) / r) ** 2 < 1))
        dk = 0.05 + 0.10 * np.clip(z / top, 0, 1)
        col[arch] = np.array([30, 30, 34]) * dk[arch, None] * 4
        rim = (a > c0 - 3) & (a < c1 + 3) & ~arch & ((z < top - r + 3) & (np.abs(a - cx) > r - .5) | (((a - cx) / (r + 3)) ** 2 + ((z - (top - r)) / (r + 3)) ** 2 < 1))
        col[rim] = sampT(T_CONC, a[rim], z[rim], 50) * 0.8
    return col
def top_dark(face, a, b, z): return sampT(T_CONC, a, b, 60) * 0.35

def north_wall(face, a, b, z):
    if face == 't': return top_dark(face, a, b, z)
    if face == 'x': return sampT(T_CONC, a, z, 60) * 0.7
    return tiled_wall(face, a, b, z, plates=((95, 165), (205, 275)), tunnel=(10, 60, 56))
def west_wall(face, a, b, z):
    if face == 't': return top_dark(face, a, b, z)
    if face == 'y': return sampT(T_CONC, a, z, 60) * 0.7
    # over the tracks the wall is raw tunnel concrete, along the platform it is tiled
    c = sampT(T_CONC, a, z, 60) * (0.55 + 0.45 * np.clip(z / 12, 0, 1))[:, None]
    return c
box_obj('Ściana stacji', 0, -6, 300, 0.01, WALL_H, north_wall)
box_obj('Ściana tunelu', -6, 0, 0.01, 300, WALL_H, west_wall)

def pillar_paint(face, a, b, z):
    if face == 't': return top_dark(face, a, b, z)
    col = sampT(T_TILE, a * 3.1, z, 34) * (0.6 + 0.4 * np.clip(z / 10, 0, 1))[:, None]
    col *= (1 - 0.35 * np.clip((z - 55) / 25, 0, 1))[:, None]
    if face == 'x': col *= 0.78
    return col
for py in (95, 175, 255):
    box_obj('Filar', 150, py, 160, py + 10, WALL_H, pillar_paint, mat=9)

# ---------------- floor: tracks in the west strip, granite platform ----------------
yy, xx = np.mgrid[0:BH, 0:BW]
sxp = xx + 0.5; syp = yy + 0.5
gx = ((sxp - OX) / 2 + (syp - OY)) / 2; gy = ((syp - OY) - (sxp - OX) / 2) / 2
inside = (gx >= 0) & (gy >= 0) & (gx < W) & (gy < D)
def vnoise(scale, seed):
    r = np.random.default_rng(seed).random((int(W / scale) + 3, int(D / scale) + 3))
    return ndimage.map_coordinates(r, [np.clip(gx / scale, 0, r.shape[0] - 2), np.clip(gy / scale, 0, r.shape[1] - 2)], order=3, mode='nearest')
n1 = vnoise(20, 3); n2 = vnoise(7, 4)
TRK0, TRK1, EDGE = 6, 62, 68
col = sampT(T_GRAN, gx, gy, 48) * (0.85 + 0.25 * n1)[..., None]
trk = gx < TRK0 + (TRK1 - TRK0)
grav = sampT(T_GRAV, gx, gy, 40) * (0.75 + 0.3 * n2)[..., None]
col[trk] = grav[trk]
# sleepers and rails along y
sl = trk & (gx > 14) & (gx < 54) & ((gy % 7) < 2.6)
col[sl] = col[sl] * 0.3 + np.array([62, 46, 34]) * 0.7 * (0.8 + 0.3 * n2[sl])[..., None]
for rx in (26, 41):
    r_ = trk & (np.abs(gx - rx) < 0.9)
    col[r_] = np.array([118, 112, 104]) * (0.85 + 0.3 * n2[r_])[..., None]
    r2 = trk & (np.abs(gx - rx - 1.3) < 0.45); col[r2] = col[r2] * 0.45
# the drop from the platform: dark band on the track side, a worn yellow safety line on the edge
drop = (gx >= TRK1 - 3) & (gx < TRK1); col[drop] *= 0.35
edge = (gx >= TRK1) & (gx < EDGE); col[edge] = np.array([150, 146, 140]) * (0.8 + 0.25 * n2[edge])[..., None]
yl = (gx >= TRK1 + 1) & (gx < TRK1 + 3) & (n2 > .25); col[yl] = col[yl] * 0.35 + np.array([200, 170, 50]) * 0.65
# ambient occlusion along the walls, dirt and puddles
ao = np.clip(np.minimum(gx, gy) / 18, 0, 1); col *= (0.55 + 0.45 * ao)[..., None]
dirt = (n1 > .62) & ~trk; col[dirt] *= 0.82
pud = (n2 > .8) & (n1 > .45) & ~trk; col[pud] = col[pud] * 0.55 + np.array([40, 48, 56]) * 0.45
out = np.zeros((BH, BW, 4), np.uint8)
out[..., :3] = np.clip(col, 0, 255); out[..., 3] = np.where(inside, 255, 0)
for side in range(1, 14):
    sh = np.zeros_like(inside); sh[side:] = inside[:-side]
    e = sh & ~inside & (out[..., 3] == 0); shade = 52 - side * 2
    out[e, :3] = [shade + 6, shade + 4, shade]; out[e, 3] = 255
out[out[..., 3] == 0] = 0
Image.fromarray(out).save(OUT + 'ground.png', optimize=True)

# ---------------- props from the 4x4 sheet ----------------
SH = key_magenta('mag8/rekwizyty_baza.png')
C = SH[1].shape[0] // 4
def cell(i, kill_pink=False):
    r, c = divmod(i, 4); a = SH[1].copy(); keep = np.zeros_like(a); keep[r * C:(r + 1) * C, c * C:(c + 1) * C] = 1; a *= keep
    rgb = SH[0]
    if kill_pink:
        R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]; a = a * ~((R > 140) & (B > 100) & (G < R - 50))
    ys, xs = np.nonzero(a > .5); return (rgb, a), (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1)
def place(i, name, mat, X1, Y1, wtot, kill_pink=False, blocks=True):
    src_, box = cell(i, kill_pink); w = box[3] - box[2]
    return place_box_img(src_, box, 2 * wtot / w, name, mat, X1, Y1, blocks=blocks)
def place_c(i, name, mat, CX, CY, R, hpx, kill_pink=False, blocks=True):
    src_, box = cell(i, kill_pink); place_cyl_img(src_, box, hpx / (box[1] - box[0]), name, mat, CX, CY, R, blocks=blocks)
PROPS = [  # sheet cell, name, material, front corner x, y, width (Wd+Dd units)
    (13, 'Wagon metra', 8, 50, 62, 82),
    (0, 'Brama', 8, 56, 214, 62),
    (2, 'Generator', 8, 272, 40, 40),
    (3, 'Terminal radiowy', 8, 200, 34, 38),
    (4, 'Warsztat', 8, 112, 40, 34),
    (6, 'Szafki', 8, 250, 30, 34),
    (5, 'Prycza', 6, 296, 140, 34),
    (5, 'Prycza', 6, 296, 196, 34),
    (8, 'Skrzynie z zaopatrzeniem', 6, 206, 282, 36),
    (14, 'Stół polowy', 8, 138, 150, 26),
    (15, 'Worki z piaskiem', 11, 96, 118, 34),
    (11, 'Zasypane schody', 2, 298, 298, 56),
]
for (i, n, m, X1, Y1, wt) in PROPS: place(i, n, m, X1, Y1, wt)
place_c(9, 'Filtr wody', 8, 92, 248, 6, 46)
for (cx, cy) in [(80, 60), (210, 120), (250, 250), (120, 220)]:
    place_c(7, 'Lampa robocza', 8, cx, cy, 2, 58, kill_pink=True, blocks=False)

# ---------------- pack (same as the street) ----------------
pk = src[src.index('# ---------------- pack objects ----------------'):]
pk = pk.replace("    return mt\ntiles = []", '''    if name == 'Lampa robocza': mt[:] = 8; mt[((v > .75) & (sat < .55)) | ((r > 215) & (g > 170))] = 7
    elif name == 'Brama': mt[:] = 8; mt[(b > r + 40) & (v > .5)] = 7
    elif name == 'Terminal radiowy': mt[:] = 8; mt[(b > r + 25) & (v > .45)] = 7
    elif name in ('Generator', 'Szafki', 'Wagon metra', 'Filtr wody', 'Stół polowy', 'Warsztat'): mt[:] = 8
    elif name == 'Prycza': mt[:] = 8
    return mt
tiles = []''')
pk = pk.replace("Image.fromarray(np.clip(prev, 0, 255).astype(np.uint8)).save('world_preview.png')", "Image.fromarray(np.clip(prev, 0, 255).astype(np.uint8)).save('base_preview.png')")
exec(pk)
