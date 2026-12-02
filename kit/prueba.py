import math, sys, subprocess, wave
import numpy as np
from multiprocessing import Pool
from PIL import Image, ImageFilter
import kit as k
W, H, LW, LH, FPS = k.W, k.H, k.LW, k.LH, 30
k.ensure_scenes()
SC = {n: k.load_layers(n) for n in ("cuarto", "techos", "sotano")}
PAR = Image.open(f"{k.CACHE}/x_parapeto.png").convert("RGBA")
MESA = Image.open(f"{k.CACHE}/x_mesa.png").convert("RGBA")
GRADE = {"cuarto": (0.9, 0.92, 1.08), "techos": (0.92, 0.94, 1.1), "sotano": (1.08, 0.97, 0.86)}
SHOTS = [("cuarto", 0.0, 3.6), ("techos", 3.6, 7.2), ("sotano", 7.2, 10.8)]
DUR = 10.8
yy, xx = np.mgrid[0:H, 0:W]
VIG = (1 - 0.5 * np.clip(np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) - 0.5, 0, 1) ** 1.4)[..., None].astype(np.float32)
NOISE = [np.random.default_rng(i).normal(0, 3.5, (H, W, 1)).astype(np.float32) for i in range(6)]
def sm(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def lerp(a, b, t): return a + (b - a) * t

def chars(scene, li, img, u, t):
    if scene == "cuarto":
        if li == 1:
            k.draw_cat(img, 905, 960, "sospecha" if u > 1.8 else "normal", sc=0.5, tail=12 * math.sin(t * 2.2), shadow=False)
        if li == 2:
            face = "sorprendido" if u > 2.0 else ("parpadeo" if 1.1 < u < 1.22 else "sospecha")
            k.draw_lucho(img, 470, 1960, face, "pijama", arms=(-10 - 3 * math.sin(t * 2), 10 + 3 * math.sin(t * 2.3)), bob=4 * math.sin(t * 2.4), tilt=-4 if u < 2 else 3)
    if scene == "techos" and li == 3:
        k.draw_lucho(img, 330, 2140, "sorprendido", "pijama", arms=(-20, 20), bob=10 * math.sin(t * 1.6) - 10)
        img.alpha_composite(PAR)
        k.draw_cat(img, 820, k.PARAPET_TOP - 8, "sonrisa" if u > 1.2 else "normal", tie=True, sc=0.72, tail=16 * math.sin(t * 2.6), shadow=False)
    if scene == "sotano":
        if li == 0:
            k.comp(img, k.scaled("head", "sorprendido", 0.32), 90, 300)
            from PIL import ImageDraw
            d = ImageDraw.Draw(img)
            for x in range(78, 240, 26): d.rectangle([x, 306, x + 10, 424], fill=(70, 72, 80))
        if li == 1:
            cols = [(120, 124, 140), (40, 38, 46), (246, 240, 232), (196, 150, 100), (150, 156, 170)]
            for i, (x, c) in enumerate(zip((330, 470, 830, 980, 1120), cols)):
                k.draw_cat(img, x, 1560 - (0 if i % 2 else 20), "normal" if i != 2 else "sospecha", color=c, sc=0.5, tail=8 * math.sin(t * 2 + i), shadow=False)
            img.alpha_composite(MESA)
            k.draw_cat(img, 650, 1600, "sospecha" if u > 2.0 else "normal", tie=True, sc=0.78, tail=14 * math.sin(t * 2.3), shadow=False)

CAM = {"cuarto": ((-70, 30, 1.0), (60, -20, 1.14)), "techos": ((-130, -20, 1.06), (130, 0, 1.08)), "sotano": ((0, 60, 1.0), (0, -60, 1.28))}

def render(i):
    t = i / FPS
    for scene, t0, t1 in SHOTS:
        if t < t1: break
    u = t - t0; p = sm(u / (t1 - t0))
    a, b = CAM[scene]; cx, cy, z = [lerp(a[j], b[j], p) for j in range(3)]
    cx += 6 * math.sin(t * 1.3); cy += 5 * math.sin(t * 0.9 + 1)
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    for li, (lay, dep) in enumerate(SC[scene]):
        im = lay
        if (scene == "cuarto" and li in (1, 2)) or (scene == "techos" and li == 3) or (scene == "sotano" and li in (0, 1)):
            im = lay.copy(); chars(scene, li, im, u, t)
        zl = 1 + (z - 1) * dep
        vw, vh = W / zl, H / zl
        ccx, ccy = LW / 2 + cx * dep, LH / 2 + cy * dep
        x0 = min(max(ccx - vw / 2, 0), LW - vw); y0 = min(max(ccy - vh / 2, 0), LH - vh)
        frame.alpha_composite(im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + vw, y0 + vh)))
    rgb = frame.convert("RGB")
    arr = np.asarray(rgb, np.float32) * np.array(GRADE[scene], np.float32)
    sa = np.asarray(rgb.resize((W // 4, H // 4), Image.BILINEAR), np.float32)
    bl = Image.fromarray(np.clip((sa - 165) * 1.8, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12)).resize((W, H), Image.BILINEAR)
    arr = arr + np.asarray(bl, np.float32) * 0.5
    arr = arr * VIG + NOISE[i % 6]
    f = min(1, u / 0.25, (t1 - t) / 0.2) if scene != "cuarto" else min(1, (t1 - t) / 0.2, 0.3 + u / 0.3)
    arr *= max(0, f)
    return np.clip(arr, 0, 255).astype(np.uint8).tobytes()

def audio(path):
    sr = 44100; n = int(sr * DUR); tt = np.arange(n) / sr; a = np.zeros(n)
    for f in (110, 130.8, 164.8, 220): a += 0.04 * np.sin(2 * np.pi * f * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * tt))
    for j, t0 in enumerate(np.arange(0.2, DUR, 0.45)):
        f = (440, 523, 659, 587, 523, 494)[j % 6]; s = int(t0 * sr); x = np.arange(int(0.4 * sr)) / sr
        w = 0.07 * np.sin(2 * np.pi * f * x) * np.exp(-x * 7); a[s:s + len(w)] += w[: n - s]
    a *= np.minimum(1, np.minimum(tt / 0.3, (DUR - tt) / 0.5))
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())

if __name__ == "__main__":
    out = sys.argv[1]; audio(out + ".wav")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", out + ".wav",
           "-vf", "hqdn3d=3:3:5:5", "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(2) as pool:
        for b in pool.imap(render, range(int(DUR * FPS)), chunksize=3): p.stdin.write(b)
    p.stdin.close(); p.wait()
