"""Poprawia atlas hi-res assets/hr_obj.webp: w półprzezroczystych i przezroczystych teksel kolor jest zastępowany
kolorem najbliższego prawie-nieprzezroczystego piksela; różowe (magenta) piksele są domalowywane sąsiednim kolorem (bez różowej/ciemnej obwódki przy filtrowaniu i mipmapach).
Uruchamiać z katalogu głównego repo; idempotentne."""
import json, numpy as np
from PIL import Image
from scipy import ndimage
im = np.asarray(Image.open('assets/hr_obj.webp').convert('RGBA')).copy()
for x, y, w, h in json.load(open('assets/hr_obj.json'))['r']:
    c = im[y:y + h, x:x + w]; a = c[..., 3]
    R, G, B = (c[..., i].astype(int) for i in range(3))
    pink = (B > G + 8) & (R > G + 25)   # różowy spill klucza magenta
    solid = (a >= 200) & ~pink
    if not solid.any(): continue
    idx = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    fixed = c[idx[0], idx[1], :3]
    c[..., :3] = np.where(solid[..., None], c[..., :3], fixed)
Image.fromarray(im, 'RGBA').save('assets/hr_obj.webp', quality=92, alpha_quality=100, method=4)
print('ok')
