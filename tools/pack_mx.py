# pack_mx.py: zmniejsza części ciała z render_rig.py (PARTS=1, HR_SS=3) do skali gry i składa je buforem głębokości (jak silnik)
# użycie: python3 tools/pack_mx.py RENDER_DIR OUT_GIF [SS=3]
import sys, os, numpy as np
from PIL import Image
AX, AY = 64, 100
PN = ['legL', 'legR', 'torso', 'armL', 'armR', 'head', 'rifle']
def load(p):
    a = np.asarray(Image.open(p)); return a.astype(np.float64) / (65535.0 if a.dtype == np.uint16 else 255.0)
def tile(c, g, ss):
    """c: kolor RGBA, g: głębokość (R=(dep+64)/128, G=z/64), ss: nadpróbkowanie -> (rgb, mask, dep, zh) w skali gry"""
    h, w = c.shape[:2]; H, W = h // ss, w // ss
    def blk(a): return a[:H * ss, :W * ss].reshape(H, ss, W, ss, *a.shape[2:])
    al = blk(c[..., 3]).mean(axis=(1, 3)); pre = blk(c[..., :3] * c[..., 3:4]).sum(axis=(1, 3)); asum = blk(c[..., 3]).sum(axis=(1, 3))
    rgb = pre / np.maximum(asum, 1e-6)[..., None]
    m = (c[..., 3] > .5) & (g[..., 3] > .5); mv = blk(m.astype(float)); cnt = mv.sum(axis=(1, 3))
    dep = g[..., 0] * 128 - 64; zh = g[..., 1] * 64
    dd = (blk(dep) * mv).sum(axis=(1, 3)) / np.maximum(cnt, 1); zz = (blk(zh) * mv).sum(axis=(1, 3)) / np.maximum(cnt, 1)
    mm = (al >= .5) & (cnt > 0)
    return rgb, mm, np.where(mm, dd, 0), np.where(mm, zz, 0)
def compose(d, idx, R, ss, parts=PN, hide=()):
    S = 128; col = np.zeros((S, S, 3)); dep = np.full((S, S), -1e9); occ = np.zeros((S, S), bool)
    for k in parts:
        if k in hide: continue
        p = f'{R}/part_{idx}_{d}_{k}.png'
        if not os.path.exists(p): continue
        rgb, m, dd, zz = tile(load(p), load(f'{R}/partz_{idx}_{d}_{k}.png'), ss)
        sel = m & (dd > dep[:m.shape[0], :m.shape[1]]); dep[:m.shape[0], :m.shape[1]][sel] = dd[sel]; col[:m.shape[0], :m.shape[1]][sel] = rgb[sel]; occ[:m.shape[0], :m.shape[1]] |= sel
    return col, occ
if __name__ == '__main__':
    R, OUT = sys.argv[1], sys.argv[2]; ss = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    n = len([f for f in os.listdir(R) if f.startswith('prev_mx') and f.endswith('_1.png')]); frames = []
    for i in range(n):
        im = Image.new('RGB', (4 * 128 * 3, 2 * 128 * 3), (96, 98, 104))
        for d in range(8):
            col, occ = compose(d, i, R, ss)
            t = np.where(occ[..., None], col, 0.0); a = Image.fromarray((np.dstack([t, occ * 1.0]) * 255).astype(np.uint8), 'RGBA').resize((384, 384), Image.NEAREST)
            im.paste(a, ((d % 4) * 384, (d // 4) * 384), a)
        frames.append(im.quantize(128, dither=Image.NONE))
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=80, loop=0); print('ok', OUT, n)
