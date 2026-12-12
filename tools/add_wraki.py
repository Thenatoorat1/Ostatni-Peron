"""Dokłada na ulicę kilka wraków z mag/pojazdy2 (arkusze 2x2 na magencie, 4 widoki kamery) do istniejącego assets/world*.
Kopia kolizyjnego wraku samochodu jest przesuwana na nowe miejsce, a widoki generuje car_views.add_car_views.
Uruchamiać z katalogu głównego repo raz (skrypt sam pomija wraki już dodane: znacznik 'nowy_wrak')."""
import sys, copy, os
sys.path.insert(0, os.path.dirname(__file__))
from worldkit import *
from car_views import add_car_views
w = World.load('assets/')
if any(o.get('nowy_wrak') for o in w.objects):
    print('już dodane'); sys.exit()
base = [o for o in w.objects if o['name'] == 'Wrak samochodu' and o.get('pv') is None][0]
bc = [(base['fp'][0] + base['fp'][2]) / 2, (base['fp'][1] + base['fp'][3]) / 2]
# (arkusz, środek x, środek y, szerokość sprite'a)
PLAN = [('izometryczny_obrot_zardzewialego_vana_2', None), ]
SPOTS = [('obraz_chatgpt_11_gru_2026_09_36_39_1', 130, 326, 104),   # hatchback na poboczu drogi
         ('obraz_chatgpt_11_gru_2026_09_36_40_2', 545, 348, 124),   # van
         ('obraz_chatgpt_11_gru_2026_09_36_42_4', 430, 520, 128),   # minibus
         ('obraz_chatgpt_11_gru_2026_09_36_41_3', 255, 610, 112),   # kombi
         ('obrot_wokol_zardzewialego_wraku_samochodu', 500, 470, 112)]  # sedan
def hits(cx, cy):
    r = [cx - 14, cy - 14, cx + 14, cy + 14]
    for o in w.objects:
        f = o.get('fp')
        if not f or o.get('pv') is not None or o is base: continue
        if f[0] < r[2] and f[2] > r[0] and f[1] < r[3] and f[3] > r[1]: return o['name']
    return None
n = 0
for name, cx, cy, wd in SPOTS:
    h = hits(cx, cy)
    if h: print('pomijam', name, 'koliduje z', h); continue
    c = copy.deepcopy(base)
    w.translate(c, cx - bc[0], cy - bc[1]); c['nowy_wrak'] = True
    w.objects.append(c)
    add_car_views(w, 'mag/pojazdy2/' + name + '.webp', wd, car=c)
    # widoki dziedziczą znacznik, żeby ponowne uruchomienie było no-op
    for o in w.objects[-4:]: o['nowy_wrak'] = True
    n += 1
w.save('assets/')
print('dodano wraków:', n)
