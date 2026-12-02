"""Renders an AI-generated creature (GLB from Magnific/Tripo) for the game: every pose x 8 directions, a colour pass and a position pass
(depth/height), like render_tick.py. The GLB skeleton is ignored: the mesh is deformed procedurally (walk, bite, death) because the
Tripo rigs have unnamed bones.   blender-python:  python3 tools/render_mon.py <glb> <outdir> <biped|quad|spider> <size m> <full|preview> [flip] [poses]
size = height (biped), body length (quad) or leg span (spider) in metres. The model must face -Y (use 'flip' when it faces +Y)."""
import bpy, sys, math, json, os, time
import numpy as np
from mathutils import Vector, Matrix

GLB, OUT, KIND, SIZE, MODE = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5]
FLIP = len(sys.argv) > 6 and sys.argv[6] == 'flip'
PLIST = sys.argv[7].split(',') if len(sys.argv) > 7 else None
U = 10.0; KZ = 2.449489743 / 2; SS = int(os.environ.get('HR_SS', 2)); P = 2 * math.sqrt(2) * U * SS
RES = 128 * SS; AX, AY = 64 * SS, 100 * SS
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
scn = bpy.context.scene; vl = bpy.context.view_layer
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
mesh_o = [o for o in bpy.data.objects if o.type == 'MESH'][0]
for m in list(mesh_o.modifiers): mesh_o.modifiers.remove(m)
for o in list(bpy.data.objects):
    if o.type == 'ARMATURE': bpy.data.objects.remove(o)
mesh_o.parent = None; mesh_o.matrix_world = Matrix.Identity(4)
bpy.context.view_layer.objects.active = mesh_o
for o in bpy.data.objects: o.select_set(o is mesh_o)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = mesh_o.data; n = len(me.vertices)
V0 = np.zeros(n * 3); me.vertices.foreach_get('co', V0); V0 = V0.reshape(n, 3)
if FLIP: V0[:, :2] *= -1
if os.environ.get('HR_PRE'):
    a_ = math.radians(float(os.environ['HR_PRE'])); c_, s_ = math.cos(a_), math.sin(a_)
    V0[:, :2] = np.stack([V0[:, 0] * c_ - V0[:, 1] * s_, V0[:, 0] * s_ + V0[:, 1] * c_], 1)
# normalise: size, feet on z=0, centred
ext = V0.max(0) - V0.min(0)
if KIND == 'biped': s = SIZE / ext[2]
elif KIND == 'quad': s = SIZE / max(ext[0], ext[1])
else: s = SIZE / max(ext[0], ext[1])
V0 *= s
V0[:, 2] -= V0[:, 2].min()
lo = V0[V0[:, 2] < 0.15 * (V0[:, 2].max())]
V0[:, 0] -= (V0[:, 0].min() + V0[:, 0].max()) / 2
V0[:, 1] -= (V0[:, 1].min() + V0[:, 1].max()) / 2
H = V0[:, 2].max(); print('size after', V0.max(0) - V0.min(0), flush=True)

def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def rotx(V, piv, ang, w):
    """rotate about X axis through piv by ang, weighted per-vertex by w (0..1)"""
    c, s_ = math.cos(ang) , math.sin(ang)
    R = V - piv; y = R[:, 1].copy(); z = R[:, 2].copy()
    ang_w = ang * w
    c, s_ = np.cos(ang_w), np.sin(ang_w)
    ny = y * c - z * s_; nz = y * s_ + z * c
    out = V.copy(); out[:, 1] = piv[1] + ny; out[:, 2] = piv[2] + nz; return out
def roty(V, piv, ang, w):
    R = V - piv; x = R[:, 0].copy(); z = R[:, 2].copy(); a = ang * w; c, s_ = np.cos(a), np.sin(a)
    out = V.copy(); out[:, 0] = piv[0] + x * c + z * s_; out[:, 2] = piv[2] - x * s_ + z * c; return out

