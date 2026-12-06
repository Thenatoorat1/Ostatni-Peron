# render_mx_new.py: części ciała nowych póz gracza (leżenie, czołganie, strzał leżąc, celowanie z kucania, drabina, śmierć na plecach). użycie: python3 tools/render_mx_new.py RIG.glb OUT_DIR [anim ...]
import subprocess, os, sys
RIG, OUT = sys.argv[1], sys.argv[2]
SET = {'prone_crawl': (71, 8), 'prone_idle': (149, 1), 'prone_fire': (14, 4), 'crouch_aim': (64, 1), 'climb_ladder': (24, 8), 'death_back': (139, 8)}
for n, (nf, k) in SET.items():
    if len(sys.argv) > 3 and n not in sys.argv[3:]: continue
    d = f'{OUT}/{n}'
    if os.path.exists(d + '/.done'): continue
    ph = [0] if k == 1 else (sorted({round(i * (nf - 1) / (k - 1)) for i in range(k)}) if n in ('prone_fire', 'death_back') else [i * nf // k for i in range(k)])
    os.makedirs(d, exist_ok=True)
    env = dict(os.environ, PARTS='1', MX=f'mag/mixamo/{n}.fbx', ANIM='mx', DIRS='0,1,2,3,4,5,6,7', HR_SS='3', PHASES=','.join(map(str, ph)))
    subprocess.run(['python3', 'tools/render_rig.py', RIG, d], env=env, capture_output=True)
    open(d + '/.done', 'w').close(); print('done', n, ph, flush=True)
