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
import toon, cuerpos, caras, generador, animaciones as an, ropa, props, efectos, criaturas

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
elif mode == "ropa":
    S = scene(1920, 1400); P = ortho(S, 0, 1.25, 10.4, 1920, 1400); items = []
    trajes = list(ropa.TRAJES); gorros = {"casual": "gorra", "buzo": "lana", "campera": "sombrero"}
    for i, tr in enumerate(trajes[:18]):
        x, z = -4.5 + (i % 9) * 1.12, 2.45 - (i // 9) * 2.75
        R = cuerpos.build_human(f"_r{i}", ["adulto", "flaco", "robusto", "adolescente"][i % 4], list(caras.PIEL)[i % 6],
                                (["corto", "largo", "rapado", "colita"][i % 4], list(caras.PELO)[i % 5]), loc=(x, 0, z - 1.25))
        ropa.vestir(R, tr, gorro=gorros.get(tr))
        R["base"]["yaw"] = math.radians(-18); an.pose(R, "idle", 0.4 * i, blink=False)
        items.append((P(x, z - 1.32), tr))
    toon.render_still(S, out); label(out, items, 24)
elif mode == "props":
    S = scene(1920, 1080); P = ortho(S, 0, 0.9, 8.4, 1920, 1080); items = []
    small = [("celular", 3.2), ("llaves", 3.2), ("billete", 3.0), ("moneda", 3.5), ("pizza", 2.6), ("hamburguesa", 2.4), ("manzana", 2.8), ("vaso", 2.6), ("botella", 2.0)]
    for i, (n, sc) in enumerate(small):
        x = -3.6 + i * 0.9; o = getattr(props, n)(f"_{i}"); o.location = (x, 0, 2.3); o.scale = (sc,) * 3
        if n in ("billete", "pizza"): o.rotation_euler = (math.radians(70), 0, 0)
        o.rotation_euler.z += math.radians(-20); items.append((P(x, 1.85), n))
    big = [("maletin", 1.3), ("caja", 1.0), ("cartel", 0.8), ("silla", 0.9), ("mesa", 0.7), ("sillon", 0.65), ("puerta", 0.55), ("auto", 0.38)]
    for i, (n, sc) in enumerate(big):
        x = -3.5 + i * 1.0; o = getattr(props, n)(f"_b{i}"); o.location = (x, 0, -0.9); o.scale = (sc,) * 3
        o.rotation_euler = (math.radians(12), 0, math.radians(-25)); items.append((P(x, -1.05), n))
    toon.render_still(S, out); label(out, items, 24)
elif mode == "efectos":
    f0 = int(sys.argv[3]) if len(sys.argv) > 3 else 1; f1 = int(sys.argv[4]) if len(sys.argv) > 4 else 60
    S = scene(1920, 1080); P = ortho(S, 0, 0.9, 10.4, 1920, 1080); os.makedirs(out, exist_ok=True)
    R = generador.personaje(7, loc=(-3.9, 0, -0.7)); R["base"]["yaw"] = math.radians(-18)
    ph = props.celular("_fx"); props.en_mano(R, ph, 1, rot=(math.radians(-60), 0, 0), off=(0, -0.06, 0.02)); ph.scale = (1.4,) * 3
    fx = [("poof", efectos.poof((-2.4, -0.5, 0.3), "_a", size=0.7), -2.4), ("brillo", efectos.brillo((-1.1, -0.5, 1.0), "_b", size=0.5), -1.1),
          ("impacto", efectos.impacto((0.2, -0.5, 1.0), "_c", size=0.8), 0.2), ("humo", efectos.humo((1.5, -0.5, 0.2), "_d"), 1.5),
          ("lluvia", efectos.lluvia((2.8, 0.0, 1.0), "_e", w=1.0, h=2.6, n=25), 2.8), ("confeti", efectos.confeti((4.1, 0.0, 1.0), "_f", w=1.0, h=2.6, n=25), 4.1)]
    sg = efectos.signo((-3.7, -0.6, 1.75), "!?", "_g", size=1.0)
    items = [(P(-3.9, -0.95), "celular+signo")] + [(P(x, -0.95), n) for n, _, x in fx]
    for f in range(f0, f1 + 1):
        t = (f - 1) / 30
        an.pose(R, "idle", t); an.arm(R, 1, -25, 5, -75)
        caras.set_expr(R["face"], caras.expr("sorpresa"))
        sg(t % 2.0)
        for n, up, _ in fx: up(((t + 0.2) % 1.0) if n in ("poof", "impacto") else t)
        p = f"{out}/f_{f:04d}.png"; toon.render_still(S, p); label(p, items, 26)
elif mode in ("criaturas", "criaturas_anim"):
    anim = mode == "criaturas_anim"
    f0 = int(sys.argv[3]) if len(sys.argv) > 3 else 1; f1 = int(sys.argv[4]) if len(sys.argv) > 4 else 90
    W0, H0 = (960, 540) if anim else (1920, 1080)
    S = scene(W0, H0); P = ortho(S, 0, 0.95, 9.2, W0, H0); Rs = []; items = []
    lista = [("gato", criaturas.gato, "caminar"), ("gato naranja", lambda t, loc: criaturas.gato(t, (250, 240, 235), False, loc), "saltar"),
             ("perro", criaturas.perro, "correr"), ("paloma", criaturas.paloma, "saltar"), ("robot", criaturas.robot, "bailar"),
             ("monstruo", criaturas.monstruo, "reir"), ("angel", criaturas.angel, "idle"), ("diablito", criaturas.diablito, "asustarse")]
    lista[1] = ("gata blanca", lista[1][1], "saltar")
    for i, (n, fn, a) in enumerate(lista):
        x = -3.85 + i * 1.1
        R = fn(f"_k{i}", loc=(x, 0, -0.2)); R["base"]["yaw"] = math.radians(-35 if R["d"].get("quad") else -18)
        Rs.append((R, a)); items.append((P(x, -0.3), n if not anim else f"{n}: {a}"))
    if not anim:
        for R, a in Rs: an.pose(R, "idle", 0.5, blink=False)
        toon.render_still(S, out); label(out, items, 26)
    else:
        os.makedirs(out, exist_ok=True)
        for f in range(f0, f1 + 1):
            t = (f - 1) / 30
            for R, a in Rs: an.pose(R, a, t)
            p = f"{out}/f_{f:04d}.png"; toon.render_still(S, p); label(p, items, 13)
