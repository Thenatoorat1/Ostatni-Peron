"""Edit a built world (world.json + atlases) without the original Magnific sources.
Engine projection: sx=(x-y)*2+OX, sy=x+y-2z+OY ; depth=x+y+z (sprite pixels store x0+y0+3t) ; 10 units = 1 m.
Used by expand_street.py (bigger street map) and edit_base.py (base layout)."""
import json, math, copy
import numpy as np
from PIL import Image
from scipy import ndimage


class World:
    def __init__(self, W, D, H=180):
        self.W, self.D, self.H = W, D, H
        self.objects = []

    # derived screen constants
    @property
    def BW(self): return (self.W + self.D) * 2 + 8
    @property
    def BH(self): return (self.W + self.D) + 2 * self.H + 8
    @property
    def OX(self): return 2 * self.D
    @property
    def OY(self): return 2 * self.H

    @staticmethod
    def load(d):
        j = json.load(open(d + 'world.json'))
        w = World(j['W'], j['D'], j['H'])
        C = np.asarray(Image.open(d + 'world_color.png').convert('RGBA'))
        G = np.asarray(Image.open(d + 'world_geo.png').convert('RGB')).astype(np.int64)
        M = np.asarray(Image.open(d + 'world_mat.png').convert('RGB'))[..., 0]
        for m in j['objects']:
            o = {k: v for k, v in m.items() if k not in ('layers',)}
            o['layers'] = []
            for t in m['layers']:
                x, y, ww, hh = j['rects'][t]
                c = C[y:y + hh, x:x + ww].copy(); g = G[y:y + hh, x:x + ww]
                dep = ((g[..., 0] << 8) | g[..., 1]) / 16.0; zh = g[..., 2].astype(np.float64)
                o['layers'].append(dict(col=c, dep=dep, zh=zh, mt=M[y:y + hh, x:x + ww].copy()))
            w.objects.append(o)
        return w

    def save(self, d, AW=2048):
        tiles, meta = [], []
        for o in self.objects:
            L = []
            for ly in o['layers']:
                c = ly['col']; m = c[..., 3] > 0
                g = np.zeros(c.shape[:2] + (3,), np.uint8)
                d16 = np.clip(np.round(ly['dep'] * 16), 0, 65535).astype(np.int64)
                g[..., 0] = d16 >> 8; g[..., 1] = d16 & 255; g[..., 2] = np.clip(np.round(ly['zh']), 0, 255)
                g[~m] = 0
                cc = c.copy(); cc[~m] = 0
                tiles.append((cc, g, np.where(m, ly['mt'], 0).astype(np.uint8))); L.append(len(tiles) - 1)
            mm = {k: v for k, v in o.items() if k != 'layers'}
            mm['layers'] = L
            meta.append(mm)
        x = y = rowh = 0; pos = {}
        for i in sorted(range(len(tiles)), key=lambda i: -tiles[i][0].shape[0]):
            hgt, wid = tiles[i][0].shape[:2]
            if x + wid > AW: x = 0; y += rowh + 1; rowh = 0
            pos[i] = (x, y); x += wid + 1; rowh = max(rowh, hgt)
        AH = y + rowh + 1
        CA = np.zeros((AH, AW, 4), np.uint8); GA = np.zeros((AH, AW, 3), np.uint8); MA = np.zeros((AH, AW), np.uint8)
        for i, (c, g, mm) in enumerate(tiles):
            px_, py_ = pos[i]; hgt, wid = c.shape[:2]
            CA[py_:py_ + hgt, px_:px_ + wid] = c; GA[py_:py_ + hgt, px_:px_ + wid] = g; MA[py_:py_ + hgt, px_:px_ + wid] = mm
        Image.fromarray(CA).save(d + 'world_color.png', optimize=True)
        Image.fromarray(GA).save(d + 'world_geo.png', optimize=True)
        Image.fromarray(MA, 'L').convert('RGB').save(d + 'world_mat.png', optimize=True)
        rects = [[pos[i][0], pos[i][1], tiles[i][0].shape[1], tiles[i][0].shape[0]] for i in range(len(tiles))]
        def cv(v):
            if isinstance(v, (np.floating,)): return round(float(v), 2)
            if isinstance(v, (np.integer,)): return int(v)
            return str(v)
        json.dump(dict(W=self.W, D=self.D, H=self.H, objects=meta, rects=rects), open(d + 'world.json', 'w'), separators=(',', ':'), default=cv)
        print('saved', d, 'objects', len(meta), 'atlas', AW, AH)

    # ---------- transforms ----------
    def resize(self, W, D):
        """change map size; objects keep world coordinates (only OX moves)"""
        dOX = 2 * D - self.OX
        for o in self.objects: o['x0'] += dOX
        self.W, self.D = W, D

    @staticmethod
    def _shift_rect(r, dx, dy): return [r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy]

    def translate(self, o, dx, dy):
        o['x0'] += int(round(2 * (dx - dy))); o['y0'] += int(round(dx + dy))
        for ly in o['layers']: ly['dep'] = ly['dep'] + (dx + dy)
        if o.get('fp'): o['fp'] = self._shift_rect(o['fp'], dx, dy)
        if o.get('c'): o['c'] = [o['c'][0] + dx, o['c'][1] + dy, o['c'][2]]
        if o.get('light'): o['light'] = [o['light'][0] + dx, o['light'][1] + dy, o['light'][2]]
        b = o.get('bld')
        if b:
            b['fp'] = self._shift_rect(b['fp'], dx, dy)
            for dd in b.get('doors') or []: dd['rect'] = self._shift_rect(dd['rect'], dx, dy)
            s = b.get('stairs')
            if s:
                s['rect'] = self._shift_rect(s['rect'], dx, dy)
                s['low'] = [s['low'][0] + dx, s['low'][1] + dy]; s['high'] = [s['high'][0] + dx, s['high'][1] + dy]
            for hh in b.get('holes') or []: hh['rect'] = self._shift_rect(hh['rect'], dx, dy)
            for p in b.get('props') or []: p['rect'] = self._shift_rect(p['rect'], dx, dy)
        return o

    def mirror(self, o):
        """swap world x<->y (reflection): the picture flips left-right, depth stays (x+y is symmetric)"""
        w = o['w']
        o['x0'] = 2 * self.OX - o['x0'] - w
        for ly in o['layers']:
            for k in ('col', 'dep', 'zh', 'mt'): ly[k] = ly[k][:, ::-1].copy()
        if o.get('fp'): f = o['fp']; o['fp'] = [f[1], f[0], f[3], f[2]]
        if o.get('c'): c = o['c']; o['c'] = [c[1], c[0], c[2]]
        return o

    def clone(self, o): return copy.deepcopy(o)

    def find(self, name, i=0): return [o for o in self.objects if o['name'] == name][i]

    # ---------- new sprite objects ----------
    def add_object(self, name, mat, rgb, mask, shape, ex=False, thick=5, blocks=True, mt=None, extra_layers=()):
        """shape: ('box', X1, Y1, Wd, Dd, Htop|None) front corner + size, or ('cyl', CX, CY, R)"""
        OX, OY = self.OX, self.OY
        h, w = mask.shape
        ys, xs = np.nonzero(mask)
        by = ys.max(); bx = int(np.round(xs[ys >= by - 1].mean()))
        if shape[0] == 'box':
            _, X1, Y1, Wd, Dd, Ht = shape
            fsx = (X1 - Y1) * 2 + OX; fsy = X1 + Y1 + OY
            px0 = fsx - bx; py0 = fsy - by
        else:
            _, CX, CY, R = shape
            fsx = (CX - CY) * 2 + OX; fsy = CX + CY + OY + math.sqrt(2) * R
            px0 = fsx - bx; py0 = round(fsy - by)
        px0 = int(round(px0)); py0 = int(round(py0))
        yy, xx = np.mgrid[0:h, 0:w]
        sx = xx + px0 + 0.5; sy = yy + py0 + 0.5
        x0r = ((sx - OX) / 2 + (sy - OY)) / 2; y0r = ((sy - OY) - (sx - OX) / 2) / 2
        if shape[0] == 'box':
            t = np.minimum(X1 - x0r, Y1 - y0r)
            if Ht: t = np.minimum(t, Ht)
            fp = [X1 - Wd, Y1 - Dd, X1, Y1]
        else:
            ax_ = x0r - CX; ay_ = y0r - CY
            Bq = 2 * (ax_ + ay_); Cq = ax_ ** 2 + ay_ ** 2 - R ** 2
            disc = Bq * Bq - 8 * Cq
            t = np.where(disc > 0, (-Bq + np.sqrt(np.maximum(disc, 0))) / 4, -(ax_ + ay_) / 2)
            fp = [CX - R, CY - R, CX + R, CY + R]
        t = np.maximum(t, 0)
        dep = x0r + y0r + 3 * t
        col = np.zeros((h, w, 4), np.uint8); col[..., :3] = np.clip(rgb, 0, 255); col[..., 3] = np.where(mask, 255, 0)
        if mt is None: mt = np.full((h, w), mat, np.uint8)
        layers = [dict(col=col, dep=dep, zh=t.astype(np.float64), mt=mt)]
        for el in extra_layers:  # (col rgba, mt) sharing the geometry
            layers.append(dict(col=el[0], dep=dep.copy(), zh=t.astype(np.float64), mt=el[1]))
        m = mask
        dd = dep[m].mean(); zz = t[m].mean(); sxm = xs.mean() + px0
        df = (sxm - OX) / 2; ss = dd - zz
        o = dict(name=name, mat=mat, ex=ex, x0=px0, y0=py0, w=w, h=h, layers=layers, thick=thick,
                 fp=[round(v, 1) for v in fp], blocks=blocks, topple=False, c=[round((ss + df) / 2, 1), round((ss - df) / 2, 1), round(zz, 1)])
        self.objects.append(o)
        return o

    def box_proc(self, name, x0, y0, x1, y1, Ht, paint, mat=8, blocks=True, z0=0.0):
        """procedural box painted by paint(face, a, b, z)->rgb ; face 'x' (x=x1), 'y' (y=y1), 't' top"""
        OX, OY = self.OX, self.OY
        cs = [((x - y) * 2 + OX, x + y - 2 * z + OY) for x in (x0, x1) for y in (y0, y1) for z in (z0, Ht)]
        sx0 = int(math.floor(min(c[0] for c in cs))) - 1; sx1 = int(math.ceil(max(c[0] for c in cs))) + 1
        sy0 = int(math.floor(min(c[1] for c in cs))) - 1; sy1 = int(math.ceil(max(c[1] for c in cs))) + 1
        yy, xx = np.mgrid[sy0:sy1, sx0:sx1]
        sx = xx + .5; sy = yy + .5
        x0r = ((sx - OX) / 2 + (sy - OY)) / 2; y0r = ((sy - OY) - (sx - OX) / 2) / 2
        tx = x1 - x0r; ty = y1 - y0r; t = np.minimum(np.minimum(tx, ty), Ht)
        px = x0r + t; py = y0r + t; pz = t
        eps = .02
        m = (t >= z0) & (px >= x0 - eps) & (px <= x1 + eps) & (py >= y0 - eps) & (py <= y1 + eps)
        face = np.where(t == Ht, 't', np.where(tx <= ty, 'x', 'y'))
        rgb = np.zeros(m.shape + (3,), np.float32)
        for f, (a, b) in (('x', (py, pz)), ('y', (px, pz)), ('t', (px, py))):
            sel = m & (face == f)
            if sel.any(): rgb[sel] = paint(f, a[sel], b[sel], pz[sel])
        dep = x0r + y0r + 3 * t
        ys, xs = np.nonzero(m); y_0, y_1, x_0, x_1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sl = (slice(y_0, y_1), slice(x_0, x_1))
        col = np.zeros(m.shape + (4,), np.uint8); col[..., :3] = np.clip(rgb, 0, 255); col[..., 3] = np.where(m, 255, 0)
        mm = m[sl]
        o = dict(name=name, mat=mat, ex=False, x0=int(sx0 + x_0), y0=int(sy0 + y_0), w=int(x_1 - x_0), h=int(y_1 - y_0),
                 layers=[dict(col=col[sl], dep=dep[sl], zh=t[sl].astype(np.float64), mt=np.full(mm.shape, mat, np.uint8))],
                 thick=6, fp=[x0, y0, x1, y1], blocks=blocks, topple=False, c=[(x0 + x1) / 2, (y0 + y1) / 2, Ht / 2])
        self.objects.append(o)
        return o


