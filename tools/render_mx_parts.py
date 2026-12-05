# render_mx_parts.py: części ciała (PARTS=1) wszystkich póz gracza z Mixamo, do pack_mx_atlas.py. użycie: python3 tools/render_mx_parts.py RIG.glb OUT_DIR [anim ...]
import subprocess, os, sys
RIG, OUT = sys.argv[1], sys.argv[2]
SET = {'rifle_run': (23, 8), 'rifle_crouch_walk': (60, 8), 'rifle_aim_idle': (94, 1), 'rifle_fire': (9, 4), 'reload': (111, 8), 'rifle_death': (115, 8)}
for n, (nf, k) in SET.items():
    if len(sys.argv) > 3 and n not in sys.argv[3:]: continue
    ph = sorted({round(i * (nf - 1) / (k - 1)) if k > 1 else 0 for i in range(k)}) if n != 'rifle_crouch_walk' else [i * nf // k for i in range(k)]
    d = f'{OUT}/{n}'; os.makedirs(d, exist_ok=True)
    env = dict(os.environ, PARTS='1', MX=f'mag/mixamo/{n}.fbx', ANIM='mx', DIRS='0,1,2,3,4,5,6,7', HR_SS='3', PHASES=','.join(map(str, ph)))
    subprocess.run(['python3', 'tools/render_rig.py', RIG, d], env=env, capture_output=True)
    print('done', n, ph, flush=True)
