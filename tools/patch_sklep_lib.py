"""Wspólne funkcje obróbki obrazów (klucz magenty, skalowanie, wyostrzenie)."""
import numpy as np
from PIL import Image
from scipy import ndimage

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

