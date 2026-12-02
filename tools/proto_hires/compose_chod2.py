# chód nowego modelu gracza (rozkrok, broń sztywno w dół) w scenie prototypowej
src = open('/home/claude/ostatni-peron/tools/proto_hires/compose_shot.py').read()
exec(src[:src.index('# --- głowa')])
exec(src[src.index('def cast_shadow'):src.index('\nframes = []')])
CR = (215, 40, 625, 300); SC2 = .75
def ld2(p):
    im = tint(ld(p)); return im.resize((int(im.width * SC2), int(im.height * SC2)), Image.LANCZOS)
W8 = [ld2(f'/tmp/v{i}/prev_walk1_1.png') for i in range(8)]; ID = ld2('/tmp/v8/prev_idle_1.png')
bb = ID.getchannel('A').getbbox(); print('idle bbox', bb)
def place(base, spr, x, gy):
    lay = Image.new('RGBA', base.size, (0, 0, 0, 0)); lay.paste(spr, (int(x - (bb[0] + bb[2]) / 2 + 25), int(gy - bb[3])), spr); cast_shadow(base, lay); base.alpha_composite(lay)
frames = []; x = 290.0; gy = G + 4
for f in range(80):
    base = CLEAN.copy()
    if f < 8 or f >= 72: sp = ID; 
    else: sp = W8[((f - 8) // 2) % 8]; x += 3.0
    place(base, sp, x, gy); frames.append(base.convert('RGB'))
q = [f.crop(CR).quantize(128, dither=Image.NONE) for f in frames]
q[0].save('/tmp/gracz_chod2.gif', save_all=True, append_images=q[1:], duration=[60] * len(q), loop=0, optimize=True)
sh = Image.new('RGB', (410 * 3, 260))
for i, f in enumerate([2, 20, 40]): sh.paste(frames[f].crop(CR), (i * 410, 0))
sh.save('/tmp/gracz_chod2_klatki.png')
