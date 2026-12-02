"""El trabajo secreto de mi gato — 2.5D con acciones, cámara y efectos."""
import math, json, sys, random, subprocess
from functools import lru_cache
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
import kit as k
from kit import CV, comp, dark, font
from PIL import ImageFont
_FC = {}
def FM(size, var="Black", name="Montserrat[wght].ttf"):
    key = (name, int(size), var)
    if key not in _FC:
        f = ImageFont.truetype("/home/claude/fonts/" + name, max(4, int(size)))
        if var: f.set_variation_by_name(var)
        _FC[key] = f
    return _FC[key]
def hard_shadow(fr, lay, off=(9, 10), blur=0, a=255):
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); sh.putalpha(lay.getchannel("A").point(lambda v: v * a // 255))
    if blur: sh = sh.filter(ImageFilter.GaussianBlur(blur))
    fr.alpha_composite(sh, off); fr.alpha_composite(lay)

W, H, LW, LH, FPS = k.W, k.H, k.LW, k.LH, 30
TL = json.load(open("/home/claude/kit/timeline2.json")); BE = TL["beats"]; TOTAL = TL["total"]
k.ensure_scenes()
SC = {n: k.load_layers(n) for n in ("cuarto", "techos", "sotano")}
PAR = Image.open(f"{k.CACHE}/x_parapeto.png").convert("RGBA")
MESA = Image.open(f"{k.CACHE}/x_mesa.png").convert("RGBA")
OR, ACC, OUT = k.CAT_ORANGE, (255, 206, 70), (30, 20, 36)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def sm(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, t): return a + (b - a) * t
def ob(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def pop(u, t0, d=0.3): return ob((u - t0) / d) if u > t0 else 0.0

# ------------------------------------------------------------------ sprites extra
@lru_cache(None)
def leg(outfit, right=False):
    top, pants = k.OUTFITS[outfit]
    cv = CV(640, 640)
    cv.part(lambda d: cv.ln(d, [(320, 320), (320, 560)], 76), pants, soft=16)
    cv.part(lambda d: cv.el(d, 258, 546, 374, 622), (246, 246, 250), soft=14)
    fd = cv.flat()
    if outfit == "buzo": fd.chord(cv.B(258, 584, 374, 622), 0, 180, fill=(220, 72, 80))
    else:
        for y in (400, 480): fd.ellipse(cv.B(310, y, 326, y + 16), fill=(255, 232, 120, 220))
    im = cv.out()
    return ImageOps.mirror(im) if right else im

@lru_cache(None)
def chicken():
    cv = CV(260, 260)
    cv.part(lambda d: cv.ln(d, [(150, 140), (215, 212)], 34), (250, 246, 236), soft=8)
    cv.part(lambda d: (cv.el(d, 196, 186, 236, 226), cv.el(d, 214, 204, 254, 244)), (250, 246, 236), soft=8)
    cv.part(lambda d: cv.el(d, 20, 20, 190, 170), (214, 128, 56), soft=26)
    fd = cv.flat(); fd.ellipse(cv.B(56, 44, 110, 80), fill=(255, 220, 160, 160))
    return cv.out()

@lru_cache(None)
def can_icon():
    cv = CV(220, 280)
    cv.part(lambda d: cv.rr(d, 40, 40, 180, 260, 20), (188, 194, 206), soft=18)
    cv.part(lambda d: cv.rr(d, 40, 110, 180, 200, 4), (250, 214, 80), soft=8, ow=2)
    fd = cv.flat(); fd.text(cv.B(110, 155), "$0,99", font=font(34 * cv.s), fill=(150, 40, 40), anchor="mm")
    return cv.out()

@lru_cache(None)
def bed_icon():
    cv = CV(340, 240)
    cv.part(lambda d: cv.rr(d, 20, 40, 60, 200, 10), (150, 100, 76), soft=8)
    cv.part(lambda d: cv.rr(d, 30, 120, 320, 190, 14), (150, 100, 76), soft=10)
    cv.part(lambda d: cv.rr(d, 50, 90, 310, 140, 16), (108, 128, 214), soft=12)
    cv.part(lambda d: cv.el(d, 64, 64, 150, 116), (250, 250, 255), soft=10)
    return cv.out()

@lru_cache(None)
def blanket():
    cv = CV(LW, LH, 1)
    cv.part(lambda d: (d.polygon([(990, 1440), (1320, 1420), (1320, 1720), (960, 1745)], fill=255), d.ellipse([990, 1385, 1330, 1520], fill=255)), (108, 128, 214), soft=34)
    fd = cv.flat()
    for x in range(1030, 1320, 80): fd.line([x, 1450, x + 20, 1720], fill=(255, 255, 255, 40), width=8)
    return cv.img

@lru_cache(None)
def grille():
    cv = CV(LW, LH, 1)
    cv.part(lambda d: d.rounded_rectangle([970, 1730, 1130, 1860], radius=12, fill=255), (70, 72, 84), soft=12)
    fd = cv.flat()
    for y in range(1752, 1850, 22): fd.rounded_rectangle([986, y, 1114, y + 10], radius=5, fill=(20, 20, 28))
    return cv.img

@lru_cache(None)
def lucho_head_rot(face, a, sc=1.0):
    h = k.lucho_head(face)
    if sc != 1: h = h.resize((int(h.width * sc), int(h.height * sc)), Image.LANCZOS)
    return h.rotate(a, resample=Image.BICUBIC, expand=True)

# ------------------------------------------------------------------ personajes por cuadro
def lucho_frame(face="neutral", outfit="buzo", walk=0.0, amp=0.0, arms=(-8, 8), tilt=0.0, item=None, swing=1.0):
    im = Image.new("RGBA", (900, 1300), (0, 0, 0, 0))
    FX, FY = 450, 1230
    bob = abs(math.sin(walk)) * 16 * amp
    ox, oy = FX - 210, FY - 600 - bob
    la = (30 * amp * math.sin(walk), -30 * amp * math.sin(walk))
    for (hx, hy), a, spr in (((160, 300), la[0], leg(outfit)), ((260, 300), la[1], leg(outfit, True))):
        comp(im, spr.rotate(a, resample=Image.BICUBIC, center=(320, 320)), ox + hx - 320, oy + hy - 320)
    comp(im, k.lucho_body(outfit, False), ox, oy)
    sw = 28 * amp * math.sin(walk) * swing
    arm = k.lucho_arm(outfit)
    hands = []
    for (sx, sy), a in (((112, 85), arms[0] - sw), ((308, 85), arms[1] - sw)):
        comp(im, arm.rotate(a, resample=Image.BICUBIC, center=(260, 260)), ox + sx - 260, oy + sy - 260)
        r = math.radians(a); hands.append((ox + sx + 201 * math.sin(r), oy + sy + 201 * math.cos(r)))
    head = k.lucho_head(face)
    if tilt: head = head.rotate(tilt, resample=Image.BICUBIC, center=(200, 340))
    comp(im, head, ox + 10, oy - 275)
    if item == "pollo":
        hx, hy = hands[1]; comp(im, chicken().rotate(-20, resample=Image.BICUBIC, expand=True), hx - 150, hy - 200)
    return im, (FX, FY)

def cat_frame(expr="normal", color=OR, tie=False, tail=0.0):
    im = Image.new("RGBA", (760, 640), (0, 0, 0, 0)); ox, oy = 150, 60
    comp(im, k.tail_sprite(color).rotate(tail, resample=Image.BICUBIC, center=(200, 200)), ox + 120, oy + 270)
    comp(im, k.cat_sprite(expr, color, tie), ox, oy)
    return im, (380, 590)

def place(dst, fr, x, y, sc=1.0, sx=1.0, sy=1.0, rot=0.0, alpha=1.0):
    im, (ax, ay) = fr
    fx, fy = sc * sx, sc * sy
    if fx < 0.02 or fy < 0.02 or alpha <= 0.01: return
    if abs(fx - 1) > 1e-3 or abs(fy - 1) > 1e-3:
        im = im.resize((max(1, int(im.width * fx)), max(1, int(im.height * fy))), Image.BICUBIC); ax, ay = ax * fx, ay * fy
    if rot: im = im.rotate(rot, resample=Image.BICUBIC, center=(ax, ay))
    if alpha < 1:
        im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    comp(dst, im, x - ax, y - ay)

def shadow(dst, x, y, r, a=1.0):
    sh = k.shadow_sprite(max(8, int(r)))
    if a < 1: sh = sh.copy(); sh.putalpha(sh.getchannel("A").point(lambda v: int(v * a)))
    comp(dst, sh, x - sh.width / 2, y - sh.height / 2)

def poof(dst, x, y, u, r=120):
    if not 0 <= u < 0.5: return
    d = ImageDraw.Draw(dst, "RGBA"); p = u / 0.5
    for i in range(8):
        a = i * math.pi / 4 + 0.3; rr = r * (0.3 + 0.9 * p); s = 34 * (1 - p) + 6
        cx, cy = x + math.cos(a) * rr, y + math.sin(a) * rr * 0.8
        d.ellipse([cx - s, cy - s, cx + s, cy + s], fill=(255, 255, 255, int(220 * (1 - p))))

def zzz(dst, x, y, t):
    d = ImageDraw.Draw(dst, "RGBA")
    for i in range(3):
        q = (t * 0.6 + i / 3) % 1
        d.text((x + 50 * q + i * 20, y - 220 * q), "Z", font=font(46 + 26 * i), fill=(255, 255, 255, int(255 * (1 - q))), anchor="mm", stroke_width=4, stroke_fill=(60, 50, 110, int(255 * (1 - q))))

def impact(dst, x, y, u, r=200):
    if not 0 <= u < 0.4: return
    d = ImageDraw.Draw(dst, "RGBA"); p = u / 0.4
    for i in range(10):
        a = i * math.pi / 5
        r0, r1 = r * (0.5 + 0.6 * p), r * (0.8 + 0.8 * p)
        d.line([x + math.cos(a) * r0, y + math.sin(a) * r0 * 0.6, x + math.cos(a) * r1, y + math.sin(a) * r1 * 0.6], fill=(255, 240, 180, int(255 * (1 - p))), width=10)

# ------------------------------------------------------------------ cámara
def focus(x, y, d=1.0): return ((x - LW / 2) / d, (y - LH / 2) / d)
def viewport(cam, d):
    cx, cy, z = cam
    zl = 1 + (z - 1) * d; vw, vh = W / zl, H / zl
    x0 = min(max(LW / 2 + cx * d - vw / 2, 0), LW - vw); y0 = min(max(LH / 2 + cy * d - vh / 2, 0), LH - vh)
    return x0, y0, zl, vw, vh
def project(cam, x, y, d=1.0):
    x0, y0, zl, _, _ = viewport(cam, d); return (x - x0) * zl, (y - y0) * zl
def cam_lerp(a, b, p):
    fa, fb = focus(a[0], a[1], a[2]), focus(b[0], b[1], b[2])
    return (lerp(fa[0], fb[0], p), lerp(fa[1], fb[1], p), lerp(a[3], b[3], p))

# ------------------------------------------------------------------ crowd sótano
RND = random.Random(9)
CAT_COLS = [(120, 124, 140), (44, 42, 52), (246, 240, 232), (196, 150, 100), (150, 156, 170), (236, 140, 64), (90, 80, 76)]
BACK = [(x, 1470, 0.34, RND.choice(CAT_COLS), RND.random() * 6) for x in range(300, 1020, 72)]
MIDC = [(x, 1545 - (i % 2) * 18, 0.5, c, i) for i, (x, c) in enumerate(zip((300, 445, 855, 1000, 1140), CAT_COLS))]

def crowd(img, t, stand=None, expr="normal", nod=0.0):
    for i, (x, fy, sc, c, ph) in enumerate(BACK + MIDC):
        dy, sy = 0.0, 1 + 0.03 * math.sin(t * 3 + ph)
        if stand is not None:
            q = clamp((stand - i * 0.05) / 0.35)
            dy = -50 * math.sin(math.pi * q) * sc; sy *= 1 + 0.12 * q
        rot = nod * math.sin(t * 6 + ph) * 6
        place(img, cat_frame(expr if i % 3 else "normal", c, False, 10 * math.sin(t * 2 + ph)), x, fy + dy, sc, sy=sy, rot=rot)

def vent_head(img, face, dy=0.0, shake=0.0):
    h = lucho_head_rot(face, 0, 0.34)
    tmp = Image.new("RGBA", (190, 132), (14, 10, 14, 255))
    comp(tmp, h, 26 + shake, -4 + dy)
    d = ImageDraw.Draw(tmp)
    for x in range(12, 185, 26): d.rectangle([x, 0, x + 10, 132], fill=(62, 64, 72))
    comp(img, tmp, 860, 296)

# ------------------------------------------------------------------ guion visual
KW = [["secreto."], ["tres"], ["corbata."], ["seguí."], ["techos."], ["rejilla."], ["voces."], ["Cincuenta"], ["pie."],
      ["puntuamos", "humanos."], ["ranking"], ["nueve.", "pollo"], ["yo.", "cuatro"], ["barata…", "cama."], ["ojos."], ["pollo."], ["nota."]]

def shot(b, u, D, t):
    L, ov = {}, []
    sh, grade, scene, dip = 0.0, None, "cuarto", 0.0
    add = lambda i, f: L.setdefault(i, []).append(f)
    p = sm(u / D)
    if b == 0:
        cam = cam_lerp((860, 780, 0.6, 2.0), (860, 800, 0.6, 2.35), p)
        ex = "sospecha" if u > 1.3 else "normal"
        hop = -60 * math.sin(math.pi * clamp((u - 1.3) / 0.35))
        add(1, lambda im: place(im, cat_frame(ex, tail=14 * math.sin(t * 2.4)), 860, 960 + hop, 0.5, sy=1 + 0.08 * math.sin(math.pi * clamp((u - 1.3) / 0.35))))
    elif b == 1:
        cam = cam_lerp((760, 1250, 1, 1.05), (800, 1200, 1, 1.12), p)
        def r1(im):
            jq = clamp((u - 1.4) / 0.6)
            if jq < 1:
                x = lerp(860, 990, jq); y = lerp(960, 560, jq) - 240 * math.sin(math.pi * jq)
                place(im, cat_frame("normal", tail=20 * math.sin(t * 3)), x, y, lerp(0.5, 0.3, jq), sy=1 + 0.15 * math.sin(math.pi * jq), rot=-20 * jq, alpha=1 - clamp((jq - 0.7) / 0.3))
            poof(im, 990, 520, u - 2.0, 80)
        add(1, r1)
        def m1(im):
            comp(im, lucho_head_rot("dormido", 80, 0.95), 700, 1210)
            im.alpha_composite(blanket()); zzz(im, 860, 1250, t)
        add(2, m1)
        ov.append(("pill", "3:00 AM", u, 0.2))
    elif b == 2:
        cam = cam_lerp((860, 860, 0.6, 1.7), (860, 900, 0.6, 2.1), p)
        def r2(im):
            jq = clamp(u / 0.55)
            x = lerp(990, 860, jq); y = lerp(500, 960, jq) - 160 * math.sin(math.pi * jq)
            land = clamp((u - 0.55) / 0.35)
            sy = 1 - 0.28 * math.sin(math.pi * land) if land > 0 else 1.1
            wob = 7 * math.sin(t * 4) if u > 1.0 else 0
            place(im, cat_frame("sospecha", tie=True, tail=8 * math.sin(t * 1.5)), x, y, 0.5, sx=2 - sy, sy=sy, rot=wob)
            if u > 2.5:
                d = ImageDraw.Draw(im, "RGBA"); q = (u - 2.5) / 0.6
                for i in range(4):
                    a = i * 1.6 + t * 2; rr = 60 + 30 * math.sin(q * 3 + i)
                    cx, cy = 862 + math.cos(a) * rr, 870 + math.sin(a) * rr
                    d.polygon([(cx, cy - 16), (cx + 5, cy - 5), (cx + 16, cy), (cx + 5, cy + 5), (cx, cy + 16), (cx - 5, cy + 5), (cx - 16, cy), (cx - 5, cy - 5)], fill=(255, 250, 200, 230))
        add(1, r2)
        ov.append(("pill", "5:00 AM", u, 0.15))
    elif b == 3:
        if u < 1.05:
            cam = cam_lerp((900, 1330, 1, 1.9), (900, 1330, 1, 2.05), u / 1.05)
            face = "dormido" if u < 0.5 else "sospecha"
            add(2, lambda im: (comp(im, lucho_head_rot(face, 80, 0.95), 700, 1210), im.alpha_composite(blanket())))
        else:
            q = clamp((u - 1.05) / (D - 1.05))
            cam = cam_lerp((560, 1450, 1, 1.15), (680, 1420, 1, 1.2), q)
            x = lerp(380, 680, q)
            add(2, lambda im: (im.alpha_composite(blanket()), shadow(im, x, 1960, 150),
                               place(im, lucho_frame("sospecha", "pijama", walk=u * 7, amp=0.55, arms=(-38, 38), swing=0.4), x, 1960 - 18 * abs(math.sin(u * 7)), 1.0, rot=4 * math.sin(u * 7))))
            add(1, lambda im: place(im, cat_frame("normal", tail=10 * math.sin(t * 3)), 990, 960, 0.36, alpha=1 - q))
    elif b == 4:
        scene = "techos"
        mx = lerp(560, 1250, u / D)
        lx = mx - 360
        jq = clamp((u - 1.3) / 0.6)
        jy = -170 * math.sin(math.pi * jq)
        cam = cam_lerp((lx + 200, 1360, 1, 1.3), (lx + 200, 1360, 1, 1.3), 0)
        def r4(im):
            im.alpha_composite(PAR)
            hop = -abs(math.sin(u * 9)) * 34
            shadow(im, mx, k.PARAPET_TOP, 70)
            place(im, cat_frame("normal", tie=True, tail=20 * math.sin(t * 6)), mx, k.PARAPET_TOP + hop, 0.55, rot=-6)
            arms = (-150, 150) if 0 < jq < 1 else (-78 + 10 * math.sin(u * 6), 78 + 10 * math.sin(u * 6 + 1))
            shadow(im, lx, k.PARAPET_TOP, 120, 1 - 0.5 * math.sin(math.pi * jq))
            place(im, lucho_frame("sorprendido" if 0 < jq < 1 else "sospecha", "pijama", walk=u * 9, amp=0.0 if 0 < jq < 1 else 0.9, arms=arms, swing=0.3),
                  lx, k.PARAPET_TOP + jy, 0.62, rot=7 * math.sin(u * 5))
        add(3, r4)
    elif b == 5:
        scene = "techos"
        cam = cam_lerp((880, 1620, 1, 1.45), (900, 1640, 1, 1.55), p)
        def r5(im):
            im.alpha_composite(PAR); im.alpha_composite(grille())
            if u < 0.5:
                place(im, cat_frame("sonrisa", tie=True, tail=15 * math.sin(t * 4)), 1050, k.PARAPET_TOP, 0.55)
            elif u < 1.5:
                q = clamp((u - 0.5) / 0.45); y = lerp(k.PARAPET_TOP, 1830, q) - 80 * math.sin(math.pi * q)
                s = 0.55 * (1 - clamp((u - 0.95) / 0.5))
                place(im, cat_frame("normal", tie=True), 1050, y, s, sx=1 - 0.4 * clamp((u - 0.95) / 0.5), rot=180 * clamp((u - 0.95) / 0.5))
            poof(im, 1050, 1790, u - 1.45, 90)
            if u > 0.8:
                q = clamp((u - 0.8) / 1.0); x = lerp(420, 760, q)
                face = "sorprendido" if u > 1.5 else "sospecha"
                shadow(im, x, k.PARAPET_TOP, 120)
                place(im, lucho_frame(face, "pijama", walk=u * 8, amp=0.8 * (1 - clamp((u - 1.7) / 0.2)), arms=(-60, 60) if u < 1.5 else (-140, 140), swing=0.4), x, k.PARAPET_TOP, 0.62)
        add(3, r5)
    elif b == 6:
        scene = "sotano"
        cam = cam_lerp((955, 365, 0.55, 2.8), (955, 368, 0.55, 3.0), p)
        grade = (0.62, 0.6, 0.62)
        add(0, lambda im: vent_head(im, "sospecha", dy=lerp(120, 0, sm(u / 0.6))))
        ov.insert(0, ("dark", "", 1, 0))
        ov.append(("bubble", "Miau… ¿empezamos?", u, 0.9, (300, 1180)))
        ov.append(("bubble", "¡Silencio, ya viene!", u, 1.7, (760, 1380)))
    elif b == 7:
        scene = "sotano"
        cam = cam_lerp((650, 1380, 1, 2.1), (650, 1260, 1, 1.0), sm(u / (D * 0.8)))
        add(1, lambda im: (crowd(im, t), im.alpha_composite(MESA)))
    elif b == 8:
        scene = "sotano"
        cam = cam_lerp((600, 1420, 1, 1.15), (640, 1440, 1, 1.2), p)
        def r8(im):
            stand = (u - 1.9) if u > 1.9 else None
            crowd(im, t, stand=stand, expr="shock" if u > 1.9 else "normal"); im.alpha_composite(MESA)
            if u < 1.4:
                x = lerp(-120, 520, u / 1.4)
                shadow(im, x, 1960, 90)
                place(im, cat_frame("normal", tie=True, tail=20 * math.sin(t * 6)), x, 1960 - abs(math.sin(u * 9)) * 40, 0.78, rot=-6)
            else:
                q = clamp((u - 1.4) / 0.45)
                x = lerp(520, 650, q); y = lerp(1960, 1600, q) - 200 * math.sin(math.pi * q)
                land = clamp((u - 1.85) / 0.3)
                sy = 1 - 0.25 * math.sin(math.pi * land) if land > 0 else 1 + 0.15 * math.sin(math.pi * q)
                place(im, cat_frame("sospecha", tie=True, tail=12 * math.sin(t * 2)), x, y, 0.78, sx=2 - sy, sy=sy)
        add(1, r8)
    elif b == 9:
        scene = "sotano"
        cam = cam_lerp((650, 1330, 1, 1.85), (650, 1310, 1, 2.0), p)
        slam = u - 1.1
        sh = 22 * max(0, 1 - slam / 0.45) if slam > 0 else 0
        def r9(im):
            crowd(im, t, expr="shock" if u > 1.1 else "normal"); im.alpha_composite(MESA)
            if slam < 0: sy = 1 + 0.18 * sm(u / 1.1)
            else: sy = 1 - 0.3 * math.exp(-slam * 6) * math.cos(slam * 18)
            place(im, cat_frame("sospecha", tie=True, tail=20 * math.sin(t * 3)), 650, 1600, 0.78, sx=2 - sy, sy=sy)
            impact(im, 650, 1600, slam, 230)
        add(1, r9)
        ov.append(("bubble", "¡Hoy puntuamos a los humanos!", u, 1.6, (540, 620)))
    elif b == 10:
        scene = "sotano"
        a = (650, 1400, 1, 1.2); bb = (650, 870, 0.55, 1.55)
        cam = cam_lerp(a, bb, sm(u / (D * 0.75)))
        add(1, lambda im: (crowd(im, t), im.alpha_composite(MESA), place(im, cat_frame("normal", tie=True, tail=10 * math.sin(t * 2)), 650, 1600, 0.78)))
    elif b == 11:
        scene = "sotano"
        cam = cam_lerp((650, 960, 0.55, 1.8), (650, 960, 0.55, 1.95), p)
        ov.append(("icon", "pollo", u, 1.4, (300, 1400)))
        ov.append(("stamp", "9/10", u, 0.6, (770, 1400), (80, 220, 130)))
    elif b == 12:
        scene = "sotano"
        if u < 1.9:
            cam = cam_lerp((650, 960, 0.55, 1.8), (640, 1060, 0.55, 2.1), sm(u / 1.5))
            ov.append(("ring", "", u, 0.3, (905, 1085, 0.55)))
        else:
            cam = cam_lerp((955, 365, 0.55, 2.9), (955, 365, 0.55, 3.0), clamp((u - 1.9) / 1.3))
            add(0, lambda im: vent_head(im, "triste")); ov.insert(0, ("dark", "", 1, 0))
    elif b == 13:
        scene = "sotano"
        cam = cam_lerp((650, 1300, 1, 1.3), (650, 1280, 1, 1.38), p)
        add(1, lambda im: (crowd(im, t, expr="sospecha", nod=1.0), im.alpha_composite(MESA), place(im, cat_frame("sospecha", tie=True, tail=10 * math.sin(t * 2)), 650, 1600, 0.78)))
        ov.append(("cross", "can", u, 0.6, (290, 1180)))
        ov.append(("cross", "bed", u, 2.1, (790, 1180)))
    elif b == 14:
        scene = "sotano"
        if u < 1.55:
            cam = cam_lerp((650, 1335, 1, 3.0), (650, 1335, 1, 3.5), u / 1.55)
            grade = (1.15, 0.85, 0.85)
            add(1, lambda im: (crowd(im, t), im.alpha_composite(MESA), place(im, cat_frame("sospecha", tie=True), 650, 1600, 0.78)))
        else:
            q = u - 1.55
            sh = 20 * max(0, 1 - q / 0.5)
            cam = cam_lerp((955, 365, 0.55, 3.0), (955, 365, 0.55, 2.7), clamp(q / 2))
            add(0, lambda im: vent_head(im, "sorprendido", dy=-40 * math.exp(-q * 5) * math.cos(q * 20), shake=6 * math.sin(q * 50) * max(0, 1 - q)))
            ov.insert(0, ("dark", "", 1, 0))
    elif b == 15:
        cam = cam_lerp((560, 1420, 1, 1.18), (600, 1400, 1, 1.25), p)
        grade = (1.12, 1.04, 0.95)
        def r15(im):
            jq = (u * 1.6) % 1
            y = 1960 - 90 * math.sin(math.pi * jq)
            sy = 1 - 0.08 * math.sin(math.pi * clamp(jq * 5)) if jq < 0.2 else 1
            shadow(im, 470, 1960, 150, 1 - 0.4 * math.sin(math.pi * jq))
            place(im, lucho_frame("feliz", "buzo", arms=(-30 - 20 * math.sin(t * 6), 150 + 10 * math.sin(t * 8)), item="pollo"), 470, y, 1.0, sy=sy)
        add(2, r15)
        add(1, lambda im: place(im, cat_frame("sonrisa", tie=True, tail=18 * math.sin(t * 3)), 860, 960, 0.5))
        ov.append(("pill", "MAÑANA: SEGUNDA EVALUACIÓN", u, 1.0))
    else:
        cam = cam_lerp((860, 820, 0.6, 1.9), (860, 830, 0.6, 2.2), p)
        add(1, lambda im: place(im, cat_frame("sonrisa" if u < 2.2 else "sospecha", tie=True, tail=18 * math.sin(t * 3)), 860, 960, 0.5))
        ov.append(("stamp", "¿?/10", u, 0.5, (540, 620), ACC))
        ov.append(("cta", "COMENTÁ TU NOTA", u, 1.6))
    z0 = 1 + 0.07 * (1 - sm(u / 0.3))
    cam = (cam[0], cam[1], cam[2] * z0)
    return scene, cam, L, ov, sh, grade

# ------------------------------------------------------------------ overlays de pantalla
def ov_draw(fr, cam, items):
    d = ImageDraw.Draw(fr, "RGBA")
    for it in items:
        kind, txt, u, t0 = it[:4]
        s = pop(u, t0)
        if s <= 0.02: continue
        if kind == "pill":
            f = FM(45 * s, "ExtraBold", "Baloo2[wght].ttf"); w = f.getlength(txt) + 110 * s; h = 78 * s
            L = Image.new("RGBA", fr.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
            dl.rounded_rectangle([540 - w / 2, 170, 540 + w / 2, 170 + h], radius=int(h / 2) + 1, fill=(30, 24, 60, 235))
            dl.ellipse([540 - w / 2 + 22 * s, 170 + h / 2 - 18 * s, 540 - w / 2 + 58 * s, 170 + h / 2 + 18 * s], fill=(255, 92, 120))
            dl.text((540 + 20 * s, 170 + h / 2 + 2), txt, font=f, fill=(255, 255, 255), anchor="mm")
            hard_shadow(fr, L, (0, 8), 12, 140); d = ImageDraw.Draw(fr, "RGBA")
        elif kind in ("bubble", "boom"):
            x, y = it[4]
            if kind == "boom":
                f = font(150 * s)
                d.text((x, y), txt, font=f, fill=ACC, anchor="mm", stroke_width=12, stroke_fill=OUT)
                continue
            f = FM(46, "ExtraBold"); words = txt.split(); lines = [txt]
            if f.getlength(txt) > 640:
                best = min(range(1, len(words)), key=lambda i: abs(f.getlength(" ".join(words[:i])) - f.getlength(" ".join(words[i:]))))
                lines = [" ".join(words[:best]), " ".join(words[best:])]
            tw = max(f.getlength(l) for l in lines) + 70; th = 58 * len(lines) + 44
            L = Image.new("RGBA", fr.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
            sw, sh_ = tw * s, th * s
            dl.rounded_rectangle([x - sw / 2, y - sh_ / 2, x + sw / 2, y + sh_ / 2], radius=int(34 * s) + 1, fill=(255, 255, 255), outline=(0, 0, 0), width=6)
            ty = y + sh_ / 2 - 3
            dl.polygon([(x - 34 * s, ty), (x + 24 * s, ty), (x - 14 * s, ty + 56 * s)], fill=(255, 255, 255))
            dl.line([(x - 34 * s, ty + 2), (x - 14 * s, ty + 56 * s), (x + 24 * s, ty + 2)], fill=(0, 0, 0), width=6)
            for i, l in enumerate(lines):
                dl.text((x, y + (i - (len(lines) - 1) / 2) * 58 * s), l, font=FM(46 * s, "ExtraBold"), fill=(20, 20, 20) if i == 0 or len(lines) == 1 else (220, 40, 60), anchor="mm")
            hard_shadow(fr, L, (9, 10)); d = ImageDraw.Draw(fr, "RGBA")
        elif kind == "icon":
            x, y = it[4]
            ic = chicken().resize((int(300 * s), int(300 * s)), Image.BICUBIC).rotate(10 * math.sin(u * 6), resample=Image.BICUBIC, expand=True)
            comp(fr, ic, x - ic.width / 2, y - ic.height / 2)
        elif kind == "stamp":
            pos, col = it[4], it[5]
            x, y = project(cam, *pos) if len(pos) == 3 else pos
            if len(pos) == 3: y += 300
            sc = 1 + 1.5 * (1 - clamp((u - t0) / 0.18))
            tmp = Image.new("RGBA", (700, 300), (0, 0, 0, 0)); td = ImageDraw.Draw(tmp)
            td.rounded_rectangle([20, 20, 680, 280], radius=40, outline=col, width=14)
            td.text((350, 150), txt, font=FM(150), fill=col, anchor="mm")
            tmp = tmp.resize((int(700 * sc * 0.6), int(300 * sc * 0.6)), Image.BICUBIC).rotate(-12, resample=Image.BICUBIC, expand=True)
            comp(fr, tmp, x - tmp.width / 2, y - tmp.height / 2)
        elif kind == "ring":
            x, y = project(cam, *it[4])
            r = 150 + 12 * math.sin(u * 10)
            for w_, c in ((18, (255, 70, 70, 200)), (6, (255, 220, 220, 255))):
                d.ellipse([x - r * 1.3, y - r * 0.55, x + r * 1.3, y + r * 0.55], outline=c, width=w_)
        elif kind == "cross":
            x, y = it[4]
            ic = can_icon() if txt == "can" else bed_icon()
            ic = ic.resize((int(ic.width * 1.05 * s), int(ic.height * 1.05 * s)), Image.BICUBIC)
            comp(fr, ic, x - ic.width / 2 + 0, y - ic.height / 2)
            q = clamp((u - t0 - 0.35) / 0.2)
            if q > 0:
                r = 120
                d.line([x - r, y - r, x - r + 2 * r * q, y - r + 2 * r * q], fill=(235, 50, 60), width=20)
                if q >= 1: d.line([x + r, y - r, x - r, y + r], fill=(235, 50, 60), width=20)
            lab = "COMIDA\nBARATA" if txt == "can" else "NO COMPARTE\nLA CAMA"
            d.multiline_text((x, y + 215), lab, font=FM(37 * s), fill=(255, 255, 255), anchor="mm", align="center", stroke_width=6, stroke_fill=OUT)
        elif kind == "dark":
            a = np.zeros((H, W, 4), np.uint8); a[..., 3] = np.clip((np.linspace(0, 1, H) - 0.36) * 3.2 * 255, 0, 245).astype(np.uint8)[:, None]
            fr.alpha_composite(Image.fromarray(a))
        elif kind == "cta":
            f = FM(48 * s); w = f.getlength(txt) + 90 * s; h = 96 * s
            L = Image.new("RGBA", fr.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
            dl.rounded_rectangle([540 - w / 2, 1360, 540 + w / 2, 1360 + h], radius=24, fill=(255, 214, 0), outline=(0, 0, 0), width=6)
            dl.text((540, 1360 + h / 2 + 2), txt, font=f, fill=(0, 0, 0), anchor="mm")
            hard_shadow(fr, L, (8, 9)); d = ImageDraw.Draw(fr, "RGBA")

def chunks_of(words):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        if len(cur) >= 3 or w[-1] in ",.…?:!" or len(" ".join(words[j] for j in cur)) > 16:
            out.append(cur); cur = []
    if cur: out.append(cur)
    return out

def captions(fr, b, t):
    bt = BE[b]; words = bt["text"].split()
    tot = sum(len(w) + 1 for w in words); acc, rev = 0, []
    for w in words: rev.append(bt["t0"] + bt["d"] * acc / tot); acc += len(w) + 1
    if t < rev[0]: return
    ch = [c for c in chunks_of(words) if rev[c[0]] <= t][-1]
    f, fk = FM(74), FM(83)
    ws = [(words[i].upper(), words[i] in KW[b], i) for i in ch]
    lines = [ws]
    if sum((fk if k else f).getlength(w) for w, k, _ in ws) + 16 * len(ws) > 900 and len(ws) > 1:
        lines = [ws[:len(ws) // 2 + len(ws) % 2], ws[len(ws) // 2 + len(ws) % 2:]]
    L = Image.new("RGBA", fr.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    y0 = 1640 - (len(lines) - 1) * 44
    for li, ln in enumerate(lines):
        widths = [(fk if k else f).getlength(w) for w, k, _ in ln]
        xx = 540 - (sum(widths) + 18 * (len(ln) - 1)) / 2
        for (w, k, i), wd in zip(ln, widths):
            if t >= rev[i]:
                u = ob((t - rev[i]) / 0.14); sz = (83 if k else 74) * (0.75 + 0.25 * u)
                d.text((xx + wd / 2, y0 + li * 88), w, font=FM(sz), fill=(255, 214, 0) if k else (255, 255, 255), anchor="mm", stroke_width=10, stroke_fill=(0, 0, 0))
            xx += wd + 18
    hard_shadow(fr, L, (0, 9), 5, 190)

# ------------------------------------------------------------------ render
GR = {"cuarto": (0.9, 0.92, 1.08), "techos": (0.92, 0.94, 1.1), "sotano": (1.08, 0.97, 0.86)}
yy, xx = np.mgrid[0:H, 0:W]
VIG = (1 - 0.5 * np.clip(np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) - 0.5, 0, 1) ** 1.4)[..., None].astype(np.float32)
NOISE = [np.random.default_rng(i).normal(0, 3.5, (H, W, 1)).astype(np.float32) for i in range(6)]

def beat_at(t):
    for i, bt in enumerate(BE):
        if t < bt["t1"]: return i
    return len(BE) - 1

def render(i):
    t = i / FPS
    b = beat_at(t); bt = BE[b]
    t0 = bt["t0"] if b > 0 else 0.0
    u = t - t0; D = bt["t1"] - t0
    scene, cam, L, ov, sh, grade = shot(b, u, D, t)
    cx, cy, z = cam
    cx += 6 * math.sin(t * 1.3) + sh * math.sin(t * 61); cy += 5 * math.sin(t * 0.9 + 1) + sh * math.cos(t * 53)
    cam = (cx, cy, z)
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    for li, (lay, dep) in enumerate(SC[scene]):
        im = lay
        if li in L:
            im = lay.copy()
            for f in L[li]: f(im)
        x0, y0, zl, vw, vh = viewport(cam, dep)
        frame.alpha_composite(im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + vw, y0 + vh)))
    rgb = frame.convert("RGB")
    g = np.array(GR[scene], np.float32) * (np.array(grade, np.float32) if grade else 1)
    arr = np.asarray(rgb, np.float32) * g
    sa = np.asarray(rgb.resize((W // 4, H // 4), Image.BILINEAR), np.float32)
    bl = Image.fromarray(np.clip((sa - 165) * 1.8, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12)).resize((W, H), Image.BILINEAR)
    arr = (arr + np.asarray(bl, np.float32) * 0.5) * VIG + NOISE[i % 6]
    prev_scene = shot(b - 1, 0.01, 1, t)[0] if b > 0 else None
    if b == 0: arr *= clamp(0.2 + u / 0.3)
    elif prev_scene != scene: arr *= clamp(0.25 + u / 0.14)
    if t > TOTAL - 0.4: arr *= clamp((TOTAL - t) / 0.4)
    fr = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    ov_draw(fr, cam, ov)
    captions(fr, b, t)
    return fr.convert("RGB").tobytes()

if __name__ == "__main__":
    out = sys.argv[1]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "/home/claude/kit/gato_mix.wav",
           "-vf", "hqdn3d=3:3:5:5", "-c:v", "libx264", "-preset", "medium", "-crf", "25", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(2) as pool:
        for fb in pool.imap(render, range(int(TOTAL * FPS)), chunksize=3): p.stdin.write(fb)
    p.stdin.close(); p.wait()
