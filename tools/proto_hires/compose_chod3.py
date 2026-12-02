# chód gracza ze szkieletem (render_rig.py) w scenie prototypowej
src = open('/home/claude/ostatni-peron/tools/proto_hires/compose_shot.py').read()
exec(src[:src.index('# --- głowa')])
exec(src[src.index('def cast_shadow'):src.index('\nframes = []')])
CR = (215, 40, 625, 300); SC3 = .78
def ld3(p):
    im = tint(ld(p)); return im.resize((int(im.width * SC3), int(im.height * SC3)), Image.LANCZOS)
Wk = [ld3(f'/tmp/g3/prev_walk{i}_1.png') for i in range(16)]; ID = ld3('/tmp/g3i/prev_idle0_1.png')
cx0 = 256 * SC3
def place(base, spr, x, gy):
    lay = Image.new('RGBA', base.size, (0, 0, 0, 0)); lay.paste(spr, (int(x - cx0), int(gy - 414 * SC3)), spr); cast_shadow(base, lay); base.alpha_composite(lay)
frames = []; x = 330.0; gy = G + 4; STEP = float(__import__('os').environ.get('STEP', 7.6))
seq = ['i'] * 6 + list(range(32)) + ['i'] * 8
for t in seq:
    base = CLEAN.copy()
    if t == 'i': sp = ID
    else: sp = Wk[t % 16]; x += STEP
    place(base, sp, x, gy); frames.append(base.convert('RGB'))
q = [f.crop(CR).quantize(128, dither=Image.NONE) for f in frames]
q[0].save('/tmp/gracz_chod3.gif', save_all=True, append_images=q[1:], duration=[55] * len(q), loop=0, optimize=True)
sh = Image.new('RGB', (410 * 3, 260))
for i, f in enumerate([8, 20, 34]): sh.paste(frames[f].crop(CR), (i * 410, 0))
sh.save('/tmp/gracz_chod3_klatki.png')
