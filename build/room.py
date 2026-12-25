# Builds Sidney's parlor in Blender and saves parlor.blend. Metres; +Y is the fireplace wall, Z is up.
# Usage: python room.py <Poly Haven models> <Poly Haven textures> <painted textures> <out.blend> <Rocketbox Assets folder> <depth.npz> <relief.bin>
import bpy, bmesh, sys, math, random, os
from mathutils import Vector, Matrix
MODELS, PH, OWN, OUT, PEOPLE, DEPTH, RELIEF = sys.argv[1:8]
random.seed(11)
pi = math.pi
W, L, H = 4.2, 5.0, 3.1                 # room
X0, X1, Y0, Y1 = -W/2, W/2, -L/2, L/2
FX, FW, FD = -.45, 1.7, .36             # chimney breast: centre, width, depth
FY = Y1 - FD                            # its face
WY, WW, WZ0, WZ1 = .75, 1.15, .5, 2.4   # window in the west wall
RAIL = 2.42
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene; col = scene.collection

# ---------- materials ----------
mats = {}
def img(path, data=False):
    i = bpy.data.images.load(path, check_existing=True)
    if data: i.colorspace_settings.name = 'Non-Color'
    return i
def mat(name, color=(.8, .8, .8), tex=None, rough=.6, metal=0, normal=None, emit=None, alpha=False, tint=None):
    if name in mats: return mats[name]
    m = mats[name] = bpy.data.materials.new(name); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        t = n.new('ShaderNodeTexImage'); t.image = img(tex)
        l.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha: l.new(t.outputs['Alpha'], b.inputs['Alpha'])
    if normal:
        t = n.new('ShaderNodeTexImage'); t.image = img(normal, True); k = n.new('ShaderNodeNormalMap')
        l.new(t.outputs['Color'], k.inputs['Color']); l.new(k.outputs['Normal'], b.inputs['Normal'])
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 1
    return m
own = lambda n: f'{OWN}/{n}.png'
wall = mat('wallpaper', tex=own('wallpaper'), rough=.85)
fr = mat('frieze', tex=own('frieze'), rough=.85)
plaster = mat('plaster', (.70, .64, .50), rough=.9)
walnut = mat('walnut', tex=own('walnut'), rough=.38)
floor = mat('floor', tex=own('floor'), rough=.42, normal=f'{PH}/wood_floor_nor_gl_1k.jpg')
rugm = mat('rug', tex=own('rug'), rough=1)
drape = mat('drape', tex=own('drape'), rough=.9)
lace = mat('lace', tex=own('lace'), rough=.95, alpha=True)
tile = mat('tiles', tex=own('tiles'), rough=.16)
iron = mat('iron', (.018, .017, .016), rough=.5)
brass = mat('brass', (.62, .42, .16), rough=.26, metal=1)
steel = mat('steel', (.5, .5, .5), rough=.3, metal=1)
soot = mat('soot', (.012, .01, .009), rough=.95)
coal = mat('coal', (.02, .018, .018), rough=.6)
slate = mat('slate', (.016, .016, .018), rough=.14)
glass = mat('shade', (.95, .88, .74), rough=.4)
mirror = mat('mirror', (.6, .6, .6), rough=.05)
fringe = mat('fringe', (.42, .27, .09), rough=.95)
books = mat('books', tex=own('books'), rough=.6)
page = mat('page', tex=own('page'), rough=.95)
paper = mat('paper', (.66, .56, .38), rough=.95)
sketch = mat('sketch', tex=own('sketch'), rough=.6)
dial = mat('dial', tex=own('dial'), rough=.5)
street = mat('street', tex=own('street'), rough=1)
ink = mat('ink', (.01, .01, .015), rough=.08)
fern = mat('dark', (.02, .014, .01), rough=.9)

# ---------- shape helpers: everything gets UVs in metres divided by the tile size ----------
TILE = {'wallpaper': (.8, .53), 'walnut': (1.1, 1.1), 'floor': (1.7, 1.7), 'drape': (.62, .41), 'lace': (.62, .41), 'tiles': (.305, .305), 'frieze': (.86, .43)}
def obj(name, bm, m, kind='shell', smooth=False, uv='box', shell_uv=True):
    me = bpy.data.meshes.new(name); 
    if uv == 'box':
        u = bm.loops.layers.uv.verify(); t = TILE.get(m.name, (1, 1)); bm.normal_update()
        for f in bm.faces:
            a = [abs(c) for c in f.normal]; k = a.index(max(a))
            for lp in f.loops:
                c = lp.vert.co; p = (c.y, c.z) if k == 0 else (c.x, c.z) if k == 1 else (c.x, c.y)
                lp[u].uv = (p[0] / t[0], p[1] / t[1])
    for f in bm.faces: f.smooth = smooth
    bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); col.objects.link(o); o['kind'] = kind
    return o
def quad(name, m, pts, uvs=None, **k):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new(p) for p in pts])
    if uvs:
        u = bm.loops.layers.uv.verify()
        for lp, q in zip(f.loops, uvs): lp[u].uv = q
        k['uv'] = 'own'
    return obj(name, bm, m, **k)
def box(name, m, x0, x1, y0, y1, z0, z1, bevel=0, turn=None, **k):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)) @ Matrix.Diagonal((x1-x0, y1-y0, z1-z0, 1)), verts=bm.verts)
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect='EDGES', profile=.7)
    if turn: bmesh.ops.transform(bm, matrix=turn, verts=bm.verts)
    return obj(name, bm, m, **k)
def extrude(name, m, prof, a, b, inward, **k):
    """Run a moulding from a to b. prof is (distance out from the wall, height)."""
    a, b, n = Vector(a), Vector(b), Vector(inward).normalized(); bm = bmesh.new()
    rows = [[bm.verts.new(p + n * d + Vector((0, 0, z))) for d, z in prof] for p in (a, b)]
    for i in range(len(prof) - 1): bm.faces.new((rows[0][i], rows[1][i], rows[1][i+1], rows[0][i+1]))
    for r in rows: bm.faces.new(r)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, bm, m, **k)
def lathe(name, m, prof, at=(0, 0, 0), n=24, turn=None, smooth=True, kind='prop'):
    bm = bmesh.new(); rings = []
    for r, z in prof: rings.append([bm.verts.new((r * math.cos(2*pi*i/n), r * math.sin(2*pi*i/n), z)) for i in range(n)] if r > 1e-5 else [bm.verts.new((0, 0, z))])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            if len(a) == 1 and len(b) == 1: continue
            if len(a) == 1: bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1: bm.faces.new((a[i], a[j], b[0]))
            else: bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(at) @ (turn or Matrix()), verts=bm.verts)
    return obj(name, bm, m, kind=kind, smooth=smooth)
