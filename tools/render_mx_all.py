# render_mx_all.py: hi-res (HR_SS=3) 8 kierunków wszystkich animacji Mixamo na gracza. użycie: python3 tools/render_mx_all.py RIG.glb OUT_DIR
import subprocess, os, sys
RIG, OUT = sys.argv[1], sys.argv[2]
SET = {'rifle_walk': (40, 20), 'rifle_run': (23, 12), 'rifle_crouch_walk': (60, 20), 'rifle_idle': (258, 12), 'rifle_aim_idle': (94, 12),
       'rifle_fire': (9, 9), 'reload': (111, 20), 'rifle_death': (115, 20), 'walking': (32, 16), 'running': (20, 10), 'rifle_walk_back': (39, 20)}
for n, (nf, k) in SET.items():
    ph = sorted({round(i * (nf - 1) / (k - 1)) if k > 1 else 0 for i in range(k)} if n != 'rifle_walk' and n != 'rifle_crouch_walk' else {i * nf // k for i in range(k)})
    d = f'{OUT}/{n}'; os.makedirs(d, exist_ok=True)
    env = dict(os.environ, MX=f'mag/mixamo/{n}.fbx', ANIM=n, DIRS='0,1,2,3,4,5,6,7', HR_SS='3', PHASES=','.join(map(str, ph)))
    # ANIM=n zawiera 'mx' tylko dla MX – render_rig używa MXF; nazwa pliku prev_{ANIM}{idx}_{d}.png
    subprocess.run(['python3', 'tools/render_rig.py', RIG, d], env=env, capture_output=True)
    open(f'{d}/frames.txt', 'w').write(','.join(map(str, ph)))
    print('done', n, len(ph), flush=True)
