#!/usr/bin/env python3
"""cutout.py photo.jpg out.png  - remove the background of a product / object / person photo.
Flat studio backgrounds are keyed directly; anything else goes through a segmentation model (IS-Net, 170 MB, fetched once)."""
import sys, numpy as np, cv2
from common import fetch, die
def flat_key(im):
    h, w = im.shape[:2]; b = np.concatenate([im[:6].reshape(-1, 3), im[-6:].reshape(-1, 3), im[:, :6].reshape(-1, 3), im[:, -6:].reshape(-1, 3)]).astype(int)
    c = np.median(b, 0)
    if (np.abs(b - c).max(1) < 14).mean() < .93: return None
    m = np.zeros((h + 2, w + 2), np.uint8); src = im.copy()
    for x in range(0, w, 12):
        for y in (0, h - 1):
            if not m[y + 1, x + 1]: cv2.floodFill(src, m, (x, y), 0, (9,) * 3, (9,) * 3, 4 | cv2.FLOODFILL_MASK_ONLY | (255 << 8))
    a = 255 - m[1:-1, 1:-1]; a = cv2.erode(a, np.ones((3, 3), np.uint8)); return cv2.GaussianBlur(a, (0, 0), 1.1)
def net(im):
    import onnxruntime as ort
    s = ort.InferenceSession(fetch("https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx"), providers=["CPUExecutionProvider"])
    x = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2RGB), (1024, 1024)).astype(np.float32) / 255 - .5
    y = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]; y = (y - y.min()) / (np.ptp(y) + 1e-6)
    return (cv2.resize(y, im.shape[1::-1], interpolation=cv2.INTER_CUBIC).clip(0, 1) * 255).astype(np.uint8)
if __name__ == "__main__":
    if len(sys.argv) < 3: die(__doc__)
    im = cv2.imread(sys.argv[1]); im is None and die("cannot read " + sys.argv[1])
    a = flat_key(im); how = "flat background"
    if a is None: a = net(im); how = "segmentation model"
    ys, xs = np.where(a > 12); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    cv2.imwrite(sys.argv[2], np.dstack([im, a])[y0:y1, x0:x1]); print(f"{sys.argv[2]}  ({how}, {x1-x0}x{y1-y0})")
