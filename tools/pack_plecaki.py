# pack_plecaki.py: sprite'y plecaków (assets/plecaki_hr, 5x, 120x160, kotwica: środek bryły) -> atlas gry assets/plecaki.png (24x32 na kierunek) + ikony ekwipunku assets/przedmioty/plecak_*.png
import os, numpy as np
from PIL import Image
V = ['p1', 'p2', 'p3', 'p3b', 'p3c', 'p4']
ICON = {'p1': (2, 2), 'p2': (2, 3), 'p3': (3, 3), 'p3b': (3, 3), 'p3c': (3, 3), 'p4': (3, 4)}
def down(im, f):
    a = np.asarray(im.convert('RGBA')).astype(np.float64) / 255; w, h = a.shape[1] // f, a.shape[0] // f
    a = a[:h * f, :w * f]; al = a[..., 3].reshape(h, f, w, f).mean((1, 3)); pre = (a[..., :3] * a[..., 3:]).reshape(h, f, w, f, 3).sum((1, 3)) / (f * f)
    rgb = pre / np.maximum(al, 1e-6)[..., None]; o = np.zeros((h, w, 4)); o[..., :3] = rgb; o[..., 3] = np.where(al > .4, 1, 0)
    return Image.fromarray((o * 255 + .5).astype(np.uint8), 'RGBA')
atlas = Image.new('RGBA', (24 * 8, 32 * len(V)))
for r, v in enumerate(V):
    for k in range(8):
        atlas.paste(down(Image.open(f'assets/plecaki_hr/{v}_{k}.png'), 5), (k * 24, r * 32))
atlas.save('assets/plecaki.png', optimize=True)
for v in V:
    im = Image.open(f'assets/plecaki_hr/{v}_5.png').convert('RGBA'); im = im.crop(im.getbbox())
    cw, ch = ICON[v]; W, H = cw * 96, ch * 96; s = min((W - 16) / im.width, (H - 16) / im.height)
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    o = Image.new('RGBA', (W, H)); o.paste(im, ((W - im.width) // 2, (H - im.height) // 2), im)
    o.save(f'assets/przedmioty/plecak_{v}.png', optimize=True)
print('ok')
