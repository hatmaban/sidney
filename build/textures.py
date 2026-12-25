# Paints the parlor's own textures: wallpaper, frieze, rug, lace, tiles, paper and the view outside.
# Usage: python textures.py <folder of Poly Haven 1k textures> <output folder> <folder of Poly Haven models> <Rocketbox Assets folder>
import sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from scipy.ndimage import gaussian_filter, zoom
SRC, OUT = sys.argv[1], sys.argv[2]
random.seed(4); rng = np.random.default_rng(4)
load = lambda n: np.asarray(Image.open(f'{SRC}/{n}').convert('RGB')).astype(np.float32) / 255
def save(a, n):
    im = a if isinstance(a, Image.Image) else Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    im.save(f'{OUT}/{n}'); return im
hexc = lambda h: np.array([int(h[i:i+2], 16) / 255 for i in (0, 2, 4)], np.float32)
mix = lambda a, b, t: a * (1 - t[..., None]) + b * t[..., None]

# A damask figure, taken from a woven jacquard
g = load('floral_jacquard_diff_1k.jpg').mean(2)
g = np.asarray(Image.fromarray(np.rot90(g).copy()).resize((1024, 1024), Image.LANCZOS))     # the tile is half again as wide as it is tall
g = gaussian_filter(g, 1.6, mode='wrap') - gaussian_filter(g, 60, mode='wrap')
m = np.clip((g - np.median(g)) / (g.std() * .9) + .5, 0, 1)
grain = gaussian_filter(rng.normal(size=m.shape).astype(np.float32), .7, mode='wrap') * .035
edge = np.clip(np.hypot(*np.gradient(gaussian_filter(m, 1.2, mode='wrap'))) * 9, 0, 1)
wall = mix(np.broadcast_to(hexc('666f50'), m.shape + (3,)), hexc('8b8358'), m * .85)
wall = mix(wall, hexc('4c553c'), edge * .55) * (1 + grain[..., None])
save(wall, 'wallpaper.png')
velvet = mix(np.broadcast_to(hexc('5a1a1c'), m.shape + (3,)), hexc('7c2a26'), m) * (1 + grain[..., None] * 2)
save(velvet, 'drape.png')

# Nottingham lace: the same figure as threadwork on an open net
yy, xx = np.mgrid[0:1024, 0:1024]
net = np.maximum(np.abs(np.sin((xx + yy) * math.pi / 16)) > .9, np.abs(np.sin((xx - yy) * math.pi / 16)) > .9).astype(np.float32)
alpha = np.clip(m * .72 + net * .42 + edge * .3 + .16, 0, .93)
lace = np.concatenate([np.broadcast_to(hexc('efe6d2'), m.shape + (3,)), alpha[..., None]], 2)
save(lace, 'lace.png')

# Frieze: the wider printed band above the picture rail
def frieze():
    W, H, S = 1024, 512, 2
    im = Image.new('RGB', (W * S, H * S), '#8d8058'); d = ImageDraw.Draw(im)
    def leaf(x, y, a, l, w, c):
        pts = []
        for t in np.linspace(0, 1, 14): pts.append((t * l, math.sin(t * math.pi) ** .8 * w))
        pts += [(x_, -y_) for x_, y_ in reversed(pts)]
        ca, sa = math.cos(a), math.sin(a)
        d.polygon([((x + px * ca - py * sa) * S, (y + px * sa + py * ca) * S) for px, py in pts], fill=c, outline='#4d5236')
    for ox in range(-512, W + 512, 512):
        for sgn in (1, -1):
            pts = []
            cx, cy = ox + 256 + sgn * 128, 256 + sgn * 20
            for t in np.linspace(0, 1, 90):
                r = 118 * (1 - t) + 14; a = sgn * (t * 3.1 * math.pi) + (math.pi if sgn > 0 else 0)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a) * 1.05))
            d.line([(x * S, y * S) for x, y in pts], fill='#4d5236', width=9 * S, joint='curve')
            for i in range(2, 80, 7):
                (x, y), (x2, y2) = pts[i], pts[i + 1]; a = math.atan2(y2 - y, x2 - x)
                for s in (.8, -.8): leaf(x, y, a + s, 40 - i * .28, 9, '#5f6a45' if s > 0 else '#7b7a4a')
            for k in range(8):
                a = k * math.pi / 4; leaf(cx, cy, a, 34, 11, '#a4553c' if sgn > 0 else '#c9a55c')
            d.ellipse([(cx - 9) * S, (cy - 9) * S, (cx + 9) * S, (cy + 9) * S], fill='#e0c98a', outline='#4d5236')
    for y, h, c in ((0, 14, '#5b2f22'), (18, 5, '#c9a55c'), (H - 14, 14, '#5b2f22'), (H - 23, 5, '#c9a55c')):
        d.rectangle([0, y * S, W * S, (y + h) * S], fill=c)
    for x in range(0, W, 32): d.ellipse([(x + 11) * S, 28 * S, (x + 21) * S, 38 * S], fill='#c9a55c'); d.ellipse([(x + 11) * S, (H - 38) * S, (x + 21) * S, (H - 28) * S], fill='#c9a55c')
    save(im.resize((W, H), Image.LANCZOS), 'frieze.png')
