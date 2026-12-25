"""Dokłada na ulicę kilka wraków z mag/pojazdy2 (arkusze 2x2 na magencie, 4 widoki kamery) do istniejącego assets/world*.
Kopia kolizyjnego wraku samochodu jest przesuwana na nowe miejsce, a widoki generuje car_views.add_car_views.
Uruchamiać z katalogu głównego repo raz (skrypt sam pomija wraki już dodane: znacznik 'nowy_wrak')."""
import sys, copy, os
sys.path.insert(0, os.path.dirname(__file__))
from worldkit import *
from car_views import add_car_views, HR, HRS
w = World.load('assets/')
for o in w.objects:
    if o.get('zastapiony'): o.pop('zastapiony'); o.pop('rotShow', None)
w.objects = [o for o in w.objects if not o.get('nowy_wrak')]   # przebudowa od zera (nowa orientacja + atlas hi-res)
base = [o for o in w.objects if o['name'] == 'Wrak samochodu' and o.get('pv') is None][0]
bc = [(base['fp'][0] + base['fp'][2]) / 2, (base['fp'][1] + base['fp'][3]) / 2]
# Ulica biegnie wzdłuż osi X (y ok. 300..375). Widoki 1 i 3 arkusza mają długą oś wzdłuż X, 0 i 2 wzdłuż Y.
# (arkusz, środek x, środek y, szerokość sprite'a, widok startowy = orientacja)
SPOTS = [('obraz_chatgpt_11_gru_2026_09_36_39_1', 130, 318, 104, 1),   # hatchback, na ulicy, wzdłuż
         ('obraz_chatgpt_11_gru_2026_09_36_40_2', 545, 352, 124, 3),   # van, na ulicy, w drugą stronę
         ('obraz_chatgpt_11_gru_2026_09_36_41_3', 300, 346, 112, 1),   # kombi, na ulicy
         ('obraz_chatgpt_11_gru_2026_09_36_43_5', 415, 322, 56, 3, 'Motocykl'),   # motocykl (ok. 2 m), na ulicy
         ('obraz_chatgpt_11_gru_2026_09_36_42_4', 430, 520, 128, 2),   # minibus, w poprzek, na trawie
         ('obraz_chatgpt_11_gru_2026_09_36_44_6', 255, 610, 34, 0, 'Hulajnoga'),   # hulajnoga elektryczna (ok. 1,2 m)
         ('obrot_wokol_zardzewialego_wraku_samochodu', 500, 470, 112, 1)]  # sedan wzdłuż
def hits(cx, cy):
    r = [cx - 14, cy - 14, cx + 14, cy + 14]
    for o in w.objects:
        f = o.get('fp')
        if not f or o.get('pv') is not None or o is base: continue
        if f[0] < r[2] and f[2] > r[0] and f[1] < r[3] and f[3] > r[1]: return o['name']
    return None
n = 0
for name, cx, cy, wd, rot, *kind in SPOTS:
    h = hits(cx, cy)
    if h: print('pomijam', name, 'koliduje z', h); continue
    if kind:   # mały pojazd: kolizja jak beczka, nie jak auto
        sb = [o for o in w.objects if o['name'] == 'Beczka' and o.get('pv') is None and not o.get('nowy_wrak')][0]
        sc = [(sb['fp'][0] + sb['fp'][2]) / 2, (sb['fp'][1] + sb['fp'][3]) / 2]
        c = copy.deepcopy(sb); w.translate(c, cx - sc[0], cy - sc[1]); c['name'] = kind[0]
    else:
        c = copy.deepcopy(base); w.translate(c, cx - bc[0], cy - bc[1])
    c['nowy_wrak'] = True
    w.objects.append(c)
    add_car_views(w, 'mag/pojazdy2/' + name + '.webp', wd, car=c, rot=rot)
    # widoki dziedziczą znacznik, żeby ponowne uruchomienie było no-op
    for o in w.objects[-4:]: o['nowy_wrak'] = True
    n += 1
# ---- rekwizyty z mag/elementy_map: hi-res w miejscu starych beczek/skrzyń/opon/worków + znaki wzdłuż ulicy ----
import random
from PIL import ImageOps
from props_lib import components
rng = random.Random(7)
EM = 'mag/elementy_map/'
ind = components(EM + 'izometryczne_rekwizyty_przemyslowe_33.webp')   # 0 skrzynia 1 dwie skrzynie 2 beczka rdzawa 3 beczka niebieska 4 worki 5 opony 6 skrzynka 7 deski 8 kartony
A = components(EM + 'zniszczone_znaki_i_slupy_infrastruktury_2.webp')
B = components(EM + 'zardzewiale_znaki_i_infrastruktura_drogowa_1.webp')
Dd = components(EM + 'tyly_zardzewialych_znakow_drogowych.webp')
def bw(cell):
    import numpy as np
    from props_lib import mag_mask
    ys, xs = np.nonzero(mag_mask(cell)); return xs.max() - xs.min(), ys.max() - ys.min()
