# build_hr_pk.py: atlas hi-res plecaków (5x, kafle 120x160 z assets/plecaki_hr) -> assets/hr/chars_pk.webp/.json; klucze jak kafle 1x w assets/plecaki.png
import json, numpy as np
from PIL import Image
from scipy import ndimage
V = ['p1', 'p2', 'p3', 'p3b', 'p3c', 'p4']; W, H, P = 120, 160, 4
CW, CH = W + 2 * P, H + 2 * P
A = np.zeros((CH * len(V), CW * 8, 4), np.uint8); K = {}
for r, v in enumerate(V):
    for k in range(8):
        t = np.asarray(Image.open(f'assets/plecaki_hr/{v}_{k}.png').convert('RGBA'))
        x, y = k * CW + P, r * CH + P
        A[y:y + H, x:x + W] = t; K[f'{v}:{k * 24},{r * 32}'] = [x, y, W, H]
m = A[..., 3] > 0
idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
rgb = A[..., :3][idx[0], idx[1]]
out = np.concatenate([np.where(m[..., None], A[..., :3], rgb), A[..., 3:]], -1)
Image.fromarray(out, 'RGBA').save('assets/hr/chars_pk.webp', quality=88, alpha_quality=100, method=6)
json.dump({'S': 5, 'w': out.shape[1], 'h': out.shape[0], 'k': K}, open('assets/hr/chars_pk.json', 'w'), separators=(',', ':'))
print(out.shape, len(K))