def tube(name, m, pts, r, n=8, steps=None, kind='prop', caps=True):
    """A round bar through pts. r is a radius or a function of 0..1."""
    P = [Vector(p) for p in pts]
    if steps:                                      # Catmull-Rom through the points
        Q = [P[0]] + P + [P[-1]]; out = []
        for i in range(1, len(Q) - 2):
            for s in range(steps):
                t = s / steps; a, b, c, d = Q[i-1:i+3]
                out.append(.5 * ((2*b) + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (3*b-a-3*c+d)*t**3))
        P = out + [P[-1]]
    R = r if callable(r) else (lambda t: r)
    bm = bmesh.new(); rings = []; up = Vector((0, 0, 1))
    for i, p in enumerate(P):
        d = (P[min(i+1, len(P)-1)] - P[max(i-1, 0)]).normalized()
        s = d.cross(up); s = s.normalized() if s.length > 1e-3 else Vector((1, 0, 0)); u = s.cross(d); rr = R(i / (len(P) - 1))
        rings.append([bm.verts.new(p + (s * math.cos(2*pi*k/n) + u * math.sin(2*pi*k/n)) * rr) for k in range(n)])
    for a, b in zip(rings, rings[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k+1) % n], b[(k+1) % n], b[k]))
    if caps: bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, bm, m, kind=kind, smooth=True)
def cloth(name, m, fn, nu, nv, uvsize, kind='prop', toward=(1, 0, 0)):
    bm = bmesh.new(); u = bm.loops.layers.uv.verify(); t = TILE.get(m.name, (1, 1))
    g = [[bm.verts.new(fn(i/nu, j/nv)) for i in range(nu+1)] for j in range(nv+1)]
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((g[j][i], g[j][i+1], g[j+1][i+1], g[j+1][i]))
            for lp, (a, b) in zip(f.loops, ((i, j), (i+1, j), (i+1, j+1), (i, j+1))): lp[u].uv = (a/nu*uvsize[0]/t[0], b/nv*uvsize[1]/t[1])
    bm.normal_update()                             # light is baked on the side the normals face, so face them into the room
    if sum((f.normal * f.calc_area() for f in bm.faces), Vector()).dot(Vector(toward)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return obj(name, bm, m, kind=kind, smooth=True, uv='own')

# ---------- shell ----------
box('floor', floor, X0-.2, X1+.2, Y0-.2, Y1+.2, -.05, 0)
quad('ceiling', plaster, [(X0, Y0, H), (X0, Y1, H), (X1, Y1, H), (X1, Y0, H)])
def panel(a, b, z0, z1, m, name):               # upright wall piece from a to b (seen from the room, left to right)
    d = math.dist(a, b); t = TILE[m.name]
    s = (a[0] + a[1]) if m is wall else 0
    v0, v1 = (z0 / t[1], z1 / t[1]) if m is wall else ((z0 - RAIL) / (H - RAIL - .1), (z1 - RAIL) / (H - RAIL - .1))
    quad(name, m, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(s/t[0], v0), ((s+d)/t[0], v0), ((s+d)/t[0], v1), (s/t[0], v1)])
FL, FR = FX - FW/2, FX + FW/2
runs = [((X0, Y1), (FL, Y1)), ((FL, Y1), (FL, FY)), ((FL, FY), (FR, FY)), ((FR, FY), (FR, Y1)), ((FR, Y1), (X1, Y1)), ((X1, Y1), (X1, Y0)), ((X1, Y0), (X0, Y0)), ((X0, Y0), (X0, Y1))]
DW, DH = 1.35, 2.3                              # doorway in the south wall
OW, OH = .84, .86                               # fireplace opening
for i, (a, b) in enumerate(runs):
    panel(a, b, RAIL, H, fr, f'frieze{i}')
    if i == 7:
        panel(a, (X0, WY-WW/2), 0, RAIL, wall, 'west1'); panel((X0, WY+WW/2), b, 0, RAIL, wall, 'west2')
        panel((X0, WY-WW/2), (X0, WY+WW/2), 0, WZ0, wall, 'west3'); panel((X0, WY-WW/2), (X0, WY+WW/2), WZ1, RAIL, wall, 'west4')
    elif i == 6:
        panel(a, (DW/2, Y0), 0, RAIL, wall, 's1'); panel((-DW/2, Y0), b, 0, RAIL, wall, 's2'); panel((DW/2, Y0), (-DW/2, Y0), DH, RAIL, wall, 's3')
    elif i == 2:
        panel(a, (FX-OW/2, FY), 0, RAIL, wall, 'f1'); panel((FX+OW/2, FY), b, 0, RAIL, wall, 'f2'); panel((FX-OW/2, FY), (FX+OW/2, FY), OH, RAIL, wall, 'f3')
    else: panel(a, b, 0, RAIL, wall, f'wall{i}')
base = [(0, 0), (.028, 0), (.028, .17), (.022, .185), (.024, .2), (.012, .225), (.006, .24), (0, .24)]
railp = [(0, -.02), (.018, -.02), (.03, 0), (.03, .012), (.04, .022), (.03, .035), (0, .035)]
corn = [(0, -.16), (.015, -.16), (.02, -.145), (.02, -.13), (.05, -.11), (.075, -.075), (.085, -.045), (.1, -.045), (.1, -.03), (.135, -.012), (.135, 0), (0, 0)]
def inward(a, b): d = (Vector(b) - Vector(a)).normalized(); return (d.y, -d.x, 0)
for i, (a, b) in enumerate(runs):
    n = inward(a, b); d = (Vector(b) - Vector(a)).normalized()
    segs = [(a, b)]
    if i == 6: segs = [(a, (DW/2+.12, Y0)), ((-DW/2-.12, Y0), b)]
    if i == 2: segs = [(a, (FX-.72, FY)), ((FX+.72, FY), b)]
    for p, q in segs: extrude(f'base{i}', walnut, base, (*p, 0), (*q, 0), n)
    ext = .04 if i in (1, 2, 3) else 0          # wrap the outer corners of the chimney breast
    p, q = Vector(a) - d * ext, Vector(b) + d * ext
    extrude(f'rail{i}', walnut, railp, (*p, RAIL), (*q, RAIL), n)
    ext = .135 if i == 2 else 0
    p, q = Vector(a) - d * ext, Vector(b) + d * ext
    extrude(f'corn{i}', plaster, corn, (*p, H), (*q, H), n)
