"""Renders the mechanical tick (a six-legged robot with a round dial shell) for the game, the same way the spider
was rendered: every pose x 8 directions x part (body, legL, legR), a colour pass and a position pass (depth/height).
The model is built here from primitives, pose by pose (no armature): legs are solved from hip, knee and foot points.
Run: python3 tools/render_tick.py <shell texture png> <out dir> [preview]"""
import bpy, bmesh, sys, math, json, os, time
from mathutils import Vector, Matrix

TEX, OUT = sys.argv[1], sys.argv[2]
MODE = sys.argv[3] if len(sys.argv) > 3 else 'full'
U = 10.0; KZ = 2.449489743 / 2; SS = int(os.environ.get('HR_SS', 2)); P = 2 * math.sqrt(2) * U * SS
RES = 128 * SS; AX, AY = 64 * SS, 100 * SS
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene; vl = bpy.context.view_layer

# ---------------- materials ----------------
def mat(name, col, rough=.45, metal=.6, tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(tex); nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m
M_TOP = mat('top', (.8, .8, .8), .55, .2, TEX)
M_RIM = mat('rim', (.55, .30, .17), .38, .85)
M_HULL = mat('hull', (.17, .17, .18), .5, .7)
M_LEG = mat('leg', (.80, .80, .78), .42, .25)
M_JNT = mat('joint', (.06, .06, .065), .5, .6)
M_TIP = mat('tip', (.03, .03, .03), .6, .3)
M_WIRE = mat('wire', (.15, .3, .75), .6, .0)

PARTS = ['body', 'legL', 'legR']
objs = {p: [] for p in PARTS}
def put(o, part, m):
    o.data.materials.append(m); objs[part].append(o)
def cyl(part, m, r, depth, loc, rot=None, r2=None, verts=28):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc)
    else: bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc)
    o = bpy.context.object
    if rot is not None: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = rot
    put(o, part, m); return o
def sph(part, m, r, loc):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=r, location=loc); o = bpy.context.object
    bpy.ops.object.shade_smooth(); put(o, part, m); return o
def seg(part, m, a, b, r, r2=None, verts=12):
    a, b = Vector(a), Vector(b); d = b - a; L = d.length
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    o = cyl(part, m, r, L, (a + b) / 2, q, r2, verts); bpy.ops.object.shade_smooth(); return o
def box_seg(part, m, a, b, w, h):
    """flat painted plate along a leg segment (the white armour of the upper legs)"""
    a, b = Vector(a), Vector(b); d = b - a; L = d.length
    bpy.ops.mesh.primitive_cube_add(size=1, location=(a + b) / 2); o = bpy.context.object
    o.scale = (w, h, L); q = Vector((0, 0, 1)).rotation_difference(d.normalized()); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bev = o.modifiers.new('b', 'BEVEL'); bev.width = .015; bev.segments = 2
    put(o, part, m); return o

def clear():
    for p in PARTS:
        for o in objs[p]: bpy.data.objects.remove(o, do_unlink=True)
        objs[p] = []

# ---------------- the model, built for one pose ----------------
FWD = Vector((0, -1, 0))   # the model faces -Y (see render_spider: the turn for direction d is applied on top)
def dirv(phi):  # phi from forward, positive = to the model's left (+X)
    return Vector((math.sin(phi), -math.cos(phi), 0))
LEGS = [('legL', math.radians(a)) for a in (38, 90, 142)] + [('legR', -math.radians(a)) for a in (38, 90, 142)]
TRI_A = {0, 4, 2}   # tripod gait: left front, right middle, left back move together