frieze()

# Rug: drawn as one quarter, then mirrored, with knotted-wool grain and faded bands
def rug():
    w, h, S = 640, 860, 2                             # quarter size in knots
    RED, NAVY, CREAM, GOLD, ROSE, TEAL, INK = '#6b1f1d', '#1e2639', '#cbb68d', '#a9813f', '#9c4a3a', '#3c5a58', '#2a1613'
    im = Image.new('RGB', (w * S, h * S), RED); d = ImageDraw.Draw(im)
    P = lambda pts: [(x * S, y * S) for x, y in pts]
    def rosette(x, y, r, cols, n=8):
        for k, c in enumerate(cols):
            rr = r * (1 - k / len(cols) * .78)
            d.polygon(P([(x + rr * (1 + .22 * math.cos(n * a)) * math.cos(a), y + rr * (1 + .22 * math.cos(n * a)) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 96)]), fill=c)
    def leaf(x, y, a, l, wd, c):
        q = [(t * l, math.sin(t * math.pi) * wd) for t in np.linspace(0, 1, 12)]; q += [(u, -v) for u, v in reversed(q)]
        d.polygon(P([(x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)) for u, v in q]), fill=c)
    # field: a lattice of vines and small flowers
    for j in range(0, 14):
        for i in range(0, 11):
            x, y = 130 + i * 58 + (j % 2) * 29, 130 + j * 58
            for a in (.6, 2.54, 3.74, 5.68): leaf(x, y, a, 30, 4.5, TEAL if (i + j) % 2 else GOLD)
            rosette(x, y, 11, [CREAM, ROSE, INK] if (i * 2 + j) % 3 else [GOLD, NAVY, CREAM], 6)
    # corner spandrel and centre medallion
    def lobed(cx, cy, r, c, a0, a1, k=16, sy=1.25):
        d.polygon(P([(cx, cy)] + [(cx + r * (1 + .07 * abs(math.sin(k / 2 * a))) * math.cos(a), cy + sy * r * (1 + .07 * abs(math.sin(k / 2 * a))) * math.sin(a)) for a in np.linspace(a0, a1, 200)]), fill=c)
    for r, c in ((262, INK), (256, CREAM), (249, NAVY)): lobed(100, 100, r, c, 0, math.pi / 2)
    for r, c in ((330, INK), (323, CREAM), (315, NAVY), (232, GOLD), (226, RED), (120, CREAM), (114, TEAL)): lobed(w, h, r, c, math.pi, 1.5 * math.pi)
    for cx, cy, a0, rs in ((100, 100, 0, (95, 165, 220)), (w, h, math.pi, (170, 275))):
        for r in rs:
            n = max(3, int(r / 26))
            for k in range(n + 1):
                a = a0 + k / n * math.pi / 2; x, y = cx + r * math.cos(a), cy + 1.25 * r * math.sin(a)
                for b in (-.9, .9): leaf(x, y, a + b, 34, 6, GOLD if b > 0 else ROSE)
                rosette(x, y, 15, [CREAM, ROSE, NAVY, GOLD])
    rosette(w, h, 84, [GOLD, NAVY, CREAM, ROSE, INK], 12)
    # borders
    for inset, c in ((100, INK), (96, CREAM), (91, NAVY), (84, GOLD), (80, ROSE), (70, INK), (67, NAVY)):
        for b in ([0, 0, w, inset], [0, 0, inset, h]): d.rectangle([v * S for v in b], fill=c)
    for along, horiz in ((w, True), (h, False)):
        L = along; n = round((L - 45) / 54); st = (L - 45) / n
        for k in range(n + 1):
            t = 45 + k * st; x, y = (t, 45) if horiz else (45, t)
            for b in (0, math.pi): leaf(x, y, b + (0 if horiz else math.pi / 2) + .45, 30, 6, TEAL); leaf(x, y, b + (0 if horiz else math.pi / 2) - .45, 30, 6, GOLD)
            rosette(x, y, 16, [CREAM, ROSE, GOLD, INK] if k % 2 else [ROSE, CREAM, NAVY])
        for k in range(int(L / 12)):
            t = 6 + k * 12; x, y = (t, 87.5) if horiz else (87.5, t); d.polygon(P([(x - 5, y), (x, y - 3.4), (x + 5, y), (x, y + 3.4)]), fill=INK)
    for inset, c in ((22, INK), (19, GOLD), (14, RED)):
        for b in ([0, 0, w, inset], [0, 0, inset, h]): d.rectangle([v * S for v in b], fill=c)
    q = im.resize((w, h), Image.LANCZOS)
    full = Image.new('RGB', (2 * w, 2 * h)); full.paste(q, (0, 0)); full.paste(q.transpose(0), (w, 0)); full.paste(full.crop((0, 0, 2 * w, h)).transpose(1), (0, h))
    a = np.asarray(full).astype(np.float32) / 255
    knots = rng.normal(size=a.shape[:2]) * .09
    fade = gaussian_filter(rng.normal(size=(a.shape[0], 1)), (5, 0)) * .3 + zoom(gaussian_filter(rng.normal(size=(43, 32)), 3), (40, 40), order=1) * .55
    a = a * (1 + knots + fade)[..., None] * .92 + .02
    save(a, 'rug.png')