# ceiling medallion
lathe('medallion', plaster, [(.52, H), (.5, H-.02), (.47, H-.025), (.45, H-.012), (.4, H-.012), (.37, H-.035), (.33, H-.04), (.3, H-.015), (.16, H-.02), (.13, H-.05), (.07, H-.06), (0, H-.06)], n=64, kind='shell').data.flip_normals()
for k in range(16):
    a = k * pi / 8; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((.225*math.cos(a), .225*math.sin(a), H-.014)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Diagonal((.065, .028, .022, 1)), verts=bm.verts); obj('petal', bm, plaster, smooth=True)
# rug and its fringe
RX, RY = 1.32, 1.72; RC = (.12, .05)
quad('rug', rugm, [(RC[0]-RX, RC[1]-RY, .012), (RC[0]+RX, RC[1]-RY, .012), (RC[0]+RX, RC[1]+RY, .012), (RC[0]-RX, RC[1]+RY, .012)], [(0, 0), (1, 0), (1, 1), (0, 1)])
for s in (-1, 1):
    bm = bmesh.new(); y = RC[1] + s * RY
    for k in range(150):
        x = RC[0] - RX + (k + .5) * 2 * RX / 150; j = random.uniform(-.008, .008); l_ = random.uniform(.05, .07)
        p = [bm.verts.new(v) for v in ((x-.005, y, .011), (x+.005, y, .011), (x+.004+j, y+s*l_, .003), (x-.004+j, y+s*l_, .003))]; f = bm.faces.new(p if s > 0 else p[::-1]); f.normal_update()
        if f.normal.z < 0: f.normal_flip()
    obj('rugfringe', bm, paper)

# ---------- window ----------
wy0, wy1 = WY - WW/2, WY + WW/2
for s, y in ((-1, wy0), (1, wy1)):              # reveals
    quad('reveal', walnut, [(X0, y, WZ0), (X0-.2, y, WZ0), (X0-.2, y, WZ1), (X0, y, WZ1)][::s])
quad('reveal', walnut, [(X0, wy0, WZ1), (X0-.2, wy0, WZ1), (X0-.2, wy1, WZ1), (X0, wy1, WZ1)][::-1])
box('sill', walnut, X0-.2, X0+.075, wy0-.13, wy1+.13, WZ0-.035, WZ0, .006); box('apron', walnut, X0, X0+.022, wy0-.1, wy1+.1, WZ0-.14, WZ0-.035, .004)
def casing(wallx, out, ya, yb, z0, z1, axis):
    for s, y in ((-1, ya), (1, yb)):
        lo, hi = sorted((y, y + s * .12))
        for d, i0, i1 in ((.022, 0, 0), (.032, .018, .018), (.026, .05, .05)):
            a0, a1 = lo + i0, hi - i1
            (box('case', walnut, *sorted((wallx, wallx + out*d)), a0, a1, z0, z1, .004) if axis == 'x' else box('case', walnut, a0, a1, *sorted((wallx, wallx + out*d)), z0, z1, .004))
    for d, a, b, e in ((.026, z1, z1+.12, .12), (.04, z1+.12, z1+.135, .13), (.06, z1+.135, z1+.16, .15), (.035, z1+.02, z1+.05, .125)):
        (box('head', walnut, *sorted((wallx, wallx + out*d)), ya-e, yb+e, a, b, .004) if axis == 'x' else box('head', walnut, ya-e, yb+e, *sorted((wallx, wallx + out*d)), a, b, .004))
casing(X0, 1, wy0, wy1, WZ0, WZ1, 'x')
mid = (WZ0 + WZ1) / 2
for x, z0, z1 in ((X0-.13, mid-.02, WZ1), (X0-.09, WZ0, mid+.02)):   # two sashes, two panes each
    for y0, y1, a, b in ((wy0, wy0+.045, z0, z1), (wy1-.045, wy1, z0, z1), (WY-.012, WY+.012, z0, z1), (wy0, wy1, z0, z0+.05), (wy0, wy1, z1-.045, z1)): box('sash', walnut, x-.02, x+.02, y0, y1, a, b)
quad('street', street, [(X0-6, WY-6.5, -4.3), (X0-6, WY+6.5, -4.3), (X0-6, WY+6.5, 8.7), (X0-6, WY-6.5, 8.7)], [(0, 0), (1, 0), (1, 1), (0, 1)], kind='sky')
# lace against the glass, then velvet drapes tied back, then a valance
for s in (-1, 1):
    cloth('lace', lace, lambda u, v, s=s: (X0+.045+.012*math.sin(u*44)*(1-.3*v), WY + s*(-.02 + u*(WW/2+.05)), WZ0+.02+v*(WZ1-WZ0)), 60, 6, (.85, 1.85))
POLE = WZ1 + .13
def drapefn(s):
    def f(u, v):
        z = .015 + v * (POLE - .015); tie = 1.05
        g = math.exp(-((z - tie) / .42) ** 2); wide = .40 * (1 - .66 * g) * (.86 if z < tie else 1)
        inner = .30 * min(1, max(0, (z - tie) / 1.0)) ** 1.5
        y = WY + s * (WW/2 + .16 - (u - .12) * (wide + inner)); a = .034 * (1 - .45 * g) * (1 + .2*math.sin(5*z))
        return (X0 + .105 + a * math.sin(u * 2*pi*6.5 + .5*math.sin(3*z+s)) + .02 * math.sin(2*pi*u*2.3+1), y + .006*math.sin(9*z+u*20), z)
    return f
for s in (-1, 1):
    cloth('drape', drape, drapefn(s), 90, 46, (1.25, 2.5))
    tube('tieback', fringe, [(X0+.02, WY+s*(WW/2+.2), 1.13), (X0+.12, WY+s*(WW/2+.2), 1.06), (X0+.17, WY+s*(WW/2+.1), 1.03), (X0+.12, WY+s*(WW/2-.03), 1.06), (X0+.05, WY+s*(WW/2-.03), 1.08)], .011, steps=6)
    lathe('tassel', fringe, [(0, 0), (.022, .0), (.018, .1), (.012, .115), (.018, .13), (.012, .15), (0, .155)], (X0+.165, WY+s*(WW/2+.1), .86), 12)
