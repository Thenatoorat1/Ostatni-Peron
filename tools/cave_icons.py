"""Icons for the cave items (drawn, 192x192): Bury's dog tags, the 'Głębia' keycard, a neural module."""
from PIL import Image, ImageDraw, ImageFilter
S = 4; W = 192 * S // 2
def base(): return Image.new('RGBA', (800, 800), (0, 0, 0, 0))
def save(im, n):
    bb = im.getbbox(); im = im.crop(bb); L = max(im.size) + 24; out = Image.new('RGBA', (L, L), (0, 0, 0, 0)); out.alpha_composite(im, ((L - im.size[0]) // 2, (L - im.size[1]) // 2))
    out.resize((192, 192), Image.LANCZOS).save(f'assets/przedmioty/{n}.png')
def shadow(im, box_fn):
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(sh); box_fn(d, (0, 0, 0, 120)); sh = sh.filter(ImageFilter.GaussianBlur(10)); im.alpha_composite(sh)
# tags
im = base(); R = im.size[0]
def tags(d, c, off=(0, 0)):
    for (cx, cy, a) in [(300, 410, -12), (430, 440, 8)]:
        pass
d = ImageDraw.Draw(im)
shadow(im, lambda d, c: [d.rounded_rectangle((170, 250, 430, 520), 60, fill=c), d.rounded_rectangle((330, 290, 620, 560), 60, fill=c)])
d = ImageDraw.Draw(im)
d.arc((150, 60, 560, 420), 190, 350, fill=(150, 150, 140, 255), width=14)
for k in range(14):
    import math
    a = math.radians(190 + k * 12); x = 355 + 205 * math.cos(a); y = 240 + 180 * math.sin(a)
    d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(176, 176, 164, 255), outline=(90, 90, 84, 255))
for (x0, y0, x1, y1, tone) in [(170, 250, 430, 520, 168), (330, 290, 620, 560, 186)]:
    d.rounded_rectangle((x0, y0, x1, y1), 60, fill=(tone, tone, tone - 8, 255), outline=(70, 70, 66, 255), width=8)
    d.rounded_rectangle((x0 + 22, y0 + 22, x1 - 22, y1 - 22), 44, outline=(tone - 40, tone - 40, tone - 46, 255), width=5)
    d.ellipse((x0 + 100 if x0 < 200 else x0 + 40, y0 + 26, x0 + 134 if x0 < 200 else x0 + 74, y0 + 60), fill=(40, 40, 38, 255))
    for i, w_ in enumerate((150, 110, 140)): d.rounded_rectangle((x0 + 38, y0 + 100 + i * 46, x0 + 38 + w_, y0 + 124 + i * 46), 8, fill=(88, 88, 82, 255))
d.ellipse((470, 440, 560, 520), fill=(130, 24, 20, 150)); d.ellipse((200, 330, 250, 380), fill=(110, 22, 18, 120))
save(im, 'bury_tags')
# keycard
im = base(); shadow(im, lambda d, c: d.rounded_rectangle((110, 170, 690, 520), 36, fill=c)); d = ImageDraw.Draw(im)
d.rounded_rectangle((90, 130, 670, 480), 36, fill=(52, 58, 66, 255), outline=(20, 22, 26, 255), width=8)
d.rectangle((90, 190, 670, 250), fill=(26, 26, 28, 255)); d.rectangle((90, 300, 670, 350), fill=(200, 38, 32, 255))
for i in range(14): d.rectangle((120 + i * 38, 306, 138 + i * 38, 344), fill=(220, 70, 60, 255) if i % 2 else (160, 28, 24, 255))
d.rounded_rectangle((130, 380, 250, 450), 10, fill=(212, 176, 78, 255), outline=(140, 108, 40, 255), width=4)
for yy in (398, 415, 432): d.line((138, yy, 242, yy), fill=(150, 116, 44, 255), width=3)
d.line((190, 380, 190, 450), fill=(150, 116, 44, 255), width=3)
for i, w_ in enumerate((220, 150)): d.rounded_rectangle((300, 384 + i * 36, 300 + w_, 404 + i * 36), 6, fill=(176, 186, 196, 255))
d.text((130, 150), "GŁĘBIA · -3", fill=(210, 214, 220, 255))
save(im, 'keycard_deep')
# neural module
im = base(); shadow(im, lambda d, c: d.rounded_rectangle((170, 170, 600, 560), 24, fill=c)); d = ImageDraw.Draw(im)
d.rounded_rectangle((150, 130, 580, 520), 24, fill=(30, 84, 56, 255), outline=(12, 40, 26, 255), width=8)
import random; random.seed(3)
for _ in range(26):
    x = random.randint(180, 540); y = random.randint(160, 480); l = random.randint(40, 120)
    if random.random() < .5: d.line((x, y, min(x + l, 550), y), fill=(206, 168, 70, 255), width=5)
    else: d.line((x, y, x, min(y + l, 490)), fill=(206, 168, 70, 255), width=5)
d.rounded_rectangle((260, 230, 440, 400), 12, fill=(24, 24, 28, 255), outline=(80, 80, 88, 255), width=5)
d.ellipse((330, 290, 370, 330), fill=(120, 250, 255, 255)); 
for i in range(6): d.rectangle((270 + i * 28, 214, 284 + i * 28, 230), fill=(190, 190, 196, 255)); d.rectangle((270 + i * 28, 400, 284 + i * 28, 416), fill=(190, 190, 196, 255))
glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow); gd.ellipse((300, 260, 400, 360), fill=(90, 240, 255, 170)); glow = glow.filter(ImageFilter.GaussianBlur(26)); im.alpha_composite(glow)
d = ImageDraw.Draw(im); d.ellipse((335, 295, 365, 325), fill=(230, 255, 255, 255))
d.line((560, 430, 640, 520), fill=(190, 40, 36, 255), width=10); d.line((560, 450, 620, 540), fill=(40, 40, 44, 255), width=8)
save(im, 'cave_chip' if False else 'cyber_chip')
