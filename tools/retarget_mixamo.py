# retarget_mixamo.py: przenosi animację Mixamo (X Bot, FBX) na szkielet Tripo (gracz2_rig.glb) metodą "kierunków kości".
# użycie z render_rig.py:  RM.load(fbx, arm) -> dane;  RM.apply(arm, data, frame, vl)
# Przestrzeń szkieletu Tripo: postać patrzy w +X, góra +Z, bok +Y (= lewa strona postaci).
import bpy, math
from mathutils import Vector, Matrix

def _nm(n): return n if n.startswith('bone_') else 'tripo::' + n

def _chain(names, segs):
    return [(_nm(n), seg) for n, seg in zip(names, segs) if n]

def _leg(side, names):      # udo, goleń, stopa, palce
    s = side
    return _chain(names, [(s + 'UpLeg', s + 'Leg'), (s + 'Leg', s + 'Foot'), (s + 'Foot', s + 'ToeBase'), (s + 'ToeBase', s + 'Toe_End')])
def _arm(side, names):      # obojczyk, ramię, przedramię, dłoń
    s = side
    return _chain(names, [(s + 'Shoulder', s + 'Arm'), (s + 'Arm', s + 'ForeArm'), (s + 'ForeArm', s + 'Hand'), (s + 'Hand', s + 'HandMiddle1')])
def _spine(names):          # kręgosłup od miednicy do głowy (5 odcinków: Spine, Spine1, Spine2, Neck, Head)
    return _chain(names, [('Spine', 'Spine1'), ('Spine1', 'Spine2'), ('Spine2', 'Neck'), ('Neck', 'Head'), ('Head', 'HeadTop_End')])