yv = WW/2 + .24
cloth('valance', drape, lambda u, v: (X0+.165+.018*math.sin(u*2*pi*15), WY-yv+u*2*yv, POLE+.02-(1-v)*(.24+.07*abs(math.cos(u*3*pi)))), 120, 6, (2.6, .32))
cloth('valfringe', fringe, lambda u, v: (X0+.168+.018*math.sin(u*2*pi*15), WY-yv+u*2*yv, POLE+.02-(.24+.07*abs(math.cos(u*3*pi)))-(1-v)*.035), 120, 1, (1, 1))
for s in (-1, 1): cloth('valside', drape, lambda u, v, s=s: (X0+u*.17, WY+s*yv, POLE+.02-(1-v)*.31), 4, 3, (.17, .3), toward=(0, s, 0))
tube('pole', brass, [(X0+.165, WY-yv-.06, POLE+.035), (X0+.165, WY+yv+.06, POLE+.035)], .016, 12)
for s in (-1, 1): lathe('finial', brass, [(0, -.04), (.02, -.035), (.034, 0), (.02, .035), (.012, .045), (.018, .055), (0, .07)], (X0+.165, WY+s*(yv+.08), POLE+.035), 14, Matrix.Rotation(-s*pi/2, 4, 'X'))

# ---------- doorway, sliding doors and portieres ----------
casing(Y0, 1, -DW/2, DW/2, 0, DH, 'y')
box('doors', walnut, -DW/2, DW/2, Y0-.1, Y0-.06, 0, DH)
for s in (-1, 1):
    quad('jamb', walnut, [(s*DW/2, Y0, 0), (s*DW/2, Y0-.1, 0), (s*DW/2, Y0-.1, DH), (s*DW/2, Y0, DH)][::-s])
    for z0, z1 in ((.22, .85), (1.0, 1.25), (1.4, 2.12)):
        for k, dd in ((0, .012), (.035, .005)): box('dpanel', walnut, *sorted((s*(.09+k), s*(DW/2-.09-k))), Y0-.062, Y0-.06+dd, z0+k, z1-k, .003)
    box('escutcheon', brass, *sorted((s*.03, s*.065)), Y0-.062, Y0-.054, 1.05, 1.2, kind='prop')
def portiere(s):
    def f(u, v):
        z = .012 + v * (DH + .02); tie = 1.0; g = math.exp(-((z - tie)/.5)**2)
        return (s*(DW/2+.2 - u*(.52*(1-.5*g))), Y0+.12+.036*(1-.4*g)*math.sin(u*2*pi*6+.4*math.sin(2.5*z)), z)
    return f
for s in (-1, 1): cloth('portiere', drape, portiere(s), 72, 30, (1.2, 2.3), toward=(0, 1, 0))
tube('doorpole', brass, [(-DW/2-.3, Y0+.12, DH+.06), (DW/2+.3, Y0+.12, DH+.06)], .017, 12)
for s in (-1, 1): lathe('dfinial', brass, [(0, -.04), (.02, -.035), (.036, 0), (.02, .035), (0, .06)], (s*(DW/2+.32), Y0+.12, DH+.06), 14, Matrix.Rotation(s*pi/2, 4, 'Y'))
for k in range(12): lathe('ring', brass, [(.026, -.004), (.032, 0), (.026, .004), (.022, 0), (.026, -.004)], ((-1 if k < 6 else 1)*(DW/2+.17-(k % 6)*.09), Y0+.12, DH+.052), 14, Matrix.Rotation(pi/2, 4, 'Y'))