rug()

# Glazed hearth tiles
def tiles():
    im = Image.new('RGB', (512, 512), '#2b2119'); d = ImageDraw.Draw(im)
    for i in range(2):
        for j in range(2):
            x, y = i * 256 + 4, j * 256 + 4; c = 128 + i * 256, 128 + j * 256
            d.rectangle([x, y, x + 247, y + 247], fill='#5c3a22')
            d.rectangle([x + 14, y + 14, x + 233, y + 233], outline='#8a6334', width=5)
            for k in range(8):
                a = k * math.pi / 4
                q = [(t * 88, math.sin(t * math.pi) * 21) for t in np.linspace(0, 1, 14)]; q += [(u, -v) for u, v in reversed(q)]
                d.polygon([(c[0] + u * math.cos(a) - v * math.sin(a), c[1] + u * math.sin(a) + v * math.cos(a)) for u, v in q], fill='#93703d' if k % 2 else '#7a4f2a', outline='#3b2415')
            d.ellipse([c[0] - 16, c[1] - 16, c[0] + 16, c[1] + 16], fill='#a98549', outline='#3b2415')
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.3))).astype(np.float32) / 255
    save(a * (1 + zoom(rng.normal(size=(16, 16)), 32, order=1) * .06)[..., None], 'tiles.png')
tiles()

