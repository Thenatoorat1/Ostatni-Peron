"""Czyści wgrane widoki drzew (sosna i brzoza, 4 obroty kamery) do mag/drzewa_4_widoki/{gatunek}_{0,90,180,270}.png:
- alfa: odcięcie jasnej obwódki i drobnej siatki (alfa < ~70 znika, 70-190 rozciągnięte), usunięcie drobnych odprysków,
- kolor w półprzezroczystych/przezroczystych pikselach dopełniony kolorem najbliższego pełnego piksela (bez jasnego halo),
- wszystkie widoki skalowane tak, by drzewo miało tę samą wysokość (spójny rozmiar przy obrocie).
Użycie: python3 tools/prep_trees.py KATALOG_ZRODEL  (pliki o nazwach z wgrania)"""
import sys, glob, os
import numpy as np
from PIL import Image
from scipy import ndimage
SRC = sys.argv[1] if len(sys.argv) > 1 else '/mnt/user-data/uploads'
MAP = {  # (gatunek, kąt) -> fragment nazwy pliku
    ('sosna', 0): 'Samotna_sosna', ('sosna', 90): 'po_obrocie_o_90', ('sosna', 180): 'Odwr_cona_sosna', ('sosna', 270): 'Sosna_zwyczajna_w_izometrycznym',
    ('brzoza', 0): 'Samotna_srebrna_brzoza', ('brzoza', 90): 'Obr_cona_srebrna_brzoza', ('brzoza', 180): 'Odwr_cona_srebrna_brzoza', ('brzoza', 270): 'widok_270',
    ('martwe', 0): 'Samotne_martwe', ('martwe', 90): 'Zw_glone_drzewo', ('martwe', 180): 'Ty__martwego', ('martwe', 270): 'Obumar_e_drzewo'}
OUT = 'mag/drzewa_4_widoki/'; os.makedirs(OUT, exist_ok=True)
TH = 1400
for sp in ('sosna', 'brzoza', 'martwe'):
    for ang in (0, 90, 180, 270):
        f = [x for x in glob.glob(SRC + '/*') if MAP[(sp, ang)] in x][0]
        a = np.asarray(Image.open(f).convert('RGBA')).copy()
        al = a[..., 3].astype(np.float32)
        al2 = np.clip((al - 70) / 120, 0, 1)
        lab, n = ndimage.label(al2 > .5)
        if n:
            sz = ndimage.sum(np.ones_like(al2), lab, range(1, n + 1)); keep = np.zeros(n + 1, bool); keep[1:] = sz > 400
            al2 *= keep[lab]
        solid = al >= 230
        idx = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
        rgb = np.where(solid[..., None], a[..., :3], a[..., :3][idx[0], idx[1]])
        o = np.dstack([rgb, np.round(al2 * 255).astype(np.uint8)]).astype(np.uint8)
        ys, xs = np.nonzero(al2 > .5); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        im = Image.fromarray(o, 'RGBA').crop((x0, y0, x1, y1))
        k = TH / im.height; im = im.resize((max(1, round(im.width * k)), TH), Image.LANCZOS)
        im.save(OUT + f'{sp}_{ang}.png'); print(sp, ang, im.size)