def pose_biped(name):
    V = V0.copy(); X, Y, Z = V[:, 0], V[:, 1], V[:, 2]; u = Z / H
    side = np.where(X >= 0, 1.0, -1.0); ax = np.abs(X) / (V0[:, 0].max())
    legw = ss(0.56, 0.40, u)                    # legs hang below the hips
    armw = ss(.12, .30, np.abs(X) / H) * ss(.40, .52, u) * ss(.92, .78, u) * (1 - legw)
    ph = 0.0; amp = 0.0; lean = 0.0; armA = 0.0; bob = 0.0
    if name.startswith('walk'):
        k = int(name[-1]) - 1; ph = k * math.pi / 2; amp = float(os.environ.get('AMP', .32)); armA = float(os.environ.get('ARMA', .35)); bob = .012 * H; lean = -.12
        if os.environ.get('HR_PHASE'): ph = float(os.environ['HR_PHASE'])
    elif name == 'bite1': armA = -1.9; lean = .25; amp = 0
    elif name == 'bite2': armA = 1.25; lean = -.5; amp = 0
    elif name == 'idle': lean = -.06
    sw = math.sin(ph)
    # legs swing in opposite phase, with the knee lifting the foot
    for sd in (1, -1):
        m = (side == sd)
        ang = amp * sw * sd * -1                                          # forward on one leg, back on the other
        w = legw * m * ss(*[float(x) for x in os.environ.get('HR_SPLIT', '.02,.08').split(',')], np.abs(V0[:, 0]))
        V = rotx(V, np.array([0, 0, .52 * H]), ang, w)
        lift = max(0, math.sin(ph + (0 if sd == 1 else math.pi) + math.pi / 2)) * .05 * H if amp else 0
        V[:, 2] += lift * w * ss(.52, .10, u)
        if os.environ.get('HR_KNEE') and amp:
            kn = float(os.environ['HR_KNEE']) * max(0.0, math.cos(ph + (0 if sd == 1 else math.pi)))
            V = rotx(V, np.array([0, 0, .27 * H]), kn, m * legw * ss(.30, .20, u))
    for sd in (1, -1):
        m = (side == sd)
        ang = armA * sw * sd if name.startswith('walk') else armA
        V = rotx(V, np.array([0, 0, .80 * H]), -ang if name.startswith('walk') else -ang, armw * m)
    V[:, 2] += bob * abs(sw)
    V = rotx(V, np.array([0, 0, .5 * H]), lean, ss(.45, .6, u) * (1 - legw * .0))
    if name in ('d1', 'd2', 'd3'):
        s_ = {'d1': 0, 'd2': 1, 'd3': 2}[name]
        # buckle at the knees, then topple backwards
        ang = [-.5, -1.1, -1.5707][s_]
        V = V0.copy() if s_ == 2 else rotx(V0.copy(), np.array([0, 0, .5 * H]), .35 * (1 + s_), ss(.40, .6, u) * 0)
        V = rotx(V, np.array([0, 0, 0]), ang, np.ones(n))
        V[:, 2] -= V[:, 2].min() - [0, .03 * H, .0][s_] if s_ < 2 else V[:, 2].min()
        if s_ < 2: V[:, 2] += [.18, .08][s_] * H
    return V