# Old paper, used by the manuscript and the sketch
def paper(w, h, c='d9c7a0'):
    n = np.zeros((h, w), np.float32)
    for s in (4, 16, 64): n += zoom(rng.normal(size=(h // s + 2, w // s + 2)).astype(np.float32), s, order=1)[:h, :w] * .018
    y, x = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(x, w - x) / w, np.minimum(y, h - y) / h)
    return hexc(c) * (1 + n - .22 * np.exp(-e * 26))[..., None]

# Manuscript page: lines of pen strokes, deliberately not readable as words
def page():
    w, h = 768, 1024; base = paper(w, h); im = Image.new('L', (w * 2, h * 2), 0); d = ImageDraw.Draw(im)
    for r in range(25):
        x, y0 = 150 + rng.normal() * 6, 190 + r * 70
        end = 1420 if r % 9 != 8 else 800
        while x < end:
            for _ in range(rng.integers(3, 9)):
                k = rng.random(); up = 38 if k > .78 else 17; dn = 24 if k < .12 else 0; ww = rng.uniform(11, 17)
                pts = [(x + ww * t + 7 * math.sin(t * 6.28), y0 - up * math.sin(t * 3.14) ** 2 + dn * math.sin(t * 6.28) - (x - 150) * .008) for t in np.linspace(0, 1, 9)]
                d.line(pts, fill=int(rng.uniform(150, 225)), width=3, joint='curve'); x += ww
            x += rng.uniform(16, 26)
    ink = np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255
    save(mix(base, hexc('3a2414'), ink * .9), 'page.png')
page()

# Pencil sketch: the Capitol with its dome unfinished, as the camp east of it saw it in the winter of 1861
def sketch():
    w, h = 1024, 768; S = 2; im = Image.new('L', (w * S, h * S), 0); d = ImageDraw.Draw(im)
    def ln(x0, y0, x1, y1, v=150, wd=2):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 40)); j = rng.normal(size=(n + 1, 2)) * .7
        d.line([((x0 + (x1 - x0) * t / n + j[t][0]) * S, (y0 + (y1 - y0) * t / n + j[t][1]) * S) for t in range(n + 1)], fill=v, width=wd)
    def box(x0, y0, x1, y1, v=150): ln(x0, y0, x1, y0, v); ln(x1, y0, x1, y1, v); ln(x1, y1, x0, y1, v); ln(x0, y1, x0, y0, v)
    def hatch(x0, y0, x1, y1, step=5, v=80):
        x = x0
        while x < x1: ln(x, y1, min(x + (y1 - y0) * .35, x1), y0, v, 2); x += step
    base = 520
    for x0, x1, top in ((110, 290, 400), (734, 914, 400), (290, 400, 420), (624, 734, 420), (400, 624, 395)):
        box(x0, top, x1, base); ln(x0 - 4, top - 6, x1 + 4, top - 6); ln(x0, top + 14, x1, top + 14, 110); ln(x0, base - 34, x1, base - 34, 120)
        for x in np.arange(x0 + 12, x1 - 8, 17): box(x, top + 26, x + 7, top + 48, 130); box(x, top + 60, x + 7, base - 42, 130); hatch(x, top + 60, x + 7, base - 42, 3, 120)
    for cx, ww in ((200, 104), (824, 104), (512, 124)):
        ln(cx - ww / 2, 394, cx, 362); ln(cx, 362, cx + ww / 2, 394); ln(cx - ww / 2, 394, cx + ww / 2, 394)
        for k in range(9): x = cx - ww / 2 + 4 + k * (ww - 8) / 8; ln(x, 396, x, base - 34, 190, 4)
        for k in range(6): ln(cx - ww / 2 - k * 4, base - 30 + k * 6, cx + ww / 2 + k * 4, base - 30 + k * 6, 130)
    box(432, 330, 592, 390); ln(420, 390, 604, 390)                       # the drum, with columns
    for k in range(17): x = 436 + k * 9.5; ln(x, 268, x, 330, 180, 3)
    ln(428, 330, 596, 330); ln(428, 266, 596, 266); ln(434, 258, 590, 258); hatch(545, 268, 590, 388, 5, 110)
    for k in range(13):                                                      # open iron ribs, no cap yet
        t = -1 + k / 6; pts = [(512 + t * 74 * math.cos(u * .62), 258 - 62 * math.sin(u * 1.05)) for u in np.linspace(0, 1, 8)]
        for p, q in zip(pts, pts[1:]): ln(*p, *q, 150)
    ln(452, 226, 572, 226, 130); ln(462, 207, 562, 207, 130)
    ln(512, 258, 512, 92, 200, 4); ln(512, 180, 610, 108, 190, 3); ln(512, 96, 610, 108, 120); ln(610, 108, 610, 176, 120); ln(512, 180, 446, 132, 170, 3); ln(512, 96, 446, 132, 120)
    for cx, cy, s in ((130, 640, 1.2), (250, 612, .9), (345, 655, 1.3), (520, 625, 1), (655, 650, 1.25), (790, 612, .9), (905, 645, 1.2)):  # tents
        a, b = 46 * s, 52 * s; ln(cx - a, cy, cx, cy - b, 200, 3); ln(cx, cy - b, cx + a, cy, 200, 3); ln(cx - a, cy, cx + a, cy, 170); ln(cx, cy - b, cx + 5, cy, 150); hatch(cx + 4, cy - b * .55, cx + a * .6, cy, 5, 120)
    for k in range(60): x = rng.uniform(50, 970); y = rng.uniform(545, 720); ln(x, y, x + rng.uniform(15, 60), y + rng.normal() * 2, 70)
    for sx in (60, 985):
        ln(sx, 540, sx, 330, 190, 4)
        for k in range(16): y = 520 - k * 11; ln(sx, y, sx + (-1) ** k * rng.uniform(25, 50), y - rng.uniform(20, 45), 130)
    ink = gaussian_filter(np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255, .5)
    base_ = paper(w, h, 'dccfae'); ink = np.clip(gaussian_filter(ink, .8) * 3.2, 0, 1)
    save(mix(base_, hexc('35302b'), ink * .85), 'sketch.png')
