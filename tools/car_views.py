"""Wrak samochodu z 4 stron: 4 sprite'y (po jednym na widok kamery) z mag/sklep_src/wrak_auta_4.png (siatka 2x2: widok 0..3).
Silnik pokazuje tylko ten sprite, który odpowiada bieżącemu obrotowi kamery (rotShow), przesuwając go na obrócone miejsce.
Oryginalny obiekt zostaje jako niewidoczny kolizyjny/lootowy (rotShow=[])."""
import numpy as np
from PIL import Image
from scipy import ndimage
from patch_sklep_lib import key_magenta, crop_scale, sharpen, hsv

HRC = {}   # klucz wspólnego sprite'a hi-res -> indeks w HR
HRMAX = 400
HR = []   # (r, m) sprite'y w S-krotnej rozdzielczości; indeks = o['hr'] (atlas buduje tools/add_wraki.py)
HRS = 3

def add_car_views(w, path, width0=112, car=None, rot=0, cells=None, hr_cell=None, hr_key=None, hr_mir=False, hr_cells=None, hr_keys=None, base_band=1):
    """hr_cells/hr_keys: osobny sprite hi-res (i klucz współdzielenia) dla każdego z 4 widoków kamery (drzewa 4-widokowe)"""
    car = car or [o for o in w.objects if o['name'] == 'Wrak samochodu'][0]
    fp0 = list(car['fp']); RC = w.W / 2.0
    rp = lambda x, y: (RC - (y - RC), RC + (x - RC))
    img = Image.open(path).convert('RGB') if cells is None else None; cw, ch = (img.width // 2, img.height // 2) if img else (0, 0)
    sprites = []; hsprites = []; scale = None
    for k in range(4):
        cell = img.crop(((k % 2) * cw, (k // 2) * ch, (k % 2) * cw + cw, (k // 2) * ch + ch)) if cells is None else cells[k]; cell.save('/tmp/_cell.png')
        rgb, al = key_magenta('/tmp/_cell.png')
        if scale is None:
            ys, xs = np.nonzero(al > .5); scale = width0 / (xs.max() - xs.min())
        grade = lambda r: np.clip((r.mean(2, keepdims=True) + (r - r.mean(2, keepdims=True)) * 1.05) * np.array([.9, .86, .8]), 0, 255)
        r, m, _ = crop_scale(rgb, al, scale); r = grade(sharpen(r))
        if hr_cell is None and not hr_cells:
            rh, mh, _ = crop_scale(rgb, al, scale * HRS); rh = grade(sharpen(rh)); hsprites.append((rh, mh))
        sprites.append((r, m))
    sprites = [sprites[(k + rot) % 4] for k in range(4)]; hsprites = [hsprites[(k + rot) % 4] for k in range(4)] if hsprites else []
    OX, OY = w.OX, w.OY
    c0 = ((fp0[0] + fp0[2]) / 2, (fp0[1] + fp0[3]) / 2); fp = fp0[:]; cc = c0
    out = []
    for k in range(4):
        r, m = sprites[k]
        hc = hr_cells[k] if hr_cells else hr_cell; hk = hr_keys[k] if hr_keys else hr_key
        if k:
            p1 = rp(fp[0], fp[1]); p2 = rp(fp[2], fp[3]); fp = [min(p1[0], p2[0]), min(p1[1], p2[1]), max(p1[0], p2[0]), max(p1[1], p2[1])]
            cc = rp(*cc)
        Dx, Dy = cc[0] - c0[0], cc[1] - c0[1]
        X1, Y1 = fp[2], fp[3]
        h, wd = m.shape; ys, xs = np.nonzero(m); by = ys.max(); bx = int(np.round(xs[ys >= by - base_band].mean()))
        fsx = (X1 - Y1) * 2 + OX; fsy = X1 + Y1 + OY
        px0 = int(round(fsx - bx)); py0 = int(round(fsy - by))
        yy, xx = np.mgrid[0:h, 0:wd]; sx = xx + px0 + .5; sy = yy + py0 + .5
        x0r = ((sx - OX) / 2 + (sy - OY)) / 2; y0r = ((sy - OY) - (sx - OX) / 2) / 2
        t = np.maximum(np.minimum(X1 - x0r, Y1 - y0r), 0); dep = x0r + y0r + 3 * t - (Dx + Dy)
        H_, S_, V_ = hsv(r); darkgl = (V_ < .27) & (S_ < .38); bluegl = (r[..., 2] > r[..., 0] + 6) & (S_ < .4) & (V_ > .3)
        mt = np.full(m.shape, 8, np.uint8); mt[(bluegl | (darkgl & (V_ > .1))) & (t > np.percentile(t[m], 45))] = 7
        col = np.dstack([np.clip(r, 0, 255), m * 255]).astype(np.uint8); col[~m] = 0
        from PIL import Image as _I
        if hc is None:
            rh, mh = hsprites[k]
            rr = np.dstack([np.clip(rh, 0, 255), mh * 255]).astype(np.uint8)
            rr = np.array(_I.fromarray(rr, 'RGBA').resize((wd * HRS, h * HRS), _I.LANCZOS)); HR.append(rr); hidx = len(HR) - 1; hs = float(HRS)
        else:
            if hk not in HRC:
                hc.save('/tmp/_cell.png'); rgb0, al0 = key_magenta('/tmp/_cell.png'); ys0, xs0 = np.nonzero(al0 > .5)
                sc = min(1.0, HRMAX / max(xs0.max() - xs0.min(), ys0.max() - ys0.min()))
                rc, mc, _ = crop_scale(rgb0, al0, sc); rc = np.clip((rc.mean(2, keepdims=True) + (rc - rc.mean(2, keepdims=True)) * 1.05) * np.array([.9, .86, .8]), 0, 255)
                HR.append(np.dstack([np.clip(rc, 0, 255), mc * 255]).astype(np.uint8)); HRC[hk] = len(HR) - 1
            hidx = HRC[hk]; hh, hw_ = HR[hidx].shape[:2]; hs = float(np.sqrt((hw_ / wd) * (hh / h)))
        o = {k_: v for k_, v in car.items() if k_ not in ('layers', 'x0', 'y0', 'w', 'h')}
        o.update(x0=px0 - int(round(2 * (Dx - Dy))), y0=py0 - int(round(Dx + Dy)), w=wd, h=h, blocks=False, pv=k, rotShow=[k], fp=fp0[:], hr=hidx, hrs=hs, hrm=int(hr_mir) if hc is not None else 0,
                 layers=[dict(col=col, dep=dep, zh=t, mt=np.where(m, mt, 0).astype(np.uint8))])
        out.append(o)
    car['rotShow'] = []           # niewidoczny kolizyjny oryginał
    w.objects.extend(out)
    print('wrak z 4 stron:', [(o['w'], o['h']) for o in out])
