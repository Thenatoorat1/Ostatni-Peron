# render_mx_outfit.py: renderuje części (z kikutami) wszystkich póz dla rigu stroju/szkieletu. użycie: python3 tools/render_mx_outfit.py RIG.glb OUT_DIR
import subprocess, os, sys
RIG, OUT = sys.argv[1], sys.argv[2]
SET = {'rifle_walk': (40, 8), 'rifle_idle': (258, 1), 'rifle_run': (23, 8), 'rifle_crouch_walk': (60, 8), 'rifle_aim_idle': (94, 1), 'rifle_fire': (9, 4), 'reload': (111, 8), 'rifle_death': (115, 8)}
for n, (nf, k) in SET.items():
    if n == 'rifle_walk': ph = list(range(0, 40, 4))
    elif k == 1: ph = [0]
    elif n == 'rifle_crouch_walk': ph = [i * nf // k for i in range(k)]
    else: ph = sorted({round(i * (nf - 1) / (k - 1)) for i in range(k)})
    d = f'{OUT}/{n}'
    if os.path.exists(d + '/.done'): continue
    os.makedirs(d, exist_ok=True)
    env = dict(os.environ, PARTS='1', MX=f'mag/mixamo/{n}.fbx', ANIM='mx', DIRS='0,1,2,3,4,5,6,7', HR_SS='3', PHASES=','.join(map(str, ph)))
    subprocess.run(['python3', 'tools/render_rig.py', RIG, d], env=env, capture_output=True)
    open(d + '/.done', 'w').close(); print('done', n, ph, flush=True)