def build(pz):
    """pz: dict with hb (body height), pitch/roll (deg), and per-leg foot/knee tweaks"""
    clear()
    hb = pz['hb']; R = Matrix.Rotation(math.radians(pz.get('roll', 0)), 3, 'Y') @ Matrix.Rotation(math.radians(pz.get('pitch', 0)), 3, 'X')
    C = Vector((0, 0, hb))
    def W(v): return C + R @ Vector(v)
    up = R @ Vector((0, 0, 1)); rq = up.to_track_quat('Z', 'Y')
    # shell: textured dial on top, copper rim, dark hull below
    top = cyl('body', M_TOP, .56, .1, W((0, 0, .02)), rq, verts=48)
    me = top.data; uv = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            # texture: north of the dial towards the front (-Y)
            uv.data[li].uv = (.5 + v.x / 1.14, .5 - v.y / 1.14)
    cyl('body', M_RIM, .585, .06, W((0, 0, -.01)), rq, verts=48)
    cyl('body', M_HULL, .46, .16, W((0, 0, -.11)), rq, verts=32)
    cyl('body', M_HULL, .30, .12, W((0, 0, -.22)), rq, r2=.2, verts=24)
    # front "eye" block on the rim and a couple of cables
    sph('body', M_RIM, .07, W((0, -.56, -.01)))
    for a in (-.9, 2.3):
        seg('body', M_WIRE, W((math.sin(a) * .3, -math.cos(a) * .3, .08)), W((math.sin(a + .7) * .5, -math.cos(a + .7) * .5, .03)), .012, verts=6)
    for i, (part, phi) in enumerate(LEGS):
        lp = pz['legs'][i]
        hip = W(tuple(dirv(phi) * .44 + Vector((0, 0, -.09))))
        foot = Vector(lp['foot']); kn = Vector(lp['knee'])
        sph(part, M_JNT, .075, hip)
        # upper leg: white armoured plate over a dark strut
        seg(part, M_JNT, hip, kn, .035)
        box_seg(part, M_LEG, hip.lerp(kn, .08), hip.lerp(kn, .92), .11, .075)
        sph(part, M_JNT, .065, kn)
        # lower leg: white tapering shin, black needle foot
        mid = kn.lerp(foot, .78)
        box_seg(part, M_LEG, kn.lerp(foot, .06), mid, .08, .06)
        seg(part, M_JNT, kn, mid, .03)
        seg(part, M_TIP, mid, foot, .035, .006, verts=8)
    return hb

def leg_points(i, phi, hb, pitch=0, roll=0, reach=1.02, fz=0.0, fwd=0.0, side=0.0, knee_h=.34, knee_out=.42, lift=0.0):
    """foot on the ground (or raised), knee above and outside the line hip-foot"""
    d = dirv(phi); f2 = Vector((0, -1, 0))
    foot = d * reach + f2 * fwd + Vector((-f2.y, f2.x, 0)) * side; foot.z = fz + lift
    hip = Vector((0, 0, hb)) + d * .44; hip.z -= .09
    kn = hip.lerp(foot, knee_out); kn.z = max(hip.z, foot.z) + knee_h
    return {'foot': tuple(foot), 'knee': tuple(kn)}

def pose(name):
    L = []
    if name.startswith('walk'):
        k = int(name[-1]) - 1; t = k * math.pi / 2; hb = .5 + .025 * math.cos(2 * t)
        for i, (part, phi) in enumerate(LEGS):
            tt = t if i in TRI_A else t + math.pi
            L.append(leg_points(i, phi, hb, fwd=math.sin(tt) * .2, lift=max(0, math.cos(tt)) * .2))
        return {'hb': hb, 'pitch': -3, 'legs': L}
    if name in ('idle1', 'idle2'):
        hb = .5 if name == 'idle1' else .47
        for i, (part, phi) in enumerate(LEGS):
            L.append(leg_points(i, phi, hb, reach=1.02 + (.04 if (name == 'idle2' and i % 2) else 0), knee_h=.34 if name == 'idle1' else .37))
        return {'hb': hb, 'legs': L}
    if name == 'hide':   # flattened behind cover, legs splayed low
        hb = .2
        for i, (part, phi) in enumerate(LEGS): L.append(leg_points(i, phi, hb, reach=1.12, knee_h=.2, knee_out=.5))
        return {'hb': hb, 'legs': L}
    if name == 'jump1':  # coiled before the leap
        hb = .26
        for i, (part, phi) in enumerate(LEGS): L.append(leg_points(i, phi, hb, reach=.92, knee_h=.48, knee_out=.35))
        return {'hb': hb, 'pitch': 8, 'legs': L}
    if name == 'jump2':  # in the air: front legs thrown forward, back legs trailing
        hb = .55
        for i, (part, phi) in enumerate(LEGS):
            j = i % 3
            if j == 0: L.append(leg_points(i, phi, hb, reach=.8, fwd=.5, fz=.55, knee_h=.25, knee_out=.4))
            elif j == 1: L.append(leg_points(i, phi, hb, reach=1.05, fz=.25, knee_h=.25))
            else: L.append(leg_points(i, phi, hb, reach=.8, fwd=-.45, fz=.05, knee_h=.2))
        return {'hb': hb, 'pitch': 14, 'legs': L}
    if name in ('bite1', 'bite2'):  # front legs raised high, then stabbing down in front
        hb = .58 if name == 'bite1' else .44
        for i, (part, phi) in enumerate(LEGS):
            j = i % 3
            if j == 0:
                if name == 'bite1': L.append(leg_points(i, phi, hb, reach=.55, fwd=.55, fz=1.0, knee_h=.3, knee_out=.5))
                else: L.append(leg_points(i, phi, hb, reach=.35, fwd=1.0, fz=.02, knee_h=.42, knee_out=.45))
            else: L.append(leg_points(i, phi, hb, reach=1.05 if j == 1 else 1.0, fwd=-.12 if name == 'bite1' else .05))
        return {'hb': hb, 'pitch': 16 if name == 'bite1' else -12, 'legs': L}
    if name in ('d1', 'd2', 'd3'):
        s = {'d1': 0, 'd2': 1, 'd3': 2}[name]; hb = [.36, .2, .1][s]
        for i, (part, phi) in enumerate(LEGS):
            if s < 2: L.append(leg_points(i, phi, hb, reach=1.05 + .1 * s, knee_h=[.18, .1][s], knee_out=.5))
            else: L.append(leg_points(i, phi, hb, reach=.62, fz=.28 + .06 * (i % 3), knee_h=.18, knee_out=.6))
        return {'hb': hb, 'roll': [14, 24, 10][s], 'pitch': [-6, -10, 4][s], 'legs': L}
    raise ValueError(name)

