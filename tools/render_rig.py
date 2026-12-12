# render_rig.py: render animowanego (zeszkieletowanego) GLB gracza do sprite'ów, tak jak render_mon (ta sama kamera/światło/skala)
# użycie: blender-python render_rig.py RIG.glb OUT_DIR   (env: DIRS, HR_SS, ANIM=walk|idle|aim, PHASES=0,1,..., FWD=1|-1, PRE=yaw°)
import bpy, sys, math, json, os
import numpy as np
from mathutils import Vector, Matrix, Quaternion
GLB, OUT = sys.argv[1], sys.argv[2]
U = 10.0; KZ = 2.449489743 / 2; SS = int(os.environ.get('HR_SS', 2)); P = 2 * math.sqrt(2) * U * SS
RES = 128 * SS; AX, AY = 64 * SS, 100 * SS
SIZE = float(os.environ.get('SIZE', 1.8))
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
scn = bpy.context.scene; vl = bpy.context.view_layer
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
body = max([o for o in bpy.data.objects if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
vl.update()
# czyszczenie błędnych wag auto-rigu: kość nie może wpływać na wierzchołki dalej niż MAXD od swojego odcinka (np. kości dłoni ciągnące buty)
def clean_weights(maxd=float(os.environ.get('WCLEAN', 0.30))):
    Mi = arm.matrix_world.inverted() @ body.matrix_world; seg = {}
    for b in arm.data.bones: seg[b.name] = (b.head_local.copy(), b.tail_local.copy())
    n = 0
    for v in body.data.vertices:
        p = Mi @ v.co
        for g in list(v.groups):
            nm = body.vertex_groups[g.group].name
            if nm not in seg: continue
            a, bb = seg[nm]; ab = bb - a; t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9))); d = (p - (a + ab * t)).length
            if d > maxd: body.vertex_groups[g.group].remove([v.index]); n += 1
    print('WCLEAN removed', n)
clean_weights()
W = np.array([(body.matrix_world @ v.co)[:] for v in body.data.vertices])
ext = W.max(0) - W.min(0); s = SIZE / ext[2]
root = bpy.data.objects.new('ROOT', None); scn.collection.objects.link(root)        # obrót kierunku (dir)
inner = bpy.data.objects.new('INNER', None); scn.collection.objects.link(inner); inner.parent = root
inner.rotation_euler = (0, 0, math.radians(float(os.environ.get('PRE', 0))))
ctr = Vector(((W.min(0)[0] + W.max(0)[0]) / 2, (W.min(0)[1] + W.max(0)[1]) / 2, W.min(0)[2]))
inner.scale = (s, s, s)
inner.location = (0, 0, 0)
for o in (arm, body):
    if o.parent is None: o.parent = inner
# przesunięcie: stopy na z=0, środek w 0 (po obrocie PRE — liczone w przestrzeni inner)
rot = Matrix.Rotation(math.radians(float(os.environ.get('PRE', 0))), 3, 'Z')
off = -(rot @ (ctr * s)); inner.location = off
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

def color_mode(): vl.material_override = None; scn.cycles.samples = 24; scn.cycles.filter_width = 1.2; scn.cycles.max_bounces = 3

piv = root
dirs = [int(x) for x in os.environ.get('DIRS', '7,1,3').split(',')]
pb = arm.pose.bones
FWD = float(os.environ.get('FWD', 1))
def rotb(name, axis, ang, pivot=None):
    b = pb[name]; M = b.matrix.copy(); p = M.translation.copy() if pivot is None else pivot
    R = Matrix.Rotation(ang, 4, axis); T = Matrix.Translation(p)
    b.matrix = T @ R @ T.inverted() @ M; vl.update()
LAT = Vector((0, 1, 0))       # oś boczna w przestrzeni szkieletu (ramiona leżą wzdłuż Y)
L1, L2 = 'tripo::0_Left_Limb_', 'tripo::1_Left_Limb_'                      # nogi (y>0, y<0)
ARMA = ['bone_6', 'bone_7', 'bone_8', 'bone_9']; ARMB = ['tripo::Spine_0', 'tripo::Spine_1', 'bone_27', 'bone_28']
def reset():
    for b in pb: b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0)
    vl.update()
def pose_walk(ph, A=.42, K=.75, AA=.35, EL=.25):
    reset()
    for pre, sd in ((L1, 1), (L2, -1)):
        h = A * math.sin(ph) * sd; c = math.cos(ph) * sd
        rotb(pre + '0', LAT, FWD * h)
        k = K * max(0.0, c) ** 1.3 + .12 * max(0.0, -c)
        rotb(pre + '1', LAT, -FWD * k)
        rotb(pre + '2', LAT, FWD * (-(h - k * .0) * .35 + k * .3))
    for ch, sd in ((ARMA, -1), (ARMB, 1)):
        a = AA * math.sin(ph) * sd
        rotb(ch[1], LAT, FWD * a); rotb(ch[2], LAT, FWD * (EL + .2 * max(0, math.sin(ph) * sd)))