# tabele ręczne per rig (Tripo nadaje różną topologię kości każdemu modelowi); y+ = lewa strona postaci
TABLES = {
 'gracz2_rig': dict(
    torso=_chain(['0_Right_Limb_0', '0_Right_Limb_1', 'Head_0', 'Head_1', 'Head_2'], [('Spine', 'Spine1'), ('Spine1', 'Spine2'), ('Spine2', 'Neck'), ('Neck', 'Head'), ('Head', 'HeadTop_End')]),
    armL=_arm('Left', ['bone_6', 'bone_7', 'bone_8', 'bone_9']), armR=_arm('Right', ['Spine_0', 'Spine_1', 'bone_27', 'bone_28']),
    legL=_leg('Left', ['0_Left_Limb_0', '0_Left_Limb_1', '0_Left_Limb_2', '0_Left_Limb_3']), legR=_leg('Right', ['1_Left_Limb_0', '1_Left_Limb_1', '1_Left_Limb_2', '1_Left_Limb_3']),
    hands=('bone_28', 'bone_9')),
 'cyborg_rig': dict(   # rig 2 (lekka siatka 30k): brak osobnych kości głowy; Head_0/Head_1 to obojczyk i ramię po stronie y-
    torso=_chain(['0_Left_Limb_0', '0_Left_Limb_1', '0_Left_Limb_2'], [('Spine', 'Spine1'), ('Spine1', 'Spine2'), ('Spine2', 'Neck')]),
    armL=_arm('Left', ['0_Left_Limb_3', '0_Left_Limb_4', '0_Left_Limb_5', '0_Left_Limb_6']),
    armR=_chain(['Head_0', 'Head_1', 'bone_23', 'bone_37', 'bone_24'], [('RightShoulder', 'RightArm'), ('RightArm', 'RightForeArm'), ('RightForeArm', 'RightHand'), ('RightForeArm', 'RightHand'), ('RightHand', 'RightHandMiddle1')]),
    legL=_leg('Left', ['1_Left_Limb_0', '1_Left_Limb_1', '1_Left_Limb_2', '1_Left_Limb_3']),
    legR=_chain(['0_Right_Limb_0', '0_Right_Limb_1', 'bone_44', '0_Right_Limb_2', '0_Right_Limb_3'], [('RightUpLeg', 'RightLeg'), ('RightLeg', 'RightFoot'), ('RightLeg', 'RightFoot'), ('RightFoot', 'RightToeBase'), ('RightToeBase', 'RightToe_End')]),
    hands=('bone_24', '0_Left_Limb_6')),
 'stroj_kurtka_rig': dict(
    torso=_chain(['0_Left_Limb_1', '0_Left_Limb_2', '0_Left_Limb_3', 'Head_0', 'Head_1'], [('Spine', 'Spine1'), ('Spine1', 'Spine2'), ('Spine2', 'Neck'), ('Neck', 'Head'), ('Head', 'HeadTop_End')]),
    armL=_arm('Left', ['bone_15', 'bone_16', 'bone_17', None]), armR=_arm('Right', ['0_Left_Limb_4', '0_Left_Limb_5', '0_Left_Limb_6', '0_Left_Limb_7']),
    legL=_leg('Left', ['bone_2', 'bone_3', 'bone_4', 'bone_5']), legR=_leg('Right', ['bone_6', 'bone_7', 'bone_8', 'bone_9']),
    hands=('0_Left_Limb_7', 'bone_17')),
 'stroj_peleryna_rig': dict(
    torso=_spine(['Spine_0', 'Spine_1', 'Head_0', 'Head_1', 'Head_2']),
    armL=_arm('Left', ['bone_6', '0_Left_Limb_0', '0_Left_Limb_1', '0_Left_Limb_2']), armR=_arm('Right', ['1_Right_Limb_0', '1_Right_Limb_1', '1_Right_Limb_2', '1_Right_Limb_3']),
    legL=_leg('Left', ['1_Left_Limb_0', '1_Left_Limb_1', '1_Left_Limb_2', '1_Left_Limb_3']),
    legR=_chain(['0_Right_Limb_0', '0_Right_Limb_1', '0_Right_Limb_2'], [('RightUpLeg', 'RightLeg'), ('RightLeg', 'RightFoot'), ('RightLeg', 'RightFoot')]),
    hands=('1_Right_Limb_3', '0_Left_Limb_2')),
 'stroj_plaszcz_rig': dict(
    torso=_spine(['Spine_0', 'Spine_1', 'Spine_2', 'Head_0', 'Head_1']),
    armL=_arm('Left', ['Spine_3', '0_Right_Limb_0', '0_Right_Limb_1', '0_Right_Limb_2']) + _chain(['Spine_4', 'Spine_5'], [('LeftArm', 'LeftForeArm'), ('LeftForeArm', 'LeftHand')]),
    armR=_arm('Right', ['1_Left_Limb_0', 'bone_16', 'bone_17', 'bone_18']) + _chain(['1_Left_Limb_1', 'bone_14', '1_Left_Limb_2'], [('RightArm', 'RightForeArm'), ('RightForeArm', 'RightHand'), ('RightForeArm', 'RightHand')]),
    legL=_leg('Left', ['1_Right_Limb_0', '1_Right_Limb_1', '1_Right_Limb_2', '1_Right_Limb_3']), legR=_leg('Right', ['0_Left_Limb_0', '0_Left_Limb_1', '0_Left_Limb_2', '0_Left_Limb_3']),
    hands=('bone_18', '0_Right_Limb_2')),
 'szkielet_rig2': dict(
    torso=_chain(['0_Right_Limb_0', '0_Right_Limb_1', '0_Right_Limb_2', '0_Right_Limb_3', '0_Right_Limb_4', 'Head_0'], [('Hips', 'Spine'), ('Spine', 'Spine1'), ('Spine1', 'Spine2'), ('Spine2', 'Neck'), ('Neck', 'Head'), ('Head', 'HeadTop_End')]),
    armL=_arm('Left', ['0_Right_Limb_5', '0_Right_Limb_6', '0_Right_Limb_7', '0_Right_Limb_8']), armR=_arm('Right', ['Spine_0', 'bone_7', 'bone_8', None]),
    legL=_chain(['0_Left_Limb_0', '0_Left_Limb_1', '0_Left_Limb_2'], [('LeftUpLeg', 'LeftLeg'), ('LeftLeg', 'LeftFoot'), ('LeftLeg', 'LeftFoot')]),
    legR=_leg('Right', ['1_Left_Limb_0', '1_Left_Limb_1', '1_Left_Limb_2', '1_Left_Limb_3']),
    hands=('bone_8', '0_Right_Limb_8')),
 'kreska_rig': dict(   # Kreska (Tripo, 50 kości): kręgosłup 0_Right_Limb_0..Spine_1, głowa Head_0/1, lewe kończyny = y+
    torso=_chain(['0_Right_Limb_0', 'Spine_0', 'Spine_1', 'Head_0', 'Head_1'], [('Hips', 'Spine'), ('Spine', 'Spine1'), ('Spine1', 'Spine2'), ('Neck', 'Head'), ('Head', 'HeadTop_End')]),
    armL=_arm('Left', ['bone_4', 'bone_5', 'bone_6', 'bone_7']), armR=_arm('Right', ['Spine_2', 'bone_24', 'bone_25', 'bone_26']),
    legL=_chain(['1_Left_Limb_0', '1_Left_Limb_1', '1_Left_Limb_2'], [('LeftUpLeg', 'LeftLeg'), ('LeftLeg', 'LeftFoot'), ('LeftLeg', 'LeftFoot')]),
    legR=_chain(['0_Left_Limb_0', '0_Left_Limb_1', '0_Left_Limb_2'], [('RightUpLeg', 'RightLeg'), ('RightLeg', 'RightFoot'), ('RightLeg', 'RightFoot')]),
    hands=('bone_26', 'bone_7')),
 'zawias_rig': dict(   # Zawias (Tripo, 56 kości; lewa noga i prawa ręka metalowe)
    torso=_chain(['Spine_0', '1_Left_Limb_0', '1_Left_Limb_1', 'Head_0', 'Head_1'], [('Spine', 'Spine1'), ('Spine1', 'Spine2'), ('Spine2', 'Neck'), ('Neck', 'Head'), ('Head', 'HeadTop_End')]),
    armL=_arm('Left', ['bone_4', 'bone_5', 'bone_6', 'bone_7']), armR=_arm('Right', ['1_Left_Limb_2', '1_Left_Limb_3', '1_Left_Limb_4', '1_Left_Limb_5']) + _chain(['bone_25'], [('RightArm', 'RightForeArm')]),
    legL=_chain(['0_Left_Limb_0', 'bone_49', '0_Left_Limb_1', '0_Left_Limb_2', '0_Left_Limb_3'], [('LeftUpLeg', 'LeftLeg'), ('LeftUpLeg', 'LeftLeg'), ('LeftLeg', 'LeftFoot'), ('LeftFoot', 'LeftToeBase'), ('LeftToeBase', 'LeftToe_End')]),
    legR=_chain(['0_Right_Limb_0', 'bone_54', '0_Right_Limb_1', '0_Right_Limb_2', '0_Right_Limb_3'], [('RightUpLeg', 'RightLeg'), ('RightUpLeg', 'RightLeg'), ('RightLeg', 'RightFoot'), ('RightFoot', 'RightToeBase'), ('RightToeBase', 'RightToe_End')]),
    hands=('1_Left_Limb_5', 'bone_7')),
}
def tables(key):
    t = TABLES[key]; order = []; mp = {}
    import os; drop = int(os.environ.get('MX_DROP', 0))
    for part in ('torso', 'armL', 'armR', 'legL', 'legR'):
        for n, seg in (t[part][:len(t[part]) - drop] if part.startswith('leg') and drop else t[part]): order.append(n); mp[n] = seg
    return mp, order, tuple(_nm(h) for h in t['hands'])

