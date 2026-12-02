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
        if b[5] > 70: continue
        b[0] += b[2]; b[1] += b[3]; b[3] += .55; b[5] += 1
        if b[1] > ground + random.uniform(-6, 6) and b[3] > 0: b[2] *= .2; b[3] = 0; b[1] = min(b[1], ground + 4)
        r = b[4]; d.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=(130, 12, 14, 235))
        if b[5] > 3: d.line([b[0] - b[2] * .8, b[1] - b[3] * .8, b[0], b[1]], fill=(110, 10, 12, 200), width=1)
def shadow(base, cx, cy, w, h, al=95):
    sh = Image.new('RGBA', base.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse([cx - w, cy - h, cx + w, cy + h], fill=(0, 0, 0, al)); sh = sh.filter(ImageFilter.GaussianBlur(4)); base.alpha_composite(sh)
def zfall(img, deg):
    pv = (FEET[0] - ZO[0], FEET[1] - ZO[1] - 2)
    return img.rotate(-deg, resample=Image.BICUBIC, center=pv, expand=False)
CR = (215, 40, 625, 300)
frames = []; pool = Image.new('RGBA', CLEAN.size, (0, 0, 0, 0))
T0 = 8   # klatka strzału
seq = []
for f in range(52):
    base = CLEAN.copy()
    k = f - T0
    # --- gracz
    pk = 'p0' if k < 0 or k > 9 else ('p1' if k in (0, 1) else ('p2' if k in (2, 3, 4) else 'p2' if k in (5, 6) else 'p0'))
    if k in (7, 8, 9): pk = 'p0'
    # --- zombie
    ang = 0; zk = 'z0'
    if k >= 1: zk = 'z1' if k == 1 else 'z2'
    if k >= 3: ang = [0, 0, 0, 7, 17, 30, 45, 60, 72, 80, 85, 88][min(k - 3, 11)] if k - 3 < 12 else 88
    zsw = math.sin(f * .25) * 1.2 if k < 1 else 0
    shadow(base, PO[0] + (pb[0] + pb[2]) / 2 - 30, G, 26, 7)
    if ang < 80: shadow(base, FEET[0] - ang * .4, G + 2, 17 + ang * .2, 5, 90)
    elif True: shadow(base, FEET[0] + 40, G + 5, 62, 9, 80)
    if pool.getbbox(): base.alpha_composite(pool)
    zi = Z[zk]; layer = Image.new('RGBA', base.size, (0, 0, 0, 0)); layer.paste(zi, (ZO[0], ZO[1]), zi)
    if ang: layer = zfall(layer.crop((0, 0, base.width, base.height)), ang) if False else layer.rotate(-ang, resample=Image.BICUBIC, center=(FEET[0], FEET[1] - 2))
    base.alpha_composite(layer)
    pi = P[pk]; base.alpha_composite(pi, (PO[0], PO[1]))
    if k == 0: puff(7, 1.2)
    if k in (1, 2): puff(3)
    if k == 2: spray(14)
    if k in (3, 4): spray(4)
    draw_smoke(base)
    draw_blood(base)
    if 0 <= k <= 3: base = flash(base, k / 3.0)
    if 1 <= k <= 2: base = add(base, glow(30, (255, 60, 40), 1.4), HEAD2) if k == 2 else base
    if k == 14:
        ImageDraw.Draw(pool).ellipse([FEET[0] + 30 - 32, G + 5 - 6, FEET[0] + 30 + 36, G + 5 + 8], fill=(90, 8, 10, 200)); pool = pool.filter(ImageFilter.GaussianBlur(1.5))
    frames.append(base.convert('RGB'))
    if f in (T0 - 1, T0, T0 + 1, T0 + 4, T0 + 9, T0 + 20): frames[-1].save(f'/tmp/shot_f{f}.png')
dur = [70] * T0 + [45] * 4 + [60] * 40
fr = [f.crop(CR).quantize(96, dither=Image.NONE) for f in frames]
fr[0].save('/tmp/proto_strzal.gif', save_all=True, append_images=fr[1:], duration=[70] * 7 + [100] + [45] * 6 + [65] * (len(frames) - 14), loop=0, optimize=True)
sheet = Image.new('RGB', (390 * 3, 255 * 2))
for i, f in enumerate([T0 - 1, T0, T0 + 1, T0 + 4, T0 + 9, T0 + 22]): sheet.paste(frames[f].crop((CR[0], CR[1], CR[0] + 390, CR[1] + 255)), ((i % 3) * 390, (i // 3) * 255))
sheet.save('/tmp/proto_strzal_klatki.png')