# ---------- image helpers ----------
def key_bg(path, kind='magenta', tol=40):
    """returns rgb float, alpha 0..1. kind: magenta | flood (solid colour flood-filled from the border)"""
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    if kind == 'magenta':
        R, G, B = a[..., 0], a[..., 1], a[..., 2]
        m = np.minimum(R, B) - G
        alpha = 1 - np.clip((m - 55) / 50, 0, 1)
        alpha[(G > 140)] = 1
        sp = np.clip(m - 10, 0, None) * (1 - alpha * 0.6)
        a[..., 0] -= sp * 0.55; a[..., 2] -= sp * 0.55
        a = np.clip(a, 0, 255)
    else:
        bgc = np.median(np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)]), 0)
        near = np.abs(a - bgc).sum(2) < tol
        lab, _ = ndimage.label(near)
        edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))); edge.discard(0)
        sizes = ndimage.sum(near, lab, range(1, lab.max() + 1))
        big = set((np.nonzero(sizes > 2500)[0] + 1).tolist())   # enclosed holes of background colour (between wings etc.)
        bgm = np.isin(lab, list(edge | big))
        alpha = (~bgm).astype(np.float32)
        alpha = ndimage.binary_opening(alpha > .5, iterations=1).astype(np.float32)
    lab, n = ndimage.label(alpha > 0.5)
    if n:
        sizes = ndimage.sum(np.ones_like(alpha), lab, range(1, n + 1))
        keep = np.zeros(n + 1, bool); keep[1:] = sizes > 400
        alpha = alpha * keep[lab]
    return a, alpha


