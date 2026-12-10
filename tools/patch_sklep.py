"""Podmienia w assets/ulica30 (stary blok 30 m): wrak samochodu i szyld STONKA na obrazy z mag/sklep_src/ (ChatGPT).
Uruchomić z katalogu głównego repo, potem: python3 tools/expand_street.py  (idempotentne)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from worldkit import *
SRC = 'assets/ulica30/'; IMG = 'mag/sklep_src/'

def key_magenta(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    m = np.minimum(R, B) - G
    alpha = 1 - np.clip((m - 55) / 50, 0, 1); alpha[(G > 140)] = 1
    sp = np.clip(m - 10, 0, None) * (1 - alpha * 0.6)
    a[..., 0] -= sp * 0.55; a[..., 2] -= sp * 0.55; a = np.clip(a, 0, 255)
    lab, n = ndimage.label(alpha > 0.5)
    if n:
        sizes = ndimage.sum(np.ones_like(alpha), lab, range(1, n + 1)); keep = np.zeros(n + 1, bool); keep[1:] = sizes > 400
        alpha = alpha * keep[lab]
    return a, alpha
def crop_scale(rgb, alpha, scale):
    ys, xs = np.nonzero(alpha > .5); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    r = rgb[y0:y1, x0:x1]; al = alpha[y0:y1, x0:x1]
    pre = np.dstack([r * al[..., None], al * 255]).astype(np.float32)
    h, w = al.shape; nw, nh = max(2, round(w * scale)), max(2, round(h * scale))
    ch = [np.asarray(Image.fromarray(pre[..., c]).resize((nw, nh), Image.LANCZOS)) for c in range(4)]
    A = np.clip(ch[3] / 255, 0, 1); rgbs = np.dstack([np.clip(ch[c] / np.maximum(A, 1e-3), 0, 255) for c in range(3)]); mask = A > .5
    lab, n = ndimage.label(mask)
    if n > 1:
        sizes = ndimage.sum(mask, lab, range(1, n + 1)); kp = np.zeros(n + 1, bool); kp[1:] = sizes >= max(6, sizes.max() * .02); mask = kp[lab]
    ys, xs = np.nonzero(mask)
    return rgbs[ys.min():ys.max() + 1, xs.min():xs.max() + 1], mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1], (x1 - x0)
def sharpen(rgb, amt=.35):
    bl = ndimage.gaussian_filter(rgb, sigma=(.8, .8, 0)); rgb = np.clip(rgb + (rgb - bl) * amt, 0, 255)
    s = np.clip(np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1] - 4, 0, None); rgb[..., 0] -= s; rgb[..., 2] -= s
    return rgb
def hsv(rgb):
    r, g, b = rgb[..., 0] / 255, rgb[..., 1] / 255, rgb[..., 2] / 255
    mx = np.maximum(np.maximum(r, g), b); mn = np.minimum(np.minimum(r, g), b); d = mx - mn + 1e-6
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, np.where(mx > 0, d / (mx + 1e-6), 0), mx

w = World.load(SRC)
OX, OY = w.OX, w.OY
# ---------- wrak samochodu ----------
car = [o for o in w.objects if o['name'] == 'Wrak samochodu'][0]
rgb, al = key_magenta(IMG + 'wrak_auta.png'); ys, xs = np.nonzero(al > .5)
r, m, _ = crop_scale(rgb, al, 112 / (xs.max() - xs.min())); r = sharpen(r)
# nieco cieplej/ciemniej, żeby pasował do reszty ulicy (oryginał jest jasny i beżowy)
g = r.mean(2, keepdims=True); r = np.clip((g + (r - g) * 1.05) * np.array([.9, .86, .8]) * 1.0, 0, 255)
h, wd = m.shape; ys, xs = np.nonzero(m); by = ys.max(); bx = int(np.round(xs[ys >= by - 1].mean()))
X1, Y1 = car['fp'][2], car['fp'][3]          # przedni narożnik jak w starym obiekcie
fsx = (X1 - Y1) * 2 + OX; fsy = X1 + Y1 + OY
px0 = int(round(fsx - bx)); py0 = int(round(fsy - by))
yy, xx = np.mgrid[0:h, 0:wd]; sx = xx + px0 + .5; sy = yy + py0 + .5
x0r = ((sx - OX) / 2 + (sy - OY)) / 2; y0r = ((sy - OY) - (sx - OX) / 2) / 2
t = np.maximum(np.minimum(X1 - x0r, Y1 - y0r), 0); dep = x0r + y0r + 3 * t
H_, S_, V_ = hsv(r); darkgl = (V_ < .27) & (S_ < .38); bluegl = (r[..., 2] > r[..., 0] + 6) & (S_ < .4) & (V_ > .3)
mt = np.full(m.shape, 8, np.uint8); mt[(bluegl | (darkgl & (V_ > .1))) & (t > np.percentile(t[m], 45))] = 7
col = np.dstack([np.clip(r, 0, 255), m * 255]).astype(np.uint8); col[~m] = 0
car.update(x0=px0, y0=py0, w=wd, h=h); car['layers'] = [dict(col=col, dep=dep, zh=t, mt=np.where(m, mt, 0).astype(np.uint8))]
print('wrak', wd, h)
# ---------- szyld STONKA ----------
def sign_tex(name, tw=176, th=92):
    a = np.asarray(Image.open(IMG + name).convert('RGB')).astype(np.float32); lum = a.max(2)
    ys, xs = np.nonzero(lum > 40); box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    return np.asarray(Image.fromarray(a.astype(np.uint8)).crop(box).resize((tw, th), Image.LANCZOS)).astype(np.float64)
TEX = [sign_tex('stonka_on.png'), sign_tex('stonka_off.png')]
for o in w.objects:
    if o['name'] != 'Szyld STONKA': continue
    for li, ly in enumerate(o['layers']):
        c = ly['col']; mk = c[..., 3] > 0; hh, ww = mk.shape
        yy, xx = np.mgrid[0:hh, 0:ww]; sx = xx + o['x0'] + .5; sy = yy + o['y0'] + .5
        x0r = ((sx - OX) / 2 + (sy - OY)) / 2; y0r = ((sy - OY) - (sx - OX) / 2) / 2; tt = (ly['dep'] - x0r - y0r) / 3; X = x0r + tt; Y = y0r + tt   # zh w atlasie jest zaokrąglone do liczb całkowitych — t liczę z głębokości
        pan = mk & (ly['mt'] == 7)
        alongx = (X[pan].max() - X[pan].min()) > (Y[pan].max() - Y[pan].min())
        P = X if alongx else Y; Q = Y if alongx else X       # P - wzdłuż panelu, Q - stała płaszczyzna wielkiej ściany
        vals, cnt = np.unique(np.round(Q[pan], 2), return_counts=True); q0 = vals[np.argmax(cnt)]
        f0 = pan & (np.abs(Q - q0) < .02)
        p0, p1 = P[pan].min() - .25, P[pan].max() + .25
        u = np.clip(((P - p0) / (p1 - p0)) if alongx else ((p1 - P) / (p1 - p0)), 0, .999)
        v = np.clip((34.0 - tt) / (34.0 - 22.5), 0, .999)
        T = TEX[li]; th_, tw_ = T.shape[:2]
        c[f0, :3] = T[(v[f0] * th_).astype(int), (u[f0] * tw_).astype(int)].astype(np.uint8)
        print('szyld v', o.get('v'), 'warstwa', li, 'piksele ściany', int(f0.sum()), 'wzdłuż', 'x' if alongx else 'y')
w.save(SRC)
