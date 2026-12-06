import subprocess, os, sys
RIG, OUT = 'mag/ekwipunek/szkielet_rig2.glb', '/tmp/skel'
SET = {'walking': list(range(0, 32, 4)), 'idle_unarmed': [0, 37, 75, 112, 150, 187, 224, 262], 'punch_combo': list(range(0,67,6)), 'death_back': [0, 20, 39, 59, 79, 99, 118, 138]}
for n, ph in SET.items():
    d = f'{OUT}/{n}'
    if os.path.exists(d + '/.done'): continue
    os.makedirs(d, exist_ok=True)
    env = dict(os.environ, PARTS='1', MX=f'mag/mixamo/{n}.fbx', ANIM='mx', DIRS='0,1,2,3,4,5,6,7', HR_SS='3', PHASES=','.join(map(str, ph)))
    subprocess.run(['python3', 'tools/render_rig.py', RIG, d], env=env, capture_output=True)
    open(d + '/.done', 'w').close(); print('done', n, ph, flush=True)
