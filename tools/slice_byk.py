"""BYK: tnie arkusze puszek i zgrzewek (4x2) na ikony assets/przedmioty/{byk,zgrzewka}_<smak>.png (rząd górny) i warianty assets/warianty/..._1.png (rząd dolny).
Dopisuje do assets/warianty/_liczba.json. Uruchamiać z katalogu głównego repo."""
import sys, json, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from PIL import Image
from patch_sklep_lib import key_magenta, crop_scale, sharpen
CELL = 128
def fit(path, w, h, pad=6):
    rgb, al = key_magenta(path)
    al = al * (1 - (np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1] > 22))   # różowa poświata po kluczu
    ys, xs = np.nonzero(al > .5); bw, bh = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    W, H = w * CELL - 2 * pad, h * CELL - 2 * pad; sc = min(W / bw, H / bh)
    r, m, _ = crop_scale(rgb, al, sc); r = sharpen(r)
    out = np.zeros((h * CELL, w * CELL, 4), np.uint8); hh, ww = m.shape
    x0 = (w * CELL - ww) // 2; y0 = h * CELL - pad - hh     # puszka stoi na dole pola
    out[y0:y0 + hh, x0:x0 + ww, :3] = np.clip(r, 0, 255); out[y0:y0 + hh, x0:x0 + ww, 3] = m * 255
    return Image.fromarray(out)
FL = ['classic', 'lime', 'cherry', 'tropical']
os.makedirs('assets/warianty', exist_ok=True); os.makedirs('assets/przedmioty', exist_ok=True)
def sheet(path, w, h, name):
    src = Image.open(path).convert('RGB'); cw, ch = src.width // 4, src.height // 2
    for row in range(2):
        for col in range(4):
            m = 14
            src.crop((col * cw + m, row * ch + m, (col + 1) * cw - m, (row + 1) * ch - m)).save('/tmp/_c.png')
            im = fit('/tmp/_c.png', w, h)
            im.save(('assets/przedmioty/%s_%s.png' if row == 0 else 'assets/warianty/%s_%s_1.png') % (name, FL[col]) if False else
                    ('assets/przedmioty/%s_%s.png' % (name, FL[col]) if row == 0 else 'assets/warianty/%s_%s_1.png' % (name, FL[col])))
sheet('mag/byk/byk_puszki_4_smaki_nowe_i_zuzyte.webp', 1, 2, 'byk')
sheet('mag/byk/byk_zgrzewki_4_smaki_podniszczone.webp', 2, 2, 'zgrzewka')
J = 'assets/warianty/_liczba.json'; d = json.load(open(J)); d.pop('energy_drink', None)
for f in FL: d['byk_' + f] = 1; d['zgrzewka_' + f] = 1
json.dump(d, open(J, 'w')); print('ok')
