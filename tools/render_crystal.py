"""Procedural glowing crystal cluster for the cave (no AI needed). blender-python:
python3 tools/render_crystal.py <outdir> <cyan|violet> <seed> [HR_SS env, default 6 = 3x sprite]. Colour pass only (preview); view = the game's isometric camera."""
import bpy, bmesh, sys, math, os, random
from mathutils import Vector, Matrix
OUT, PAL, SEED = sys.argv[1], sys.argv[2], int(sys.argv[3])
SS = int(os.environ.get('HR_SS', 6)); U = 10.0; P = 2 * math.sqrt(2) * U * SS; RES = 128 * SS; AY = 100 * SS
os.makedirs(OUT, exist_ok=True); random.seed(SEED)
bpy.ops.wm.read_factory_settings(use_empty=True); scn = bpy.context.scene
COL = {'cyan': ((0.35, 0.85, 1.0), (0.3, 0.85, 1.0)), 'violet': ((0.55, 0.25, 1.0), (0.7, 0.4, 1.0))}[PAL]
mat = bpy.data.materials.new('Cry'); mat.use_nodes = True; nt = mat.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (*COL[0], 1); b.inputs['Roughness'].default_value = 0.06
for k, v in (('Transmission Weight', 0.85), ('IOR', 1.55), ('Emission Strength', 0.35)):
    if k in b.inputs: b.inputs[k].default_value = v
b.inputs['Emission Color'].default_value = (*COL[0], 1)
core = bpy.data.materials.new('Core'); core.use_nodes = True; cn = core.node_tree; cn.nodes.clear()
em = cn.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*COL[1], 1); em.inputs['Strength'].default_value = 1.1
co_ = cn.nodes.new('ShaderNodeOutputMaterial'); cn.links.new(em.outputs[0], co_.inputs[0])
def crystal(x, y, h, r, tilt_x, tilt_y, mt):
    bm = bmesh.new(); n = 6; ring0 = []; ring1 = []
    for i in range(n):
        a = i / n * 2 * math.pi + random.uniform(-.12, .12); rr = r * random.uniform(.85, 1.1)
        ring0.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, 0)))
        ring1.append(bm.verts.new((math.cos(a) * rr * .92, math.sin(a) * rr * .92, h * .72)))
    tip = bm.verts.new((random.uniform(-.2, .2) * r, random.uniform(-.2, .2) * r, h))
    bm.faces.new(ring0[::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i])); bm.faces.new((ring1[i], ring1[j], tip))
    me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('c', me); scn.collection.objects.link(o)
    o.data.materials.append(mt); o.location = (x, y, 0); o.rotation_euler = (tilt_x, tilt_y, random.uniform(0, 6.28))
    for p in me.polygons: p.use_smooth = False
    return o
spec = [(0, 0, 1.45, .2, 0, 0), (.3, .12, .95, .15, .22, -.28), (-.28, .18, .7, .13, -.3, .2), (.1, -.3, .55, .11, .35, .3), (-.12, -.24, .4, .09, -.2, -.35), (.42, -.22, .35, .08, .4, .25)]
for (x, y, h, r, tx, ty) in spec:
    crystal(x, y, h, r, tx, ty, mat); crystal(x, y, h * .85, r * .4, tx, ty, core)  # bright inner core
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = 48; scn.cycles.use_denoising = False; scn.cycles.max_bounces = 8
scn.cycles.transmission_bounces = 8; scn.cycles.transparent_max_bounces = 8
scn.render.film_transparent = True; scn.render.resolution_x = scn.render.resolution_y = RES; scn.render.resolution_percentage = 100
scn.render.image_settings.file_format = 'PNG'; scn.render.image_settings.color_mode = 'RGBA'
try: scn.view_settings.view_transform = 'Standard'
except Exception: pass
w = bpy.data.worlds.new('W'); scn.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.18, .2, .26, 1); bg.inputs['Strength'].default_value = 1
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 2.2; so = bpy.data.objects.new('Sun', sun); scn.collection.objects.link(so)
Ld = Vector((0.3, -0.6, 1)).normalized(); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = (-Ld).to_track_quat('-Z', 'Y')
cam = bpy.data.cameras.new('Cam'); cam.type = 'ORTHO'; cam.ortho_scale = RES / P
cob = bpy.data.objects.new('Cam', cam); scn.collection.objects.link(cob); scn.camera = cob
e = math.radians(30)
Dc = Vector((math.cos(e) * math.cos(math.radians(45)), math.cos(e) * math.sin(math.radians(45)), math.sin(e)))
Up = Vector((-math.sin(e) * math.cos(math.radians(45)), -math.sin(e) * math.sin(math.radians(45)), math.cos(e)))
cob.location = Up * ((AY - RES / 2) / P) + Dc * 30; cob.rotation_mode = 'QUATERNION'; cob.rotation_quaternion = (-Dc).to_track_quat('-Z', 'Y'); cam.clip_end = 100
scn.render.filepath = f'{OUT}/crystal_{PAL}_{SEED}.png'; bpy.ops.render.render(write_still=True); print('DONE')