def put(o, cell, wd, mirror=None):
    mir = (rng.random() < .5) if mirror is None else mirror; cell0 = cell
    if mir: cell = ImageOps.mirror(cell)
    o['zastapiony'] = True
    add_car_views(w, None, wd, car=o, cells=[cell] * 4, hr_cell=cell0, hr_key=id(cell0), hr_mir=mir)
    for v in w.objects[-4:]: v['nowy_wrak'] = True
REPL = {'Beczka': [ind[2], ind[2], ind[3]], 'Skrzynie': [ind[0], ind[1], ind[8], ind[0]], 'Opony': [ind[5]], 'Worki z piaskiem': [ind[4]]}
nrep = 0
for o in list(w.objects):
    if o.get('pv') is not None or o.get('nowy_wrak') or o['name'] not in REPL or not o.get('fp'): continue
    cell = rng.choice(REPL[o['name']]); put(o, cell, max(14, o['w'] * (1.0 if o['name'] != 'Beczka' else 1.05))); nrep += 1
lamp = [o for o in w.objects if o['name'] == 'Latarnia' and o.get('pv') is None]
if lamp: put(lamp[0], B[7], 58); nrep += 1
print('podmieniono rekwizytów:', nrep)
HP = 'mag/hires_pustkowie/'
def comps2(n, **k): return components(HP + n + '.webp', minarea=6000, dil=9, **k)
def area(c):
    import numpy as np
    from props_lib import mag_mask
    return int(mag_mask(c).sum())
sosny, brzozy, martwe = comps2('sosny_4_warianty'), comps2('brzozy_4_warianty'), comps2('martwe_drzewa_4_warianty')
krz = comps2('krzaki_zielone_i_suche_8'); trawa = comps2('trawa_kepy_6'); glazy = comps2('glazy_4_warianty')
plyta, gruz = comps2('plyta_betonowa_4_obroty'), comps2('gruz_4_warianty')
bar, drut = comps2('bariera_betonowa_4_obroty'), comps2('zasieki_z_drutu_4_obroty')
paliwo, zar = comps2('beczka_z_paliwem_4_obroty'), comps2('beczka_z_zarem_4_obroty')
kont, kosz = comps2('kontener_na_smieci_4_obroty'), comps2('kosz_uliczny_4_obroty')
sejf = sorted(comps2('sejf_podlogowy_4_obroty'), key=area)[-4:]; robot = comps2('wrak_robota_4_obroty')
# nazwa -> (lista komórek, tryb): 'h' = zachowaj wysokość starego sprite'a, 'w' = zachowaj szerokość, 'wx' = j.w. + lustro zależne od osi długiej
SPEC = {'Sosna': ([sosny[0], sosny[2], sosny[3], sosny[3], sosny[0], sosny[2], sosny[1]], 'h'), 'Brzoza': (brzozy, 'h'), 'Martwe drzewo': (martwe, 'h'),
        'Krzak': (krz[:4], 'w'), 'Suchy krzak': (krz[4:], 'w'), 'Trawa': (trawa, 'w'), 'Głazy': (glazy, 'w'), 'Płyta betonowa': (plyta, 'w'), 'Gruz': (gruz, 'w'),
        'Bariera betonowa': (bar, 'wx'), 'Zasieki': (drut, 'wx'), 'Beczka z paliwem': ([paliwo[0], paliwo[1]], 'w'), 'Beczka z ogniskiem': ([zar[0], zar[2]], 'w'),
        'Kontener na śmieci': (kont, 'w'), 'Kosz na śmieci': (kosz, 'w'), 'Wrak robota': (robot, 'w')}
# ---- drzewa z prawdziwymi widokami na każdy obrót kamery (mag/drzewa_4_widoki, patrz tools/prep_trees.py) ----
import car_views
rng2 = random.Random(11)
def _on_magenta(path):
    im = Image.open(path).convert('RGBA'); bg = Image.new('RGBA', im.size, (255, 0, 255, 255)); bg.alpha_composite(im)
    pad = Image.new('RGB', (im.width + 80, im.height + 80), (255, 0, 255)); pad.paste(bg.convert('RGB'), (40, 40)); return pad
