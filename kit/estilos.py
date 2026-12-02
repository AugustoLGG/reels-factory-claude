import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import gato_video as g

FD = "/home/claude/fonts/"
def F(name, size, var=None):
    f = ImageFont.truetype(FD + name, int(size))
    if var: f.set_variation_by_name(var)
    return f

g.captions = lambda *a, **k: None
g.ov_draw = lambda *a, **k: None
BG = Image.frombytes("RGB", (1080, 1920), g.render(int(28.2 * 30))).convert("RGBA")

def layer(): return Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
def shadowed(base, lay, off=(0, 10), blur=10, a=150):
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); sh.putalpha(lay.getchannel("A").point(lambda v: v * a // 255))
    sh = sh.filter(ImageFilter.GaussianBlur(blur)); base.alpha_composite(sh, off); base.alpha_composite(lay)

WORDS = [("HOY", 0), ("PUNTUAMOS", 1), ("A", 0), ("LOS", 0), ("HUMANOS", 1)]

def caption_row(d, words, y, f, fk, col, kcol, stroke, scol, upper=True, gap=18, krot=0):
    ws = [(w if upper else w.lower(), k) for w, k in words]
    widths = [(fk if k else f).getlength(w) for w, k in ws]
    x = 540 - (sum(widths) + gap * (len(ws) - 1)) / 2
    for (w, k), wd in zip(ws, widths):
        d.text((x, y), w, font=fk if k else f, fill=kcol if k else col, anchor="lm", stroke_width=stroke, stroke_fill=scol)
        x += wd + gap

# A) VIRAL -------------------------------------------------------------
def estilo_a():
    im = BG.copy()
    L = layer(); d = ImageDraw.Draw(L)
    f = F("Montserrat[wght].ttf", 92, "Black")
    caption_row(d, WORDS[:2], 1560, f, F("Montserrat[wght].ttf", 104, "Black"), (255, 255, 255), (255, 214, 0), 12, (0, 0, 0))
    caption_row(d, WORDS[2:], 1680, f, F("Montserrat[wght].ttf", 104, "Black"), (255, 255, 255), (255, 214, 0), 12, (0, 0, 0))
    shadowed(im, L, (0, 12), 6, 200)
    # globo sticker
    L = layer(); d = ImageDraw.Draw(L); fb = F("Montserrat[wght].ttf", 58, "ExtraBold")
    d.rounded_rectangle([170, 520, 910, 700], radius=46, fill=(255, 255, 255), outline=(0, 0, 0), width=8)
    d.polygon([(470, 692), (560, 692), (500, 780)], fill=(255, 255, 255)); d.line([(470, 696), (500, 780), (560, 696)], fill=(0, 0, 0), width=8)
    d.text((540, 580), "¡Hoy puntuamos", font=fb, fill=(20, 20, 20), anchor="mm"); d.text((540, 645), "a los humanos!", font=fb, fill=(220, 40, 60), anchor="mm")
    shadowed(im, L, (12, 14), 0, 255)
    # etiqueta
    L = layer(); d = ImageDraw.Draw(L); fp = F("Montserrat[wght].ttf", 56, "Black")
    d.rounded_rectangle([330, 150, 750, 250], radius=24, fill=(255, 214, 0), outline=(0, 0, 0), width=7)
    d.text((540, 200), "⏰ 3:00 AM".replace("⏰ ", ""), font=fp, fill=(0, 0, 0), anchor="mm")
    shadowed(im, L, (8, 10), 0, 255)
    # onomatopeya
    L = layer(); d = ImageDraw.Draw(L)
    d.text((540, 1250), "¡PUM!", font=F("Montserrat[wght].ttf", 190, "Black"), fill=(255, 214, 0), anchor="mm", stroke_width=16, stroke_fill=(0, 0, 0))
    shadowed(im, L.rotate(-6, resample=Image.BICUBIC, center=(540, 1250)), (10, 14), 0, 255)
    return im

# B) CÓMIC -------------------------------------------------------------
def burst(d, cx, cy, r1, r2, n, fill, outline):
    pts = []
    for i in range(n * 2):
        a = i * math.pi / n; r = r1 if i % 2 == 0 else r2
        pts.append((cx + math.cos(a) * r * 1.25, cy + math.sin(a) * r))
    d.polygon(pts, fill=fill); d.line(pts + [pts[0]], fill=outline, width=9, joint="curve")

def estilo_b():
    im = BG.copy()
    L = layer(); d = ImageDraw.Draw(L)
    f = F("Bangers-Regular.ttf", 120); fk = F("Bangers-Regular.ttf", 138)
    caption_row(d, WORDS[:2], 1550, f, fk, (255, 255, 255), (255, 70, 90), 12, (20, 10, 40), gap=26)
    caption_row(d, WORDS[2:], 1690, f, fk, (255, 255, 255), (255, 70, 90), 12, (20, 10, 40), gap=26)
    shadowed(im, L, (8, 10), 0, 255)
    L = layer(); d = ImageDraw.Draw(L); fb = F("Bangers-Regular.ttf", 76)
    d.ellipse([140, 470, 940, 760], fill=(255, 250, 230), outline=(20, 10, 40), width=9)
    d.polygon([(470, 740), (580, 740), (520, 840)], fill=(255, 250, 230)); d.line([(470, 744), (520, 840), (580, 744)], fill=(20, 10, 40), width=9)
    d.text((540, 580), "¡HOY PUNTUAMOS", font=fb, fill=(20, 10, 40), anchor="mm"); d.text((540, 660), "A LOS HUMANOS!", font=fb, fill=(220, 40, 60), anchor="mm")
    im.alpha_composite(L)
    L = layer(); d = ImageDraw.Draw(L); fp = F("Bangers-Regular.ttf", 72)
    d.polygon([(300, 150), (790, 130), (770, 250), (320, 262)], fill=(70, 200, 255), outline=(20, 10, 40)); d.line([(300, 150), (790, 130), (770, 250), (320, 262), (300, 150)], fill=(20, 10, 40), width=8)
    d.text((545, 198), "3:00 AM", font=fp, fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(20, 10, 40))
    shadowed(im, L, (8, 10), 0, 255)
    L = layer(); d = ImageDraw.Draw(L)
    burst(d, 540, 1250, 230, 150, 12, (255, 214, 0), (20, 10, 40))
    d.text((540, 1250), "¡PUM!", font=F("Bangers-Regular.ttf", 170), fill=(255, 70, 90), anchor="mm", stroke_width=10, stroke_fill=(20, 10, 40))
    shadowed(im, L.rotate(-8, resample=Image.BICUBIC, center=(540, 1250)), (10, 12), 0, 255)
    return im

# C) PASTILLAS ---------------------------------------------------------
def pill_row(d, words, y, f, fk, gap=14):
    widths = [(fk if k else f).getlength(w) + 44 for w, k in words]
    x = 540 - (sum(widths) + gap * (len(words) - 1)) / 2
    for (w, k), wd in zip(words, widths):
        d.rounded_rectangle([x, y - 58, x + wd, y + 58], radius=30, fill=(255, 92, 120) if k else (255, 255, 255))
        d.text((x + wd / 2, y + 4), w, font=fk if k else f, fill=(255, 255, 255) if k else (30, 24, 50), anchor="mm")
        x += wd + gap

def estilo_c():
    im = BG.copy()
    L = layer(); d = ImageDraw.Draw(L)
    f = F("Baloo2[wght].ttf", 82, "ExtraBold")
    pill_row(d, [("Hoy", 0), ("puntuamos", 1)], 1560, f, f)
    pill_row(d, [("a", 0), ("los", 0), ("humanos", 1)], 1690, f, f)
    shadowed(im, L, (0, 12), 14, 170)
    L = layer(); d = ImageDraw.Draw(L); fb = F("Baloo2[wght].ttf", 64, "ExtraBold")
    d.rounded_rectangle([160, 510, 920, 720], radius=60, fill=(255, 255, 255))
    d.polygon([(480, 715), (570, 715), (505, 800)], fill=(255, 255, 255))
    d.text((540, 580), "¡Hoy puntuamos", font=fb, fill=(40, 32, 70), anchor="mm"); d.text((540, 655), "a los humanos!", font=fb, fill=(255, 92, 120), anchor="mm")
    shadowed(im, L, (0, 16), 18, 160)
    L = layer(); d = ImageDraw.Draw(L); fp = F("Baloo2[wght].ttf", 56, "ExtraBold")
    d.rounded_rectangle([340, 150, 740, 248], radius=49, fill=(30, 24, 60, 235))
    d.ellipse([368, 176, 414, 222], fill=(255, 92, 120)); d.text((570, 202), "3:00 AM", font=fp, fill=(255, 255, 255), anchor="mm")
    shadowed(im, L, (0, 10), 14, 140)
    L = layer(); d = ImageDraw.Draw(L)
    d.rounded_rectangle([300, 1160, 780, 1340], radius=90, fill=(255, 92, 120))
    d.text((540, 1256), "¡PUM!", font=F("Baloo2[wght].ttf", 150, "ExtraBold"), fill=(255, 255, 255), anchor="mm")
    shadowed(im, L.rotate(-7, resample=Image.BICUBIC, center=(540, 1250)), (0, 14), 18, 170)
    return im

# D) CINE --------------------------------------------------------------
def estilo_d():
    im = BG.copy()
    band = layer(); d = ImageDraw.Draw(band)
    for i in range(60):
        y = 1460 + i * 7; d.rectangle([0, y, 1080, y + 7], fill=(0, 0, 0, int(min(200, i * 6))))
    im.alpha_composite(band)
    L = layer(); d = ImageDraw.Draw(L)
    f = F("Poppins-ExtraBold.ttf", 72); fk = F("Poppins-Black.ttf", 76)
    caption_row(d, [("Hoy", 0), ("puntuamos", 1)], 1600, f, fk, (255, 255, 255), (255, 200, 90), 0, (0, 0, 0), upper=False)
    caption_row(d, [("a", 0), ("los", 0), ("humanos", 1)], 1700, f, fk, (255, 255, 255), (255, 200, 90), 0, (0, 0, 0), upper=False)
    gl = Image.new("RGBA", L.size, (255, 190, 80, 0)); gl.putalpha(L.getchannel("A").point(lambda v: v // 2)); im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(14))); im.alpha_composite(L)
    L = layer(); d = ImageDraw.Draw(L); fb = F("Poppins-ExtraBold.ttf", 56)
    d.rounded_rectangle([170, 520, 910, 710], radius=26, fill=(14, 12, 28, 210), outline=(255, 200, 90), width=3)
    d.text((540, 585), "«¡Hoy puntuamos", font=fb, fill=(255, 255, 255), anchor="mm"); d.text((540, 650), "a los humanos!»", font=fb, fill=(255, 200, 90), anchor="mm")
    im.alpha_composite(L)
    L = layer(); d = ImageDraw.Draw(L); fp = F("Poppins-ExtraBold.ttf", 46)
    d.text((540, 200), "3 : 0 0   A M", font=fp, fill=(255, 255, 255), anchor="mm"); d.line([(380, 245), (700, 245)], fill=(255, 200, 90), width=4)
    im.alpha_composite(L)
    L = layer(); d = ImageDraw.Draw(L)
    d.text((540, 1250), "PUM", font=F("Poppins-Black.ttf", 170), fill=(255, 255, 255, 235), anchor="mm")
    gl = Image.new("RGBA", L.size, (255, 200, 90, 0)); gl.putalpha(L.getchannel("A")); im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(24))); im.alpha_composite(L)
    return im

if __name__ == "__main__":
    labels = ["A · VIRAL", "B · CÓMIC", "C · PASTILLAS", "D · CINE"]
    ims = [estilo_a(), estilo_b(), estilo_c(), estilo_d()]
    M = Image.new("RGB", (540 * 4 + 60, 1010), (24, 20, 34)); dm = ImageDraw.Draw(M)
    for i, (im, lb) in enumerate(zip(ims, labels)):
        M.paste(im.convert("RGB").resize((540, 960), Image.LANCZOS), (i * 560 + 10, 46))
        dm.text((i * 560 + 280, 24), lb, font=F("Montserrat[wght].ttf", 34, "Black"), fill=(255, 214, 0), anchor="mm")
        im.convert("RGB").save(f"/home/claude/out/estilo_{'abcd'[i]}.jpg", quality=90)
    M.save("/home/claude/out/estilos_texto.jpg", quality=90)