def pose_quad(name):
    V = V0.copy(); X, Y, Z = V[:, 0], V[:, 1], V[:, 2]; Hh = H; L = V0[:, 1].max() - V0[:, 1].min()
    u = Z / Hh; front = Y < 0
    legw = ss(.55, .25, u)
    ph = 0; amp = 0; bob = 0; pitch = 0; head = 0
    if name.startswith('walk') or name.startswith('run'):
        k = int(name[-1]) - 1; ph = k * math.pi / 2; amp = .6; bob = .02 * Hh
    sw = math.sin(ph)
    if name == 'bite1': pitch = .22; head = .0
    if name == 'bite2': pitch = -.12; head = .12 * L
    for sx in (1, -1):
        for fr in (True, False):
            m = ((X >= 0) == (sx == 1)) & ((Y < 0) == fr) & (np.abs(Y) > .12 * L)
            # diagonal pairs move together
            sgn = (1 if (sx == 1) == fr else -1)
            piv = np.array([0, (-.3 if fr else .3) * L, .55 * Hh])
            V = rotx(V, piv, amp * sw * sgn, legw * m)
            V[:, 2] += max(0, math.sin(ph * 1.0 + (0 if sgn == 1 else math.pi) + math.pi / 2)) * .06 * Hh * legw * m if amp else 0
    V[:, 2] += bob * abs(sw)
    V = rotx(V, np.array([0, .3 * L, .5 * Hh]), pitch, ss(.2, -.3, Y / L))
    V[:, 1] -= head * ss(0, -.35, Y / L)
    if name in ('d1', 'd2', 'd3'):
        s_ = {'d1': 0, 'd2': 1, 'd3': 2}[name]
        V = roty(V0.copy(), np.array([0, 0, 0]), [.5, 1.1, 1.5707][s_], np.ones(n))
        V[:, 2] -= V[:, 2].min()
    return V

def pose_spider(name):
    V = V0.copy(); X, Y, Z = V[:, 0], V[:, 1], V[:, 2]; Hh = H
    r = np.hypot(X, Y); R0 = r.max()
    legw = ss(.28, .62, r / R0) * ss(.9 * Hh, .35 * Hh, Z)     # outer part of the legs
    ang = np.arctan2(Y, X)
    grp = (np.floor((ang + math.pi) / (2 * math.pi) * 6).astype(int)) % 2   # tripod groups by sector
    ph = 0; amp = 0; bob = 0
    if name.startswith('walk') or name.startswith('run'):
        k = int(name[-1]) - 1; ph = k * math.pi / 2; amp = .22 * R0; bob = .015 * Hh
    for g in (0, 1):
        m = (grp == g); p = ph + g * math.pi
        V[:, 1] += (-math.sin(p) * amp) * legw * m
        V[:, 2] += max(0, math.cos(p)) * .16 * Hh * legw * m if amp else 0
    V[:, 2] += bob * abs(math.sin(ph))
    if name in ('bite1', 'bite2'):
        fr = ss(0, -.5 * R0, Y)
        if name == 'bite1': V[:, 2] += .55 * Hh * fr * legw; V[:, 1] += .25 * R0 * fr * legw
        else: V[:, 2] -= .1 * Hh * fr * legw; V[:, 1] -= .45 * R0 * fr * legw
    if name in ('d1', 'd2', 'd3'):
        s_ = {'d1': 0, 'd2': 1, 'd3': 2}[name]
        V = roty(V0.copy(), np.array([0, 0, .4 * Hh]), [.6, 1.9, 3.1416][s_], np.ones(n))
        V[:, 2] -= V[:, 2].min()
        if s_ == 2: V[:, 2] += .0
    return V

POSE = {'biped': pose_biped, 'quad': pose_quad, 'spider': pose_spider}[KIND]
POSES = ['idle', 'walk1', 'walk2', 'walk3', 'walk4', 'run1', 'run2', 'run3', 'run4', 'bite1', 'bite2', 'd1', 'd2', 'd3']
ALIAS = {'run1': 'walk1', 'run2': 'walk2', 'run3': 'walk3', 'run4': 'walk4'}

