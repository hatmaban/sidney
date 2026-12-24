# Sidney's seated figure below the video: coat, legs, shoes, and a knee rug that is dropped onto him as cloth.
# Imported by room.py. The chair faces -Y here; room.py turns everything to match the armchair.
import bpy, bmesh, math
from mathutils import Vector, Matrix
def build(tube, obj, cloth_mats, chair):
    coat, plaid, shoe = cloth_mats; made = []
    rings = []; bm = bmesh.new(); n = 32
    for z, w, d, y in ((.5, .185, .13, .04), (.6, .195, .135, .035), (.72, .2, .13, .03), (.84, .2, .12, .035), (.92, .195, .105, .045), (.97, .175, .085, .055), (1.0, .13, .06, .06), (1.02, .06, .04, .06)):
        r = []
        for i in range(n):
            a = 2 * math.pi * i / n; c, s = math.cos(a), math.sin(a); r.append(bm.verts.new((w * math.copysign(abs(c) ** .8, c), y + d * math.copysign(abs(s) ** .8, s), z)))
        rings.append(r)
    for a, b in zip(rings, rings[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    bm.faces.new(rings[-1]); bm.faces.new(rings[0][::-1]); made.append(obj('torso', bm, coat, kind='sidney', smooth=True))
    for s in (-1, 1):
        made.append(tube('sleeve', coat, [(s*.165, .05, .945), (s*.215, .03, .88), (s*.245, .01, .76), (s*.24, -.05, .68), (s*.17, -.2, .665), (s*.1, -.3, .67)], lambda t: .058 - .012 * t, 14, steps=5, kind='sidney'))
        made.append(tube('thigh', coat, [(s*.09, .05, .555), (s*.105, -.2, .56), (s*.115, -.42, .555), (s*.12, -.49, .5), (s*.125, -.5, .4), (s*.13, -.5, .2), (s*.13, -.5, .07)], lambda t: .083 - .02 * t, 16, steps=5, kind='sidney'))
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=10, radius=1)
        for v in bm.verts:
            v.co = Vector((v.co.x * .048 * (1 + .12 * (v.co.y < 0)), v.co.y * .145, max(v.co.z, -.55) * .058 * (1 if v.co.y > .1 else .72)))
        bmesh.ops.transform(bm, matrix=Matrix.Translation((s*.145, -.565, .034)) @ Matrix.Rotation(s * .16, 4, 'Z'), verts=bm.verts); made.append(obj('shoe', bm, shoe, kind='sidney', smooth=True))
    # the rug: top edge held at his chest, the rest falls over arms, lap and knees
    N, M = 64, 84; bm = bmesh.new(); u = bm.loops.layers.uv.verify(); half = .37
    def start(i, j):
        x = (i / N * 2 - 1) * half; t = j / M * 1.18
        y0 = -.165 + .55 * max(0, abs(x) - .12) ** 1.6
        return (x, y0 - t * .86, .872 - .35 * max(0, abs(x) - .1) - t * .05)
    g = [[bm.verts.new(start(i, j)) for i in range(N + 1)] for j in range(M + 1)]
    for j in range(M):
        for i in range(N):
            f = bm.faces.new((g[j][i], g[j+1][i], g[j+1][i+1], g[j][i+1]))
            for lp, (a, b) in zip(f.loops, ((i, j), (i, j+1), (i+1, j+1), (i+1, j))): lp[u].uv = (a / N * 2 * half / .42, b / M * 1.18 / .42)
    rug = obj('kneerug', bm, plaid, kind='sidney', smooth=True, uv='own')
    vg = rug.vertex_groups.new(name='pin'); 
    for j in range(3):                                # only the middle of the edge is tucked in; the corners fall
        for i in range(N + 1):
            k = 1 - min(1, max(0, (abs(i / N * 2 - 1) - .42) / .16))
            if k > 0: vg.add([j * (N + 1) + i], k * (1 if j == 0 else .6), 'REPLACE')
    solids = made + chair
    for o in solids:
        c = o.modifiers.new('hit', 'COLLISION'); o.collision.thickness_outer = .008; o.collision.cloth_friction = 25
    c = rug.modifiers.new('cloth', 'CLOTH'); s = c.settings; s.quality = 8; s.mass = .5; s.tension_stiffness = s.compression_stiffness = 25; s.shear_stiffness = 10; s.bending_stiffness = 1.2; s.air_damping = 2
    s.vertex_group_mass = 'pin'; c.collision_settings.distance_min = .008; c.collision_settings.collision_quality = 4; c.collision_settings.use_self_collision = True; c.collision_settings.self_distance_min = .006
    scene = bpy.context.scene; scene.frame_end = 90; c.point_cache.frame_end = 90
    for f in range(1, 91): scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(rug.evaluated_get(dg)); rug.modifiers.clear(); rug.data = me
    so = rug.modifiers.new('s', 'SOLIDIFY'); so.thickness = .007; bpy.context.view_layer.objects.active = rug; bpy.ops.object.modifier_apply(modifier='s')
    for o in solids: o.modifiers.remove(o.modifiers['hit'])
    scene.frame_set(1); return made + [rug]
