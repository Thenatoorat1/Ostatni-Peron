"""Dokłada na ulicę kilka wraków z mag/pojazdy2 (arkusze 2x2 na magencie, 4 widoki kamery) do istniejącego assets/world*.
Kopia kolizyjnego wraku samochodu jest przesuwana na nowe miejsce, a widoki generuje car_views.add_car_views.
Uruchamiać z katalogu głównego repo raz (skrypt sam pomija wraki już dodane: znacznik 'nowy_wrak')."""
import sys, copy, os
sys.path.insert(0, os.path.dirname(__file__))
from worldkit import *
from car_views import add_car_views, HR, HRS
w = World.load('assets/')
w.objects = [o for o in w.objects if not o.get('nowy_wrak')]   # przebudowa od zera (nowa orientacja + atlas hi-res)
base = [o for o in w.objects if o['name'] == 'Wrak samochodu' and o.get('pv') is None][0]
bc = [(base['fp'][0] + base['fp'][2]) / 2, (base['fp'][1] + base['fp'][3]) / 2]
# Ulica biegnie wzdłuż osi X (y ok. 300..375). Widoki 1 i 3 arkusza mają długą oś wzdłuż X, 0 i 2 wzdłuż Y.
# (arkusz, środek x, środek y, szerokość sprite'a, widok startowy = orientacja)
SPOTS = [('obraz_chatgpt_11_gru_2026_09_36_39_1', 130, 318, 104, 1),   # hatchback, na ulicy, wzdłuż
         ('obraz_chatgpt_11_gru_2026_09_36_40_2', 545, 352, 124, 3),   # van, na ulicy, w drugą stronę
         ('obraz_chatgpt_11_gru_2026_09_36_41_3', 300, 346, 112, 1),   # kombi, na ulicy
         ('obraz_chatgpt_11_gru_2026_09_36_43_5', 415, 322, 112, 3),   # na ulicy
         ('obraz_chatgpt_11_gru_2026_09_36_42_4', 430, 520, 128, 2),   # minibus, w poprzek, na trawie
         ('obraz_chatgpt_11_gru_2026_09_36_44_6', 255, 610, 112, 0),   # w poprzek, poza ulicą
         ('obrot_wokol_zardzewialego_wraku_samochodu', 500, 470, 112, 1)]  # sedan wzdłuż
def hits(cx, cy):
    r = [cx - 14, cy - 14, cx + 14, cy + 14]
    for o in w.objects:
        f = o.get('fp')
        if not f or o.get('pv') is not None or o is base: continue
        if f[0] < r[2] and f[2] > r[0] and f[1] < r[3] and f[3] > r[1]: return o['name']
    return None
n = 0
for name, cx, cy, wd, rot in SPOTS:
    h = hits(cx, cy)
    if h: print('pomijam', name, 'koliduje z', h); continue
    c = copy.deepcopy(base)
    w.translate(c, cx - bc[0], cy - bc[1]); c['nowy_wrak'] = True
    w.objects.append(c)
    add_car_views(w, 'mag/pojazdy2/' + name + '.webp', wd, car=c, rot=rot)
    # widoki dziedziczą znacznik, żeby ponowne uruchomienie było no-op
    for o in w.objects[-4:]: o['nowy_wrak'] = True
    n += 1
w.save('assets/')
# atlas hi-res: sprite'y w S-krotnej rozdzielczości, kolor pod przezroczystością dopełniony (bez ciemnych obwódek w mipmapach)
import json, numpy as np
from PIL import Image
from scipy import ndimage
PAD = 8; AW = 4096; x = y = rowh = 0; rects = []; sheets = []
for r in HR:
    h, wd = r.shape[:2]
    if x + wd + PAD > AW: x = 0; y += rowh + PAD; rowh = 0
    rects.append([x, y, wd, h]); x += wd + PAD; rowh = max(rowh, h)
AH = 1
while AH < y + rowh + PAD: AH *= 2
atlas = np.zeros((AH, AW, 4), np.uint8)
for r, (ax, ay, wd, h) in zip(HR, rects):
    a = r[..., 3] > 127
    idx = ndimage.distance_transform_edt(~a, return_distances=False, return_indices=True)
    rgb = r[..., :3][idx[0], idx[1]]
    atlas[ay:ay + h, ax:ax + wd, :3] = rgb; atlas[ay:ay + h, ax:ax + wd, 3] = r[..., 3]
Image.fromarray(atlas, 'RGBA').save('assets/hr_obj.webp', quality=90, alpha_quality=100, method=4)
json.dump({'S': HRS, 'w': AW, 'h': AH, 'r': rects}, open('assets/hr_obj.json', 'w'))
print('atlas', AW, AH, len(rects))
print('dodano wraków:', n)
