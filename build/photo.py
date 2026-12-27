"""Lays the photograph of Sidney's body over his modelled body, so the picture has depth and can lean and breathe.
Usage: python photo.py photo.jpg suit.f32 suit.u32 relief.bin ArmChair_01.gltf out_folder
suit.*: his modelled body from parlor.glb, in room coordinates (position and baked light for each corner; triangles).
The photograph was made from a render of the model, so its camera is known. Units are metres from the foot of his
chair: x to his left, y up, z toward the visitor."""
import sys, math, numpy as np, bpy
from PIL import Image, ImageFilter
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from mathutils import Vector
from mathutils.bvhtree import BVHTree
photo, suit, tris, reliefbin, armchair, out = sys.argv[1:7]
CHAIR, TURN = np.array((.62, .012, -1.0)), -math.atan2(.62, 1.55)                       # same numbers as room.py
EYE, PITCH, F = np.array((0, 1.228, 1.669)), math.radians(19.5), 768 / math.tan(math.radians(33))
RIGHT, UP, AHEAD = np.array((1., 0, 0)), np.array((0, math.cos(PITCH), -math.sin(PITCH))), np.array((0, -math.sin(PITCH), -math.cos(PITCH)))
W, H, STEP = 832, 1248, 5
def ray(u, v): return AHEAD + np.multiply.outer((126 + u * 900 - 576) / F, RIGHT) - np.multiply.outer((151 + v * 1350 - 768) / F, UP)
def spot(p): q = p - EYE; d = q @ AHEAD; return np.stack([((q @ RIGHT) / d * F + 576 - 126) / 900, (768 - (q @ UP) / d * F - 151) / 1350], -1), d
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

# 1. Cut him out. The backdrop and the chair are different greens, so compare green with the pixel's own brightness.
rgb = np.asarray(Image.open(photo).convert('RGB').resize((W, H), Image.LANCZOS)).astype(np.float32); r, g, b = rgb.transpose(2, 0, 1); rest = np.maximum(r, b)
alpha = 1 - step(.12, .55, (g - rest) / np.maximum(g, 34)); solid = alpha > .5; tags, n = nd.label(solid); sizes = nd.sum(solid, tags, range(1, n + 1)); him = tags == 1 + int(np.argmax(sizes))
alpha *= nd.binary_dilation(him, iterations=2); rgb[..., 1] = np.minimum(g, rest * 1.01)
# his head is the live picture; only the tip of the beard stays, to back the live one
yy, xx = np.mgrid[:H, :W]; cx, cy = 418, 200
keep = np.maximum(step(236, 262, yy + 0 * xx) * (1 - step(34, 48, np.abs(xx - cx))), step(246, 250, yy)); collar = nd.gaussian_filter(rgb.mean(2), 1.5) < 80; collar = nd.binary_opening(collar & (yy > 212) & (yy < 256) & (np.abs(xx - cx) > 50), iterations=2); keep = np.maximum(keep, nd.gaussian_filter(collar.astype(float), .8)); alpha *= keep; solid = alpha > .5
ys, xs = nd.distance_transform_edt(alpha < .9, return_distances=False, return_indices=True); clean = rgb[ys, xs]; mix = np.where((alpha > .9)[..., None], rgb, clean)
picture = np.dstack([mix, alpha * 255]).clip(0, 255).astype(np.uint8)

# 2. How far away each part is, from the model, the shirt front and the chair.
s = np.fromfile(suit, '<f4').reshape(-1, 6); c, sn = math.cos(-TURN), math.sin(-TURN); q = s[:, :3] - CHAIR; body = np.stack([q[:, 0] * c + q[:, 2] * sn, q[:, 1], -q[:, 0] * sn + q[:, 2] * c], 1); light = s[:, 3:6]
faces = np.fromfile(tris, '<u4').reshape(-1, 3); rel = np.fromfile(reliefbin, '<f4').reshape(145, 109, 3)
tree = lambda v, f: BVHTree.FromPolygons([tuple(map(float, p)) for p in v], [tuple(map(int, t)) for t in f])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=armchair); o = [o for o in bpy.data.objects if o.type == 'MESH'][0]; o.scale = (1.04,) * 3; bpy.context.view_layer.update()
v = np.array([o.matrix_world @ p.co for p in o.data.vertices]); v -= ((v[:, 0].min() + v[:, 0].max()) / 2, (v[:, 1].min() + v[:, 1].max()) / 2, v[:, 2].min()); o.data.calc_loop_triangles(); seat = tree(np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1), [t.vertices for t in o.data.loop_triangles])
model = tree(body, faces); w, h = W // 2, H // 2
def look(t, u, v): d = ray(np.array(u), np.array(v)); L = np.linalg.norm(d); hit = t.ray_cast(Vector(EYE), Vector(d / L)); return hit[3] / L if hit[0] is not None else np.nan
near = np.array([[look(model, (i + .5) / w, (j + .5) / h) for i in range(w)] for j in range(h)]); cushion = np.array([[look(seat, (i + .5) / w, (j + .5) / h) for i in range(w)] for j in range(h)])
at, d = spot(rel[88:].reshape(-1, 3)); ok = (np.abs(at[:, 0] - .5) < .035) & (at[:, 1] > .2); shirt = np.full((h, w), np.nan)      # the shirt sits in front of the hollow of the coat
for (a, e), k in zip(at[ok], d[ok]): shirt[int(e * h), int(a * w)] = k
near = np.fmin(near, np.where(nd.maximum_filter(~np.isnan(shirt), 3), nd.generic_filter(shirt, np.nanmin, 5), np.nan)) if ok.any() else near

