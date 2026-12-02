# animacje gracza w prototypowej scenie: (1) strzał z uginaniem nóg i amortyzacją, (2) chód z bronią opuszczoną
src = open('/home/claude/ostatni-peron/tools/proto_hires/compose_shot.py').read()
exec(src[:src.index('# --- głowa')])
exec(src[src.index('def cast_shadow'):src.index('\nframes = []')])
CR = (215, 40, 625, 300)
R = {i: sc(ld(f'/tmp/r{i}/prev_idle_7.png')) for i in range(1, 6)}; R[0] = P['p0']
def place(base, spr, off, shadow_=True):
    lay = Image.new('RGBA', base.size, (0, 0, 0, 0)); lay.paste(spr, off, spr)
    if shadow_: cast_shadow(base, lay)
    base.alpha_composite(lay)
# ---------- 1) strzał
seq = [(0, 0)] * 6 + [(1, 1), (2, 1), (3, 1), (3, 1), (3, 1), (4, 1), (4, 1), (5, 1), (5, 1), (0, 1)] + [(0, 1)] * 8
fr = []; frames = []
for f, (ri, _) in enumerate(seq):
    base = CLEAN.copy(); k = f - 6
    place(base, R[ri], PO)
    if k == 0: puff(8, 1.3)
    if k in (1, 2): puff(3)
    draw_smoke(base)
    if 0 <= k <= 3: base = flash(base, k / 3.0)
    frames.append(base.convert('RGB'))
q = [f.crop(CR).quantize(128, dither=Image.NONE) for f in frames]
q[0].save('/tmp/gracz_strzal.gif', save_all=True, append_images=q[1:], duration=[110] * 6 + [60, 70, 80, 80, 90] + [90] * 3 + [150] * (len(q) - 14), loop=0, optimize=True)
sh = Image.new('RGB', (205 * 6, 130))
for i, f in enumerate([5, 6, 7, 8, 11, 14]): sh.paste(frames[f].crop((CR[0] + 60, CR[1] + 20, CR[0] + 265, CR[1] + 150)), (i * 205, 0))
sh.save('/tmp/gracz_strzal_klatki.png')
# ---------- 2) chód z opuszczoną bronią
SC2 = 1.0
S = {n: tint(ld(f'/home/claude/ostatni-peron/assets/gracz_hr/{n}_5.png')) for n in ['idle', 'walk1', 'walk2', 'walk3', 'walk4']}
S = {n: im.resize((int(im.width * SC2), int(im.height * SC2)), Image.LANCZOS) for n, im in S.items()}
b0 = S['idle'].getchannel('A').getbbox(); print('stojący bbox', b0, 'wys', b0[3] - b0[1])
frames = []; x = 285.0; gy = G + 6
cyc = ['walk1', 'walk2', 'walk3', 'walk4']
for f in range(70):
    base = CLEAN.copy()
    if f < 10 or f >= 62: n = 'idle'; bob = round(math.sin(f * .45) * 1.0)
    else:
        n = cyc[((f - 10) // 3) % 4]; x += 3.2; bob = 0
    sp = S[n]; bb = sp.getchannel('A').getbbox()
    off = (int(x - (bb[0] + bb[2]) / 2), int(gy - bb[3] + bob))
    place(base, sp, off); frames.append(base.convert('RGB'))
q = [f.crop(CR).quantize(128, dither=Image.NONE) for f in frames]
q[0].save('/tmp/gracz_chod.gif', save_all=True, append_images=q[1:], duration=[90] * len(q), loop=0, optimize=True)
sh = Image.new('RGB', (205 * 5, 160))
for i, f in enumerate([2, 12, 17, 22, 30]): sh.paste(frames[f].crop((CR[0] + 0 + i * 30 + 0, CR[1] + 40, CR[0] + 205 + i * 30, CR[1] + 200)), (i * 205, 0))
sh.save('/tmp/gracz_chod_klatki.png')