sketch()

# Clock dial
def dial():
    S = 1024; im = Image.new('RGB', (S, S), '#e9e0c8'); d = ImageDraw.Draw(im); c = S / 2
    from PIL import ImageFont
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', 96)
    for r, w in ((490, 10), (455, 4), (330, 3)): d.ellipse([c - r, c - r, c + r, c + r], outline='#201812', width=w)
    for k in range(60):
        a = k * math.pi / 30; r0 = 440 if k % 5 else 425; d.line([c + r0 * math.sin(a), c - r0 * math.cos(a), c + 455 * math.sin(a), c - 455 * math.cos(a)], fill='#201812', width=4 if k % 5 else 9)
    for k, n in enumerate('XII I II III IIII V VI VII VIII IX X XI'.split()):
        t = Image.new('L', (400, 160), 0); ImageDraw.Draw(t).text((200, 80), n, font=f, fill=255, anchor='mm'); t = t.rotate(-k * 30, expand=True, resample=3)
        a = k * math.pi / 6; im.paste('#201812', (int(c + 380 * math.sin(a) - t.width / 2), int(c - 380 * math.cos(a) - t.height / 2)), t)
    def hand(a, l, w): d.polygon([(c + x * math.cos(a) + y * math.sin(a), c + x * math.sin(a) - y * math.cos(a)) for x, y in ((-w * .4, -60), (-w, l * .6), (0, l), (w, l * .6), (w * .4, -60))], fill='#15100c')
    hand(math.radians(7.33 * 30), 270, 22); hand(math.radians(20 * 6), 410, 14); d.ellipse([c - 22, c - 22, c + 22, c + 22], fill='#8a6a35')   # 7:20 in the evening
    save(im.resize((512, 512), Image.LANCZOS), 'dial.png')
dial()

