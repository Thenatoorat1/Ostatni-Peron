"""Wycinanie pojedynczych rekwizytów z arkuszy na magencie (mag/elementy_map) i dokładanie ich na mapę jako hi-res."""
import numpy as np
from PIL import Image
from scipy import ndimage

def mag_mask(img):
    a = np.asarray(img.convert('RGB')).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mag = (r > 150) & (b > 150) & (g < 120) & (np.minimum(r, b) - g > 70)
    return ~mag

def components(path, minarea=2500, dil=7):
    img = Image.open(path).convert('RGB'); m = mag_mask(img)
    m = ndimage.binary_opening(m, iterations=2)                     # kasuje cienkie linie siatki
    lab, n = ndimage.label(ndimage.binary_dilation(m, iterations=dil))
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        reg = (lab[sl] == i) & ndimage.binary_dilation(m[sl], iterations=2)
        if (m[sl] & (lab[sl] == i)).sum() < minarea: continue
        cell = np.array(img.crop((sl[1].start, sl[0].start, sl[1].stop, sl[0].stop)))
        keep = ndimage.binary_dilation(reg, iterations=2)
        cell[~keep] = (255, 0, 255)
        ys, xs = np.nonzero(m[sl] & (lab[sl] == i))
        out.append((sl[1].start + xs.mean(), sl[0].start + ys.mean(), Image.fromarray(cell)))
    out.sort(key=lambda c: (round(c[1] / 300), c[0]))
    return [c[2] for c in out]
