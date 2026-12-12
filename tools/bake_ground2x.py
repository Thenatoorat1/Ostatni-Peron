"""Teren ulicy w 2x (5456x3456) z nowych tekstur mag/tekstury_terenu/. Pasami (pamięć).
Wyjście: assets/ground2x.webp (RGBA, lossy) oraz assets/ground.png (1x = uśrednienie 2x, więc tryb Niska też dostaje nowe tekstury).
Nie rusza world.json. Uruchamiać z katalogu głównego repo."""
import numpy as np, json, sys
from PIL import Image, ImageFilter
from scipy import ndimage
S = 2
TX = 'mag/tekstury_terenu/'
NW = 680; DX = DY = 190; ROAD = (DY + 120, DY + 176)
M = json.load(open('assets/ulica_meta.json')); MOUTH = M['mouth']
_a = [101.3, 527.2, 150, 640]; _r = [171, 538.2, 189, 556.2]
ZC = [((_a[0] + _a[2]) + (_r[0] + _r[2]) / 2) / 3, ((_a[1] + _a[3]) + (_r[1] + _r[3]) / 2) / 3]; ZR = 84
H = 180

def prep(name, units, ppu, mean, contrast=1.0, seamless=False):
    """tekstura o gęstości ppu pikseli na jednostkę świata (w buforze 2x); nie-bezszwowe lustrzane, żeby nie było szwu"""
    im = Image.open(TX + name + '.webp').convert('RGB')
    if not seamless:
        a = np.asarray(im); a = np.concatenate([a, a[:, ::-1]], 1); a = np.concatenate([a, a[::-1]], 0); im = Image.fromarray(a); units *= 2
    n = int(units * ppu)
    im = im.resize((n, n), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 90, 2))
    a = np.asarray(im).astype(np.float32)
    return (a - a.mean((0, 1))) * contrast + np.array(mean, np.float32), units
def hp(T): return np.repeat((T - ndimage.gaussian_filter(T, (3, 3, 0), mode='wrap')).mean(2, keepdims=True), 3, 2)
def samp0(T, size, gx, gy):
    n = T.shape[0]; u = (gx / size * n) % n; v = (gy / size * n) % n
    u0 = np.floor(u).astype(int) % n; v0 = np.floor(v).astype(int) % n; fu = (u - np.floor(u))[..., None]; fv = (v - np.floor(v))[..., None]
    u1 = (u0 + 1) % n; v1 = (v0 + 1) % n
    return T[v0, u0] * (1 - fu) * (1 - fv) + T[v0, u1] * fu * (1 - fv) + T[v1, u0] * (1 - fu) * fv + T[v1, u1] * fu * fv
def grade_dry(r):
    g = r.mean(2, keepdims=True); return np.clip(g + (r - g) * 0.85, 0, 255) * np.array([1.0, 0.97, 0.92])

# --- tekstury (rozmiary w jednostkach świata zachowane z bake_ground30: asfalt 170, bruk 90, trawa 100) ---
asf, asz = prep('bezszwowa_faktura_spekanego_asfaltu', 170, 4.2, (104, 100, 94), 1.2, True)
bruk, bsz = prep('zniszczone_betonowe_plyty_z_chwastami_2', 90, 4.4, (118, 110, 94), 1.12)
gr, gsz = prep('sucha_kamienista_ziemia_z_trawa_3', 100, 4.4, (120, 106, 82), 1.12)
TS = {'asf': (asf, asz), 'bruk': (bruk, bsz), 'gr': (gr, gsz)}
HP = {k: (hp(T), sz / 2.7) for k, (T, sz) in TS.items()}
dirtT, dsz = prep('bezszwowa_tekstura_suchej_spekanej_ziemi', 130, 4.6, (170, 130, 93), 1.15, True)
dirtT = grade_dry(dirtT) * 0.86; dirtHP = hp(dirtT)

def vn(gx, gy, W_, scale, seed):
    r = np.random.default_rng(seed).random((int(W_ / scale) + 3, int(W_ / scale) + 3))
    return ndimage.map_coordinates(r, [np.clip(gx / scale, 0, r.shape[0] - 2), np.clip(gy / scale, 0, r.shape[1] - 2)], order=3, mode='nearest')

def coords(x0, x1, y0, y1, OX, OY):
    yy, xx = np.mgrid[y0:y1, x0:x1]
    sxp = (xx + 0.5) / S; syp = (yy + 0.5) / S
    return ((sxp - OX) / 2 + (syp - OY)) / 2, ((syp - OY) - (sxp - OX) / 2) / 2

