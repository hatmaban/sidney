# Sidney's seated body, and the relief that his picture is laid over.
# The body is a Microsoft Rocketbox avatar (MIT) without its head, posed in the armchair. The chair faces -Y here.
import bpy, bmesh, math, glob, os, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SIZE = .95                                   # body scale
WIDE = .42; TALL = WIDE * 4 / 3               # the portrait's width and height in metres
WRIST = (.378, -.205, .742); TWIST = (1.2, 0)   # where his wrists rest on the armrests
def body(folder, coat_png, hip=(0, -.035, .528)):
    old = set(bpy.data.objects); bpy.ops.wm.fbx_import(filepath=glob.glob(f'{folder}/**/Business_Male_01.fbx', recursive=True)[0]); bpy.context.view_layer.update()
    new = [o for o in bpy.data.objects if o not in old]; arm = next(o for o in new if o.type == 'ARMATURE'); me = next(o for o in new if o.type == 'MESH')
    B = arm.pose.bones; mw = arm.matrix_world.copy(); imw = mw.inverted(); up = bpy.context.view_layer.update
    P = lambda n: mw @ B['Bip01 ' + n].head
    def spin(n, R):                                          # turn a bone about its own joint, in room directions
        b = B['Bip01 ' + n]; p = mw @ b.head; b.matrix = imw @ Matrix.Translation(p) @ R.to_4x4() @ Matrix.Translation(-p) @ mw @ b.matrix; up()
    def aim(n, child, to, twist=0):
        a = (P(child) - P(n)).normalized(); t = Vector(to).normalized(); spin(n, a.rotation_difference(t).to_matrix())
        if twist: spin(n, Matrix.Rotation(twist, 3, t))
    spin('Pelvis', Matrix.Rotation(-.10, 3, 'X'))              # leaning back a little, back slightly rounded
    spin('Spine1', Matrix.Rotation(.05, 3, 'X')); spin('Spine2', Matrix.Rotation(.08, 3, 'X'))
    for s, L in ((1, 'L'), (-1, 'R')):
        aim(f'{L} Thigh', f'{L} Calf', (s * .20, -1, -.10 if s > 0 else -.13)); aim(f'{L} Calf', f'{L} Foot', (s * .05, -.10 if s > 0 else .04, -1))
        aim(f'{L} Foot', f'{L} Toe0', (s * .25, -1, -.80))
        spin(f'{L} Clavicle', Matrix.Rotation(s * .13, 3, 'Y')); B[f'Bip01 {L} UpperArm'].scale = (1.08,) * 3; up()
        S = P(f'{L} UpperArm'); E = P(f'{L} Forearm'); a, b = (E - S).length, (P(f'{L} Hand') - E).length
        hips = (P('L Thigh') + P('R Thigh')) / 2; wrist = hips + (Vector((s * WRIST[0], WRIST[1], WRIST[2])) - Vector(hip)) / SIZE     # armrest, in the avatar's own space
        d = wrist - S; far = min(d.length, a + b - .002); along = (a * a - b * b + far * far) / (2 * far); d.normalize()
        pole = Vector((s * .25, .75, -.6)); pole = (pole - d * pole.dot(d)).normalized(); elbow = S + d * along + pole * math.sqrt(max(0, a * a - along * along))
        aim(f'{L} UpperArm', f'{L} Forearm', elbow - S); aim(f'{L} Forearm', f'{L} Hand', wrist - P(f'{L} Forearm'), s * TWIST[0])
        aim(f'{L} Hand', f'{L} Finger2', (s * -.10, -1, -.10), s * TWIST[1])
        for f in range(1, 5):
            for j, a in (('', .30), ('1', .55), ('2', .35)):
                n = f'{L} Finger{f}{j}'
                if 'Bip01 ' + n in B: spin(n, Matrix.Rotation(a, 3, 'X'))
        T0 = Vector(hip); print('ELBOW', L, [round(v, 3) for v in (T0 + (P(f'{L} Forearm') - hips) * SIZE)], 'WRIST', [round(v, 3) for v in (T0 + (P(f'{L} Hand') - hips) * SIZE)], flush=True)
    up(); dg = bpy.context.evaluated_depsgraph_get(); m = bpy.data.meshes.new_from_object(me.evaluated_get(dg)); m.transform(me.matrix_world)
    hips = (P('L Thigh') + P('R Thigh')) / 2; eyes = (P('LEye') + P('REye')) / 2
    T = Matrix.Translation(hip) @ Matrix.Scale(SIZE, 4) @ Matrix.Translation(-hips); m.transform(T)
    lowest = {s: min(v.co.z for v in m.vertices if v.co.x * s > 0) for s in (1, -1)}; hands = [T @ P(f'{L} Hand') for L in 'LR']
    print('FEET', lowest, 'EYES', T @ eyes, 'HANDS', hands, 'KNEES', T @ P('L Calf'), flush=True)
    bm = bmesh.new(); bm.from_mesh(m); u = bm.loops.layers.uv.active
    keep = [i for i, x in enumerate(m.materials) if 'body' in x.name][0]; drop = []
    for f in bm.faces:
        c = sum((l[u].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
        if f.material_index != keep or (.36 < c.x < .605 and c.y < .147): drop.append(f)      # head, eyes, necktie
        f.material_index = 0; f.smooth = True
    bmesh.ops.delete(bm, geom=drop, context='FACES')
    out = bpy.data.meshes.new('body'); bm.to_mesh(out); bm.free()
    for o in new: bpy.data.objects.remove(o)
    o = bpy.data.objects.new('body', out); bpy.context.scene.collection.objects.link(o); o['kind'] = 'sidney'; o.data.uv_layers[0].name = 'UVMap'
    return o, T @ eyes
def relief(npz, bodyobj, eyes, out):
    """A grid over the portrait. Head depth comes from the picture; the chest is laid just over the modeled coat."""
    z = np.load(npz); d = z['d']; H, W = d.shape; near, far = z['near'], z['out']
    NX, NY = 108, 144; top = eyes.z + .012 + TALL * .373; left = -.446 * WIDE      # the eyes sit 37.3% down the picture, the nose 44.6% across
    bm = bmesh.new(); bm.from_mesh(bodyobj.data); tree = BVHTree.FromBMesh(bm); bm.free()
    nose = d[int(.44 * H), int(.446 * W)]; pos = np.zeros((NY + 1, NX + 1, 3), np.float32)
    face = eyes.y - .045
    for j in range(NY + 1):
        for i in range(NX + 1):
            v, h = j / NY, i / NX; py, px = min(H - 1, int(v * H)), min(W - 1, int(h * W)); x = left + h * WIDE; zz = top - v * TALL
            y = face - (d[py, px] - nose) * .30
            e = near[py, px] * WIDE / W; y += .034 * max(0, 1 - e / .022) ** 2                # round the outline away from you
            hit = tree.ray_cast(Vector((x, -2, zz)), Vector((0, 1, 0)))[0]
            beard = math.hypot((h - .452) / .215, (v - .585) / .128)              # above and inside this oval is head; the rest is clothing
            k = 0 if v < .585 else min(1, max(0, (beard - 1) / .10))
            if k and hit is not None: y = y * (1 - k) + (hit.y - .005 - .012 * max(0, 1 - abs(h - .43) / .12) * (d[py, px] > .66)) * k
            elif k: y = min(y, face + .10)
            pos[j, i] = (x, y, zz)
    from scipy.ndimage import median_filter
    pos[..., 1] = np.minimum(median_filter(pos[..., 1], 3), face + .115)
    np.stack([pos[..., 0], pos[..., 2], -pos[..., 1]], -1).astype('<f4').tofile(out)       # x right, y up, z toward the visitor, from the chair's centre
    print('RELIEF', pos[..., 1].min(), pos[..., 1].max(), 'top', top, 'bottom', top - TALL); return pos
