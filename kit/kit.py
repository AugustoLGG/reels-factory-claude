"""Kit de arte 2.5D: sprites sombreados (volumen + luz de borde) y escenarios en capas con paralaje."""
import math, os, random
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
LW, LH = 1296, 2304
FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
RIM = (170, 195, 255)
LIGHT = (-0.5, -0.65, 0.6)
CACHE = "/home/claude/kit/cache"
os.makedirs(CACHE, exist_ok=True)

def dark(c, k=0.42): return tuple(int(v * k) for v in c)
def lite(c, k=0.35): return tuple(int(v + (255 - v) * k) for v in c)
def font(sz): return ImageFont.truetype(FONT, int(sz))

# ------------------------------------------------------------------ sombreado
def shade(mask, color, soft=20, light=LIGHT, amb=0.52, rim=RIM, rim_amt=0.4, spec=0.12, outline=None, ow=4):
    out = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    bb = mask.getbbox()
    if not bb: return out
    pad = int(soft * 3 + ow + 4)
    x0, y0 = max(0, bb[0] - pad), max(0, bb[1] - pad)
    x1, y1 = min(mask.width, bb[2] + pad), min(mask.height, bb[3] + pad)
    mk = mask.crop((x0, y0, x1, y1))
    m = np.asarray(mk, np.float32) / 255
    from scipy.ndimage import gaussian_filter
    b = gaussian_filter(m, soft / 1.6)
    gy, gx = np.gradient(b)
    k = soft * 1.7
    nx, ny = -gx * k, -gy * k
    nl = np.sqrt(nx * nx + ny * ny + 1)
    nx, ny, nz = nx / nl, ny / nl, 1 / nl
    L = np.array(light, np.float32); L /= np.linalg.norm(L)
    diff = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    col = np.array(color, np.float32) * (amb + (1 - amb) * diff)[..., None]
    Hh = L + np.array([0, 0, 1], np.float32); Hh /= np.linalg.norm(Hh)
    col += (np.clip(nx * Hh[0] + ny * Hh[1] + nz * Hh[2], 0, 1) ** 28 * spec * 255)[..., None]
    rimv = np.clip(nx * 0.85 - ny * 0.2, 0, 1) * np.clip(1 - nz * 1.05, 0, 1)
    col += np.array(rim, np.float32) * (rimv * rim_amt)[..., None]
    part = Image.fromarray(np.dstack([np.clip(col, 0, 255), m * 255]).astype(np.uint8), "RGBA")
    if outline is not None and ow > 0:
        dil = mk.filter(ImageFilter.MaxFilter(int(ow) * 2 + 1))
        o = Image.new("RGBA", mk.size, tuple(outline) + (255,)); o.putalpha(dil)
        o.alpha_composite(part); part = o
    out.paste(part, (x0, y0))
    return out