# ---------- fireplace ----------
F = lambda x: FX + x
def fbox(n, m, x0, x1, d0, d1, z0, z1, bevel=.004, **k): return box(n, m, F(x0), F(x1), FY-d1, FY-d0, z0, z1, bevel, **k)
# firebox: splayed iron and brick, open to the room
i0, i1, ib, ih = OW/2-.12, .22, .3, .74
bm = bmesh.new()
P = [(-i0, 0), (-i1, ib), (i1, ib), (i0, 0)]
lo = [bm.verts.new((F(x), FY+d, .0)) for x, d in P]; hi = [bm.verts.new((F(x), FY+d, ih)) for x, d in P]
for k in range(3): bm.faces.new((lo[k], lo[k+1], hi[k+1], hi[k]))
bm.faces.new(hi); bm.faces.new(lo[::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces:
    if (Vector((F(0), FY+.1, .35)) - f.calc_center_median()).dot(f.normal) < 0: f.normal_flip()
obj('firebox', bm, soot)
# tiled slips beside the opening, iron frame inside them
quad('slipL', tile, [(F(-.57), FY-.012, 0), (F(-i0-.02), FY-.012, 0), (F(-i0-.02), FY-.012, .915), (F(-.57), FY-.012, .915)], [(0, 0), (.5, 0), (.5, 3), (0, 3)])
quad('slipR', tile, [(F(i0+.02), FY-.012, 0), (F(.57), FY-.012, 0), (F(.57), FY-.012, .915), (F(i0+.02), FY-.012, .915)], [(0, 0), (.5, 0), (.5, 3), (0, 3)])
quad('slipT', tile, [(F(-i0-.02), FY-.012, .77), (F(i0+.02), FY-.012, .77), (F(i0+.02), FY-.012, .915), (F(-i0-.02), FY-.012, .915)], [(0, .5), (2, .5), (2, 1), (0, 1)])
for x0, x1, z0, z1 in ((-i0-.035, -i0+.015, 0, .79), (i0-.015, i0+.035, 0, .79), (-i0-.035, i0+.035, .73, .79)): fbox('ironframe', iron, x0, x1, -.02, .03, z0, z1, .008, kind='prop')
bm = bmesh.new(); N = 20                        # arched hood of the grate
for k in range(N):
    a0, a1 = pi*k/N, pi*(k+1)/N; r = i0
    p = [(F(-r*math.cos(a)), FY-.004, .48+.25*math.sin(a)) for a in (a0, a1)]; q = [(F(-r*math.cos(a)), FY-.004, .735) for a in (a0, a1)]
    bm.faces.new([bm.verts.new(v) for v in (p[0], p[1], q[1], q[0])])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = obj('hood', bm, iron, kind='prop')
if o.data.polygons[0].normal.y > 0: o.data.flip_normals()
tube('hoodrim', iron, [(F(-i0*math.cos(pi*k/N)), FY-.012, .48+.25*math.sin(pi*k/N)) for k in range(N+1)], .011)
# grate and coals
for k in range(5): z = .16 + k*.034; tube('bar', iron, [(F(-i0+.02), FY+.02, z), (F(-.16), FY-.045, z), (F(.16), FY-.045, z), (F(i0-.02), FY+.02, z)], .007, 6, steps=5)
for x in (-.2, 0, .2): tube('bar', iron, [(F(x), FY-.045+abs(x)*.12, .1), (F(x), FY-.047+abs(x)*.12, .325)], .009, 6)
fbox('ashpan', iron, -.24, .24, -.05, .04, .015, .11, .01, kind='prop')
for x in (-.05, .05): lathe('knob', brass, [(0, .016), (.009, .012), (.006, 0)], (F(x), FY-.04, .065), 10, Matrix.Rotation(pi/2, 4, 'X'))
for k in range(74):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(.024, .042))
    for v in bm.verts: v.co *= random.uniform(.75, 1.2)
    lvl = k // 26; d = random.uniform(-.015, .2); hw = (.27 - d*.35) * (1 - .18*lvl)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((F(random.uniform(-hw, hw)), FY + d, .17+lvl*.05+random.uniform(0, .02)+d*.12)), verts=bm.verts); obj('coals', bm, coal, kind='coal')
# mantel in walnut
for s in (-1, 1):
    a, b = sorted((s*.57, s*.72)); fbox('pil', walnut, a, b, 0, .075, 0, 1.1); fbox('plinth', walnut, a-.012, b+.012, 0, .092, 0, .19)
    fbox('pilpanel', walnut, a+.03, b-.03, 0, .083, .26, .92, .008); fbox('cap', walnut, a-.01, b+.01, 0, .095, .97, 1.0); fbox('cap2', walnut, a-.005, b+.005, 0, .085, 1.0, 1.02)
    c = s*.645
    lathe('rosette', walnut, [(.045, 0), (.045, .008), (.034, .014), (.028, .006), (.018, .012), (0, .018)], (F(c), FY-.075, 1.06), 20, Matrix.Rotation(pi/2, 4, 'X'), kind='shell')
    bm = bmesh.new(); pr = [(.075, 1.1), (.2, 1.1), (.205, 1.075), (.185, 1.05), (.14, 1.035), (.115, 1.0), (.105, .95), (.115, .92), (.1, .905), (.075, .92)]   # scrolled bracket
    v = [[bm.verts.new((F(c+dx), FY-d, z)) for d, z in pr] for dx in (-.035, .035)]
    for r in v: bm.faces.new(r)
    for k in range(len(pr)): j = (k+1) % len(pr); bm.faces.new((v[0][k], v[0][j], v[1][j], v[1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); obj('bracket', bm, walnut)
fbox('lintel', walnut, -.57, .57, 0, .06, .915, 1.1); fbox('lintelpanel', walnut, -.5, .5, 0, .07, .95, 1.065, .01); fbox('lintelpanel2', walnut, -.17, .17, 0, .08, .935, 1.08, .012)
fbox('bed', walnut, -.75, .75, 0, .19, 1.1, 1.125, .008); fbox('shelf', walnut, -.82, .82, 0, .27, 1.125, 1.16, .009)
SH = 1.16
# overmantel with mirror
for s in (-1, 1):
    a, b = sorted((s*.6, s*.72)); fbox('opil', walnut, a, b, 0, .045, SH, 2.12); fbox('opanel', walnut, a+.025, b-.025, 0, .052, SH+.12, 2.02, .008); fbox('oplinth', walnut, a-.008, b+.008, 0, .06, SH, SH+.08); fbox('ocap', walnut, a-.008, b+.008, 0, .06, 2.05, 2.075)
fbox('obot', walnut, -.6, .6, 0, .035, SH, SH+.07); fbox('otop', walnut, -.6, .6, 0, .035, 2.0, 2.12)
for x0, x1, z0, z1 in ((-.6, -.575, SH+.07, 2.0), (.575, .6, SH+.07, 2.0), (-.6, .6, SH+.07, SH+.095), (-.6, .6, 1.975, 2.0)): fbox('obead', walnut, x0, x1, 0, .045, z0, z1, .008)
fbox('ocorn1', walnut, -.75, .75, 0, .07, 2.12, 2.15); fbox('ocorn2', walnut, -.78, .78, 0, .11, 2.15, 2.175, .008); fbox('ocorn3', walnut, -.8, .8, 0, .135, 2.175, 2.2, .006)
quad('mirror', mirror, [(F(-.58), FY-.014, SH+.09), (F(.58), FY-.014, SH+.09), (F(.58), FY-.014, 1.98), (F(-.58), FY-.014, 1.98)], [(0, 0), (1, 0), (1, 1), (0, 1)], kind='mirror')
# hearth and fender
box('hearth', tile, F(-.76), F(.76), FY-.46, FY, 0, .022, .004)
fz = [(F(-.7), FY-.03), (F(-.7), FY-.36), (F(-.63), FY-.42), (F(.63), FY-.42), (F(.7), FY-.36), (F(.7), FY-.03)]
for z, r in ((.045, .012), (.17, .011)): tube('fender', brass, [(*p, z) for p in fz], r, 10)
for k in range(17): x = -.6+k*.075; tube('fpost', brass, [(F(x), FY-.42, .045), (F(x), FY-.42, .17)], .004, 6)
for s in (-1, 1):
    for d in (.1, .2, .3): tube('fpost', brass, [(F(s*.7), FY-d, .045), (F(s*.7), FY-d, .17)], .004, 6)
    lathe('fball', brass, [(0, 0), (.012, .003), (.022, .025), (.012, .046), (0, .05)], (F(s*.665), FY-.39, .175), 14)
# coal scuttle and poker
lathe('scuttle', brass, [(.0, 0), (.085, 0), (.09, .015), (.075, .035), (.12, .1), (.14, .2), (.125, .27), (.118, .27), (.13, .2), (.11, .11), (0, .08)], (F(1.0), FY+.0, .015), 28)
tube('scuttlehandle', brass, [(F(1.0)-.13, FY, .26), (F(1.0)-.11, FY, .38), (F(1.0), FY, .43), (F(1.0)+.11, FY, .38), (F(1.0)+.13, FY, .26)], .007, 8, steps=5)
for k in range(9):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(.03, .045))
    for v in bm.verts: v.co *= random.uniform(.75, 1.2)
    a = k * 2.4; r = .03*math.sqrt(k); bmesh.ops.transform(bm, matrix=Matrix.Translation((F(1.0)+r*math.cos(a), FY+r*math.sin(a), .24+random.uniform(-.01, .02))), verts=bm.verts); obj('cold', bm, mat('coldcoal', (.02, .018, .018), rough=.5), kind='prop')
tube('poker', brass, [(F(.8), FY-.03, .05), (F(.79), FY-.005, .72)], .006, 8); lathe('pokerknob', brass, [(0, 0), (.014, .01), (.017, .03), (.01, .05), (0, .056)], (F(.79), FY-.004, .7), 12)
# black slate mantel clock
c0 = FY - .135
def cb(m, x0, x1, d0, d1, z0, z1, b=.003): return box('clock', m, F(x0), F(x1), c0-d1, c0-d0, SH+z0, SH+z1, b, kind='prop')
cb(slate, -.17, .17, -.075, .075, 0, .03); cb(slate, -.155, .155, -.065, .065, .03, .05); cb(slate, -.115, .115, -.055, .055, .05, .25); cb(slate, -.15, .15, -.065, .065, .25, .27); cb(slate, -.16, .16, -.07, .07, .27, .285); cb(slate, -.1, .1, -.05, .05, .285, .31)
for s in (-1, 1): lathe('clockcol', brass, [(.014, 0), (.014, .012), (.009, .018), (.009, .182), (.014, .19), (.014, .2)], (F(s*.132), c0-.045, SH+.05), 14)
bm = bmesh.new(); u = bm.loops.layers.uv.verify(); f = bm.faces.new([bm.verts.new((F(.075*math.cos(a)), c0-.0565, SH+.15+.075*math.sin(a))) for a in [2*pi*k/40 for k in range(40)]])
for lp, k in zip(f.loops, range(40)): a = 2*pi*k/40; lp[u].uv = (.5+.49*math.cos(a), .5+.49*math.sin(a))
f.normal_update(); 
if f.normal.y > 0: f.normal_flip()
obj('dial', bm, dial, kind='prop', uv='own')
lathe('bezel', brass, [(.074, .0), (.078, .008), (.086, .008), (.09, 0)], (F(0), c0-.055, SH+.15), 40, Matrix.Rotation(pi/2, 4, 'X'))

# ---------- gasolier ----------
GZ = 2.12
lathe('gstem', brass, [(.0, H-.05), (.07, H-.055), (.075, H-.075), (.05, H-.1), (.02, H-.13), (.013, H-.16), (.013, GZ+.42), (.03, GZ+.4), (.022, GZ+.36), (.013, GZ+.34), (.013, GZ+.2), (.03, GZ+.18), (.05, GZ+.13), (.058, GZ+.09), (.045, GZ+.05), (.03, GZ+.03), (.055, GZ+.01), (.06, GZ-.01), (.04, GZ-.04), (.018, GZ-.06), (.026, GZ-.08), (.018, GZ-.1), (0, GZ-.115)], n=22)
flames = []
for k in range(4):
    a = pi/4 + k*pi/2; e = lambda r, z: (r*math.cos(a), r*math.sin(a), GZ+z)
    tube('garm', brass, [e(.05, .01), e(.13, -.06), e(.24, -.05), e(.34, .02), e(.4, .03), e(.42, .06), e(.42, .1)], lambda t: .0095-.002*t, 8, steps=7)
    tube('gscroll', brass, [e(.06, .1), e(.13, .15), e(.21, .11), e(.23, .04), e(.18, .01), e(.15, .05), e(.18, .075)], lambda t: .006-.002*t, 6, steps=6)
    lathe('gburner', brass, [(0, .06), (.02, .065), (.024, .08), (.014, .095), (.05, .115), (.056, .125), (.05, .13), (.012, .12), (.009, .165), (0, .17)], e(.42, 0), 16)
    tube('gkey', brass, [e(.33, .015), e(.33, -.015)], .004, 6); bm = None
    prof = [(.05, .12), (.062, .14), (.085, .175), (.092, .21), (.082, .245), (.088, .275), (.105, .295)]
    o = lathe('gshade', glass, prof, e(.42, 0), 28, kind='glow')
    flames.append(e(.42, .2))

# ---------- bookcase ----------
bx0, bx1, by0, by1, bh = X0+.0, X0+.32, -2.12, -.98, 1.72
box('bcback', walnut, bx0, bx0+.015, by0, by1, .08, bh); box('bcplinth', walnut, bx0, bx1+.01, by0-.01, by1+.01, 0, .09, .004)
for y in (by0, (by0+by1)/2-.012, by1-.025): box('bcside', walnut, bx0, bx1, y, y+.025, .09, bh)
zs = [.09, .45, .8, 1.12, 1.42, bh-.025]
for z in zs: box('bcshelf', walnut, bx0, bx1-.005, by0, by1, z, z+.025)
box('bctop', walnut, bx0, bx1+.03, by0-.03, by1+.03, bh, bh+.03, .008); box('bctop2', walnut, bx0, bx1+.015, by0-.015, by1+.015, bh-.02, bh, .004)
def book(x1, y, z, w, h, d, k, lean=0):
    """Spine faces the room. Column k of the spine sheet."""
    bm = bmesh.new(); u = bm.loops.layers.uv.verify(); N = 5; ring = []
    for i in range(N+1): t = i/N; ring.append((x1 + .006*math.sin(pi*t), y + w*t))
    v = [[bm.verts.new((px, py, zz)) for px, py in ring] for zz in (z, z+h)]
    back = [[bm.verts.new((x1-d, yy, zz)) for yy in (y, y+w)] for zz in (z, z+h)]
    def fc(vs, uvs):
        f = bm.faces.new(vs)
        for lp, q in zip(f.loops, uvs): lp[u].uv = ((k + .06 + .88*q[0])/16, q[1])
    for i in range(N): fc((v[0][i], v[0][i+1], v[1][i+1], v[1][i]), ((i/N, .13), ((i+1)/N, .13), ((i+1)/N, 1), (i/N, 1)))
    fc((back[0][0], v[0][0], v[1][0], back[1][0]), ((0, .2), (.02, .2), (.02, .24), (0, .24))); fc((v[0][N], back[0][1], back[1][1], v[1][N]), ((0, .2), (.02, .2), (.02, .24), (0, .24)))
    fc([*v[1], back[1][1], back[1][0]], [(.5, .06)]*(N+3))
    if lean: bmesh.ops.transform(bm, matrix=Matrix.Translation((0, y, z)) @ Matrix.Rotation(lean, 4, 'X') @ Matrix.Translation((0, -y, -z)), verts=bm.verts)
    obj('book', bm, books, kind='prop', uv='own')
for si, z in enumerate(zs[:-1]):
    top = zs[si+1] - z - .025
    for y0_, y1_ in ((by0+.03, (by0+by1)/2-.02), ((by0+by1)/2+.02, by1-.03)):
        y = y0_; sett = random.randrange(16)
        while y < y1_ - .05:
            if random.random() < .3: sett = random.randrange(16)
            w = random.uniform(.022, .05); h = min(top-.02, random.uniform(.19, .27) * (1.15 if si == 0 else 1)); book(bx1-.05-random.uniform(0, .02), y, z+.025, w, h, .17, sett if random.random() < .6 else random.randrange(16)); y += w + .0015
            if random.random() < .04: y += random.uniform(.03, .08)

# ---------- pictures, sabre ----------
def cord(x, y, ztop, w, n):                      # picture wire up to the rail
    for s in (-1, 1): tube('cord', fringe, [(x[0]+x[1]*s*w, y[0]+y[1]*s*w, ztop), (x[0]+n[0]*.03, y[0]+n[1]*.03, RAIL+.015)], .0022, 5)
def frame_e(cy, cz, w, h, m, uvs=((0, 0), (1, 0), (1, 1), (0, 1))):  # a framed sheet on the east wall
    x = X1; quad('art', m, [(x-.02, cy+w/2, cz-h/2), (x-.02, cy-w/2, cz-h/2), (x-.02, cy-w/2, cz+h/2), (x-.02, cy+w/2, cz+h/2)], uvs, kind='prop')
    t = .045
    for a, b, c, d in ((cy-w/2-t, cy+w/2+t, cz+h/2, cz+h/2+t), (cy-w/2-t, cy+w/2+t, cz-h/2-t, cz-h/2), (cy-w/2-t, cy-w/2, cz-h/2, cz+h/2), (cy+w/2, cy+w/2+t, cz-h/2, cz+h/2)):
        box('artframe', walnut, x-.035, x, a, b, c, d, .008, kind='prop')
    for a, b, c, d in ((cy-w/2-.006, cy+w/2+.006, cz+h/2-.006, cz+h/2+.004), (cy-w/2-.006, cy+w/2+.006, cz-h/2-.004, cz-h/2+.006), (cy-w/2-.004, cy-w/2+.006, cz-h/2, cz+h/2), (cy+w/2-.006, cy+w/2+.004, cz-h/2, cz+h/2)):
        box('artgilt', brass, x-.032, x, a, b, c, d, kind='prop')
    cord((x-.01, 0), (cy, 1), cz+h/2+t, w*.35, (0, 0))
frame_e(-.62, 1.62, .6, .45, sketch)
# a cavalry sabre in its scabbard under the sketch: curved blade, brass guard, wire grip
sy, sz, sx = -.62, 1.235, X1-.03
arc = lambda t: (sx, sy + .5*(1-2*t), sz - .055*math.sin(pi*t) + .02*(1-t))
tube('scabbard', steel, [arc(t/16) for t in range(17)], lambda t: .0155 - .004*t, 10)
for t in (.12, .4): p = arc(t); lathe('sring', steel, [(.017, -.009), (.019, 0), (.017, .009), (.0145, 0), (.017, -.009)], p, 12, Matrix.Rotation(pi/2, 4, 'X'))
g0 = Vector(arc(0)); tube('grip', ink, [g0, g0+Vector((0, .06, .014)), g0+Vector((0, .115, .014))], lambda t: .012+.003*math.sin(pi*t), 10)
lathe('pommel', brass, [(0, 0), (.015, .004), (.018, .016), (.012, .026), (0, .03)], g0+Vector((0, .11, .014)), 12, Matrix.Rotation(-pi/2, 4, 'X'))
lathe('guardplate', brass, [(0, 0), (.03, 0), (.032, .003), (0, .005)], g0, 16, Matrix.Rotation(-pi/2, 4, 'X'))
for a in (-.5, .0, .5): tube('guard', brass, [g0+Vector((-.01*0, .002, -.025)), g0+Vector((a*.05, .04, -.052)), g0+Vector((a*.05, .09, -.04)), g0+Vector((0, .13, .005))], .0036, 7, steps=6)
for y in (sy-.28, sy+.3): tube('hook', brass, [(X1, y, sz-.055), (sx-.02, y, sz-.06), (sx-.022, y, sz-.03)], .004, 6)

# ---------- Poly Haven furniture ----------
def prop(n, at, turn=0, scale=1, keep=None, ratio=None, tag='prop', tilt=None, drop=(), cover=None):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{MODELS}/{n}/{n}.gltf'); bpy.context.view_layer.update()
    new = [o for o in bpy.data.objects if o not in before]; ms = [o for o in new if o.type == 'MESH' and (not keep or any(k in o.name for k in keep))]
    for o in ms:
        mw = o.matrix_world.copy(); o.parent = None; o.data = o.data.copy(); o.data.transform(mw); o.matrix_world = Matrix()
        if mw.determinant() < 0: o.data.flip_normals()
    for o in new:
        if o not in ms: bpy.data.objects.remove(o)
    for o in ms:                                  # cut away flames and dark glass, and re-cover upholstery
        bad = [i for i, m in enumerate(o.data.materials) if any(d in m.name for d in drop)]
        if bad:
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in bad], context='FACES'); bm.to_mesh(o.data); bm.free()
        if cover:
            for m in o.data.materials:
                for t in m.node_tree.nodes:
                    if t.type == 'TEX_IMAGE' and any(l.to_socket.name == 'Base Color' for l in m.node_tree.links if l.from_node == t): t.image = img(own(cover))
    pts = [v.co for o in ms for v in o.data.vertices]; c = [(min(p[i] for p in pts) + max(p[i] for p in pts))/2 for i in range(3)]; z0 = min(p.z for p in pts)
    M = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, 'Z') @ (tilt or Matrix()) @ Matrix.Scale(scale, 4) @ Matrix.Translation((-c[0], -c[1], -z0))
    for o in ms:
        o.data.transform(M); o['kind'] = tag; o.name = n + '_' + o.name
        while len(o.data.uv_layers) > 1: o.data.uv_layers.remove(o.data.uv_layers[-1])
        if ratio:
            md = o.modifiers.new('d', 'DECIMATE'); md.ratio = ratio; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
    print('PROP', n, sum(len(o.data.loop_triangles) or len(o.data.polygons) for o in ms), [round(max((M@Vector(p) if 0 else p)[i] for p in [v.co for o in ms for v in o.data.vertices]), 2) for i in range(3)]); return ms