# --- karabin (procedurowy, sztywny) niesiony w dłoni lufą w dół; w jednostkach szkieletu (postać ~1.0 wys.)
def mat(name, col, rough=.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m
WOOD = mat('wood', (.30, .13, .05), .5); STEEL = mat('steel', (.05, .05, .055), .35, .9)
rifle = bpy.data.objects.new('RIFLE', None); scn.collection.objects.link(rifle); rifle.parent = arm
def part(kind, c, sz, m, rx=0):
    if kind == 'box': bpy.ops.mesh.primitive_cube_add(size=1)
    else: bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=.5, depth=1)
    o = bpy.context.active_object; o.scale = sz; o.location = c; o.rotation_euler = (rx, 0, 0); o.data.materials.append(m)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.parent = rifle; return o
def build_rifle():
    for o in list(rifle.children): bpy.data.objects.remove(o)
    part('box', (0, 0, .10), (.040, .024, .20), WOOD)                 # kolba
    part('box', (0, 0, -.02), (.036, .032, .07), STEEL)              # komora zamkowa
    part('box', (0, 0, -.15), (.032, .026, .17), WOOD)                # łoże
    part('cyl', (0, 0, -.30), (.022, .022, .17), STEEL)             # lufa
    part('cyl', (.040 * FACE, 0, -.025), (.034, .034, .15), STEEL)    # luneta
    part('box', (.022 * FACE, 0, -.025), (.02, .014, .05), STEEL)    # montaż lunety
FACE = 1.0     # kierunek "przód" postaci w przestrzeni szkieletu (+X)
RIFLE_HAND = os.environ.get('RIFLE_HAND', 'bone_9')
def build_pistol():
    for o in list(rifle.children): bpy.data.objects.remove(o)
    part('box', (.012, 0, -.075), (.034, .030, .17), STEEL)          # suwadło
    part('cyl', (.006, 0, -.175), (.014, .014, .04), STEEL)          # wylot lufy
    part('box', (-.040, 0, -.012), (.070, .028, .040), WOOD)         # chwyt
    part('box', (-.012, 0, -.045), (.012, .022, .05), STEEL)         # kabłąk
PISTOL = os.environ.get('PISTOL') == '1'; MUZ = .20 if PISTOL else .75
build_pistol() if PISTOL else build_rifle()
def place_rifle(swing=0.0):
    b = pb[RIFLE_HAND]; hp = (b.head + b.tail) * .5
    R = Matrix.Rotation(FWD * swing, 4, LAT)
    rifle.matrix_basis = Matrix.Translation(hp + Vector((0.0, 0, 0))) @ R

AAA = .35
MXF = os.environ.get('MX')
if MXF:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import retarget_mixamo as RM
    KEY = os.path.basename(GLB)[:-4]
    reset(); MXD = RM.load(MXF, arm, KEY); HR_, HL_ = MXD['hands']
    def place_rifle_mx():
        hr = pb[HR_]; hl = pb[HL_]
        pr = (hr.head + hr.tail) * .5; pl = (hl.head + hl.tail) * .5
        ax = (pl - pr)
        if PISTOL: ax = -(hr.head - hr.parent.head) if hr.parent else ax
        if ax.length < 1e-5: ax = Vector((.3, 0, -1))
        ax.normalize(); z = -ax                       # muzzle = -z
        up = Vector((0, 0, 1)); x = (up - z * up.dot(z))
        if x.length < 1e-4: x = Vector((1, 0, 0))
        x.normalize(); y = z.cross(x)
        Mx = Matrix(((x.x, y.x, z.x, 0), (x.y, y.y, z.y, 0), (x.z, y.z, z.z, 0), (0, 0, 0, 1)))
        rifle.matrix_basis = Matrix.Translation(pr + ax * (.0 if PISTOL else .03)) @ Mx
ANIM = os.environ.get('ANIM', 'walk'); PH = [float(x) for x in os.environ.get('PHASES', '0').split(',')]