class CV:
    def __init__(s, w, h, ss=2):
        s.w, s.h, s.s = w, h, ss
        s._img = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0)); s._ov = None
    def flush(s):
        if s._ov is not None: s._img.alpha_composite(s._ov); s._ov = None
    @property
    def img(s): s.flush(); return s._img
    @img.setter
    def img(s, v): s._img = v; s._ov = None
    def m(s):
        mk = Image.new("L", s.img.size, 0); return mk, ImageDraw.Draw(mk)
    def P(s, pts): return [(x * s.s, y * s.s) for x, y in pts]
    def B(s, *b): return [v * s.s for v in b]
    def el(s, d, x0, y0, x1, y1, f=255): d.ellipse(s.B(x0, y0, x1, y1), fill=f)
    def rr(s, d, x0, y0, x1, y1, r, f=255): d.rounded_rectangle(s.B(x0, y0, x1, y1), radius=r * s.s, fill=f)
    def pg(s, d, pts, f=255): d.polygon(s.P(pts), fill=f)
    def ln(s, d, pts, w, f=255):
        d.line(s.P(pts), fill=f, width=max(1, int(w * s.s)), joint="curve")
        for x, y in (pts[0], pts[-1]): d.ellipse(s.B(x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=f)
    def part(s, fn, color, soft=14, outline=True, ow=3, **kw):
        mk, d = s.m(); fn(d)
        s.img.alpha_composite(shade(mk, color, soft=soft * s.s, outline=dark(color, 0.38) if outline else None, ow=ow * s.s, **kw))
    def flat(s):
        s.flush(); s._ov = Image.new("RGBA", s._img.size, (0, 0, 0, 0)); return ImageDraw.Draw(s._ov)
    def masked(s, fn, color):
        mk, d = s.m(); fn(d)
        lay = Image.new("RGBA", s.img.size, tuple(color[:3]) + (0,))
        a = mk if len(color) == 3 else mk.point(lambda v: v * color[3] // 255)
        lay.putalpha(a); s.img.alpha_composite(lay)
    def glow(s, x, y, r, color, a=140):
        g = Image.new("RGBA", s.img.size, tuple(color) + (0,))
        mk, d = s.m(); s.el(d, x - r, y - r, x + r, y + r, a)
        g.putalpha(mk.filter(ImageFilter.GaussianBlur(r * s.s * 0.45))); s.img.alpha_composite(g)
    def out(s): return s.img.resize((s.w, s.h), Image.LANCZOS) if s.s > 1 else s.img

def comp(dst, src, x, y):
    x, y = int(round(x)), int(round(y))
    sx0, sy0, dx0, dy0 = max(0, -x), max(0, -y), max(0, x), max(0, y)
    w = min(src.width - sx0, dst.width - dx0); h = min(src.height - sy0, dst.height - dy0)
    if w > 0 and h > 0: dst.alpha_composite(src.crop((sx0, sy0, sx0 + w, sy0 + h)), (dx0, dy0))

def vgrad(w, h, c0, c1):
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(c0, np.float32) * (1 - t) + np.array(c1, np.float32) * t
    return Image.fromarray((a * np.ones((1, w, 1))).astype(np.uint8)).convert("RGBA")

# ------------------------------------------------------------------ LUCHO
SKIN = (255, 206, 168)
HAIR = (74, 46, 38)
LID = (238, 180, 148)
MOUTH = (120, 34, 52)
OUTFITS = {"buzo": ((70, 156, 214), (52, 60, 116)), "pijama": ((178, 152, 228), (178, 152, 228))}

def face_details(cv, face):
    s = cv.s; fd = cv.flat()
    E = lambda b, f: fd.ellipse(cv.B(*b), fill=f)
    Ln = lambda pts, w, f: (fd.line(cv.P(pts), fill=f, width=int(w * s), joint="curve"),
                            [fd.ellipse(cv.B(x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=f) for x, y in (pts[0], pts[-1])])
    ex = [(148, 232), (252, 232)]
    closed = face in ("dormido", "parpadeo")
    # rubor
    bl = Image.new("RGBA", cv.img.size, (255, 120, 120, 0)); mk, d = cv.m()
    for x in (104, 296): cv.el(d, x - 30, 272, x + 30, 316, 120)
    bl.putalpha(mk.filter(ImageFilter.GaussianBlur(9 * s))); cv.img.alpha_composite(bl)
    if not closed:
        cv.part(lambda d: [cv.el(d, x - 30, y - 37, x + 30, y + 37) for x, y in ex], (252, 252, 255), soft=8, ow=2.5, rim_amt=0.0, amb=0.75)
        fd = cv.flat()
        lk = {"sorprendido": (0, -2), "triste": (-2, 7), "sospecha": (11, 3), "feliz": (3, 0)}.get(face, (5, 2))
        pr = 12 if face == "sorprendido" else 21
        for x, y in ex:
            px, py = x + lk[0], y + lk[1]
            E((px - pr, py - pr, px + pr, py + pr), (92, 58, 40))
            E((px - pr * .55, py - pr * .55, px + pr * .55, py + pr * .55), (22, 14, 20))
            E((px + pr * .1, py - pr * .8, px + pr * .75, py - pr * .15), (255, 255, 255))
            E((px - pr * .65, py + pr * .25, px - pr * .3, py + pr * .6), (255, 255, 255, 190))
        lid = {"sospecha": 0.5, "triste": 0.22}.get(face, 0)
        if lid:
            for x, y in ex:
                mk, d = cv.m(); cv.el(d, x - 33, y - 40, x + 33, y + 40)
                d.rectangle(cv.B(x - 40, y - 38 + 76 * lid, x + 40, y + 50), fill=0)
                lay = Image.new("RGBA", cv.img.size, LID + (255,)); lay.putalpha(mk); cv.img.alpha_composite(lay)
            fd = cv.flat()
            for x, y in ex: Ln([(x - 30, y - 38 + 76 * lid), (x + 30, y - 38 + 76 * lid)], 5, (60, 34, 40))
    else:
        fd = cv.flat()
        for x, y in ex:
            fd.arc(cv.B(x - 28, y - 22, x + 28, y + 14), 20, 160, fill=(60, 34, 40), width=6 * s)
    # cejas
    B_ = {"sorprendido": [((-28, -78), (28, -82)), ((-28, -82), (28, -78))],
          "triste": [((-28, -58), (26, -74)), ((-26, -74), (28, -58))],
          "sospecha": [((-28, -56), (28, -58)), ((-28, -76), (28, -70))],
          "feliz": [((-28, -66), (0, -74), (28, -68)), ((-28, -68), (0, -74), (28, -66))]}.get(face, [((-28, -64), (28, -68)), ((-28, -68), (28, -64))])
    for (x, y), pts in zip(ex, B_): Ln([(x + a, y + b + 14) for a, b in pts], 12, (52, 30, 26))
    # nariz
    E((188, 272, 212, 292), (236, 164, 134)); E((193, 275, 201, 281), (255, 236, 220))
    # boca
    if face == "feliz":
        fd.pieslice(cv.B(156, 292, 244, 366), 0, 180, fill=MOUTH)
        fd.chord(cv.B(168, 290, 232, 318), 0, 180, fill=(255, 255, 255))
        E((180, 334, 220, 362), (238, 110, 120))
        fd.arc(cv.B(156, 292, 244, 366), 0, 180, fill=(70, 20, 34), width=5 * s)
    elif face == "sorprendido":
        E((180, 300, 220, 356), MOUTH); E((186, 334, 214, 354), (238, 110, 120))
    elif face == "triste":
        fd.arc(cv.B(170, 314, 230, 352), 205, 335, fill=(90, 36, 50), width=6 * s)
        x, y = ex[0]
        E((x - 18, y + 42, x - 4, y + 66), (120, 190, 255, 230))
    elif face == "dormido":
        E((191, 312, 209, 332), MOUTH)
    elif face == "sospecha":
        Ln([(178, 324), (206, 322), (224, 314)], 6, (90, 36, 50))
    else:
        fd.arc(cv.B(170, 290, 230, 334), 25, 155, fill=(90, 36, 50), width=6 * s)

@lru_cache(None)
def lucho_head(face="neutral"):
    cv = CV(400, 420)
    cv.part(lambda d: (cv.el(d, 40, 196, 100, 264), cv.el(d, 300, 196, 360, 264)), SKIN, soft=10)
    cv.part(lambda d: cv.el(d, 58, 60, 342, 352), SKIN, soft=40)
    def hair(d):
        cv.el(d, 48, 36, 352, 250)
        d.rectangle(cv.B(30, 130, 370, 270), fill=0)
        for i, x in enumerate(range(74, 340, 44)): cv.el(d, x - 34, 88 + (i % 2) * 12, x + 34, 162 + (i % 2) * 12)
        cv.rr(d, 52, 110, 82, 206, 14); cv.rr(d, 318, 110, 348, 206, 14)
        cv.pg(d, [(232, 52), (318, 6), (286, 92)])
    cv.part(hair, HAIR, soft=22)
    face_details(cv, face)
    return cv.out()

@lru_cache(None)
def lucho_body(outfit="buzo", legs=True):
    top, pants = OUTFITS[outfit]
    cv = CV(420, 620)
    if legs: cv.part(lambda d: (cv.rr(d, 122, 290, 198, 560, 36), cv.rr(d, 222, 290, 298, 560, 36)), pants, soft=16)
    shoe = (246, 246, 250)
    if legs: cv.part(lambda d: (cv.el(d, 98, 526, 214, 602), cv.el(d, 206, 526, 322, 602)), shoe, soft=14)
    fd = cv.flat()
    if outfit == "buzo" and legs:
        for x in (98, 206): fd.chord(cv.B(x, 560, x + 116, 602), 0, 180, fill=(220, 72, 80))
    cv.part(lambda d: cv.rr(d, 178, 0, 242, 80, 22), dark(SKIN, 0.86), soft=8)
    cv.part(lambda d: cv.rr(d, 95, 40, 325, 345, 80), top, soft=42)
    def collar(d):
        cv.el(d, 132, 14, 288, 102); cv.el(d, 164, 26, 256, 80, 0)
    cv.part(collar, dark(top, 0.86), soft=12)
    fd = cv.flat()
    if outfit == "buzo":
        cv.part(lambda d: cv.rr(d, 150, 230, 270, 310, 28), dark(top, 0.9), soft=8, ow=2)
        fd = cv.flat()
        for x0, x1 in ((190, 184), (230, 236)):
            fd.line(cv.P([(x0, 84), (x1, 168)]), fill=(255, 255, 255), width=5 * cv.s)
            fd.ellipse(cv.B(x1 - 7, 164, x1 + 7, 178), fill=(240, 240, 240))
    else:
        rnd = random.Random(4)
        for _ in range(16):
            x, y = rnd.uniform(120, 300), rnd.uniform(80, 540)
            if (300 < y < 560 and not (122 < x < 198 or 222 < x < 298)) or (not legs and y > 330): continue
            r = 9
            pts = [(x + math.cos(a) * (r if i % 2 == 0 else r * .45), y + math.sin(a) * (r if i % 2 == 0 else r * .45)) for i, a in enumerate(np.linspace(-math.pi / 2, 1.5 * math.pi, 10, endpoint=False))]
            fd.polygon(cv.P(pts), fill=(255, 232, 120, 230))
        for y in (130, 190, 250): fd.ellipse(cv.B(204, y, 216, y + 12), fill=(255, 255, 255))
    return cv.out()

@lru_cache(None)
def lucho_arm(outfit="buzo"):
    top = OUTFITS[outfit][0]
    cv = CV(520, 520)
    cv.part(lambda d: cv.ln(d, [(260, 258), (260, 430)], 70), top, soft=16)
    cv.part(lambda d: cv.el(d, 228, 412, 292, 444), dark(top, 0.85), soft=6, ow=2)
    cv.part(lambda d: cv.el(d, 228, 428, 292, 494), SKIN, soft=12)
    return cv.out()

@lru_cache(None)
def shadow_sprite(r):
    im = Image.new("RGBA", (r * 4, r * 2), (8, 6, 20, 0)); mk = Image.new("L", im.size, 0)
    ImageDraw.Draw(mk).ellipse([r * .9, r * .75, r * 3.1, r * 1.25], fill=150)
    im.putalpha(mk.filter(ImageFilter.GaussianBlur(r * .12))); return im

@lru_cache(None)
def scaled(kind, key, sc):
    src = {"head": lucho_head, "body": lucho_body, "arm": lucho_arm}[kind](key)
    return src if sc == 1 else src.resize((int(src.width * sc), int(src.height * sc)), Image.LANCZOS)

def draw_lucho(img, x, fy, face="neutral", outfit="buzo", arms=(-8, 8), bob=0.0, tilt=0.0, sc=1.0, shadow=True):
    head, body, arm = scaled("head", face, sc), scaled("body", outfit, sc), scaled("arm", outfit, sc)
    if shadow:
        sh = shadow_sprite(int(150 * sc)); comp(img, sh, x - sh.width / 2, fy - sh.height / 2)
    ox, oy = x - 210 * sc, fy - (600 + bob) * sc
    comp(img, body, ox, oy)
    c = 260 * sc
    for (sx, sy), a in (((112, 85), arms[0]), ((308, 85), arms[1])):
        r = arm.rotate(a, resample=Image.BICUBIC, center=(c, c))
        comp(img, r, ox + sx * sc - c, oy + sy * sc - c)
    h = head.rotate(tilt, resample=Image.BICUBIC, center=(200 * sc, 340 * sc)) if tilt else head
    comp(img, h, ox + 10 * sc, oy - 275 * sc)

# ------------------------------------------------------------------ MICHI (gato)
CAT_ORANGE = (238, 142, 64)
CHEST = (252, 242, 228)

@lru_cache(None)
def cat_sprite(expr="normal", color=CAT_ORANGE, tie=False):
    cv = CV(460, 540)
    stripe = dark(color, 0.6)
    cv.part(lambda d: cv.el(d, 95, 248, 365, 522), color, soft=40)
    fd = cv.flat()
    for k in range(3):
        y = 330 + k * 46
        fd.arc(cv.B(80, y - 40, 170, y + 40), 300, 40, fill=stripe + (200,), width=12 * cv.s)
        fd.arc(cv.B(290, y - 40, 380, y + 40), 140, 240, fill=stripe + (200,), width=12 * cv.s)
    cv.part(lambda d: cv.el(d, 168, 280, 292, 476), CHEST, soft=24, outline=False)
    cv.part(lambda d: (cv.el(d, 138, 470, 216, 532), cv.el(d, 244, 470, 322, 532)), CHEST, soft=12)
    if tie:
        def collar(d): cv.pg(d, [(186, 266), (230, 300), (274, 266), (262, 252), (230, 276), (198, 252)])
        cv.part(collar, (250, 250, 255), soft=6, ow=2)
        cv.part(lambda d: cv.pg(d, [(216, 290), (244, 290), (250, 312), (210, 312)]), (204, 44, 60), soft=6, ow=2)
        cv.part(lambda d: cv.pg(d, [(212, 310), (248, 310), (262, 420), (230, 450), (198, 420)]), (214, 52, 66), soft=10, ow=2.5)
        fd = cv.flat()
        for y in (340, 372, 404): fd.line(cv.P([(206, y), (254, y + 18)]), fill=(255, 210, 90, 220), width=6 * cv.s)
    cv.part(lambda d: (cv.pg(d, [(102, 156), (118, 28), (206, 96)]), cv.pg(d, [(358, 156), (342, 28), (254, 96)])), color, soft=12)
    fd = cv.flat()
    fd.polygon(cv.P([(124, 130), (130, 58), (180, 102)]), fill=(255, 176, 186))
    fd.polygon(cv.P([(336, 130), (330, 58), (280, 102)]), fill=(255, 176, 186))
    cv.part(lambda d: cv.el(d, 82, 62, 378, 302), color, soft=46)
    fd = cv.flat()
    for dx, ln_ in ((-26, 40), (0, 52), (26, 40)):
        fd.line(cv.P([(230 + dx, 70), (230 + dx * 0.8, 70 + ln_)]), fill=stripe + (220,), width=13 * cv.s)
        fd.ellipse(cv.B(230 + dx - 6.5, 63, 230 + dx + 6.5, 77), fill=stripe + (220,))
    for x in (94, 366):
        for k in range(2):
            y = 170 + k * 34; sgn = 1 if x < 200 else -1
            fd.line(cv.P([(x, y), (x + sgn * 34, y + 6)]), fill=stripe + (210,), width=10 * cv.s)
    cv.part(lambda d: (cv.el(d, 166, 196, 234, 262), cv.el(d, 226, 196, 294, 262)), CHEST, soft=14, outline=False)
    ex = [(176, 162), (284, 162)]
    if expr != "sonrisa":
        cv.part(lambda d: [cv.el(d, x - 38, y - 42, x + 38, y + 42) for x, y in ex], (190, 224, 86), soft=10, ow=2.5, rim_amt=0.1, amb=0.7)
    fd = cv.flat()
    if expr == "sonrisa":
        for x, y in ex: fd.arc(cv.B(x - 30, y - 18, x + 30, y + 22), 200, 340, fill=(52, 30, 30), width=8 * cv.s)
    else:
        for x, y in ex:
            if expr == "shock":
                fd.ellipse(cv.B(x - 9, y - 9, x + 9, y + 9), fill=(20, 16, 20))
            else:
                pw = 9 if expr == "sospecha" else 15
                fd.ellipse(cv.B(x - pw + 6, y - 32, x + pw + 6, y + 32), fill=(20, 16, 20))
            fd.ellipse(cv.B(x + 8, y - 28, x + 24, y - 12), fill=(255, 255, 255))
            fd.ellipse(cv.B(x - 18, y + 12, x - 10, y + 20), fill=(255, 255, 255, 200))
        if expr == "sospecha":
            for x, y in ex:
                mk, d = cv.m(); cv.el(d, x - 41, y - 45, x + 41, y + 45)
                d.rectangle(cv.B(x - 50, y - 4, x + 50, y + 60), fill=0)
                lay = Image.new("RGBA", cv.img.size, dark(color, 0.82) + (255,)); lay.putalpha(mk); cv.img.alpha_composite(lay)
            fd = cv.flat()
            for x, y in ex: fd.line(cv.P([(x - 38, y - 4), (x + 38, y - 4)]), fill=(52, 30, 30), width=6 * cv.s)
    fd.polygon(cv.P([(218, 204), (242, 204), (230, 220)]), fill=(240, 120, 140))
    if expr == "shock":
        fd.ellipse(cv.B(218, 232, 242, 262), fill=MOUTH)
    elif expr == "sonrisa":
        fd.arc(cv.B(196, 214, 232, 246), 10, 170, fill=(70, 30, 34), width=5 * cv.s)
        fd.arc(cv.B(228, 214, 264, 246), 10, 170, fill=(70, 30, 34), width=5 * cv.s)
    else:
        fd.arc(cv.B(206, 212, 232, 240), 20, 160, fill=(70, 30, 34), width=5 * cv.s)
        fd.arc(cv.B(228, 212, 254, 240), 20, 160, fill=(70, 30, 34), width=5 * cv.s)
    for sgn in (-1, 1):
        for k in (-1, 0, 1):
            fd.line(cv.P([(230 + sgn * 46, 226 + k * 6), (230 + sgn * 128, 216 + k * 18)]), fill=(255, 255, 255, 200), width=3 * cv.s)
    return cv.out()

@lru_cache(None)
def tail_sprite(color=CAT_ORANGE):
    cv = CV(400, 400)
    pts = [(200, 200), (262, 210), (318, 182), (346, 126), (334, 66)]
    cv.part(lambda d: cv.ln(d, pts, 46), color, soft=14)
    fd = cv.flat()
    for p in pts[1:]: fd.ellipse(cv.B(p[0] - 10, p[1] - 10, p[0] + 10, p[1] + 10), fill=dark(color, 0.6) + (200,))
    return cv.out()

@lru_cache(None)
def cat_scaled(expr, color, tie, sc):
    s = cat_sprite(expr, color, tie)
    return s if sc == 1 else s.resize((int(s.width * sc), int(s.height * sc)), Image.LANCZOS)

@lru_cache(None)
def tail_scaled(color, sc):
    s = tail_sprite(color)
    return s if sc == 1 else s.resize((int(s.width * sc), int(s.height * sc)), Image.LANCZOS)

def draw_cat(img, x, fy, expr="normal", color=CAT_ORANGE, tie=False, sc=1.0, tail=0.0, shadow=True):
    if shadow:
        sh = shadow_sprite(int(130 * sc)); comp(img, sh, x - sh.width / 2, fy - sh.height / 2)
    ox, oy = x - 230 * sc, fy - 530 * sc
    t = tail_scaled(color, sc).rotate(tail, resample=Image.BICUBIC, center=(200 * sc, 200 * sc))
    comp(img, t, ox + 320 * sc - 200 * sc, oy + 470 * sc - 200 * sc)
    comp(img, cat_scaled(expr, color, tie, sc), ox, oy)

# ------------------------------------------------------------------ escenarios
def stars(cv, n, y1, seed):
    rnd = random.Random(seed); fd = cv.flat()
    for _ in range(n):
        x, y, r = rnd.uniform(0, LW), rnd.uniform(0, y1), rnd.choice((1.5, 2, 2.5, 3.5))
        fd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 230, rnd.randint(140, 255)))
    for _ in range(8):
        x, y = rnd.uniform(0, LW), rnd.uniform(0, y1 * 0.8)
        cv.glow(x, y, 16, (210, 220, 255), 120)
        fd = cv.flat()
        fd.line([x - 14, y, x + 14, y], fill=(255, 255, 255, 220), width=2); fd.line([x, y - 14, x, y + 14], fill=(255, 255, 255, 220), width=2)

def skyline(cv, y0, y1, col, win, seed, wmin=70, wmax=170, hmin=150, hmax=520, lit=0.25):
    rnd = random.Random(seed); fd = cv.flat(); x = -20
    while x < LW + 20:
        w = rnd.uniform(wmin, wmax); h = rnd.uniform(hmin, hmax); top = y1 - h
        fd.rectangle([x, top, x + w, LH], fill=col)
        if rnd.random() < 0.3: fd.polygon([(x, top), (x + w / 2, top - rnd.uniform(30, 80)), (x + w, top)], fill=col)
        if rnd.random() < 0.25: fd.line([x + w * .7, top, x + w * .7, top - 70], fill=col, width=4)
        for wy in np.arange(top + 22, y1 + 200, 34):
            for wx in np.arange(x + 12, x + w - 16, 26):
                if rnd.random() < lit: fd.rectangle([wx, wy, wx + 12, wy + 16], fill=win)
        x += w + rnd.uniform(-10, 18)

def save_layers(name, layers):
    for i, (im, dep) in enumerate(layers): im.save(f"{CACHE}/{name}_{i}_{dep}.png")

def load_layers(name):
    fs = sorted(f for f in os.listdir(CACHE) if f.startswith(name + "_"))
    return [(Image.open(f"{CACHE}/{f}").convert("RGBA"), float(f.rsplit("_", 1)[1][:-4])) for f in fs]

def build_cuarto():
    sky = CV(LW, LH, 1); sky.img = vgrad(LW, LH, (10, 14, 46), (54, 42, 104))
    stars(sky, 140, 1100, 1)
    sky.glow(860, 560, 220, (200, 210, 255), 90)
    sky.part(lambda d: sky.el(d, 790, 490, 930, 630), (246, 242, 222), soft=30, outline=False, rim_amt=0, amb=0.85)
    skyline(sky, 700, 1220, (26, 26, 64), (255, 214, 130, 200), 3, hmin=120, hmax=360)
    sky.img = sky.img.filter(ImageFilter.GaussianBlur(1.5))
    room = CV(LW, LH, 1); room.img = vgrad(LW, LH, (58, 48, 108), (96, 74, 138))
    fd = room.flat()
    for x in range(0, LW, 96): fd.rectangle([x, 0, x + 46, LH], fill=(255, 255, 255, 10))
    wx0, wy0, wx1, wy1 = 640, 360, 1080, 930
    a = np.array(room.img); a[..., 3] = 255; a[wy0:wy1, wx0:wx1, 3] = 0; room.img = Image.fromarray(a)
    def frame(d):
        d.rectangle([wx0 - 26, wy0 - 26, wx1 + 26, wy1 + 26], fill=255); d.rectangle([wx0, wy0, wx1, wy1], fill=0)
        d.rectangle([(wx0 + wx1) / 2 - 10, wy0, (wx0 + wx1) / 2 + 10, wy1], fill=255)
        d.rectangle([wx0, (wy0 + wy1) / 2 - 10, wx1, (wy0 + wy1) / 2 + 10], fill=255)
    room.part(frame, (232, 228, 244), soft=8)
    room.part(lambda d: d.rounded_rectangle([wx0 - 60, wy1 + 20, wx1 + 60, wy1 + 64], radius=10, fill=255), (220, 214, 236), soft=10)
    def curtain(d, x0, x1):
        d.polygon([(x0, 300), (x1, 300), (x1 + (12 if x0 < 800 else -12), 1010), (x0 + 30, 1040), (x0 - 20, 1000)], fill=255)
    room.part(lambda d: curtain(d, 560, 690), (196, 84, 128), soft=26)
    room.part(lambda d: curtain(d, 1040, 1180), (196, 84, 128), soft=26)
    fd = room.flat()
    for x in (590, 630, 1070, 1110, 1150): fd.line([x, 310, x + 6, 1020], fill=(120, 40, 80, 120), width=6)
    room.part(lambda d: d.rounded_rectangle([520, 280, 1220, 316], radius=14, fill=255), (120, 84, 70), soft=8)
    room.part(lambda d: d.rectangle([150, 520, 430, 760], fill=255), (240, 230, 214), soft=10)
    fd = room.flat(); fd.polygon([(176, 740), (260, 600), (320, 680), (360, 630), (406, 740)], fill=(96, 150, 128)); fd.ellipse([340, 560, 380, 600], fill=(255, 200, 90))
    room.part(lambda d: d.rounded_rectangle([110, 900, 470, 932], radius=8, fill=255), (150, 100, 76), soft=8)
    for i, (x, h, c) in enumerate(((130, 110, (220, 90, 90)), (172, 130, (90, 160, 220)), (218, 100, (250, 200, 80)), (258, 124, (130, 200, 140)))):
        room.part(lambda d, x=x, h=h: d.rounded_rectangle([x, 900 - h, x + 38, 900], radius=6, fill=255), c, soft=6, ow=2)
    room.part(lambda d: (d.ellipse([370, 830, 440, 900], fill=255)), (120, 190, 150), soft=10)
    beam = Image.new("RGBA", (LW, LH), (180, 200, 255, 0)); mk = Image.new("L", (LW, LH), 0)
    ImageDraw.Draw(mk).polygon([(wx0, wy0), (wx1, wy0), (1100, 2304), (120, 2304)], fill=46)
    beam.putalpha(mk.filter(ImageFilter.GaussianBlur(40))); room.img.alpha_composite(beam)
    mid = CV(LW, LH, 1)
    fl = vgrad(LW, LH - 1480, (92, 60, 66), (140, 92, 84)); mid.img.paste(fl, (0, 1480))
    fd = mid.flat()
    for i in range(1, 14):
        y = 1480 + (i ** 1.55) * 9; fd.line([0, y, LW, y], fill=(40, 20, 30, 80), width=3)
    for j in range(-8, 18):
        fd.line([j * 110, 1480, 648 + (j * 110 - 648) * 2.2, LH], fill=(40, 20, 30, 50), width=3)
    mid.part(lambda d: d.rectangle([0, 1466, LW, 1500], fill=255), (70, 50, 70), soft=4, outline=False)
    mid.part(lambda d: d.ellipse([140, 1900, 1150, 2250], fill=255), (150, 64, 96), soft=30)
    fd = mid.flat(); fd.ellipse([200, 1940, 1090, 2210], outline=(255, 200, 140, 160), width=6)
    beam2 = Image.new("RGBA", (LW, LH), (190, 205, 255, 0)); mk = Image.new("L", (LW, LH), 0)
    ImageDraw.Draw(mk).polygon([(700, 1480), (1130, 1480), (1250, 2304), (300, 2304)], fill=40)
    beam2.putalpha(mk.filter(ImageFilter.GaussianBlur(50))); mid.img.alpha_composite(beam2)
    mid.part(lambda d: d.rounded_rectangle([900, 1120, 1300, 1560], radius=40, fill=255), (126, 80, 64), soft=26)
    mid.part(lambda d: d.rounded_rectangle([760, 1440, 1320, 1700], radius=30, fill=255), (240, 236, 250), soft=24)
    mid.part(lambda d: d.rounded_rectangle([800, 1360, 1060, 1480], radius=50, fill=255), (250, 250, 255), soft=30)
    mid.part(lambda d: d.polygon([(740, 1500), (1320, 1470), (1320, 1720), (760, 1760)], fill=255), (108, 128, 214), soft=36)
    fd = mid.flat()
    for x in range(800, 1320, 90): fd.line([x, 1495, x + 20, 1740], fill=(255, 255, 255, 40), width=8)
    mid.part(lambda d: d.rounded_rectangle([40, 1400, 300, 1720], radius=14, fill=255), (156, 104, 80), soft=18)
    mid.part(lambda d: d.rounded_rectangle([70, 1460, 270, 1560], radius=10, fill=255), (140, 92, 70), soft=8, ow=2)
    mid.part(lambda d: d.rectangle([160, 1290, 176, 1404], fill=255), (90, 64, 60), soft=4)
    mid.glow(168, 1250, 230, (255, 190, 110), 110)
    mid.part(lambda d: d.polygon([(100, 1300), (236, 1300), (210, 1180), (126, 1180)], fill=255), (255, 214, 150), soft=16, rim_amt=0.1, amb=0.85)
    fg = CV(LW, LH, 1)
    fg.part(lambda d: [d.ellipse([x - 70, y - 150, x + 70, y + 150], fill=255) for x, y in ((60, 2150), (170, 2230), (-10, 2010), (120, 1980))], (40, 90, 70), soft=30)
    fg.part(lambda d: d.rounded_rectangle([20, 2190, 260, 2304], radius=20, fill=255), (130, 70, 60), soft=20)
    fg.img = fg.img.filter(ImageFilter.GaussianBlur(10))
    return [(sky.img, 0.12), (room.img, 0.6), (mid.img, 1.0), (fg.img, 1.4)]

PARAPET_TOP = 1660
def parapet():
    cv = CV(LW, LH, 1)
    cv.part(lambda d: d.rectangle([-10, PARAPET_TOP, LW + 10, LH], fill=255), (122, 70, 76), soft=24)
    fd = cv.flat()
    for r, y in enumerate(range(PARAPET_TOP + 40, LH, 52)):
        fd.line([0, y, LW, y], fill=(60, 30, 40, 120), width=4)
        for x in range(-60 + (r % 2) * 60, LW, 120): fd.line([x, y, x, y + 52], fill=(60, 30, 40, 100), width=4)
    cv.part(lambda d: d.rounded_rectangle([-10, PARAPET_TOP - 24, LW + 10, PARAPET_TOP + 30], radius=10, fill=255), (176, 160, 176), soft=10)
    return cv.img

def build_techos():
    sky = CV(LW, LH, 1); sky.img = vgrad(LW, LH, (8, 12, 40), (96, 60, 120)); stars(sky, 200, 1300, 7)
    sky.glow(700, 820, 420, (200, 190, 255), 80)
    sky.part(lambda d: sky.el(d, 470, 590, 930, 1050), (248, 240, 214), soft=60, outline=False, rim_amt=0, amb=0.82)
    fd = sky.flat()
    for x, y, r in ((610, 720, 40), (780, 860, 60), (660, 940, 26), (820, 700, 22)): fd.ellipse([x - r, y - r, x + r, y + r], fill=(220, 210, 190, 120))
    far = CV(LW, LH, 1); skyline(far, 0, 1500, (44, 38, 92), (255, 220, 150, 170), 11, hmin=200, hmax=600, lit=0.18)
    far.img = far.img.filter(ImageFilter.GaussianBlur(2.5))
    haze = vgrad(LW, LH, (0, 0, 0), (0, 0, 0)); a = np.zeros((LH, LW, 4), np.uint8); a[..., :3] = (120, 90, 160)
    a[..., 3] = np.clip((np.linspace(0, 1, LH) * 255 - 120) * 0.5, 0, 90).astype(np.uint8)[:, None]; far.img.alpha_composite(Image.fromarray(a))
    near = CV(LW, LH, 1); skyline(near, 0, 1720, (26, 22, 58), (255, 200, 120, 220), 21, wmin=160, wmax=300, hmin=300, hmax=700, lit=0.12)
    near.img = near.img.filter(ImageFilter.GaussianBlur(1))
    roof = CV(LW, LH, 1)
    roof.part(lambda d: d.polygon([(-20, 1500), (520, 1380), (1320, 1460), (1320, 2304), (-20, 2304)], fill=255), (92, 56, 74), soft=40)
    fd = roof.flat()
    for y in range(1420, 2304, 46): fd.line([0, y + 40, LW, y], fill=(50, 26, 44, 110), width=6)
    roof.part(lambda d: d.rounded_rectangle([140, 1130, 330, 1460], radius=10, fill=255), (150, 82, 70), soft=22)
    roof.part(lambda d: d.rounded_rectangle([120, 1100, 350, 1150], radius=8, fill=255), (120, 70, 66), soft=10)
    fd = roof.flat()
    for y in range(1170, 1450, 40): fd.line([140, y, 330, y], fill=(80, 40, 40, 130), width=4)
    fd.line([1020, 1460, 1040, 1060], fill=(30, 26, 50), width=10)
    for k, w in enumerate((260, 200, 140)): fd.line([1040 - w / 2, 1120 + k * 60, 1040 + w / 2, 1100 + k * 60], fill=(30, 26, 50), width=8)
    fg = CV(LW, LH, 1); fd = fg.flat()
    fd.line([-20, 420, LW + 20, 560], fill=(16, 14, 30), width=8)
    for x, w, h, c in ((240, 120, 160, (220, 90, 110)), (520, 90, 130, (90, 170, 220)), (900, 140, 120, (240, 210, 110))):
        y = 420 + 140 * x / LW
        fg.part(lambda d, x=x, w=w, h=h, y=y: d.rounded_rectangle([x, y, x + w, y + h], radius=16, fill=255), c, soft=20)
    fg.img = fg.img.filter(ImageFilter.GaussianBlur(9))
    return [(sky.img, 0.05), (far.img, 0.25), (near.img, 0.5), (roof.img, 1.0), (fg.img, 1.45)]

def build_sotano():
    back = CV(LW, LH, 1); back.img = vgrad(LW, LH, (86, 52, 50), (60, 36, 40))
    fd = back.flat(); rnd = random.Random(5)
    for r, y in enumerate(range(0, 1600, 44)):
        for x in range(-50 + (r % 2) * 50, LW, 100):
            v = rnd.uniform(0.8, 1.15); c = tuple(int(q * v) for q in (150, 84, 70))
            fd.rounded_rectangle([x + 3, y + 3, x + 97, y + 41], radius=5, fill=c + (255,))
    a = np.asarray(back.img, np.float32)
    yy, xx = np.mgrid[0:LH, 0:LW]
    lightmap = np.clip(1.25 - np.sqrt(((xx - 650) / 700.) ** 2 + ((yy - 520) / 900.) ** 2), 0.25, 1.15)
    a[..., :3] *= lightmap[..., None]; back.img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    back.part(lambda d: d.rounded_rectangle([250, 560, 1050, 1180], radius=16, fill=255), (130, 92, 64), soft=16)
    back.part(lambda d: d.rectangle([280, 590, 1020, 1150], fill=255), (36, 62, 52), soft=30, rim_amt=0.05, outline=False)
    fd = back.flat()
    fd.text((650, 650), "RANKING DE HUMANOS", font=font(54), fill=(240, 240, 230, 230), anchor="mm")
    fd.line([340, 690, 960, 690], fill=(240, 240, 230, 180), width=4)
    rows = [("1. Sofi", "9/10"), ("2. Marcos", "8/10"), ("3. La abuela", "8/10"), ("...", ""), ("47. Lucho", "4/10")]
    for k, (n, s) in enumerate(rows):
        y = 760 + k * 74
        c = (255, 120, 120, 240) if "Lucho" in n else (235, 235, 225, 210)
        fd.text((340, y), n, font=font(46), fill=c, anchor="lm"); fd.text((960, y), s, font=font(46), fill=c, anchor="rm")
    fd.ellipse([800, 1050, 1000, 1120], outline=(255, 120, 120, 220), width=5)
    back.part(lambda d: d.rounded_rectangle([860, 290, 1050, 430], radius=10, fill=255), (120, 120, 130), soft=10)
    back.part(lambda d: d.rectangle([-10, 170, LW + 10, 214], fill=255), (110, 116, 126), soft=12)
    fd = back.flat(); fd.line([650, 0, 650, 380], fill=(20, 16, 20), width=6)
    back.glow(650, 430, 520, (255, 190, 100), 120)
    back.part(lambda d: d.ellipse([618, 380, 682, 470], fill=255), (255, 236, 170), soft=14, outline=False, rim_amt=0, amb=1.0)
    back.glow(650, 425, 90, (255, 245, 200), 230)
    mid = CV(LW, LH, 1)
    mid.img.paste(vgrad(LW, LH - 1560, (70, 62, 72), (40, 34, 44)), (0, 1560))
    cone = Image.new("RGBA", (LW, LH), (255, 200, 120, 0)); mk = Image.new("L", (LW, LH), 0)
    ImageDraw.Draw(mk).polygon([(610, 430), (690, 430), (1150, 2100), (150, 2100)], fill=50)
    cone.putalpha(mk.filter(ImageFilter.GaussianBlur(60))); mid.img.alpha_composite(cone)
    fg = CV(LW, LH, 1)
    fg.part(lambda d: d.rounded_rectangle([-40, 1900, 330, 2304], radius=14, fill=255), (120, 84, 56), soft=30)
    fg.part(lambda d: d.rounded_rectangle([1000, 1980, 1340, 2304], radius=14, fill=255), (110, 76, 52), soft=30)
    fg.part(lambda d: d.rectangle([1180, -10, 1240, 1980], fill=255), (100, 104, 114), soft=20)
    fg.img = fg.img.filter(ImageFilter.GaussianBlur(11))
    return [(back.img, 0.55), (mid.img, 1.0), (fg.img, 1.4)]

def table_sprite():
    cv = CV(LW, LH, 1)
    cv.part(lambda d: (d.rectangle([600, 1640, 700, 1980], fill=255)), (90, 60, 46), soft=14)
    cv.part(lambda d: d.ellipse([250, 1500, 1050, 1700], fill=255), (150, 98, 64), soft=40)
    fd = cv.flat()
    for x, y, r in ((420, 1580, 10), (840, 1590, -8)):
        fd.polygon([(x - 50, y - 30), (x + 50, y - 34 + r), (x + 54, y + 30), (x - 46, y + 34)], fill=(245, 240, 225))
    return cv.img

def ensure_scenes():
    for name, fn in (("cuarto", build_cuarto), ("techos", build_techos), ("sotano", build_sotano)):
        if not any(f.startswith(name + "_") for f in os.listdir(CACHE)): save_layers(name, fn())
    if not os.path.exists(f"{CACHE}/x_parapeto.png"): parapet().save(f"{CACHE}/x_parapeto.png")
    if not os.path.exists(f"{CACHE}/x_mesa.png"): table_sprite().save(f"{CACHE}/x_mesa.png")
