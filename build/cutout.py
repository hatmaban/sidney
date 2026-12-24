# Lifts Sidney off his backdrop and puts him on plain green, which is what a live video service should be given.
# Usage: python cutout.py portrait.jpg isnet-general-use.onnx <assets folder>
import sys, numpy as np, onnxruntime as ort
from PIL import Image
from scipy.ndimage import gaussian_filter, grey_erosion
im = Image.open(sys.argv[1]).convert('RGB'); W, H = im.size
x = np.asarray(im.resize((1024, 1024), Image.LANCZOS)).astype(np.float32) / 255 - .5
s = ort.InferenceSession(sys.argv[2]); y = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
a = np.asarray(Image.fromarray(((y - y.min()) / (y.max() - y.min())).astype(np.float32)).resize((W, H), Image.LANCZOS)).clip(0, 1)
rgb = np.asarray(im).astype(np.float32) / 255
# recover hair colour: subtract the blurred backdrop where the matte is partial
bgw = gaussian_filter((a < .02).astype(np.float32), 25) + 1e-4; bg = np.stack([gaussian_filter(rgb[..., c] * (a < .02), 25) / bgw for c in range(3)], -1)
fg = np.clip((rgb - bg * (1 - a[..., None])) / np.maximum(a[..., None], .12), 0, 1); fg = np.where(a[..., None] > .97, rgb, fg)
green = np.array([0, .82, .16]); out = fg * a[..., None] + green * (1 - a[..., None])
Image.fromarray((out * 255).astype(np.uint8)).save(f'{sys.argv[3]}/sidney-green.jpg', quality=93, subsampling=0)
chk = fg * a[..., None] + np.array([.28, .3, .2]) * (1 - a[..., None]); Image.fromarray((chk * 255).astype(np.uint8)).save('/tmp/chk.jpg')
