# arkusz 8 kierunków dla plecaków/kieszeni + GIF kołysania (render_prop.py)
from PIL import Image, ImageDraw
import os
B = (130, 126, 118)
names = [('p1', 'Plecak 1 – startowy (mały)'), ('p2', 'Plecak 2 – większy, zwykły'), ('p3', 'Plecak 3 – wojskowy MOLLE'), ('p3b', 'Wojskowy +2 kieszenie'), ('p3c', 'Wojskowy +4 kieszenie'), ('p4', 'Plecak 4 – górski, duży'), ('k1', 'Kieszeń: ładunki/narzędzia'), ('k2', 'Kieszeń: manierka'), ('k3', 'Kieszeń: apteczka')]
CW, CH = 120, 160       # komórka (px) – skala 1:1 z renderu SS=5
def crop(im): return im.convert('RGBA').crop((320 - CW // 2, 560 - CH + 0 - 40, 320 + CW // 2, 560 - 40 + 0 + 0)) if False else im.convert('RGBA').crop((320 - CW // 2, 382, 320 + CW // 2, 382 + CH))
sheet = Image.new('RGB', (CW * 8 + 150, CH * len(names)), B); d = ImageDraw.Draw(sheet)
from PIL import ImageFont
try: FNT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)
except Exception: FNT = None
for r, (n, label) in enumerate(names):
    d.text((6, r * CH + 8), label, fill=(255, 255, 255), font=FNT)
    for k in range(8):
        im = Image.open(f'/tmp/pr/{n}/prev_0_{k}.png'); c = crop(im); sheet.paste(c, (150 + k * CW, r * CH), c)
        if os.path.isdir('assets/plecaki_hr'): c.save(f'assets/plecaki_hr/{n}_{k}.png')
sheet.save('/tmp/plecaki_arkusz.png')
# GIF kołysania: wszystkie wersje obok siebie, dir 6
sw = ['p1', 'p2', 'p3', 'p3c', 'p4']; CW2, CH2 = 130, 165
frames = []
for f in range(12):
    g = Image.new('RGB', (CW2 * len(sw), CH2), B)
    for i, n in enumerate(sw):
        im = Image.open(f'/tmp/pr/{n}_sway/prev_{f}_6.png').convert('RGBA').crop((320 - CW2 // 2, 382, 320 + CW2 // 2, 382 + CH2)); g.paste(im, (i * CW2, 0), im)
    frames.append(g.resize((g.width * 2, g.height * 2), Image.LANCZOS))
q = [f.quantize(128, dither=Image.NONE) for f in frames]
q[0].save('/tmp/plecaki_kolysanie.gif', save_all=True, append_images=q[1:], duration=80, loop=0, optimize=True)
# GIF obrotu (turntable) tych samych
fr = []
for k in range(8):
    g = Image.new('RGB', (CW2 * len(sw), CH2), B)
    for i, n in enumerate(sw):
        im = Image.open(f'/tmp/pr/{n}/prev_0_{k}.png').convert('RGBA').crop((320 - CW2 // 2, 382, 320 + CW2 // 2, 382 + CH2)); g.paste(im, (i * CW2, 0), im)
    fr.append(g.resize((g.width * 2, g.height * 2), Image.LANCZOS))
q = [f.quantize(128, dither=Image.NONE) for f in fr]
q[0].save('/tmp/plecaki_obrot.gif', save_all=True, append_images=q[1:], duration=160, loop=0, optimize=True)
