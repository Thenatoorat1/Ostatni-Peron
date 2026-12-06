# render_cyborg.py: renderuje części ciała cyborga (z broni i bez) do pack_mx_atlas.py. użycie: python3 tools/render_cyborg.py RIG.glb OUT_DIR
import subprocess, os, sys
RIG, OUT = sys.argv[1], sys.argv[2]
SET = {'rifle_walk': list(range(0, 40, 4)), 'rifle_idle': [0], 'rifle_run': [0, 3, 6, 9, 13, 16, 19, 22], 'walking': list(range(0, 32, 4)), 'running': [0, 3, 6, 9, 12, 14, 16, 18], 'idle_unarmed': [0, 37, 75, 112, 150, 187, 224, 262], 'prone_forward': [0, 9, 18, 27, 35, 44, 53, 62], 'punch_combo': list(range(0, 67, 6)), 'mma_roundhouse': list(range(0, 51, 5)), 'dodge_retreat': list(range(0, 68, 9)), 'dodge_back_jump': list(range(0, 81, 8))}
ONLY = os.environ.get('ONLY')
if ONLY: SET = {k: v for k, v in SET.items() if k in ONLY.split(',')}
for n, ph in SET.items():
    d = f'{OUT}/{n}'
    if os.path.exists(d + '/.done'): continue
    os.makedirs(d, exist_ok=True)
    env = dict(os.environ, PARTS='1', MX=f'mag/mixamo/{n}.fbx', ANIM='mx', DIRS='0,1,2,3,4,5,6,7', HR_SS='3', PHASES=','.join(map(str, ph)))
    subprocess.run(['python3', 'tools/render_rig.py', RIG, d], env=env, capture_output=True)
    open(d + '/.done', 'w').close(); print('done', n, ph, flush=True)