# The street outside at dusk
def street():
    w, h = 1024, 1024; brick = load('red_brick_03_diff_1k.jpg'); b = np.tile(brick[::4, ::4], (4, 4, 1)) * hexc('58607e') * .55
    y = np.linspace(0, 1, h)[:, None]; sky = hexc('26365e') * (1 - y)[..., None] + hexc('8a7a86') * y[..., None]
    a = np.broadcast_to(sky, (h, w, 3)).copy(); a[330:900] = b[330:900]; a[900:] = hexc('1b1c26')
    im = Image.fromarray((a * 255).clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle([0, 318, w, 348], fill='#171a26')
    for x in range(0, w, 26): d.rectangle([x, 348, x + 11, 362], fill='#171a26')
    for u in range(3):
        x0 = u * 341
        for k in range(3):
            for r, yy in enumerate((400, 600)):
                x = x0 + 35 + k * 98; lit = (u, k, r) in ((0, 0, 1), (0, 1, 1), (2, 1, 0), (1, 2, 1))
                if r and k == 2: d.rectangle([x - 8, yy, x + 70, 900], fill='#12131b'); d.rectangle([x, yy + 15, x + 60, yy + 60], fill='#d99a4c' if lit else '#2a3048'); continue
                d.rectangle([x - 6, yy - 14, x + 66, yy], fill='#4a4b58'); d.rectangle([x, yy, x + 60, yy + 140], fill='#e0a255' if lit else '#232a42'); d.rectangle([x + 28, yy, x + 32, yy + 140], fill='#12131b'); d.rectangle([x, yy + 68, x + 60, yy + 73], fill='#12131b')
        d.rectangle([x0 - 2, 330, x0 + 2, 900], fill='#171a26')
    save(im.filter(ImageFilter.GaussianBlur(2.2)), 'street.png')
street()

# Woods: Poly Haven boards and veneer, stained darker
def tone(n, c, k, out, rot=False):
    a = load(n); l = a.mean(2, keepdims=True); a = (a * .45 + l * .55) * hexc(c) * k
    save(np.rot90(a) if rot else a, out)
tone('wood_floor_diff_1k.jpg', 'c98a55', 1.25, 'floor.png')
tone('wood_table_worn_diff_1k.jpg', 'bd8a5c', 1.75, 'walnut.png', True)

# Sixteen book spines side by side: cloth or calf, gilt bands and a title label. The bottom strip is page edges.
def spines():
    S = 128; im = Image.new('RGB', (16 * S, 1024), '#b9a67c'); d = ImageDraw.Draw(im)
    for k, c in enumerate('5a1f1b 2c3a2a 1f2a3d 5b3a1e 6b4a26 3a1d16 2b2b2b 4a2f3a 7a5a30 23392f 45281a 5e2a22 303a4a 6a5232 3c3320 541a24'.split()):
        x = k * S; d.rectangle([x, 0, x + S, 890], fill='#' + c); gilt = '#b08a44'; n = random.choice((3, 4, 5))
        for j in range(n):
            y = 60 + j * 770 // (n - 1)
            for o, w in ((0, 4), (12, 9), (28, 4)): d.rectangle([x, y + o, x + S, y + o + w], fill=gilt)
        ly = random.choice((180, 230, 280)); d.rectangle([x + 6, ly, x + S - 6, ly + 130], fill=random.choice(('#3a1410', '#14120f', '#' + c)))
        for j in range(3): w = random.randint(24, 46); d.rectangle([x + 64 - w, ly + 25 + j * 32, x + 64 + w, ly + 37 + j * 32], fill=gilt)
    a = np.asarray(im).astype(np.float32) / 255; a = a * (1 + zoom(rng.normal(size=(64, 128)), 16, order=1)[..., None] * .1)
    save(a, 'books.png')
spines()

# New covers for two Poly Haven seats: pale cloth becomes velvet, black wood becomes walnut
MODELS = sys.argv[3]
def cover(model, cloth, wood, out, figure=0):
    a = np.asarray(Image.open(f'{MODELS}/{model}').convert('RGB')).astype(np.float32) / 255
    l = a.mean(2); k = np.clip((gaussian_filter(l, 1) - .36) / .1, 0, 1)
    fab = np.broadcast_to(hexc(cloth), a.shape) * ((l / np.median(l[k > .9])) ** 1.6)[..., None]
    if figure: fab = fab * (1 + figure * (np.asarray(Image.fromarray(np.tile(m, (3, 3))).resize((l.shape[1], l.shape[0]))) - .5))[..., None]
    w = hexc(wood) * (.55 + l[..., None] * 2.2)
    save(mix(w, fab, k), out)
cover('ArmChair_01/textures/Armchair_01_diff_1k.jpg', '5c1c1e', '5a3420', 'claret.png')
cover('Sofa_01/textures/Sofa_01_diff_1k.jpg', '8a6c30', '6a3d24', 'gold.png', .35)

# Sidney's suit: the avatar's own cloth, in the charcoal of the portrait, with older hands
def suit():
    import glob
    a = np.asarray(Image.open(glob.glob(f'{sys.argv[4]}/**/m005_body_color.tga', recursive=True)[0]).convert('RGB')).astype(np.float32) / 255
    y, x = np.mgrid[0:2048, 0:2048] / 2048; l = a.mean(2, keepdims=True)
    out = l * np.array([1.0, .98, 1.02]) * 1.55 + .045
    skin = ((y > .82) & ((x < .25) | (x > .75)))[..., None]; k = np.clip((l - .12) / .1, 0, 1)
    hand = np.clip((a - l) * .62 + l, 0, 1) * np.array([1.0, .81, .69]); spots = np.clip(gaussian_filter(rng.normal(size=(2048, 2048)), 5) * 9 - 1.1, 0, 1)[..., None]
    hand = hand * (1 - spots * .28 * np.array([.6, 1, 1.1])); out = np.where(skin, hand * k + out * (1 - k), out)
    white = (l > .35) & ~skin; out = np.where(white, l * np.array([.93, .90, .82]), out)
    vest = ((x > .355) & (x < .61) & (y > .848))[..., None]; weave = .058 + .006 * rng.normal(size=(2048, 2048))[..., None]; out = np.where(vest, weave * np.array([1.0, .97, .98]), out)      # the modern necktie becomes a dark waistcoat
    save(Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS), 'suit.png')
suit()