# ---- tryb PARTS=1: render osobnych części ciała (kolor + głębokość) pod system części silnika
PARTS = os.environ.get('PARTS') == '1'
PN = ['legL', 'legR', 'torso', 'armL', 'armR', 'head']
partobj = {}
def build_parts():
    import bmesh
    t = RM.TABLES[KEY]; bp = {}
    for pn in ('armL', 'armR', 'legL', 'legR'):
        for n, seg in t[pn]: bp[n] = pn
    for n, seg in t['torso']: bp[n] = 'head' if seg[0] in ('Neck', 'Head') else 'torso'
    def part_of(b):
        while b is not None:
            if b.name in bp: return bp[b.name]
            b = b.parent
        return 'torso'
    gp = {vg.index: part_of(arm.data.bones.get(vg.name)) if arm.data.bones.get(vg.name) else 'torso' for vg in body.vertex_groups}
    vp = []
    for v in body.data.vertices:
        acc = {}
        for g in v.groups: acc[gp[g.group]] = acc.get(gp[g.group], 0) + g.weight
        vp.append(max(acc, key=acc.get) if acc else 'torso')
    for pn in PN:
        o = body.copy(); o.data = body.data.copy(); o.name = 'P_' + pn; scn.collection.objects.link(o)
        o.parent = body.parent; o.matrix_parent_inverse = body.matrix_parent_inverse.copy()
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        kill = []
        for f in bm.faces:
            c = {}
            for vv in f.verts: c[vp[vv.index]] = c.get(vp[vv.index], 0) + 1
            if max(c, key=c.get) != pn: kill.append(f)
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free()
        o.hide_render = True; partobj[pn] = o
    print('PARTS built', {k: len(v.data.polygons) for k, v in partobj.items()})
    build_caps(vp)
capobj = {}
def build_caps(vp):
    """Zaślepki (kikuty): dla każdej pary tułów–kończyna płaska "tarcza" w miejscu cięcia, z tymi samymi wagami szkieletu co ciało."""
    import bmesh
    bm0 = bmesh.new(); bm0.from_mesh(body.data); bm0.faces.ensure_lookup_table(); bm0.edges.ensure_lookup_table()
    fp = {}
    for f in bm0.faces:
        c = {}
        for vv in f.verts: c[vp[vv.index]] = c.get(vp[vv.index], 0) + 1
        fp[f.index] = max(c, key=c.get)
    seam = {}
    for e in bm0.edges:
        if len(e.link_faces) != 2: continue
        a, b = fp[e.link_faces[0].index], fp[e.link_faces[1].index]
        if a != b and 'torso' in (a, b):
            limb = b if a == 'torso' else a
            if limb != 'torso': seam.setdefault(limb, []).append((e.verts[0].index, e.verts[1].index))
    bm0.free()
    for limb, edges in seam.items():
        o = body.copy(); o.data = body.data.copy(); o.name = 'C_' + limb; scn.collection.objects.link(o)
        o.parent = body.parent; o.matrix_parent_inverse = body.matrix_parent_inverse.copy()
        bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
        dl = bm.verts.layers.deform.active
        bmesh.ops.delete(bm, geom=list(bm.faces), context='FACES_ONLY'); bm.verts.ensure_lookup_table()
        # składowe spójne krawędzi szwu -> wachlarz trójkątów do środka każdej pętli
        par = {}
        def fnd(x):
            while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
            return x
        for a, b in edges: par[fnd(a)] = fnd(b)
        comps = {}
        for a, b in edges: comps.setdefault(fnd(a), []).append((a, b))
        nf = 0
        for ce in comps.values():
            bm.verts.ensure_lookup_table(); vs = sorted({i for e in ce for i in e}); cen = sum((bm.verts[i].co for i in vs), Vector()) / len(vs)
            cv = bm.verts.new(cen); bm.verts.ensure_lookup_table()
            if dl:
                w = {}
                for i in vs:
                    for g, wt in bm.verts[i][dl].items(): w[g] = w.get(g, 0) + wt / len(vs)
                for g, wt in w.items(): cv[dl][g] = wt
            bm.verts.ensure_lookup_table()
            for a, b in ce:
                try: bm.faces.new((bm.verts[a], bm.verts[b], cv)); nf += 1
                except ValueError: pass
        bm.to_mesh(o.data); bm.free(); o.hide_render = True; capobj[limb] = o
    print('CAPS built', {k: len(v.data.polygons) for k, v in capobj.items()})
