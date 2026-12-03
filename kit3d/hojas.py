# Hojas de prueba (mosaicos) para el catálogo.
# Uso: python3 -I kit3d/hojas.py MODO SALIDA [args]
#   cuerpos  out.png            -> los 6 cuerpos base
#   caras    out.png            -> las 11 expresiones (una cara por celda)
#   elenco   out.png [desde]    -> 12 personajes del generador
#   anim     dir/ [f0 f1]       -> los 11 movimientos a la vez (cuadros PNG, 30 fps)
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from PIL import Image, ImageDraw, ImageFont
import toon, cuerpos, caras, generador, animaciones as an

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "Poppins-Black.ttf")
BG = (252, 238, 222)

def ortho(S, cx, cz, width, w, h):
    cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; cam.ortho_scale = width
    co = bpy.data.objects.new("cam", cam); S.collection.objects.link(co); S.camera = co
    co.location = (cx, -20, cz); co.rotation_euler = (math.radians(90), 0, 0)
    S.render.resolution_x, S.render.resolution_y = w, h
    return lambda x, z: (int((x - cx) / width * w + w / 2), int(h / 2 - (z - cz) / width * w))

def label(path, items, size=34):
    im = Image.open(path).convert("RGB"); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, size)
    for (px, py), txt in items:
        tw = d.textlength(txt, font=f); d.text((px - tw / 2, py), txt, font=f, fill=(255, 255, 255), stroke_width=4, stroke_fill=(30, 20, 30))
    im.save(path)

def scene(w, h):
    S = toon.reset(); toon.setup_render(S, w, h, samples=4, line_px=2.6); toon.daylight(S, BG); return S

mode, out = sys.argv[1], sys.argv[2]
if mode == "cuerpos":
    S = scene(1920, 1080); tipos = list(cuerpos.TIPOS); P = ortho(S, 0, 1.25, 9.6, 1920, 1080); items = []
    for i, t in enumerate(tipos):
        x = -4.0 + i * 1.6
        R = cuerpos.build_human(f"_{t}", t, list(caras.PIEL)[i], (caras.PEINADOS[i], list(caras.PELO)[i]), loc=(x, 0, 0))
        R["base"]["yaw"] = math.radians(-18); an.pose(R, "idle", 0.3, blink=False)
        items.append((P(x, -0.05), t))
    toon.render_still(S, out); label(out, items)
elif mode == "caras":
    S = scene(400, 400); R = cuerpos.build_human("_c", "nino")
    cam = bpy.data.cameras.new("cam"); cam.lens = 85; co = bpy.data.objects.new("cam", cam); S.collection.objects.link(co); S.camera = co
    co.location = (0.55, -4.2, 1.35); tgt = toon.empty("t", (0, 0, 1.22)); tc = co.constraints.new("TRACK_TO"); tc.target = tgt
    an.pose(R, "idle", 0.0, blink=False); tiles = []
    for name in caras.EXPR:
        caras.set_expr(R["face"], caras.expr(name)); p = f"/tmp/cara_{name}.png"; toon.render_still(S, p)
        label(p, [((200, 340), name)], 30); tiles.append(Image.open(p).convert("RGB"))
    M = Image.new("RGB", (400 * 4, 400 * 3), BG)
    for i, t in enumerate(tiles): M.paste(t, ((i % 4) * 400, (i // 4) * 400))
    M.save(out)
elif mode == "elenco":
    start = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    S = scene(1920, 1400); P = ortho(S, 0, 1.25, 9.6, 1920, 1400); items = []
    for i in range(12):
        x, z = -4.0 + (i % 6) * 1.6, 2.5 - (i // 6) * 2.75
        R = generador.personaje(start + i, loc=(x, 0, z - 1.25 + 0.0))
        R["base"]["yaw"] = math.radians(-18); an.pose(R, "idle", 0.2 * i, blink=False)
        items.append((P(x, z - 1.32), f"#{start + i}"))
    toon.render_still(S, out); label(out, items, 30)
elif mode == "anim":
    f0 = int(sys.argv[3]) if len(sys.argv) > 3 else 1; f1 = int(sys.argv[4]) if len(sys.argv) > 4 else 90
    S = scene(1920, 1080); P = ortho(S, 0, 0.8, 10.4, 1920, 1080); Rs = []; items = []
    os.makedirs(out, exist_ok=True)
    for i, a in enumerate(an.ANIMS):
        x, z = -4.3 + (i % 6) * 1.72, 2.45 - (i // 6) * 2.75
        R = generador.personaje(100 + i, loc=(x, 0, z - 1.55)); R["base"]["yaw"] = math.radians(-18)
        Rs.append((R, a)); items.append((P(x, z - 1.62), a))
    for f in range(f0, f1 + 1):
        t = (f - 1) / 30
        for R, a in Rs: an.pose(R, a, t)
        p = f"{out}/f_{f:04d}.png"; toon.render_still(S, p); label(p, items, 26)
