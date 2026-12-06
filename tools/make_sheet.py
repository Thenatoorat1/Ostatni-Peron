# make_sheet.py: składa arkusz sprite'ów (wiersze = 8 kierunków silnika, kolumny = klatki) i GIF z części ciała. użycie: python3 tools/make_sheet.py RENDER_DIR NAZWA N_KLATEK [--rifle]
import sys, os
from PIL import Image
D, NAME, N = sys.argv[1], sys.argv[2], int(sys.argv[3]); RIFLE = '--rifle' in sys.argv
PN = ['legL', 'legR', 'torso', 'armL', 'armR', 'head'] + (['rifle'] if RIFLE else [])
BOX = (112, 100, 272, 316); W, H = BOX[2] - BOX[0], BOX[3] - BOX[1]
def frame(ph, rd):
    c = Image.new('RGBA', (384, 384), (0, 0, 0, 0))
    for k in PN:
        p = f'{D}/part_{ph}_{rd}_{k}.png'
        if os.path.exists(p): c.alpha_composite(Image.open(p).convert('RGBA'))
    return c.crop(BOX)
sheet = Image.new('RGBA', (W * N, H * 8), (0, 0, 0, 0)); fr = {}
for d in range(8):
    rd = (6 - d) % 8; fr[d] = []
    for ph in range(N):
        f = frame(ph, rd); fr[d].append(f); sheet.alpha_composite(f, (ph * W, d * H))
os.makedirs('mag/cyborg/sheets', exist_ok=True)
sheet.save(f'mag/cyborg/sheets/{NAME}_sheet.png')
# GIF: 8 kierunków obok siebie (2 rzędy po 4), tło szare
bg = (70, 66, 58, 255); gifs = []
for ph in range(N):
    g = Image.new('RGBA', (W * 4, H * 2), bg)
    for d in range(8): g.alpha_composite(fr[d][ph], ((d % 4) * W, (d // 4) * H))
    gifs.append(g.resize((W * 4 * 2, H * 2 * 2), Image.LANCZOS).convert('P', palette=Image.ADAPTIVE))
gifs[0].save(f'mag/cyborg/sheets/{NAME}_8dir.gif', save_all=True, append_images=gifs[1:], duration=90, loop=0, disposal=2)
print('ok', NAME)