# 3. Spread those distances over the photograph's own outline, without jumps, and round the outline away.
mask = nd.zoom(alpha, .5, order=1) > .3; have = ~np.isnan(near); inner = nd.binary_erosion(have, iterations=3); hands = (yy[::2, ::2] > 545) & (yy[::2, ::2] < 650) & (np.abs(xx[::2, ::2] - 416) > 180); inner |= hands & nd.binary_erosion(have)
iy, ix = nd.distance_transform_edt(~inner, return_distances=False, return_indices=True); deep = near[iy, ix]
def soft(a, m, r): k = nd.gaussian_filter(m.astype(float), r); return nd.gaussian_filter(np.where(m, a, 0), r) / np.maximum(k, 1e-6)
area = nd.binary_dilation(mask, iterations=4); smooth = np.where(hands, soft(deep, area, 1.6), soft(deep, area, 4)); metre = smooth * 900 / F / w
edge = nd.distance_transform_edt(mask) * metre; thick = np.where(hands, .008, .035); x = np.clip(1 - edge / thick, 0, 1); smooth += np.where(hands, .006, .028) * (1 - np.sqrt(1 - x * x * .98))
front = nd.minimum_filter(np.where(np.isnan(cushion), 9, cushion), 3); smooth = np.minimum(smooth, front - .005); smooth = np.where(hands, soft(smooth, area, 1), soft(smooth, area, 2)); smooth = np.minimum(smooth, front - .003)

# 4. The sheet that carries the picture, and behind it the model, coloured by the same picture, to close the sides.
gx, gy = np.arange(0, W + 1, STEP), np.arange(0, H + 1, STEP); U, V = np.meshgrid(np.minimum(gx, W - 1) / W, np.minimum(gy, H - 1) / H); near_ = nd.map_coordinates(smooth, [V * h - .5, U * w - .5], order=1, mode='nearest')
sheet = EYE + ray(U, V) * near_[..., None]; full = nd.maximum_filter(alpha, STEP * 2 + 1) > .02
cell = lambda j, i: full[min(H - 1, gy[j] + STEP // 2), min(W - 1, gx[i] + STEP // 2)]
n = len(gx); quads = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(len(gy) - 1) for i in range(n - 1) if cell(j, i)]
idx = np.array([t for a, b_, c_, d_ in quads for t in ((a, b_, d_), (b_, c_, d_))]); used, back = np.unique(idx, return_inverse=True); P1, T1, UV1 = sheet.reshape(-1, 3)[used], back.reshape(-1, 3), np.stack([U, V], -1).reshape(-1, 2)[used]
UV2, dist = spot(body); inside = (UV2 > 0).all(1) & (UV2 < 1).all(1); lay = nd.map_coordinates(smooth, [UV2[:, 1] * h - .5, UV2[:, 0] * w - .5], order=1, mode='nearest'); want = np.where(inside, np.maximum(dist, lay + .015), dist); P2 = EYE + (body - EYE) * (want / dist)[:, None]
normal = np.zeros_like(body); fn = np.cross(body[faces[:, 1]] - body[faces[:, 0]], body[faces[:, 2]] - body[faces[:, 0]]); [np.add.at(normal, faces[:, k], fn) for k in range(3)]; seen = ((EYE - body) * normal).sum(1) > 0
length = np.linalg.norm(fn, axis=1) + 1e-12; view = EYE - body[faces].mean(1); view /= np.linalg.norm(view, axis=1)[:, None]
under = nd.map_coordinates(nd.minimum_filter(alpha, 9), [UV2[:, 1] * H, UV2[:, 0] * W], order=0, mode='constant') > .9; faces = faces[~(((fn * view).sum(1) / length > .3) & under[faces].all(1))]      # the picture hides these
mid = body[faces].mean(1); faces = faces[~((np.abs(mid[:, 0]) > .29) & (mid[:, 2] > .08))]      # cuffs and hands are thin enough to do without
dd, kk = cKDTree(body[seen]).query(P1, k=24); wt = 1 / (dd + .02) ** 2; L1 = np.einsum('ijk,ij->ik', light[seen][kk], wt) / wt.sum(1)[:, None]
L1 = np.sqrt(.55 * L1 ** 2 + .45 * (L1 ** 2).mean(0)); light = np.sqrt(.55 * light ** 2 + .45 * (light[seen] ** 2).mean(0))      # the photograph has soft shadows of its own (light is stored as a square root)
P = np.concatenate([P1, P2]).astype('<f4'); UV = np.concatenate([UV1, UV2]).astype('<f4'); L = np.concatenate([L1, light]).clip(0, 1).astype('<f4'); T = np.concatenate([T1, faces + len(P1)]).astype('<u4')
open(f'{out}/body.bin', 'wb').write(np.array([len(P), T.size], '<u4').tobytes() + P.tobytes() + UV.tobytes() + L.tobytes() + T.tobytes())
Image.fromarray(picture, 'RGBA').resize((1024, 1536), Image.LANCZOS).save(f'{out}/body.webp', quality=90, method=6, exact=True)
print('BODY', len(P1), len(T1), 'behind', len(body), len(faces), 'light', L1.mean(0), light[seen].mean(0), 'depth', smooth[mask].min(), smooth[mask].max())
