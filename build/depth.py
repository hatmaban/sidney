# Estimates how far each part of the portrait stands out, so the flat picture can be given relief.
# Usage: python depth.py portrait.jpg depth-anything-v2-small.onnx sidney-green.jpg out.npz
import sys, numpy as np, onnxruntime as ort
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
im = Image.open(sys.argv[1]).convert('RGB')
x = np.asarray(im.resize((770, 1022), Image.LANCZOS)).astype(np.float32) / 255; x = ((x - [.485, .456, .406]) / [.229, .224, .225]).astype(np.float32)
s = ort.InferenceSession(sys.argv[2]); d = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0].squeeze()
W, H = 432, 576; d = np.asarray(Image.fromarray(d).resize((W, H), Image.LANCZOS)); d = (d - d.min()) / (d.max() - d.min())
g = np.asarray(Image.open(sys.argv[3]).convert('RGB').resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
inside = (g[..., 1] - np.maximum(g[..., 0], g[..., 2])) < .15
core = distance_transform_edt(inside) > 3.5                      # trust the depth a few pixels in from the outline
idx = distance_transform_edt(~core, return_distances=False, return_indices=True); d = d[tuple(idx)]
d = gaussian_filter(d, 1.6)
near = distance_transform_edt(inside); out = distance_transform_edt(~inside)
yy = np.arange(H)[:, None] / H
np.savez(sys.argv[4], d=d, near=near, out=out, inside=inside)
print(d.min(), d.max(), {k: float(d[int(y * H), int(x * W)]) for k, (x, y) in dict(nose=(.44, .44), ear=(.215, .42), brow=(.44, .3), crown=(.43, .175), beard=(.45, .65), collar=(.42, .74), shoulderR=(.9, .75), bottom=(.44, .98), lapel=(.2, .95)).items()})
