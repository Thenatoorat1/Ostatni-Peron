# retarget_mixamo.py: przenosi animację Mixamo (X Bot, FBX) na szkielet Tripo (gracz2_rig.glb) metodą "kierunków kości".
# użycie z render_rig.py:  RM.load(fbx, arm) -> dane;  RM.apply(arm, data, frame, vl)
# Przestrzeń szkieletu Tripo: postać patrzy w +X, góra +Z, bok +Y (= lewa strona postaci).
import bpy, math
from mathutils import Vector, Matrix

def _map():
    m = {'tripo::0_Right_Limb_0': ('Spine', 'Spine1'), 'tripo::0_Right_Limb_1': ('Spine1', 'Spine2'),
         'tripo::Head_0': ('Spine2', 'Neck'), 'tripo::Head_1': ('Neck', 'Head'), 'tripo::Head_2': ('Head', 'HeadTop_End')}
    for side, legs, arm in (('Left', '0_Left', ['bone_6', 'bone_7', 'bone_8', 'bone_9']),
                            ('Right', '1_Left', ['tripo::Spine_0', 'tripo::Spine_1', 'bone_27', 'bone_28'])):
        s = side
        for i, (a, b) in enumerate([(s + 'UpLeg', s + 'Leg'), (s + 'Leg', s + 'Foot'), (s + 'Foot', s + 'ToeBase'), (s + 'ToeBase', s + 'Toe_End')]):
            m[f'tripo::{legs}_Limb_{i}'] = (a, b)
        for i, (a, b) in enumerate([(s + 'Shoulder', s + 'Arm'), (s + 'Arm', s + 'ForeArm'), (s + 'ForeArm', s + 'Hand'), (s + 'Hand', s + 'HandMiddle1')]):
            m[arm[i]] = (a, b)
    return m
MAP = _map()
ORDER = ['tripo::0_Right_Limb_0', 'tripo::0_Right_Limb_1', 'tripo::Head_0', 'tripo::Head_1', 'tripo::Head_2',
         'bone_6', 'bone_7', 'bone_8', 'bone_9', 'tripo::Spine_0', 'tripo::Spine_1', 'bone_27', 'bone_28'] + \
        [f'tripo::{l}_Limb_{i}' for l in ('0_Left', '1_Left') for i in range(4)]

def load(fbx, arm):
    """czyta pozycje stawów Mixamo dla każdej klatki, obrócone tak, by postać patrzyła w +X i skalowane do nóg Tripo"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx)
    new = [o for o in bpy.data.objects if o not in before]
    ma = [o for o in new if o.type == 'ARMATURE'][0]
    sc = bpy.context.scene; act = ma.animation_data.action
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    J = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        J.append({b.name.split(':')[-1]: ma.matrix_world @ b.head for b in ma.pose.bones})
        J[-1]['_tip'] = {b.name.split(':')[-1]: ma.matrix_world @ b.tail for b in ma.pose.bones}
    for o in new: bpy.data.objects.remove(o)
    # orientacja: średni kierunek stopa->palce ma wskazywać +X
    v = Vector((0, 0, 0))
    for j in J:
        for s in ('Left', 'Right'): v += j[s + 'ToeBase'] - j[s + 'Foot']
    v.z = 0; v.normalize(); ang = math.atan2(v.y, v.x)
    R = Matrix.Rotation(-ang, 3, 'Z')
    # skala: długość nogi Mixamo -> długość nogi Tripo
    j = J[0]; mxl = (j['LeftUpLeg'] - j['LeftLeg']).length + (j['LeftLeg'] - j['LeftFoot']).length
    pb = arm.pose.bones
    tl = pb['tripo::0_Left_Limb_0'].length + pb['tripo::0_Left_Limb_1'].length
    k = tl / mxl
    mean_h = sum(j['Hips'].z for j in J) / len(J)
    out = []
    for j in J:
        out.append({'p': {n: R @ p for n, p in j.items() if n != '_tip'}, 'dz': (j['Hips'].z - mean_h) * k})
    return {'frames': out, 'k': k, 'rest_root': pb['tripo::Root'].matrix.translation.copy()}

def apply(arm, data, frame, vl, bob=1.0):
    pb = arm.pose.bones
    for b in pb: b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0)
    vl.update()
    fr = data['frames'][frame % len(data['frames'])]; P = fr['p']
    r = pb['tripo::Root']; M = r.matrix.copy(); M.translation += Vector((0, 0, fr['dz'] * bob)); r.matrix = M; vl.update()
    for n in ORDER:
        a, b = MAP[n]; d = (P[b] - P[a])
        if d.length < 1e-6: continue
        d.normalize(); pbn = pb[n]; M = pbn.matrix.copy(); R3 = M.to_3x3()
        cur = (R3 @ Vector((0, 1, 0))).normalized()
        q = cur.rotation_difference(d)
        N = (q.to_matrix() @ R3).to_4x4(); N.translation = M.translation
        pbn.matrix = N; vl.update()