TREE4 = {sp: [_on_magenta('mag/drzewa_4_widoki/%s_%d.png' % (sp, a_)) for a_ in (0, 90, 180, 270)] for sp in ('sosna', 'brzoza', 'martwe')}
TREE_SHARE = {'Sosna': ('sosna', .55), 'Brzoza': ('brzoza', .55), 'Martwe drzewo': ('martwe', .85)}   # reszta drzew zostaje przy starych wariantach
def put_tree(o, sp, wd, mir):
    """4 widoki: obrót kamery k pokazuje widok drzewa o k*90 stopni; lustro odwraca kolejność widoków"""
    cells = TREE4[sp]; j = [((4 - k) % 4) if mir else k for k in range(4)]
    one = [ImageOps.mirror(cells[x]) if mir else cells[x] for x in j]
    o['zastapiony'] = True
    car_views.HRMAX = 560
    add_car_views(w, None, wd, car=o, cells=one, hr_cells=[cells[x] for x in j], hr_keys=[(sp, x) for x in j], hr_mir=mir, base_band=4)
    car_views.HRMAX = 400
    for v in w.objects[-4:]: v['nowy_wrak'] = True
n2 = 0
for o in list(w.objects):
    if o.get('pv') is not None or o.get('nowy_wrak') or o.get('zastapiony') or o['name'] not in SPEC or not o.get('fp'): continue
    cells, mode = SPEC[o['name']]; cell = rng.choice(cells); bwid, bh = bw(cell)
    if o['name'] in TREE_SHARE and rng2.random() < TREE_SHARE[o['name']][1]:
        sp = TREE_SHARE[o['name']][0]; bw0, bh0 = bw(TREE4[sp][0]); mir_t = rng2.random() < .5
        put_tree(o, sp, o['h'] * .95 * rng2.uniform(.92, 1.1) * bw0 / bh0, mir_t); n2 += 1; continue
    if mode == 'h': wd = o['h'] * .95 * bwid / bh; mir = None
    else: wd = max(14, o['w'] * (.95 if o['name'] not in ('Głazy', 'Trawa', 'Krzak', 'Suchy krzak') else 1.0)); mir = None
    if mode == 'wx': mir = (o['fp'][2] - o['fp'][0]) > (o['fp'][3] - o['fp'][1])   # długa oś X -> sprite z długą osią w dół-prawo
    put(o, cell, wd, mir); n2 += 1
print('podmieniono (hi-res pustkowie):', n2)

# znaki: (komórka, wysokość docelowa w px)
SIGNS = [(A[0], 74), (A[1], 74), (A[2], 76), (A[3], 78), (A[4], 74), (A[6], 74), (A[7], 76), (A[9], 104), (A[8], 100),
         (B[0], 70), (B[1], 74), (B[2], 70), (B[3], 76), (B[4], 70), (B[6], 72), (B[7], 76), (B[8], 80), (B[9], 78), (B[10], 74),
         (Dd[0], 70), (Dd[1], 74), (Dd[3], 76), (Dd[6], 72), (A[11], 92)]
lbase = [o for o in w.objects if o['name'] == 'Latarnia' and o.get('pv') is None][0]
lc = [(lbase['fp'][0] + lbase['fp'][2]) / 2, (lbase['fp'][1] + lbase['fp'][3]) / 2]
spots = []
for i in range(11):                                     # pobocze ulicy, obie strony
    spots.append((40 + i * 55 + rng.uniform(-12, 12), 293 + rng.uniform(-4, 4)))
    spots.append((55 + i * 55 + rng.uniform(-12, 12), 381 + rng.uniform(-4, 4)))
spots += [(rng.uniform(60, 620), rng.uniform(420, 600)) for _ in range(5)]
ns = 0
for cx, cy in spots:
    if hits(cx, cy): continue
    cell, th = rng.choice(SIGNS); bwid, bh = bw(cell)
    c = copy.deepcopy(lbase); w.translate(c, cx - lc[0], cy - lc[1]); c['name'] = 'Znak drogowy'
    w.objects.append(c); c['nowy_wrak'] = True
    put(c, cell, max(14, th * bwid / bh)); ns += 1
print('znaków:', ns)
w.save('assets/')
# atlas hi-res: sprite'y w S-krotnej rozdzielczości, kolor pod przezroczystością dopełniony (bez ciemnych obwódek w mipmapach)
import json, numpy as np
from PIL import Image
from scipy import ndimage
PAD = 6; AW = 4096; x = y = rowh = 0; rects = [None] * len(HR); sheets = []
for i in sorted(range(len(HR)), key=lambda i: -HR[i].shape[0]):    # pakowanie półkami od najwyższych
    h, wd = HR[i].shape[:2]
    if x + wd + PAD > AW: x = 0; y += rowh + PAD; rowh = 0
    rects[i] = [x, y, wd, h]; x += wd + PAD; rowh = max(rowh, h)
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
