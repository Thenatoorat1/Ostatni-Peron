# render_mx_caps.py: dorenderowuje tylko zaślepki kikutów (CAPSONLY) do już wyrenderowanych katalogów póz. użycie: python3 tools/render_mx_caps.py RIG.glb
import subprocess, os, sys
RIG = sys.argv[1]
JOBS = [('/tmp/pw', 'rifle_walk', list(range(0, 40, 4))), ('/tmp/pi', 'rifle_idle', [0])]
SET = {'rifle_run': (23, 8), 'rifle_crouch_walk': (60, 8), 'rifle_aim_idle': (94, 1), 'rifle_fire': (9, 4), 'reload': (111, 8), 'rifle_death': (115, 8)}
for n, (nf, k) in SET.items():
    ph = sorted({round(i * (nf - 1) / (k - 1)) if k > 1 else 0 for i in range(k)}) if n != 'rifle_crouch_walk' else [i * nf // k for i in range(k)]
    JOBS.append((f'/tmp/mxp/{n}', n, ph))
for d, n, ph in JOBS:
    env = dict(os.environ, CAPSONLY='1', PARTS='1', MX=f'mag/mixamo/{n}.fbx', ANIM='mx', DIRS='0,1,2,3,4,5,6,7', HR_SS='3', PHASES=','.join(map(str, ph)))
    subprocess.run(['python3', 'tools/render_rig.py', RIG, d], env=env, capture_output=True)
    print('done', n, flush=True)
