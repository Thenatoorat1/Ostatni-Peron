"""BYK: tnie arkusz puszek (4x2) na warianty assets/warianty/energy_drink_<1..8>.png (1x2 pola) oraz zgrzewkę assets/przedmioty/energy_pack.png (2x2 pola).
Dopisuje energy_drink do assets/warianty/_liczba.json. Uruchamiać z katalogu głównego repo."""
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
src = Image.open('mag/byk/byk_puszki_4_smaki_nowe_i_zuzyte.webp').convert('RGB'); cw, ch = src.width // 4, src.height // 2
os.makedirs('assets/warianty', exist_ok=True); n = 0
for row in range(2):
    for col in range(4):
        n += 1; m = 14
        cell = src.crop((col * cw + m, row * ch + m, (col + 1) * cw - m, (row + 1) * ch - m)); cell.save('/tmp/_c.png')
        fit('/tmp/_c.png', 1, 2).save('assets/warianty/energy_drink_%d.png' % n)
fit('mag/byk/byk_zgrzewka_4_puszek_w_folii.webp'.replace('.webp', '.webp'), 2, 2).save('assets/przedmioty/energy_pack.png')
fit('/tmp/_c.png', 1, 2).save('assets/przedmioty/energy_drink.png')
J = 'assets/warianty/_liczba.json'; d = json.load(open(J)); d['energy_drink'] = 8; json.dump(d, open(J, 'w'))
print('ok', n)
