# Misma toma que kit3d/prueba_toon.py, con el kit 2.5D (para comparar). Uso: python3 kit/prueba_comp25d.py DIR
import math, sys, os
import numpy as np
from PIL import Image, ImageFilter
import kit as k
W, H, LW, LH = k.W, k.H, k.LW, k.LH
k.ensure_scenes(); L = k.load_layers("cuarto")
yy, xx = np.mgrid[0:H, 0:W]
VIG = (1 - 0.5 * np.clip(np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2) - 0.5, 0, 1)**1.4)[..., None].astype(np.float32)
def sm(x): x = max(0, min(1, x)); return x*x*(3-2*x)
def lerp(a, b, t): return a + (b-a)*t
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
for f in range(90):
    t = f/30; scare = t >= 1.95; walk = t < 1.7
    x = lerp(300, 560, sm(t/1.7)); jz = 0
    if scare:
        u = t-1.95
        if 0.12 <= u < 0.5: jz = -160*math.sin(math.pi*(u-0.12)/0.38)
    face = "sorprendido" if scare else ("parpadeo" if 0.9 < t < 0.97 else "neutral")
    arms = (-150, 150) if scare else (-10 + 18*math.sin(t*11), 10 + 18*math.sin(t*11))
    z = lerp(1.0, 1.25, sm((t-1.95)/0.25)) if scare else 1.0
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    for li, (lay, dep) in enumerate(L):
        im = lay
        if li == 2:
            im = lay.copy(); k.draw_lucho(im, x, 1960 + jz, face, "pijama", arms=arms, bob=(8*abs(math.sin(t*11)) if walk else 0))
        zl = 1 + (z-1)*dep; vw, vh = W/zl, H/zl
        ccx, ccy = LW/2 + 40*dep, LH/2 - 60*dep*(z-1)*4
        x0 = min(max(ccx - vw/2, 0), LW - vw); y0 = min(max(ccy - vh/2, 0), LH - vh)
        frame.alpha_composite(im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0+vw, y0+vh)))
    arr = np.asarray(frame.convert("RGB"), np.float32) * VIG
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(f"{out}/f_{f+1:04d}.png")