# ---------- stary blok 30 m w 2x ----------
def bake_old():
    W = D = 300
    BW = ((W + D) * 2 + 8) * S; BH = ((W + D) + 2 * H + 8) * S; OX = 2 * D; OY = 2 * H
    gx, gy = coords(0, BW, 0, BH, OX, OY)
    def vnO(scale, seed): return vn(gx, gy, 300, scale, seed)
    def sm(name): return samp0(*TS[name][:1], TS[name][1], gx, gy) + .42 * samp0(HP[name][0], HP[name][1], gx, gy)
    n1 = vnO(18, 1); n2 = vnO(6, 2)
    road = (gy >= 120) & (gy < 176); curb = ((gy >= 116) & (gy < 120)) | ((gy >= 176) & (gy < 180))
    plaza = (gy >= 180) & (gx < 170 + (n1 - .5) * 30); yard = gy < 116
    G_ = sm('gr'); A_ = sm('asf'); Bk = sm('bruk')
    col = G_.copy(); col *= (0.86 + 0.24 * n1)[..., None]
    wb = np.clip(plaza.astype(float) - (n2 < 0.18) * 0.8, 0, 1)
    col = col * (1 - wb[..., None]) + Bk * wb[..., None] * (0.92 + 0.16 * n2)[..., None]
    yw = np.clip(yard * (0.55 + 0.6 * (n1 - .5)) + yard * (n2 > .6) * .3, 0, 1)
    col = col * (1 - yw[..., None]) + (Bk * 0.55 + G_ * 0.45) * yw[..., None] * 0.92
    col[road] = A_[road] * (0.94 + 0.12 * n1[road])[..., None]
    col[curb] = np.array([150, 146, 138]) * (0.9 + 0.2 * n2[curb])[..., None]
    mark = road & (np.abs(gy - 148) < 1.2) & (((gx // 20) % 2) == 0) & (n2 > 0.3)
    col[mark] = col[mark] * 0.4 + np.array([190, 178, 120]) * 0.6
    return col.astype(np.float32), BW, BH, OX, OY
print('stary blok...', flush=True)
old, oBW, oBH, oOX, oOY = bake_old()
def sample_old(ox_, oy_):
    sx = np.clip(((ox_ - oy_) * 2 + oOX) * S, 0, oBW - 1.001); sy = np.clip((ox_ + oy_ + oOY) * S, 0, oBH - 1.001)
    return np.dstack([ndimage.map_coordinates(old[..., c], [sy, sx], order=1) for c in range(3)])

# ---------- cała mapa pasami ----------
BW = ((NW + NW) * 2 + 8) * S; BH = ((NW + NW) + 2 * H + 8) * S; OX = 2 * NW; OY = 2 * H
# jak World.resize: BW=(W+D)*2+8, BH=(W+D)+2*H+8, OX=2*D, OY=2*H
OX = 2 * NW; OY = 2 * H
PAD = 40; STRIP = 384
OUT = np.zeros((BH, BW, 4), np.uint8)
for y0 in range(0, BH, STRIP):
    y1 = min(BH, y0 + STRIP); a0 = max(0, y0 - PAD); a1 = min(BH, y1 + PAD)
    gx, gy = coords(0, BW, a0, a1, OX, OY)
    inside = (gx >= 0) & (gy >= 0) & (gx < NW) & (gy < NW)
    if not inside.any() and not (np.pad(inside, 0)).any():
        # pas może jeszcze trafić w pas krawędziowy sąsiada; tylko pomiń obliczenia koloru
        pass
    n1 = vn(gx, gy, NW, 26, 11); n2 = vn(gx, gy, NW, 7, 12); n3 = vn(gx, gy, NW, 60, 13)
    dirt = (samp0(dirtT, dsz, gx, gy) + .45 * samp0(dirtHP, 48, gx, gy)) * (0.82 + 0.3 * n1)[..., None]
    grs = (samp0(*TS['gr'][:1], TS['gr'][1], gx, gy) + .42 * samp0(HP['gr'][0], HP['gr'][1], gx, gy)) * (0.86 + 0.24 * n1)[..., None]
    gw = np.clip((n3 - .45) * 3, 0, 1) * np.clip((n2 - .3) * 2, 0, 1)
    col = dirt * (1 - gw[..., None]) + grs * gw[..., None]
    ox_ = gx - DX; oy_ = gy - DY
    inner = np.minimum.reduce([ox_, oy_, 300 - ox_, 300 - oy_])
    ow = np.clip((inner - 4 + (n2 - .5) * 16) / 18, 0, 1)
    oldc = sample_old(np.clip(ox_, 0, 299.9), np.clip(oy_, 0, 299.9))
    col = col * (1 - ow[..., None]) + oldc * ow[..., None]
    road = (gy >= ROAD[0] - 4) & (gy < ROAD[1] + 4) & ((ox_ < 4) | (ox_ > 296))
    per = np.where(ox_ < 4, 30 + (ox_ % 120), 150 + (ox_ % 120))
    rc = sample_old(per, gy - DY)
    edge_fade = np.clip(np.minimum(gx, NW - gx) / 30 + (n2 - .5) * .8, 0, 1)
    rw = road * edge_fade * np.clip(1 - (np.abs(gy - (ROAD[0] + ROAD[1]) / 2) - 28) / 6, 0, 1)
    rw = rw * np.where((n2 > .72) & road, .4, 1)
    col = col * (1 - rw[..., None]) + rc * rw[..., None]
    px_, py_ = MOUTH
    path = (np.abs(gx - (px_ + 8 + (gy - py_) * .12)) < 5 + (n2 - .5) * 4) & (gy > py_) & (gy < ROAD[0])
    if path.any(): col[path] = col[path] * 0.6 + samp0(dirtT, 50, gx[path] * 1.7, gy[path] * 1.7) * 0.42
    dz = np.hypot(gx - ZC[0], gy - ZC[1]) / ZR
    aw = np.clip((1.2 - dz + (n1 - .5) * .35) / .35, 0, 1)
    g_ = col.mean(2, keepdims=True); sick = (g_ + (col - g_) * .5) * np.array([1.0, .98, .62]) + np.array([26, 30, 0])
    col = col * (1 - aw[..., None]) + sick * aw[..., None]
    n4 = vn(gx, gy, NW, 9, 21)
    pud = (n4 > .70) & (dz < .9); rim = (n4 > .66) & (n4 <= .70) & (dz < .92)
    col[rim] = col[rim] * .45 + np.array([40, 44, 12]) * .55
    col[pud] = np.array([112, 128, 40]) * (0.85 + 0.3 * n2[pud])[..., None] + (n2[pud] > .8)[..., None] * np.array([40, 40, 10])
    ed = np.clip(np.minimum.reduce([gx, gy, NW - gx, NW - gy]) / 25, 0, 1)
    col *= (0.78 + 0.22 * ed)[..., None]
    col = col + .35 * (col - ndimage.gaussian_filter(col, (1.2, 1.2, 0)))
    out = np.zeros(col.shape[:2] + (4,), np.uint8)
    out[..., :3] = np.clip(col, 0, 255); out[..., 3] = np.where(inside, 255, 0)
    for side in range(1, 13 * S + 1):
        sh = np.zeros_like(inside); sh[side:] = inside[:-side]
        e = sh & ~inside & (out[..., 3] == 0); shade = 70 - side // S * 2
        out[e, :3] = [shade + 10, shade, shade - 12]; out[e, 3] = 255
    out[out[..., 3] == 0] = 0
    OUT[y0:y1] = out[y0 - a0:y0 - a0 + (y1 - y0)]
    print('pas', y0, '/', BH, flush=True)
im = Image.fromarray(OUT, 'RGBA')
im.save('assets/ground2x.webp', quality=90, method=4)
# 1x = uśrednienie 2x (kolor ważony alfą, żeby krawędź nie rozjaśniała się czernią)
a = OUT.astype(np.float32); al = a[..., 3:4]
pm = (a[..., :3] * al).reshape(BH // 2, 2, BW // 2, 2, 3).sum((1, 3)); aa = al.reshape(BH // 2, 2, BW // 2, 2, 1).sum((1, 3))
o1 = np.zeros((BH // 2, BW // 2, 4), np.uint8)
o1[..., :3] = np.clip(pm / np.maximum(aa, 1), 0, 255); o1[..., 3] = np.where(aa[..., 0] >= 2 * 255, 255, 0)
Image.fromarray(o1, 'RGBA').save('assets/ground.png', optimize=True)
print('gotowe', OUT.shape, o1.shape)
