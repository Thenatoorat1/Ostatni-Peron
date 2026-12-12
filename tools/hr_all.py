# hr_all.py: renderuje (Blender, 3x, tylko kolor) i buduje atlasy hi-res postaci. użycie: python3 tools/hr_all.py [fn ...]  (domyślnie wszystkie z ORDER). Wznawialne (.done); po atlasie kasuje render.
import os, sys, shutil, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from hr_recipes import JOBS, ORDER
from build_hr_chars import build
ROOT = '/tmp/hrr'
for fn in (sys.argv[1:] or ORDER):
    J = JOBS[fn]
    if os.path.exists(f'assets/hr/chars_{fn}.webp'): print('jest', fn, flush=True); continue
    anims = {}
    for sname, (anim, ph) in J['sets'].items(): anims[anim] = ph
    for anim, ph in anims.items():
        d = f'{ROOT}/{fn}/{anim}'
        if os.path.exists(d + '/.done'): continue
        os.makedirs(d, exist_ok=True)
        env = dict(os.environ, PARTS='1', HRONLY='1', MX=f'mag/mixamo/{anim}.fbx', ANIM='mx', DIRS='0,1,2,3,4,5,6,7', HR_SS='3', PHASES=','.join(map(str, ph)), **J['env'])
        subprocess.run(['python3', 'tools/render_rig.py', J['rig'], d], env=env, capture_output=True)
        open(d + '/.done', 'w').close(); print('render', fn, anim, flush=True)
    ok = build(fn, f'{ROOT}/{fn}', {k: v[0] for k, v in J['sets'].items()})
    print('atlas', fn, ok, flush=True)
    shutil.rmtree(f'{ROOT}/{fn}', ignore_errors=True)