def depth_override():
    # kodowanie jak w render_char3.py (POS): R = ((x+y)*U + z*U*KZ + 64)/128, G = z*U*KZ/64
    m = bpy.data.materials.new('POS'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Position'], sep.inputs[0])
    def mth(op, a_, b_):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a_, b_)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: nt.links.new(v, n.inputs[i])
        return n.outputs[0]
    xy = mth('ADD', sep.outputs[0], sep.outputs[1])
    dep = mth('ADD', mth('MULTIPLY', xy, U), mth('MULTIPLY', sep.outputs[2], U * KZ))
    Rr = mth('MULTIPLY', mth('ADD', dep, 64), 1 / 128); Gc = mth('MULTIPLY', sep.outputs[2], U * KZ / 64)
    cc = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(Rr, cc.inputs[0]); nt.links.new(Gc, cc.inputs[1]); cc.inputs[2].default_value = 0.5
    em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(cc.outputs[0], em.inputs[0]); em.inputs[1].default_value = 1
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0]); return m
def flesh_override():
    m = bpy.data.materials.new('FLESH'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (0.42, 0.045, 0.04, 1); em.inputs[1].default_value = 1
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0]); return m
def render_set(path):
    scn.render.filepath = path; bpy.ops.render.render(write_still=True)
scn.render.use_persistent_data = False
JALL = {}
if PARTS: build_parts(); DM = depth_override(); FM = flesh_override()
for idx, ph in enumerate(PH):
    if MXF: RM.apply(arm, MXD, int(ph), vl); place_rifle_mx(); swing_done = True
    elif ANIM == 'walk': pose_walk(ph * math.pi / 4)
    else: reset()
    if not MXF: place_rifle((AAA * math.sin(ph * math.pi / 4)) * (-1 if RIFLE_HAND == 'bone_9' else 1) if ANIM == 'walk' else 0)
    vl.update()
    if PARTS:  # stawy w układzie lokalnym postaci (x=bok, y=przód, z=wysokość), jak render_char3.joints
        rz = piv.rotation_euler.copy(); piv.rotation_euler = (0, 0, 0); vl.update(); mwa = arm.matrix_world
        def Ej(w): return [round(w.y * U, 2), round(w.x * U, 2), round(w.z * U * KZ, 2)]
        tt = RM.TABLES[KEY]; hd = lambda n: Ej(mwa @ arm.pose.bones[n].head)
        Jn = {'armL': hd(tt['armL'][1][0]), 'armR': hd(tt['armR'][1][0]), 'legL': hd(tt['legL'][0][0]), 'legR': hd(tt['legR'][0][0]),
              'torsoC': hd(tt['torso'][1][0]), 'head': hd(tt['torso'][2][0]), 'handL': hd(HL_) if MXF else None, 'handR': hd(HR_) if MXF else None}
        rm = mwa @ rifle.matrix_basis; Jn['muzzle'] = Ej(rm @ Vector((0, 0, -MUZ))); JALL[idx] = Jn; piv.rotation_euler = rz; vl.update()
    for d in dirs:
        piv.rotation_euler = (0, 0, math.pi / 2 + (d + int(os.environ.get('DSHIFT', 0))) * math.pi / 4); vl.update()
        color_mode(); scn.render.filepath = f'{OUT}/prev_{ANIM}{idx}_{d}.png'; bpy.ops.render.render(write_still=True)
        if PARTS:
            def vis(names):
                body.hide_render = True
                for k, o in partobj.items(): o.hide_render = k not in names
                for o in rifle.children: o.hide_render = 'rifle' not in names
            for k in ([] if os.environ.get('CAPSONLY') else PN + ['rifle']):
                vis([k]); scn.cycles.samples = 24; vl.material_override = None
                render_set(f'{OUT}/part_{idx}_{d}_{k}.png')
                if not os.environ.get('HRONLY'):
                    vl.material_override = DM; scn.cycles.samples = 1; scn.cycles.filter_width = 0.01; scn.view_settings.view_transform = 'Raw'
                    render_set(f'{OUT}/partz_{idx}_{d}_{k}.png')
                    vl.material_override = None; scn.view_settings.view_transform = 'Standard'; scn.cycles.filter_width = 1.2
            for k, co in ({} if os.environ.get('HRONLY') else capobj).items():
                body.hide_render = True
                for o in partobj.values(): o.hide_render = True
                for o in rifle.children: o.hide_render = True
                for o in capobj.values(): o.hide_render = o is not co
                vl.material_override = FM; scn.cycles.samples = 4; scn.view_settings.view_transform = 'Raw'
                render_set(f'{OUT}/part_{idx}_{d}_cap_{k}.png')
                vl.material_override = DM; scn.cycles.samples = 1; scn.cycles.filter_width = 0.01
                render_set(f'{OUT}/partz_{idx}_{d}_cap_{k}.png')
                vl.material_override = None; scn.view_settings.view_transform = 'Standard'; scn.cycles.filter_width = 1.2
            for o in capobj.values(): o.hide_render = True
            body.hide_render = False
            for o in partobj.values(): o.hide_render = True
            for o in rifle.children: o.hide_render = False
import json as _j; _j.dump(JALL, open(f'{OUT}/joints.json', 'w')) if PARTS else None
print('ALLDONE', flush=True)
