"""Przepieka teren starego bloku 30 m (assets/ulica30/ground.png) z nowych tekstur (mag/tex_src/: asfalt, plyty, trawa).
Maski jak w build_world.py (jezdnia, krawężnik, plac, dziedziniec). Potem uruchom: python3 tools/expand_street.py
Uruchamiać z katalogu głównego repo."""
import numpy as np
from PIL import Image
from scipy import ndimage
from PIL import ImageFilter
W = D = 300; H = 180
BW = (W + D) * 2 + 8; BH = (W + D) + 2 * H + 8; OX = 2 * D; OY = 2 * H
SRC = 'mag/tex_src/'; OUT = 'assets/ulica30/'

def prep(name, n, mean, contrast=1.0):
    # gęstość ~2.3 piksela tekstury na jednostkę świata (blisko 1:1 z ekranem), wyostrzone, żeby pęknięcia nie znikały
    im = Image.open(SRC + name + '.png').convert('RGB').resize((n, n), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.4, 110, 2))
    a = np.asarray(im).astype(np.float32)
    return (a - a.mean((0, 1))) * contrast + np.array(mean, np.float32)
T_asf = prep('asfalt', 420, (104, 100, 94), 1.2)
T_bruk = prep('plyty', 210, (118, 110, 94), 1.12)
T_gr = prep('trawa', 230, (120, 106, 82), 1.12)
TS = {'asf': (T_asf, 170.0), 'bruk': (T_bruk, 90.0), 'gr': (T_gr, 100.0)}
# warstwa drobnego detalu: górnoprzepustowy filtr tekstury, próbkowany ~2.7x drobniej (ziarno żwiru, pęknięcia na poziomie piksela)
HP = {k: (lambda h: (np.repeat(h.mean(2, keepdims=True), 3, 2), sz / 2.7))(T - ndimage.gaussian_filter(T, (3, 3, 0), mode='wrap')) for k, (T, sz) in TS.items()}   # tylko jasność, bez szumu barwnego
yy, xx = np.mgrid[0:BH, 0:BW]
sxp = xx + 0.5; syp = yy + 0.5
gx = ((sxp - OX) / 2 + (syp - OY)) / 2; gy = ((syp - OY) - (sxp - OX) / 2) / 2
inside = (gx >= 0) & (gy >= 0) & (gx < W) & (gy < D)
def samp(name):
    return samp0(*TS[name]) + .42 * samp0(*HP[name])
def samp0(T, size):
    n = T.shape[0]
    u = (gx / size * n) % n; v = (gy / size * n) % n
    u0 = np.floor(u).astype(int) % n; v0 = np.floor(v).astype(int) % n; fu = (u - np.floor(u))[..., None]; fv = (v - np.floor(v))[..., None]
    u1 = (u0 + 1) % n; v1 = (v0 + 1) % n
    return (T[v0, u0] * (1 - fu) * (1 - fv) + T[v0, u1] * fu * (1 - fv) + T[v1, u0] * (1 - fu) * fv + T[v1, u1] * fu * fv)
def vnoise(scale, seed):
    r = np.random.default_rng(seed).random((int(W / scale) + 3, int(D / scale) + 3))
    return ndimage.map_coordinates(r, [np.clip(gx / scale, 0, r.shape[0] - 2), np.clip(gy / scale, 0, r.shape[1] - 2)], order=3, mode='nearest')
n1 = vnoise(18, 1); n2 = vnoise(6, 2)
road = (gy >= 120) & (gy < 176)
curb = ((gy >= 116) & (gy < 120)) | ((gy >= 176) & (gy < 180))
plaza = (gy >= 180) & (gx < 170 + (n1 - .5) * 30)
yard = (gy < 116)
G_ = samp('gr'); A_ = samp('asf'); Bk = samp('bruk')
col = G_.copy()
col *= (0.86 + 0.24 * n1)[..., None]
w_bruk = np.clip((plaza.astype(float) - (n2 < 0.18) * 0.8), 0, 1)
col = col * (1 - w_bruk[..., None]) + Bk * w_bruk[..., None] * (0.92 + 0.16 * n2)[..., None]
yardw = np.clip(yard * (0.55 + 0.6 * (n1 - .5)) + yard * (n2 > .6) * .3, 0, 1)
col = col * (1 - yardw[..., None]) + (Bk * 0.55 + G_ * 0.45) * yardw[..., None] * 0.92
col[road] = A_[road] * (0.94 + 0.12 * n1[road])[..., None]
col[curb] = (np.array([150, 146, 138]) * (0.9 + 0.2 * n2[curb])[..., None])
mark = road & (np.abs(gy - 148) < 1.2) & (((gx // 20) % 2) == 0) & (n2 > 0.3)
col[mark] = col[mark] * 0.4 + np.array([190, 178, 120]) * 0.6
col = col + .4 * (col - ndimage.gaussian_filter(col, (.9, .9, 0)))   # wyostrzenie końcowe
out = np.zeros((BH, BW, 4), np.uint8)
out[..., :3] = np.clip(col, 0, 255); out[..., 3] = np.where(inside, 255, 0)
for side in range(1, 14):
    sh = np.zeros_like(inside); sh[side:] = inside[:-side]
    edge = sh & ~inside & (out[..., 3] == 0)
    shade = 70 - side * 2
    out[edge, :3] = [shade + 10, shade, shade - 12]; out[edge, 3] = 255
Image.fromarray(out).save(OUT + 'ground.png', optimize=True)
print('ground30 ok', out.shape)
