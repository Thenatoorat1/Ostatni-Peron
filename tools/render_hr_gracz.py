# render_hr_gracz.py: części ciała gracza w 3× (tylko kolor) do atlasu hi-res postaci. użycie: python3 tools/render_hr_gracz.py RIG.glb OUT_DIR [anim ...]
import subprocess, os, sys
RIG, OUT = sys.argv[1], sys.argv[2]
SET = {'rifle_walk': (40, 10, 'a'), 'rifle_run': (23, 8, 'b'), 'rifle_crouch_walk': (60, 8, 'a'), 'rifle_aim_idle': (94, 1, 'b'), 'rifle_fire': (9, 4, 'b'), 'reload': (111, 8, 'b'), 'rifle_death': (115, 8, 'b')}
for n, (nf, k, mode) in SET.items():
    if len(sys.argv) > 3 and n not in sys.argv[3:]: continue
    ph = sorted({round(i * (nf - 1) / (k - 1)) if k > 1 else 0 for i in range(k)}) if mode == 'b' else [i * nf // k for i in range(k)]
    d = f'{OUT}/{n}'; os.makedirs(d, exist_ok=True)
    env = dict(os.environ, PARTS='1', HRONLY='1', MX=f'mag/mixamo/{n}.fbx', ANIM='mx', DIRS='0,1,2,3,4,5,6,7', HR_SS='3', PHASES=','.join(map(str, ph)))
    subprocess.run(['python3', 'tools/render_rig.py', RIG, d], env=env, capture_output=True)
    print('done', n, ph, flush=True)