# ---------------- camera, light (as in render_tick) ----------------
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.use_denoising = False
scn.render.film_transparent = True; scn.render.resolution_x = scn.render.resolution_y = RES; scn.render.resolution_percentage = 100
scn.render.image_settings.file_format = 'PNG'; scn.render.image_settings.color_mode = 'RGBA'; scn.render.image_settings.color_depth = '16'
try: scn.view_settings.view_transform = 'Standard'
except Exception as e: print('VT', e)
world = bpy.data.worlds.new('W'); scn.world = world; world.use_nodes = True
bgn = world.node_tree.nodes['Background']; bgn.inputs['Color'].default_value = (0.62, 0.66, 0.74, 1); bgn.inputs['Strength'].default_value = 1.0
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 4.6; sun.angle = math.radians(4)
so = bpy.data.objects.new('Sun', sun); scn.collection.objects.link(so)
Ld = Vector((0.3, -0.6, 1)).normalized(); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = (-Ld).to_track_quat('-Z', 'Y')
cam = bpy.data.cameras.new('Cam'); cam.type = 'ORTHO'; cam.ortho_scale = RES / P
co = bpy.data.objects.new('Cam', cam); scn.collection.objects.link(co); scn.camera = co
e = math.radians(30)
Dc = Vector((math.cos(e) * math.cos(math.radians(45)), math.cos(e) * math.sin(math.radians(45)), math.sin(e)))
Up = Vector((-math.sin(e) * math.cos(math.radians(45)), -math.sin(e) * math.sin(math.radians(45)), math.cos(e)))
co.location = Up * ((AY - RES / 2) / P) + Dc * 30
co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = (-Dc).to_track_quat('-Z', 'Y'); cam.clip_end = 100

pm = bpy.data.materials.new('POS'); pm.use_nodes = True; nt = pm.node_tree; nt.nodes.clear()
geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Position'], sep.inputs[0])
def math_(op, a_, b_):
    nn = nt.nodes.new('ShaderNodeMath'); nn.operation = op
    for i, v in enumerate((a_, b_)):
        if isinstance(v, (int, float)): nn.inputs[i].default_value = v
        else: nt.links.new(v, nn.inputs[i])
    return nn.outputs[0]
xy = math_('ADD', sep.outputs[0], sep.outputs[1])
dep = math_('ADD', math_('MULTIPLY', xy, U), math_('MULTIPLY', sep.outputs[2], U * KZ))
Rr = math_('MULTIPLY', math_('ADD', dep, 64), 1 / 128)
Gc = math_('MULTIPLY', sep.outputs[2], U * KZ / 64)
cc = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(Rr, cc.inputs[0]); nt.links.new(Gc, cc.inputs[1]); cc.inputs[2].default_value = 0.5
em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(cc.outputs[0], em.inputs[0]); em.inputs[1].default_value = 1
out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])
def color_mode(): vl.material_override = None; scn.cycles.samples = 24; scn.cycles.filter_width = 1.2; scn.cycles.max_bounces = 3
def pos_mode(): vl.material_override = pm; scn.cycles.samples = 1; scn.cycles.filter_width = 0.01; scn.cycles.max_bounces = 0

piv = bpy.data.objects.new('PIV', None); scn.collection.objects.link(piv)
mesh_o.parent = piv; mesh_o.matrix_parent_inverse = Matrix.Identity(4)
dirs = [int(x) for x in os.environ.get('DIRS','7,1,3').split(',')] if MODE == 'preview' else list(range(8))
todo = PLIST if PLIST else [p for p in POSES if p not in ALIAS]
meta = {'parts': ['body'], 'poseNames': POSES, 'alias': ALIAS, 'poses': {}}
def eng(v):
    w = Matrix.Rotation(math.pi / 2, 4, 'Z') @ Vector(v)
    return [round(w.y * U, 2), round(w.x * U, 2), round(w.z * U * KZ, 2)]
