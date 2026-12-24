# Bakes light into the room and exports it. Three light groups (gas, fire, dusk) go to the red, green and blue
# channels, so the web page can turn each one up or down. Large surfaces use a lightmap; furniture stores light per vertex.
# Usage: python bake.py <in.blend> <out folder> <lightmap size> <samples>
import bpy, sys, json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, median_filter
SRC, OUT, SIZE, SPP = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
bpy.ops.wm.open_mainfile(filepath=SRC); S = bpy.context.scene; V = bpy.context.view_layer
S.render.engine = 'CYCLES'; S.cycles.samples = SPP; S.cycles.max_bounces = 4; S.cycles.diffuse_bounces = 4; S.cycles.sample_clamp_indirect = 1; S.cycles.glossy_bounces = 0; S.cycles.caustics_reflective = False
def join(kinds, name):
    os_ = [o for o in bpy.data.objects if o.type == 'MESH' and o.get('kind') in kinds]
    bpy.ops.object.select_all(action='DESELECT')
    for o in os_:
        if o.data.uv_layers: o.data.uv_layers[0].name = 'UVMap'; o.data.uv_layers['UVMap'].active = True
        else: o.data.uv_layers.new(name='UVMap')
        for a in list(o.data.color_attributes): o.data.color_attributes.remove(a)
        o.select_set(True)
    V.objects.active = os_[0]; bpy.ops.object.join(); o = V.objects.active; o.name = o.data.name = name; return o
shell = join(['shell'], 'shell'); props = join(['prop', 'sidney'], 'props'); glow = join(['glow'], 'shades'); coals = join(['coal'], 'coals')
lm = shell.data.uv_layers.new(name='Light'); lm.active = True
bpy.ops.object.select_all(action='DESELECT'); shell.select_set(True); V.objects.active = shell
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=3 / SIZE, area_weight=0, correct_aspect=False, scale_to_bounds=False)
bpy.ops.object.mode_set(mode='OBJECT')
target = bpy.data.images.new('light', SIZE, SIZE, float_buffer=True, alpha=True)
nodes = {}
for m in shell.data.materials:
    n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = target; m.node_tree.nodes.active = n; nodes[m] = n
    for l in [l for l in m.node_tree.links if l.from_node.type == 'TEX_IMAGE']: pass
    # base textures must keep using the first UV map while the lightmap UV is active
    u = m.node_tree.nodes.new('ShaderNodeUVMap'); u.uv_map = 'UVMap'
    for t in m.node_tree.nodes:
        if t.type == 'TEX_IMAGE' and t is not n: m.node_tree.links.new(u.outputs['UV'], t.inputs['Vector'])
attr = props.data.color_attributes.new(name='bake', type='FLOAT_COLOR', domain='POINT'); props.data.color_attributes.active_color = attr
metal = []                                         # metals take no diffuse light, so they pose as paint while baking
for m in bpy.data.materials:
    if m.node_tree and (p := m.node_tree.nodes.get('Principled BSDF') or next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)):
        i = p.inputs['Metallic']; f = [l.from_socket for l in i.links]; metal.append((m, i, i.default_value, f))
        for l in list(i.links): m.node_tree.links.remove(l)
        i.default_value = 0
lights = [o for o in bpy.data.objects if o.type == 'LIGHT']
def bake(o, where):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); V.objects.active = o
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, target=where, margin=6, use_clear=True)
lum = np.array([.3, .55, .15], np.float32)
L, P, scale = [], [], {}
for g in ('gas', 'fire', 'dusk'):
    for o in lights: o.hide_render = o['group'] != g
    bake(shell, 'IMAGE_TEXTURES'); a = np.empty(SIZE*SIZE*4, np.float32); target.pixels.foreach_get(a); a = a.reshape(SIZE, SIZE, 4); L.append(a[..., :3] @ lum); mask = a[..., 3] > .5
    bake(props, 'VERTEX_COLORS'); b = np.empty(len(props.data.vertices)*4, np.float32); props.data.color_attributes['bake'].data.foreach_get('color', b); P.append(b.reshape(-1, 4)[:, :3] @ lum)
    print('BAKED', g, L[-1].mean(), P[-1].mean(), flush=True)
np.savez(f'{OUT}/raw.npz', L=np.array(L), P=np.array(P), mask=mask)
def smooth(x):                                      # edge-keeping blur, to take out render noise
    x = np.sqrt(np.maximum(x, 0)); m = median_filter(x, 3); x = np.where(np.abs(x - m) > .25 * m, m, x); num = np.zeros_like(x); den = np.zeros_like(x); g0 = gaussian_filter(x, 1.2)
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            q = np.roll(x, (dy, dx), (0, 1)); qg = np.roll(g0, (dy, dx), (0, 1)); w = np.exp(-(dx*dx+dy*dy)/9 - ((qg-g0)/.05)**2); num += w*q; den += w
    return num / den
# pictures and the clock dial have all their corners tucked under a frame; give them the light at the frame's face
def group_verts(part):
    ids = {i for i, m in enumerate(props.data.materials) if part in m.name}; vs = set()
    for p in props.data.polygons:
        if p.material_index in ids: vs.update(p.vertices)
    return np.array(sorted(vs), int)
co = np.empty(len(props.data.vertices) * 3, np.float32); props.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
for flat, near in (('canvas', 'fancy_picture_frame'), ('sketch', 'walnut'), ('dial', 'brass')):
    vs = group_verts(flat)
    if not len(vs): print('no', flat); continue
    for vset in ([vs] if flat != 'canvas' else [vs[co[vs, 0] < 0], vs[co[vs, 0] >= 0]]):
        if not len(vset): continue
        c = co[vset].mean(0); r = np.abs(co[vset] - c).max() * 1.25; ring = group_verts(near); ring = ring[np.linalg.norm(co[ring] - c, axis=1) < r]
        for x in P: x[vset] = np.percentile(x[ring], 80)
R = []; pv = []
for k, g in enumerate(('gas', 'fire', 'dusk')):
    x = smooth(L[k]); y = np.sqrt(np.maximum(P[k], 0)); top = float(max(np.percentile(x, 99.8), np.percentile(y, 99.5))); scale[g] = top ** 2
    R.append(np.clip(x / top, 0, 1)); pv.append(np.clip(y / top, 0, 1))
im = (np.dstack(R)[::-1] * 255 + .5).astype(np.uint8); Image.fromarray(im).save(f'{OUT}/light.jpg', quality=93, subsampling=0)
json.dump(scale, open(f'{OUT}/light.json', 'w'))
props.data.color_attributes.remove(props.data.color_attributes['bake'])
att = props.data.attributes.new('_LIGHT', 'FLOAT_VECTOR', 'POINT'); att.data.foreach_set('vector', np.stack(pv, 1).astype(np.float32).ravel())
for m, n in nodes.items(): m.node_tree.nodes.remove(n)
for o in lights: bpy.data.objects.remove(o)
for m, i, v0, f in metal:
    i.default_value = v0
    for s_ in f: m.node_tree.links.new(s_, i)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/baked.blend')
bpy.ops.export_scene.gltf(filepath=f'{OUT}/raw.glb', export_format='GLB', export_attributes=True, export_image_format='AUTO', export_yup=True, export_apply=False, export_extras=False, export_animations=False, export_texcoords=True, export_normals=True, export_tangents=False)
print('DONE', scale)
