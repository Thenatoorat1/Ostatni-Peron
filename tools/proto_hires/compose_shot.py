# kompozyt: strzał gracza (odrzut, błysk, dym) + headshot zombie. Wejście: renderowane klatki z tools/render_mon.py (HR_RECOIL / HR_HEAD / HR_LEAN)
import math, random, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
random.seed(7)
BASE = Image.open('/tmp/proto_v4.png').convert('RGBA')
CLEAN = Image.open('/tmp/proto_k3.png').convert('RGBA')   # scena bez postaci
SC = .74
def ld(p): return Image.open(p).convert('RGBA')
def tint(im):
    r, g, b, a = im.split(); r = r.point(lambda v: int(v * .92)); g = g.point(lambda v: int(v * .88)); b = b.point(lambda v: int(v * .86)); return Image.merge('RGBA', (r, g, b, a))
def sc(im): return tint(im).resize((int(im.width * SC), int(im.height * SC)), Image.LANCZOS)
P = {k: sc(ld(f'/tmp/{d}/prev_idle_7.png')) for k, d in [('p0', 'p0'), ('p1', 'p1'), ('p2', 'p2')]}
Z = {k: sc(ld(f'/tmp/{d}/prev_idle_5.png')) for k, d in [('z0', 'zi'), ('z1', 'za'), ('z2', 'zb')]}
bb = lambda im: im.getchannel('A').getbbox()
pb = bb(P['p0']); zb = bb(Z['z0'])
DX, DY = -12, -45; G = 272 + DY
PO = (312 + DX - pb[0], 271 + DY - pb[3]); ZO = (440 + DX - zb[0], 272 + DY - zb[3])      # początek sprite'a w scenie
# koniec lufy PRZED odrzutem: skrajnie prawy nieprzezroczysty piksel p0
a = np.array(P['p0'].getchannel('A')) > 40
xs = np.where(a.any(0))[0].max(); ys = np.where(a[:, xs - 3:xs + 1].any(1))[0].mean()
MUZ = (PO[0] + xs + 2, PO[1] + ys)
# głowa zombie (z2) – punkt trafienia
a2 = np.array(Z['z2'].getchannel('A')) > 40; top = np.where(a2.any(1))[0].min()
cx = np.where(a2[top:top + 22].any(0))[0].mean(); HEAD2 = (ZO[0] + cx, ZO[1] + top + 11)
FEET = (ZO[0] + (zb[0] + zb[2]) / 2, ZO[1] + zb[3])
print('muzzle', MUZ, 'head', HEAD2)

def glow(size, col, power=2.0):
    n = int(size * 2); y, x = np.mgrid[-n:n + 1, -n:n + 1]; d = np.hypot(x, y) / size
    v = np.clip(1 - d, 0, 1) ** power; im = np.zeros((2 * n + 1, 2 * n + 1, 4), np.uint8)
    im[..., 0] = col[0]; im[..., 1] = col[1]; im[..., 2] = col[2]; im[..., 3] = (v * 255).astype(np.uint8); return Image.fromarray(im)
def add(base, layer, pos):   # addytywnie
    L = Image.new('RGBA', base.size, (0, 0, 0, 0)); L.paste(layer, (int(pos[0] - layer.width / 2), int(pos[1] - layer.height / 2)), layer)
    rgb = ImageChops.add(base.convert('RGB'), Image.composite(L.convert('RGB'), Image.new('RGB', base.size, 0), L.getchannel('A'))); out = rgb.convert('RGBA'); return out
def over(base, layer, pos, alpha=1.0):
    L = layer.copy()
    if alpha < 1: L.putalpha(L.getchannel('A').point(lambda v: int(v * alpha)))
    base.alpha_composite(L, (int(pos[0] - L.width / 2), int(pos[1] - L.height / 2)))