t0 = time.time()
for name in todo:
    pi = POSES.index(name); V = POSE(name)
    # optional effect hooks (env): HR_RECOIL='dist_m,pitch_deg' = rifle kick (whole body back along the barrel axis, tilted up); HR_HEAD=deg = headshot head snap; HR_LEAN=rad = extra lean back of the torso
    if os.environ.get('HR_RIGID'):   # karabin sztywny: bez zginania od pochylenia/rąk (tylko pozycja z V0)
        pts_ = V0[:, :2] - V0[:, :2].mean(0); kk = int(np.argmax(np.hypot(pts_[:, 0], pts_[:, 1]))); fs_ = 1.0 if pts_[kk][1] > 0 else -1.0
        fw_ = (V0[:, 1] - V0[:, 1].mean()) * fs_; rw_ = ss(.10 * H, .16 * H, fw_) * ss(.12, .22, V0[:, 2] / H)
        V = V * (1 - rw_)[:, None] + V0 * rw_[:, None]
    if os.environ.get('HR_LOWER') or os.environ.get('HR_CROUCH'):
        uu = V0[:, 2] / H; pts_ = V0[:, :2] - V0[:, :2].mean(0); kk = int(np.argmax(np.hypot(pts_[:, 0], pts_[:, 1]))); fs = 1.0 if pts_[kk][1] > 0 else -1.0
        if os.environ.get('HR_LOWER'):
            fwd = (V0[:, 1] - V0[:, 1].mean()) * fs; w_ = ss(.065 * H, .08 * H, fwd) * ss(.12, .22, uu)
            V = rotx(V, np.array([0, V0[:, 1].mean() + fs * .05 * H, .78 * H]), -fs * math.radians(float(os.environ['HR_LOWER'])), w_)
        if os.environ.get('HR_CROUCH'):
            V = V.copy(); V[:, 2] -= float(os.environ['HR_CROUCH']) * H * ss(.04, .48, uu)
    if os.environ.get('HR_HEAD'):
        uu = V0[:, 2] / H; V = rotx(V, np.array([0, 0, .80 * H]), math.radians(float(os.environ['HR_HEAD'])), ss(.78, .86, uu))
    if os.environ.get('HR_LEAN'):
        uu = V0[:, 2] / H; V = rotx(V, np.array([0, 0, .45 * H]), float(os.environ['HR_LEAN']), ss(.42, .6, uu))
    if os.environ.get('HR_RECOIL'):
        dist_, pit_ = [float(x) for x in os.environ['HR_RECOIL'].split(',')]
        pts_ = V0[:, :2] - V0[:, :2].mean(0); k_ = int(np.argmax(np.hypot(pts_[:, 0], pts_[:, 1]))); f_ = pts_[k_] / np.hypot(*pts_[k_])
        V = V.copy(); V[:, :2] -= f_ * dist_
        a_ = np.array([-f_[1], f_[0], 0.0]); th = math.radians(pit_); c_, s_ = math.cos(th), math.sin(th)
        Vc = V - np.array([0, 0, 0]); V = Vc * c_ + np.cross(a_, Vc) * s_ + np.outer(Vc @ a_, a_) * (1 - c_)
        V[:, 2] -= V[:, 2].min()
    me.vertices.foreach_set('co', V.reshape(-1)); me.update()
    c = V.mean(0); top = V[V[:, 2] > V[:, 2].max() - .12 * H].mean(0) if KIND == 'biped' else V[V[:, 1] < V[:, 1].min() + .15 * (V[:, 1].max() - V[:, 1].min())].mean(0)
    meta['poses'][pi] = {'joints': {'torsoC': eng(c), 'body': eng(c), 'head': eng(top)}}
    for d in dirs:
        piv.matrix_world = Matrix.Rotation(math.pi / 2 + d * math.pi / 4 + math.radians(float(os.environ.get("HR_YAW", 0))), 4, "Z"); vl.update()
        if MODE == 'preview':
            color_mode(); scn.render.filepath = f'{OUT}/prev_{name}_{d}.png'; bpy.ops.render.render(write_still=True); continue
        for mode in ('c', 'p'):
            color_mode() if mode == 'c' else pos_mode()
            scn.render.filepath = f'{OUT}/{mode}_{pi}_{d}_body.png'; bpy.ops.render.render(write_still=True)
    print('pose', name, 'done', round(time.time() - t0, 1), flush=True)
if MODE != 'preview': json.dump(meta, open(f'{OUT}/meta.json', 'w'))
print('ALLDONE', flush=True)