def comps(alpha, k, minarea=4000, rowh=500):
    lab, n = ndimage.label(ndimage.binary_dilation(alpha > 0.5, iterations=6))
    sl = ndimage.find_objects(lab)
    boxes = [(s[0].start, s[0].stop, s[1].start, s[1].stop) for s in sl]
    boxes = [b for b in boxes if (b[1] - b[0]) * (b[3] - b[2]) > minarea]
    boxes.sort(key=lambda b: ((b[0] + b[1]) // 2 // rowh, (b[2] + b[3]) // 2))
    assert len(boxes) >= k, len(boxes)
    return boxes[:k]


def crop_scale(rgb, alpha, box, scale):
    y0, y1, x0, x1 = box
    r = rgb[y0:y1, x0:x1]; al = alpha[y0:y1, x0:x1]
    pre = np.dstack([r * al[..., None], al * 255]).astype(np.float32)
    h, w = al.shape; nw, nh = max(2, round(w * scale)), max(2, round(h * scale))
    chans = [np.asarray(Image.fromarray(pre[..., c]).resize((nw, nh), Image.LANCZOS)) for c in range(4)]
    A = np.clip(chans[3] / 255, 0, 1)
    rgbs = np.dstack([np.clip(chans[c] / np.maximum(A, 1e-3), 0, 255) for c in range(3)])
    mask = A > 0.5
    lab, n = ndimage.label(mask)
    if n > 1:
        sizes = ndimage.sum(mask, lab, range(1, n + 1))
        keepl = np.zeros(n + 1, bool); keepl[1:] = sizes >= max(6, sizes.max() * 0.02)
        mask = keepl[lab]
    ys, xs = np.nonzero(mask)
    yy0, yy1, xx0, xx1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return rgbs[yy0:yy1, xx0:xx1], mask[yy0:yy1, xx0:xx1]


def sharpen(rgb, amt=0.35):
    bl = ndimage.gaussian_filter(rgb, sigma=(0.8, 0.8, 0))
    rgb = np.clip(rgb + (rgb - bl) * amt, 0, 255)
    s = np.clip(np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1] - 4, 0, None)
    rgb[..., 0] -= s; rgb[..., 2] -= s
    return rgb


def box_from_silhouette(mask):
    """front corner column and the two footprint half-widths (in px) of an isometric picture"""
    h, w = mask.shape; ys, xs = np.nonzero(mask)
    by = ys.max(); bx = xs[ys >= by - 1].mean()
    low = ys > ys.min() + (by - ys.min()) * 0.62
    lx = xs[low].min(); rx = xs[low].max()
    return (bx - lx) / 2, (rx - bx) / 2


def place_box(world, src, box, target_w, name, mat, X1, Y1, flatroof=False, mtfun=None, blocks=True, ex=False, Ht=None, grade=None):
    """target_w: screen width of the cropped picture in px"""
    rgb, al = src
    if box is None:
        ys, xs = np.nonzero(al > .5); box = (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1)
    r, m = crop_scale(rgb, al, box, target_w / (box[3] - box[2]))
    r = sharpen(r)
    if grade: r = grade(r)
    Wd, Dd = box_from_silhouette(m)
    mt = mtfun(r, m) if mtfun else None
    o = world.add_object(name, mat, r, m, ('box', X1, Y1, Wd, Dd, Ht), blocks=blocks, ex=ex, mt=mt)
    print(f'{name}: footprint {Wd:.0f}x{Dd:.0f} at ({X1},{Y1}) img {m.shape[1]}x{m.shape[0]}')
    return o


def place_cyl(world, src, box, target_h, name, mat, CX, CY, R, mtfun=None, blocks=True, ex=False, grade=None, flip=False):
    rgb, al = src
    if box is None:
        ys, xs = np.nonzero(al > .5); box = (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1)
    r, m = crop_scale(rgb, al, box, target_h / (box[1] - box[0]))
    r = sharpen(r)
    if flip: r = r[:, ::-1].copy(); m = m[:, ::-1].copy()
    if grade: r = grade(r)
    mt = mtfun(r, m) if mtfun else None
    return world.add_object(name, mat, r, m, ('cyl', CX, CY, R), blocks=blocks, ex=ex, mt=mt)
