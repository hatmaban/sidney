// Finds Sidney's face in a live video, so the picture lands on his sculpted head whatever way the service frames it.
const shrink = (image, w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(image, 0, 0, w, h); return g.getImageData(0, 0, w, h).data; };
const isGreen = (d, i) => d[i + 1] > 90 && d[i + 1] - Math.max(d[i], d[i + 2]) > 50;
const grey = d => { const out = new Float32Array(d.length / 4); for (let i = 0; i < out.length; i++) out[i] = .3 * d[i * 4] + .59 * d[i * 4 + 1] + .11 * d[i * 4 + 2]; return out; };

// Returns where the whole portrait sits in the video (x, y, w, h, as fractions from the top left), how alike the two
// faces are (1 is the same) and how strong its green background is (0 for none).
// view is a small canvas holding one picture from the video.
export function fit(portrait, view) {
  const PW = 60, PH = 80, pd = shrink(portrait, PW, PH), pg = grey(pd), points = [];
  for (let y = 4; y < 46; y++) for (let x = 8; x < 48; x++) if (!isGreen(pd, (y * PW + x) * 4)) points.push([(x + .5) / PW, (y + .5) / PH, pg[y * PW + x]]);
  const VW = view.width, VH = view.height, shape = portrait.width / portrait.height;
  const at = size => { const w = Math.round(VW * size / Math.max(VW, VH)), h = Math.round(VH * size / Math.max(VW, VH)), d = shrink(view, w, h); return { w, h, d, g: grey(d) }; };
  const score = (v, few, k, cx, cy) => {                                 // k: portrait height over video height; cx, cy: its face in the video
    const h = k * v.h, w = h * shape, x0 = cx * v.w - .45 * w, y0 = cy * v.h - .32 * h; let n = 0, a = 0, b = 0, aa = 0, bb = 0, ab = 0;
    for (const [u, t, p] of few) { const x = Math.floor(x0 + u * w), y = Math.floor(y0 + t * h); if (x < 0 || y < 0 || x >= v.w || y >= v.h) continue; const q = v.g[y * v.w + x]; n++; a += p; b += q; aa += p * p; bb += q * q; ab += p * q; }
    if (n < few.length * .85) return -1; const spread = (aa - a * a / n) * (bb - b * b / n); return spread > 0 ? (ab - a * b / n) / Math.sqrt(spread) : -1;
  };
  let v = at(130), best = { s: -1, k: 1.2, x: .5, y: .4 }; const few = points.filter((_, i) => i % 7 === 0);
  for (let k = .4; k < 2.7; k *= 1.07) for (let x = .15; x < .86; x += .025) for (let y = .12; y < .8; y += .025) { const s = score(v, few, k, x, y); if (s > best.s) best = { s, k, x, y }; }
  v = at(360); best.s = score(v, points, best.k, best.x, best.y);
  for (let step = .02; step > .001;) {
    let moved = false;
    for (const [dk, dx, dy] of [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) { const t = { k: best.k * (1 + dk * step), x: best.x + dx * step, y: best.y + dy * step }; t.s = score(v, points, t.k, t.x, t.y); if (t.s > best.s) { best = t; moved = true; } }
    if (!moved) step /= 2;
  }
  let count = 0, sum = 0; for (let x = 0; x < v.w; x++) { const i = (4 * v.w + x) * 4; if (isGreen(v.d, i)) { count++; sum += v.d[i + 1] - Math.max(v.d[i], v.d[i + 2]); } }
  if (best.s < .6) best = { ...best, k: 1.2, x: .5, y: .4 };              // somebody else's face: a sensible guess
  const h = best.k, w = h * shape * VH / VW; return { x: best.x - .45 * w, y: best.y - .32 * h, w, h, alike: best.s, green: count > v.w * .5 ? sum / count / 255 : 0 };
}