def load(fbx, arm, key='gracz2_rig'):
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
    legn = [n for n, sg in tables(key)[0].items() if sg[0] == 'LeftUpLeg' or sg[0] == 'LeftLeg'][:2]
    tl = sum(pb[n].length for n in legn)
    k = tl / mxl
    mean_h = sum(j['Hips'].z for j in J) / len(J)
    out = []
    for j in J:
        out.append({'p': {n: R @ p for n, p in j.items() if n != '_tip'}, 'dz': (j['Hips'].z - mean_h) * k})
    mp, order, hands = tables(key)
    return {'frames': out, 'k': k, 'MAP': mp, 'ORDER': order, 'hands': hands}

def apply(arm, data, frame, vl, bob=1.0):
    pb = arm.pose.bones
    for b in pb: b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0)
    vl.update()
    fr = data['frames'][frame % len(data['frames'])]; P = fr['p']
    r = pb['tripo::Root']; M = r.matrix.copy(); M.translation += Vector((0, 0, fr['dz'] * bob)); r.matrix = M; vl.update()
    for n in data['ORDER']:
        a, b = data['MAP'][n]; d = (P[b] - P[a])
        if d.length < 1e-6: continue
        d.normalize(); pbn = pb[n]; M = pbn.matrix.copy(); R3 = M.to_3x3()
        cur = (R3 @ Vector((0, 1, 0))).normalized()
        q = cur.rotation_difference(d)
        N = (q.to_matrix() @ R3).to_4x4(); N.translation = M.translation
        pbn.matrix = N; vl.update()