SX, SY = .62, 1.0; face = -math.atan2(SX, SY + .55)      # Sidney's chair looks at the visitor
chair = prop('ArmChair_01', (0, 0, 0), 0, 1.04, cover='claret')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figure
him, eyes = figure.body(PEOPLE, None); him.data.materials.append(mat('suit', tex=own('suit'), rough=.85)) if not him.data.materials else him.data.materials.__setitem__(0, mat('suit', tex=own('suit'), rough=.85))
while len(him.data.materials) > 1: him.data.materials.pop()
figure.relief(DEPTH, him, eyes, RELIEF)
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1)      # the back of his head, for the mirror; kept well behind his face
bmesh.ops.transform(bm, matrix=Matrix.Translation((0, eyes.y + .125, eyes.z + .012)) @ Matrix.Diagonal((.072, .072, .098, 1)), verts=bm.verts)
hair = obj('hair', bm, mat('hair', (.17, .165, .155), rough=.9), kind='sidney', smooth=True)
for o in chair + [him, hair]: o.data.transform(Matrix.Translation((SX, SY, .012)) @ Matrix.Rotation(face, 4, 'Z'))
prop('GreenChair_01', (-.03, -.62, .012), pi + face)
prop('Sofa_01', (X1-.4, -.62, 0), -pi/2, cover='gold')
prop('vintage_grandfather_clock_01', (1.72, Y1-.25, 0), 0, drop=['glass'])
prop('round_wooden_table_01', (1.42, 1.38, 0), .3, .62 )
TZ = 1.01*.62
prop('side_table_tall_01', (-1.62, .15-.42+.0, 0), 0, 1); prop('potted_plant_02', (-1.62, -.27, .76), 1.2, .82, ratio=.3)
prop('GothicCommode_01', (-1.66, Y1-.30, 0), 0, .62)
CZ_ = 1.34*.62
prop('marble_bust_01', (-1.83, Y1-.27, CZ_), .25, .8, ratio=.4); prop('antique_ceramic_vase_01', (-1.48, Y1-.27, CZ_), 0, .62, ratio=.5)
prop('fancy_picture_frame_01', (-1.68, Y1-.02, 1.52), 0, .95); cord((-1.68, 1), (Y1-.02, 0), 1.95, .18, (0, 0))
prop('fancy_picture_frame_02', (1.02, Y1-.05, 1.42), 0, .8, ratio=.25); cord((1.02, 1), (Y1-.03, 0), 2.02, .18, (0, 0))
c3 = prop('brass_candleholders', (F(-.55), FY-.15, SH), 0, .92, keep=['holder_02'], ratio=.45, drop=['flame'])
prop('brass_vase_03', (F(.38), FY-.14, SH), 0, 1.0)
prop('vintage_oil_lamp', (1.52, 1.52, TZ), 0, 1.0, keep=['vintage_oil_lamp'], drop=['flame', 'glass'])
lathe('chimney', mat('chimney', (.9, .9, .9), rough=.05), [(.024, .455), (.034, .49), (.036, .53), (.024, .6), (.021, .76), (.023, .775)], (1.52, 1.52, TZ), 20, kind='glass')
prop('vintage_pocket_watch', (1.18, 1.36, TZ+.012), 2.2, .85, ratio=.25, tilt=Matrix.Rotation(-pi/2, 4, 'X'))
for k, (x, y, t) in enumerate(((1.45, 1.2, .5), (1.66, 1.3, 2.4))): prop('tea_set_01', (x, y, TZ), 0, 1, keep=[f'saucer_circular_0{3+k}'], ratio=.4); prop('tea_set_01', (x, y, TZ+.012), t, 1, keep=[f'cup_small_0{1+k}'], ratio=.4)
# manuscript, pen and inkwell on the table
for k in range(7):
    a = .28 + random.uniform(-.05, .05); M = Matrix.Translation((1.27+random.uniform(-.006, .006), 1.44+random.uniform(-.006, .006), TZ + k*.0045)) @ Matrix.Rotation(a, 4, 'Z')
    box('sheets', paper, -.1, .1, -.13, .13, 0, .0042, turn=M, kind='prop')
    if k == 6: o = quad('toppage', page, [M @ Vector(p) for p in ((-.1, -.13, .0047), (.1, -.13, .0047), (.1, .13, .0047), (-.1, .13, .0047))], [(0, 0), (1, 0), (1, 1), (0, 1)], kind='prop')