def flash(base, t):    # t 0..1 (0 = moment strzału)
    k = max(0, 1 - t * 1.6)
    if k <= 0: return base
    base = add(base, glow(95 * k + 20, (255, 150, 60), 2.2), MUZ)            # światło na scenie
    base = add(base, glow(26 * k + 4, (255, 235, 170), 1.6), MUZ)
    # języki ognia wzdłuż lufy + lekko w górę
    st = Image.new('RGBA', (140, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(st)
    L = 52 * k + 8
    for ang, ln, w in [(0, 1.0, 5), (14, .55, 3), (-14, .55, 3), (28, .32, 2), (-28, .32, 2), (180, .22, 3)]:
        r = math.radians(ang); d.polygon([(70 + 6 * math.sin(r), 70 - 6 * math.cos(r)), (70 + L * ln * math.cos(r), 70 + L * ln * math.sin(r)), (70 - 6 * math.sin(r), 70 + 6 * math.cos(r))], fill=(255, 225, 140, 255))
    st = st.filter(ImageFilter.GaussianBlur(1.2)); core = st.copy()
    base = add(base, st, (MUZ[0] + 50 * k * .5, MUZ[1]))
    return base
smoke = []   # puffs: pos, vel, r, age
def puff(n, boost=1):
    for _ in range(n): smoke.append([MUZ[0] + random.uniform(-2, 4), MUZ[1] + random.uniform(-3, 3), random.uniform(.9, 2.4) * boost, random.uniform(-.7, .15), random.uniform(5, 8), 0])
def draw_smoke(base):
    for s in smoke:
        s[0] += s[2]; s[1] += s[3]; s[3] -= .02; s[4] += .55; s[5] += 1
        al = max(0, .42 * (1 - s[5] / 34)); r = int(s[4])
        if al <= 0: continue
        im = glow(r, (205, 200, 195), .8); A = im.getchannel('A').point(lambda v: int(v * al)); im.putalpha(A); over(base, im, (s[0], s[1]))
blood = []
def spray(n):
    for _ in range(n):
        ang = math.radians(random.uniform(-70, 20)); sp = random.uniform(2.5, 7); blood.append([HEAD2[0] - 6, HEAD2[1], sp * math.cos(ang), sp * math.sin(ang), random.uniform(.9, 2.0), 0])
def draw_blood(base, ground=None):
    ground = G if ground is None else ground
    d = ImageDraw.Draw(base)
    for b in blood:
        if b[5] > 45: continue
        b[0] += b[2]; b[1] += b[3]; b[3] += .55; b[5] += 1
        if b[1] > ground + random.uniform(-6, 6) and b[3] > 0: b[2] *= .2; b[3] = 0; b[1] = min(b[1], ground + 4)
        r = b[4]; d.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=(130, 12, 14, 235))
        if 3 < b[5] < 12: d.line([b[0] - b[2] * .5, b[1] - b[3] * .5, b[0], b[1]], fill=(110, 10, 12, 200), width=1)
def shadow(base, cx, cy, w, h, al=95):
    sh = Image.new('RGBA', base.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse([cx - w, cy - h, cx + w, cy + h], fill=(0, 0, 0, al)); sh = sh.filter(ImageFilter.GaussianBlur(4)); base.alpha_composite(sh)
def zfall(img, deg):
    pv = (FEET[0] - ZO[0], FEET[1] - ZO[1] - 2)
    return img.rotate(-deg, resample=Image.BICUBIC, center=pv, expand=False)

CR = (215, 40, 625, 300)
# --- głowa / korpus zombie: tnę sprite w "szyi" (najwęższy wiersz tuż pod czubkiem)
zA = np.array(Z['z2'].getchannel('A')) > 40; rows = np.where(zA.any(1))[0]; top = rows.min()
wid = [(zA[r].sum() if zA[r].any() else 999) for r in range(top + 14, top + 40)]
neck = top + 14 + int(np.argmin(wid))
ZB = Z['z2'].copy(); ZB.paste((0, 0, 0, 0), (0, 0, ZB.width, neck))                       # korpus bez głowy
ZH = Z['z2'].crop((0, top, ZB.width, neck + 3))                                           # głowa
hcx = np.where(np.array(ZH.getchannel('A')).max(0) > 40)[0].mean()
HC = (ZO[0] + hcx, ZO[1] + top + (neck - top) / 2)                                         # środek głowy w scenie
def fragments():
    fr = []; w, h = ZH.size; hw = 20; x0 = int(hcx - hw); nx, ny = 4, 3
    for i in range(nx):
        for j in range(ny):
            m = Image.new('L', ZH.size, 0); a, b = x0 + i * 2 * hw / nx, j * h / ny
            pts = [(a + random.uniform(-3, 3), b + random.uniform(-2, 2)), (a + 2 * hw / nx + random.uniform(-3, 3), b + random.uniform(-2, 2)), (a + 2 * hw / nx + random.uniform(-3, 3), b + h / ny + random.uniform(-2, 2)), (a + random.uniform(-3, 3), b + h / ny + random.uniform(-2, 2))]
            ImageDraw.Draw(m).polygon(pts, fill=255); m = m.filter(ImageFilter.GaussianBlur(.6))
            piece = ZH.copy(); piece.putalpha(ImageChops.multiply(piece.getchannel('A'), m)); bb_ = piece.getchannel('A').getbbox()
            if not bb_: continue
            piece = piece.crop(bb_); cxp = (bb_[0] + bb_[2]) / 2 + ZO[0]; cyp = (bb_[1] + bb_[3]) / 2 + ZO[1] + top
            vx = random.uniform(1.5, 6.5) + (cxp - HC[0]) * .12; vy = random.uniform(-6, -1.5) + (cyp - HC[1]) * .1
            fr.append([piece, cxp, cyp, vx, vy, random.uniform(-25, 25), 0.0, 0])
    return fr
frags = []
def draw_frags(base):
    for f in frags:
        pc, x, y, vx, vy, spin, ang, n = f
        f[1] += vx; f[2] += vy; f[4] += .6; f[6] += spin; f[7] += 1
        if f[2] > G + 2 and f[4] > 0:
            f[2] = G + 2; f[4] *= -.28; f[3] *= .55; f[5] *= .5
            if abs(f[4]) < .8: f[4] = 0; f[3] *= .3; f[5] = 0
        im = pc.rotate(f[6], expand=True, resample=Image.BICUBIC); base.alpha_composite(im, (int(f[1] - im.width / 2), int(f[2] - im.height / 2)))
        if f[7] < 14 and random.random() < .6: blood.append([f[1], f[2], f[3] * .3, f[4] * .3, random.uniform(.8, 1.6), 30])
mist = []
def draw_mist(base):
    for m in mist:
        m[0] += m[2]; m[1] += m[3]; m[4] += 1.1; m[5] += 1; al = max(0, .5 * (1 - m[5] / 14))
        if al <= 0: continue
        im = glow(int(m[4]), (150, 12, 14), 1.0); im.putalpha(im.getchannel('A').point(lambda v: int(v * al))); over(base, im, (m[0], m[1]))
def bent(img, ang_of_u, pivot, drop=0, step=1.0, h=2):
    """gnie sprite w łańcuchu pasków od stóp do góry; ang_of_u(u)->kąt (° zgodnie z zegarem). zwraca warstwę + pozycję szyi"""
    L = Image.new('RGBA', CLEAN.size, (0, 0, 0, 0)); bb_ = img.getchannel('A').getbbox(); y0, y1 = bb_[1], bb_[3]; H = y1 - y0
    cxs = (bb_[0] + bb_[2]) / 2; x, y = pivot[0], pivot[1] - drop; tipp = (x, y); yy = y1
    while yy > y0:
        u = (y1 - yy) / H; a = ang_of_u(u); strip = img.crop((0, max(y0, int(yy) - h), img.width, int(yy)))
        if strip.getchannel('A').getbbox():
            R = int(max(strip.width, 8) * .8) + 4; cv = Image.new('RGBA', (2 * R, 2 * R), (0, 0, 0, 0))
            cv.paste(strip, (int(R - cxs), R - strip.height))
            cv = cv.rotate(-a, resample=Image.BICUBIC, center=(R, R)); L.alpha_composite(cv, (int(x - R), int(y - R)))
        r = math.radians(a); x += step * math.sin(r); y -= step * math.cos(r); yy -= step; tipp = (x, y)
    return L, tipp
def sm(a, b, x): t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def cast_shadow(base, lay, cast=.55):
    """cień kontaktowy (ciemny tuż pod każdą stopą/ciałem, zanika z wysokością nad ziemią) + miękki cień rzucony (spłaszczony, ścięty w prawo-w głąb)"""
    a = np.array(lay.getchannel('A')); W, H = lay.size; m = a > 60
    out = np.zeros((H, W), np.float32)
    cols = np.where(m.any(0))[0]
    yy = np.arange(H)[:, None]
    for x in cols:
        b = H - 1 - np.argmax(m[::-1, x])
        hgt = max(0, G + 1 - b - 24)
        amp = 255 * math.exp(-hgt / 16.0)
        if amp < 6: continue
        out[:, x] = np.maximum(out[:, x], amp * np.exp(-((np.arange(H) - (b + 3)) ** 2) / (2 * 4.2 ** 2)))
    ct = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.0)).point(lambda v: min(255, int(v * 1.15)))
    # cień rzucony
    k = .26; sh_ = .55; e = 1 / k
    cs = lay.getchannel('A').transform((W, H), Image.AFFINE, (1, sh_ * e, -sh_ * e * G, 0, e, G - e * G), resample=Image.BILINEAR)
    cs = cs.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * cast * .6))
    tot = ImageChops.lighter(ct, cs)
    sh = Image.new('RGBA', (W, H), (8, 4, 6, 0)); sh.putalpha(tot); base.alpha_composite(sh)

