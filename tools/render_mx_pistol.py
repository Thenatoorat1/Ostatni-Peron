# render_mx_pistol.py: części ciała póz z pistoletem (jedna ręka). użycie: python3 tools/render_mx_pistol.py RIG.glb OUT_DIR  (opcjonalnie PISTOL ustawiany tu)
import subprocess, os, sys
RIG, OUT = sys.argv[1], sys.argv[2]
SET = {'pistol_idle': [0], 'pistol_walk': [0, 3, 6, 9, 12, 15, 18, 21], 'pistol_run': [0, 3, 6, 9, 12, 15, 18, 21], 'pistol_fire': [0, 3, 6, 9, 13]}
for n, ph in SET.items():
    d = f'{OUT}/{n}'
    if os.path.exists(d + '/.done'): continue
    os.makedirs(d, exist_ok=True)
    env = dict(os.environ, PISTOL='1', PARTS='1', MX=f'mag/mixamo/{n}.fbx', ANIM='mx', DIRS='0,1,2,3,4,5,6,7', HR_SS='3', PHASES=','.join(map(str, ph)))
    subprocess.run(['python3', 'tools/render_rig.py', RIG, d], env=env, capture_output=True)
    open(d + '/.done', 'w').close(); print('done', n, ph, flush=True)
