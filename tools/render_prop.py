# render_prop.py: render statycznego/lekko animowanego GLB (plecak, kieszeń) w 8 kierunkach jak render_mon (ta sama kamera/światło/skala)
# env: SIZE (wysokość w jednostkach gry, postać = 1.8), DIRS, HR_SS, YAW (offset), SWAY=1 (kołysanie: fazy PHASES), ATTACH="plik:x,y,z,scale,yaw;..." (kieszenie na panelu MOLLE)
import bpy, sys, math, json, os
import numpy as np
from mathutils import Vector, Matrix
GLB, OUT = sys.argv[1], sys.argv[2]
U = 10.0; KZ = 2.449489743 / 2; SS = int(os.environ.get('HR_SS', 2)); P = 2 * math.sqrt(2) * U * SS
RES = 128 * SS; AX, AY = 64 * SS, 100 * SS
SIZE = float(os.environ.get('SIZE', .6))
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in list(new):
        if o.type == 'MESH' and o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
    meshes = [o for o in new if o.type == 'MESH' and o.name in bpy.data.objects]
    return max(meshes, key=lambda o: len(o.data.vertices))
scn = bpy.context.scene; vl = bpy.context.view_layer
body = load(GLB); body.parent = None; vl.update()
def bbox(o):
    return np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices])
W = bbox(body); ext = W.max(0) - W.min(0)
root = bpy.data.objects.new('ROOT', None); scn.collection.objects.link(root)
inner = bpy.data.objects.new('INNER', None); scn.collection.objects.link(inner); inner.parent = root
body.parent = inner
# model Tripo: z w górę (po imporcie glTF). skala wg wysokości
s = SIZE / ext[2]; inner.scale = (s, s, s)
ctr = Vector(((W.min(0)[0] + W.max(0)[0]) / 2, (W.min(0)[1] + W.max(0)[1]) / 2, W.min(0)[2]))
inner.rotation_euler = (0, 0, math.radians(float(os.environ.get('YAW', 0))))
rot = Matrix.Rotation(math.radians(float(os.environ.get('YAW', 0))), 3, 'Z')
inner.location = -(rot @ (ctr * s))
extras = []
for spec in [x for x in os.environ.get('ATTACH', '').split(';') if x]:
    f, v = spec.split(':'); x, y, z, sc, yw = [float(t) for t in v.split(',')]
    o = load(f); o.parent = None; vl.update(); We = bbox(o); ee = We.max(0) - We.min(0)
    c = Vector(((We.min(0)[0] + We.max(0)[0]) / 2, (We.min(0)[1] + We.max(0)[1]) / 2, (We.min(0)[2] + We.max(0)[2]) / 2))
    k = sc * ext[2] / ee[2]          # sc = wysokość kieszeni jako ułamek wysokości plecaka
    em = bpy.data.objects.new('EM', None); scn.collection.objects.link(em); em.parent = inner
    em.location = (W.min(0)[0] + x * ext[0], W.min(0)[1] + y * ext[1], W.min(0)[2] + z * ext[2])    # pozycja w bbox plecaka (ułamki)
    em.rotation_euler = (0, 0, math.radians(yw))
    o.parent = em; o.scale = (o.scale[0] * k, o.scale[1] * k, o.scale[2] * k); o.location = -(c * k)
    extras.append(em)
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

def color_mode(): vl.material_override = None; scn.cycles.samples = 24; scn.cycles.filter_width = 1.2; scn.cycles.max_bounces = 3

dirs = [int(x) for x in os.environ.get('DIRS', '0,1,2,3,4,5,6,7').split(',')]
PH = [float(x) for x in os.environ.get('PHASES', '0').split(',')]
for idx, ph in enumerate(PH):
    a = ph * math.pi / 4
    if os.environ.get('SWAY'):        # kołysanie plecaka przy chodzie: pochylenie + przechył + podskok, kieszenie z opóźnieniem
        inner.rotation_euler = (.045 * math.sin(2 * a + .6), .03 * math.sin(a), math.radians(float(os.environ.get('YAW', 0))))
        inner.location = -(rot @ (ctr * s)) + Vector((0, 0, .012 * abs(math.sin(a)) * SIZE * 3))
        for em in extras: em.rotation_euler[0] = .05 * math.sin(2 * a - .4)
    for d in dirs:
        root.rotation_euler = (0, 0, math.pi / 2 + d * math.pi / 4); vl.update()
        color_mode(); scn.render.filepath = f'{OUT}/prev_{idx}_{d}.png'; bpy.ops.render.render(write_still=True)
print('ALLDONE', flush=True)