POSES = ['idle1', 'idle2', 'walk1', 'walk2', 'walk3', 'walk4', 'bite1', 'bite2', 'jump1', 'jump2', 'hide', 'd1', 'd2', 'd3']

# ---------------- camera, light (same as the other characters) ----------------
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
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op
    for i, v in enumerate((a_, b_)):
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]
xy = math_('ADD', sep.outputs[0], sep.outputs[1])
dep = math_('ADD', math_('MULTIPLY', xy, U), math_('MULTIPLY', sep.outputs[2], U * KZ))
Rr = math_('MULTIPLY', math_('ADD', dep, 64), 1 / 128)
Gc = math_('MULTIPLY', sep.outputs[2], U * KZ / 64)
cc = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(Rr, cc.inputs[0]); nt.links.new(Gc, cc.inputs[1]); cc.inputs[2].default_value = 0.5
em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(cc.outputs[0], em.inputs[0]); em.inputs[1].default_value = 1
out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])
def color_mode(): vl.material_override = None; scn.cycles.samples = 24; scn.cycles.filter_width = 1.2; scn.cycles.max_bounces = 3
def pos_mode(): vl.material_override = pm; scn.cycles.samples = 1; scn.cycles.filter_width = 0.01; scn.cycles.max_bounces = 0

# all parts hang under one pivot that turns for the 8 directions
piv = bpy.data.objects.new('PIV', None); scn.collection.objects.link(piv)
SCALE = 0.9   # model units -> world: about the size of the mutated spider
meta = {'parts': PARTS, 'poses': {}, 'poseNames': POSES}
dirs = [7, 1, 3] if MODE == 'preview' else list(range(8))
plist = sys.argv[4].split(',') if MODE == 'preview' and len(sys.argv) > 4 else POSES
t0 = time.time()
for name in plist:
    pi = POSES.index(name); pz = pose(name); build(pz)
    for p in PARTS:
        for o in objs[p]: o.parent = piv; o.matrix_parent_inverse = Matrix.Identity(4)
    hb = pz['hb']
    # joints in engine units (x = blender y, y = blender x), model turned to direction 0 like the render below
    def eng(v):
        w = Matrix.Rotation(math.pi / 2, 4, 'Z') @ (Vector(v) * SCALE)
        return [round(w.y * U, 2), round(w.x * U, 2), round(w.z * U * KZ, 2)]
    mid = lambda k: pz['legs'][k]['knee']
    meta['poses'][pi] = {'joints': {'torsoC': eng((0, 0, hb)), 'body': eng((0, 0, hb)), 'head': eng((0, -.5, hb)), 'legL': eng(mid(1)), 'legR': eng(mid(4))}}
    for d in dirs:
        piv.matrix_world = Matrix.Rotation(math.pi / 2 - d * math.pi / 4, 4, 'Z') @ Matrix.Diagonal((SCALE, SCALE, SCALE, 1)); vl.update()
        if MODE == 'preview':
            color_mode()
            for p in PARTS:
                for o in objs[p]: o.hide_render = False
            scn.render.filepath = f'{OUT}/prev_{name}_{d}.png'; bpy.ops.render.render(write_still=True); continue
        for mode in (('c',) if os.environ.get('HRONLY') else ('c', 'p')):
            color_mode() if mode == 'c' else pos_mode()
            for p in PARTS:
                for q in PARTS:
                    for o in objs[q]: o.hide_render = (q != p)
                scn.render.filepath = f'{OUT}/{mode}_{pi}_{d}_{p}.png'; bpy.ops.render.render(write_still=True)
    print('pose', name, 'done', round(time.time() - t0, 1), flush=True)
json.dump(meta, open(f'{OUT}/meta.json', 'w'))
print('ALLDONE', flush=True)