tube('pen', walnut, [(1.21, 1.36, TZ+.038), (1.33, 1.42, TZ+.04)], .0035, 8); lathe('inkwell', ink, [(0, 0), (.026, 0), (.028, .02), (.02, .032), (.013, .036), (.014, .045), (.009, .045), (0, .04)], (1.36, 1.6, TZ), 18)

# ---------- lights, in three groups so each can be baked alone ----------
def light(name, group, kind, at, power, size=.05, color=(1, 1, 1), aim=None, sy_=None):
    l = bpy.data.lights.new(name, kind); l.energy = power; l.color = color
    if kind == 'POINT': l.shadow_soft_size = size
    else: l.size = size; 
    if sy_: l.shape = 'RECTANGLE'; l.size_y = sy_
    o = bpy.data.objects.new(name, l); o.location = at; o['group'] = group; col.objects.link(o)
    if aim: o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
for i, p in enumerate(flames): light(f'gas{i}', 'gas', 'POINT', p, 15, .05)
light('oil', 'gas', 'POINT', (1.52, 1.52, TZ+.52), 13, .05)
light('fire', 'fire', 'AREA', (FX, FY-.03, .34), 26, .5, aim=(FX+.15, FY-2, .75), sy_=.3)
light('fire2', 'fire', 'POINT', (FX, FY+.1, .42), 5, .1)
light('dusk', 'dusk', 'AREA', (X0-.02, WY, (WZ0+WZ1)/2), 40, WW, aim=(X0+3, WY, 1.2), sy_=WZ1-WZ0)
for o in bpy.data.objects:
    if o.type == 'MESH' and (o.get('kind') in ('glow', 'sky') or o.name.startswith(('lace', 'chimney'))): o.visible_shadow = False; o.visible_diffuse = False
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('TRIS', sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'OBJECTS', len(bpy.data.objects))