_pn = [random.uniform(.78, 1.2) for _ in range(24)]
_pn = [(_pn[i] + _pn[(i + 1) % 24] + _pn[(i - 1) % 24]) / 3 for i in range(24)]
_pf = None
def draw_pool(base, t):
    """rozlewająca się kałuża krwi pod głową/tułowiem zombie; t 0..1 = narastanie (potem zostaje)"""
    global _pf
    if t <= 0: return
    if _pf is None:
        full = Image.new('RGBA', base.size, (0, 0, 0, 0)); full.paste(ZB, ZO, ZB); _, _pf = bent(full, lambda u: 90 * sm(.04, .62, u) + 5.4 * sm(.35, .95, u), (FEET[0] + 22, FEET[1] - 2), drop=0)
    e = 1 - (1 - min(1, t)) ** 2.2
    cx, cy = _pf[0] - 4, _pf[1] + 20; rx = 6 + 40 * e; ry = 2 + 13 * e
    L = Image.new('RGBA', base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    pts = [(cx + rx * _pn[i] * math.cos(i * math.tau / 24), cy + ry * _pn[i] * math.sin(i * math.tau / 24)) for i in range(24)]
    d.polygon(pts, fill=(62, 5, 8, 235))
    pts2 = [(cx + .7 * (x - cx) - rx * .06, cy + .65 * (y - cy)) for x, y in pts]; d.polygon(pts2, fill=(105, 10, 13, 215))
    d.ellipse([cx - rx * .35, cy - ry * .45, cx + rx * .05, cy - ry * .1], fill=(190, 60, 60, 90))     # połysk
    L = L.filter(ImageFilter.GaussianBlur(1.1)); base.alpha_composite(L)
    # rozbryzgi na brzegu
    if e > .4:
        dd = ImageDraw.Draw(base)
        for i in range(0, 24, 5): dd.ellipse([cx + rx * 1.08 * math.cos(i) - 1, cy + ry * 1.1 * math.sin(i) - 1, cx + rx * 1.08 * math.cos(i) + 1.5, cy + ry * 1.1 * math.sin(i) + 1], fill=(80, 6, 9, 220))

frames = []; pool = Image.new('RGBA', CLEAN.size, (0, 0, 0, 0)); T0 = 8; COL0 = 4; NC = 20
neckpos = None; seq_sheet = []
for f in range(68):
    base = CLEAN.copy(); k = f - T0
    pk = 'p1' if k in (0, 1) else ('p2' if 2 <= k <= 6 else 'p0')
    draw_pool(base, (k - (COL0 + 7)) / 24.0)
    # ---- zombie
    s = 0 if k < COL0 else min(1, (k - COL0) / NC)
    fall = 90 * (s ** 1.7) + (3 * math.sin(s * math.pi * 3) * (1 - s) if s > .7 else 0)
    sway = 0 if k < 2 else min(k - 1, 3) * 1.8                                    # po trafieniu odchyla się w tył zanim zacznie się zapadać
    knee = -28 * math.sin(math.pi * min(1, s * 1.5)) if s < .67 else 0              # kolana uginają się przed upadkiem
    def prof(u, fall=fall, sway=sway, knee=knee):
        return fall * sm(.04, .62, u) + sway * sm(.35, .95, u) + knee * sm(.08, .3, u) * (1 - sm(.3, .5, u))
    if k < 1: img = Z['z0']
    elif k == 1: img = Z['z1']
    else: img = ZB
    if k < 2:
        lay = Image.new('RGBA', base.size, (0, 0, 0, 0)); lay.paste(img, ZO, img); cast_shadow(base, lay); base.alpha_composite(lay); neckpos = None
    else:
        drop = 10 * math.sin(min(1, s * 1.4) * math.pi / 2) * (1 - sm(.55, 1, s)) if s > 0 else 0
        slide = 22 * (s ** 1.5)
        # korpus (ZB) osadzony w scenie: wycinam z pełnej sceny-warstwy
        full = Image.new('RGBA', base.size, (0, 0, 0, 0)); full.paste(ZB, ZO, ZB)
        lay, neckpos = bent(full, prof, (FEET[0] + slide, FEET[1] - 2), drop=drop)
        cast_shadow(base, lay)
        base.alpha_composite(lay)
        d = ImageDraw.Draw(base); nx_, ny_ = neckpos; d.ellipse([nx_ - 8, ny_ - 3, nx_ + 8, ny_ + 5], fill=(120, 10, 12, 255)); d.ellipse([nx_ - 5, ny_ - 2, nx_ + 5, ny_ + 2], fill=(190, 25, 25, 255))
        if k - 2 < 10: blood.extend([[nx_ + random.uniform(-4, 4), ny_ - 2, random.uniform(-1.2, 2.2), random.uniform(-4, -2) * (1 - (k - 2) / 12), random.uniform(1, 1.8), 20] for _ in range(2)])
    if k == 2:
        frags[:] = fragments(); mist.extend([[HC[0] + random.uniform(-8, 8), HC[1] + random.uniform(-8, 8), random.uniform(.5, 3), random.uniform(-1.5, .8), random.uniform(6, 14), 0] for _ in range(11)])
        blood.extend([[HC[0] + random.uniform(-6, 6), HC[1] + random.uniform(-6, 6), random.uniform(1, 8), random.uniform(-6, 2), random.uniform(1, 2.8), 0] for _ in range(16)])
    if k == 1:
        pass
    draw_frags(base); draw_mist(base)
    pi = P[pk]; lp = Image.new('RGBA', base.size, (0, 0, 0, 0)); lp.paste(pi, PO, pi); cast_shadow(base, lp); base.alpha_composite(pi, (PO[0], PO[1]))
    if k == 0: puff(7, 1.2)
    if k in (1, 2): puff(3)
    draw_smoke(base); draw_blood(base)
    if 0 <= k <= 3: base = flash(base, k / 3.0)
    if k == 2: base = add(base, glow(38, (255, 70, 40), 1.4), HC)
    frames.append(base.convert('RGB'))
fr = [f.crop(CR).quantize(96, dither=Image.NONE) for f in frames]
fr[0].save('/tmp/proto_strzal.gif', save_all=True, append_images=fr[1:], duration=[70] * 7 + [100] + [45] * 5 + [55] * (len(fr) - 13), loop=0, optimize=True)
sheet = Image.new('RGB', (390 * 4, 255 * 2))
for i, f in enumerate([T0, T0 + 1, T0 + 2, T0 + 3, T0 + 8, T0 + 13, T0 + 18, T0 + 30]): sheet.paste(frames[f].crop((CR[0], CR[1], CR[0] + 390, CR[1] + 255)), ((i % 4) * 390, (i // 4) * 255))
sheet.save('/tmp/proto_strzal_klatki.png')
