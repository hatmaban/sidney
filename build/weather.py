"""Ages a picture so it looks like a print that has been handled for thirty years.
Usage: python weather.py in.jpg out.jpg grey|sepia seed"""
import sys, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates
source, out, tone, seed = sys.argv[1:5]; rng = np.random.default_rng(int(seed))
im = Image.open(source).convert('RGB'); s = 1152 / max(im.size); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS); a = np.asarray(im).astype(np.float32) / 255; H, W = a.shape[:2]
g = a @ np.array((.10, .48, .42), np.float32)                                          # plates of the time hardly saw red
def cloud(r): n = gaussian_filter(rng.standard_normal((H, W)).astype(np.float32), r, mode='wrap'); return n / n.std()
g = gaussian_filter(g, .9); glow = gaussian_filter(g, 9); g = .88 * g + .12 * np.maximum(g, glow)      # an old lens
g = (g - .03) / .92; g = np.clip(g, 0, 1) ** .93; g = .09 + .81 * g                    # faded blacks, dulled whites
y, x = np.mgrid[:H, :W].astype(np.float32); near = np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, H - 1 - y)) / W
wander = near + .018 * cloud(26) + .006 * cloud(6)
g += (.17 * np.exp(-np.clip(wander, 0, 1) / .045)) * (.75 - g) * 1.6 + .022 * cloud(90) + .012 * cloud(1.0) + .010 * cloud(3)      # silver fading in from the edges, mottling, grain
def strokes(n, long, width, bend=.0):
    k = Image.new('L', (W * 2, H * 2)); d = ImageDraw.Draw(k)
    for _ in range(n):
        p = np.array((rng.uniform(0, W), rng.uniform(0, H))) * 2; t = rng.normal(np.pi / 2, .5); L = rng.uniform(*long) * 2; q = [tuple(p)]
        for _ in range(12): t += rng.normal(0, bend); p = p + np.array((np.cos(t), np.sin(t))) * L / 12; q.append(tuple(p))
        d.line(q, fill=int(rng.uniform(90, 255)), width=width)
    return np.asarray(k.resize((W, H), Image.BOX)).astype(np.float32) / 255
g += .22 * strokes(26, (20, 260), 1, .03) - .12 * strokes(14, (10, 120), 1, .06)       # hairline scratches
def spots(n, lo, hi):
    m = np.zeros((H, W), np.float32)
    for _ in range(n): cx, cy, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(lo, hi); m = np.maximum(m, np.clip(1.3 - np.hypot(x - cx, y - cy) / r + .25 * (rng.random() - .5), 0, 1))
    return m
g += .28 * spots(70, .8, 2.2) - .16 * spots(45, .8, 2.6); fox = gaussian_filter(spots(26, 3, 9), 1.5)
def crease(p, q):                                                                      # a fold across a corner, cracked white along its line
    p, q = np.array(p) * (W, H), np.array(q) * (W, H); v = (q - p) / np.linalg.norm(q - p); d = (x - p[0]) * v[1] - (y - p[1]) * v[0] + 2.2 * gaussian_filter(rng.standard_normal((H, W)).astype(np.float32), 5) * 6
    return .34 * np.exp(-(d / 1.3) ** 2) * (.45 + .55 * (cloud(5) > -.2)) - .07 * np.exp(-((d - 5) / 5) ** 2)
corners = [((.0, .10), (.13, .0)), ((1.0, .84), (.84, 1.0)), ((.0, .90), (.11, 1.)), ((.90, .0), (1., .12))]
for k in rng.permutation(4)[:2]: g += rng.uniform(.6, 1) * crease(*corners[k])
if tone == 'grey': low, high, paper = (.045, .045, .048), (.93, .925, .90), (.86, .84, .78)
else: low, high, paper = (.075, .048, .030), (.95, .88, .75), (.88, .81, .68)
g = np.clip(g, 0, 1)[..., None]; c = np.array(low) + (np.array(high) - np.array(low)) * g; c = c * (1 - fox[..., None] * np.array((.10, .19, .32)))
worn = np.clip((.0022 - near + .0014 * cloud(3) + .0016 * cloud(14) + .010 * np.exp(-(np.hypot(np.minimum(x, W - x), np.minimum(y, H - y)) / 20) ** 2)) * 260, 0, 1)[..., None]; c = c * (1 - worn) + np.array(paper) * worn      # paper showing at the edges and corners
Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(out, quality=88)
