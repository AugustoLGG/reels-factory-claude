# Caras modulares: ojos, cejas, boca, nariz, cachetes, lágrimas + pelo, barba y anteojos.
# Todo se arma en coordenadas de una cabeza base de radio 0.4 y se escala al cuerpo.
import math
from toon import toon, flat, sphere, empty, polyline, set_poly, capsule
import bpy

PIEL = {"clara": (255, 224, 196), "durazno": (255, 206, 168), "trigo": (236, 180, 140),
        "canela": (198, 134, 94), "morena": (150, 96, 62), "oscura": (108, 68, 44)}
PELO = {"negro": (40, 32, 36), "castano": (74, 46, 38), "rubio": (240, 200, 110), "colorado": (200, 90, 50),
        "gris": (170, 170, 175), "blanco": (240, 240, 240), "azul": (70, 110, 220), "rosa": (240, 130, 180)}
PEINADOS = ["corto", "pelado", "largo", "colita", "parado", "rulos", "rapado"]

# Expresiones: eo=apertura ojo, es=tamaño ojo, ps=pupila, px/pz=mirada, bh=altura cejas, ba=ángulo (+ = triste/preocupado,
# - = enojado), bd=ceja izquierda extra (duda), sm=sonrisa (-1..1), mo=boca abierta, mx=boca corrida, cl=ojos cerrados,
# tear=lágrimas, sweat=gota de sudor, blush=cachetes
BASE = dict(eo=1, es=1, ps=1, px=0, pz=0, bh=0, ba=0, bd=0, sm=0.25, mo=0, mx=0, cl=0, tear=0, sweat=0, blush=1, oj=0)
EXPR = {
    "neutral":  {},
    "feliz":    dict(eo=0.85, bh=0.015, sm=0.9, blush=1.3),
    "risa":     dict(cl=1, bh=0.03, sm=1, mo=0.9, blush=1.5),
    "triste":   dict(eo=0.85, ba=1, sm=-0.7, pz=-0.02, blush=0.6),
    "llanto":   dict(eo=0.7, ba=1.2, sm=-0.9, mo=0.45, tear=1, pz=-0.02),
    "enojo":    dict(eo=0.75, ba=-1.2, bh=-0.02, sm=-0.6, blush=1.6, ps=0.9),
    "sorpresa": dict(eo=1.25, es=1.1, ps=0.6, bh=0.03, mo=0.8, sm=0),
    "miedo":    dict(eo=1.3, es=1.1, ps=0.45, bh=0.025, ba=0.9, mo=0.55, sm=-0.4, sweat=1, blush=0.3),
    "duda":     dict(eo=0.85, bd=0.04, sm=-0.15, mx=0.05, px=0.02, pz=0.02),
    "asco":     dict(eo=0.5, ba=-0.6, bh=-0.01, sm=-0.8, mx=-0.04, blush=0.4),
    "sospecha": dict(eo=0.45, bh=-0.025, sm=-0.1, px=0.03, mx=0.03),
    "cansado":  dict(eo=0.42, bh=-0.015, ba=0.45, sm=-0.25, pz=-0.015, oj=1, blush=0.3),
    "sonrisa_falsa": dict(eo=0.95, ba=0.9, bh=0.02, sm=1, sweat=1, blush=0.3, ps=0.8),
}

def expr(name_a, name_b=None, w=0.0):
    a = {**BASE, **EXPR[name_a]}
    if not name_b: return a
    b = {**BASE, **EXPR[name_b]}
    return {k: a[k] + (b[k] - a[k]) * w for k in a}

HX, HY, HZ = 0.4, 0.37, 0.37   # semiejes de la cabeza base

def on_head(x, z, lift=0.006):
    v = 1 - (x / HX) ** 2 - (z / HZ) ** 2
    return -HY * math.sqrt(max(v, 0.02)) - lift

def build_face(parent, skin, hair_rgb, scale=1.0, tag=""):
    F = empty("cara" + tag, (0, 0, 0), parent); F.scale = (scale,) * 3
    mSkin = toon("piel", skin, 0.72)
    mHair = toon("pelo", hair_rgb, 0.55)
    mW = toon("ojo", (255, 255, 255), 0.85, False); mK = flat("pupila", (20, 14, 20))
    ink = flat("tinta", (30, 18, 26)); mM = toon("boca", (120, 34, 52), 0.7, False)
    f = dict(root=F, eyes=[], brows=[], closed=[], tears=[])
    for sx in (-1, 1):
        ep = empty(f"ojo_piv{sx}{tag}", (0.14 * sx, -0.30, 0.0), F)
        ball = sphere(f"ojo{sx}{tag}", (0, 0, 0), (0.085, 0.04, 0.105), mW, ep, 0.014)
        pp = empty(f"pup{sx}{tag}", (0, -0.035, 0), ep)
        sphere(f"pupila{sx}{tag}", (0, 0, 0), (0.05, 0.02, 0.062), mK, pp, 0.006, 16)
        sphere(f"brillo{sx}{tag}", (0.018 * sx, -0.015, 0.025), (0.016, 0.01, 0.016), flat("brillo", (255, 255, 255), 1.2), pp, 0, 12)
        f["eyes"].append((ep, pp, ball, sx))
        f["brows"].append((polyline(f"ceja{sx}{tag}", [(0, 0, 0)] * 6, mHair, 0.02, F), sx))
        f["closed"].append((polyline(f"ojo_cerrado{sx}{tag}", [(0, 0, 0)] * 7, ink, 0.012, F), sx))
        f["tears"].append(sphere(f"lagrima{sx}{tag}", (0.17 * sx, -0.3, -0.14), (0.03, 0.02, 0.05), toon("lagrima", (120, 190, 255), 0.85), F, 0.008, 16))
        f.setdefault("cheeks", []).append(sphere(f"cachete{sx}{tag}", (0.24 * sx, -0.27, -0.12), (0.05, 0.02, 0.03), flat("cachete", (255, 150, 140)), F, 0, 12))
    from toon import sin_lineas
    sin_lineas(sphere("nariz" + tag, (0, -0.36, -0.08), (0.042, 0.036, 0.036), mSkin, F, 0.012, 16))   # solo contorno de casco: sin puntitos
    f["ojeras"] = [sphere(f"ojera{sx}{tag}", (0.14 * sx, on_head(0.14 * sx, -0.1, 0.002), -0.1), (0.075, 0.012, 0.022), flat("ojera", (150, 100, 150)), F, 0, 16) for sx in (-1, 1)]
    f["mouth"] = polyline("boca" + tag, [(0, 0, 0)] * 9, ink, 0.013, F)
    f["open"] = sphere("boca_abierta" + tag, (0, -0.33, -0.2), (0.065, 0.02, 0.032), mM, F, 0.012, 16)
    f["sweat"] = sphere("sudor" + tag, (0.34, -0.2, 0.06), (0.035, 0.02, 0.055), toon("lagrima", (120, 190, 255), 0.85), F, 0.008, 16)
    for sx in (-1, 1):
        sphere(f"oreja{sx}{tag}", (0.39 * sx, 0.02, -0.02), (0.06, 0.05, 0.08), mSkin, F)
    set_expr(f, expr("neutral"))
    return f

def set_expr(f, e):
    for ep, pp, ball, sx in f["eyes"]:
        ep.scale = (e["es"], 1, max(0.05, e["es"] * e["eo"]))
        pp.scale = (e["ps"] / e["es"], 1, e["ps"] / max(0.05, e["es"] * e["eo"]) * e["eo"])
        pp.location = (e["px"], -0.035, e["pz"] / max(0.3, e["eo"]))
        for o in [ball] + list(pp.children): o.hide_render = e["cl"] > 0.5
    for o, sx in f["brows"]:
        cx, z0 = 0.14 * sx, 0.165 + e["bh"] + (e["bd"] if sx < 0 else 0) + 0.04 * (e["eo"] - 1)
        pts = []
        for i in range(6):
            u = -1 + 2 * i / 5                       # -1 = exterior ... +1 = interior
            x = cx - sx * 0.075 * u
            z = z0 + 0.012 * (1 - u * u) + 0.035 * e["ba"] * u * 0.5 + 0.0 * u
            pts.append((x, on_head(x, z, 0.012), z))
        set_poly(o, pts)
    for o, sx in f["closed"]:
        o.hide_render = e["cl"] <= 0.5
        pts = []
        for i in range(7):
            u = -1 + 2 * i / 6; x = 0.14 * sx + 0.08 * u; z = 0.03 * (1 - u * u) - 0.01
            pts.append((x, on_head(x, z, 0.014), z))
        set_poly(o, pts)
    w = 0.075 * (1 + 0.25 * abs(e["sm"]))
    pts = []
    for i in range(9):
        u = -1 + 2 * i / 8; x = e["mx"] + w * u; z = -0.2 + 0.045 * e["sm"] * (u * u - 0.35)
        pts.append((x, on_head(x, z, 0.008), z))
    set_poly(f["mouth"], pts)
    f["mouth"].hide_render = e["mo"] > 0.1
    f["open"].hide_render = e["mo"] <= 0.1
    f["open"].location = (e["mx"], on_head(e["mx"], -0.21), -0.21 - 0.02 * e["mo"])
    f["open"].scale = (0.05 + 0.05 * e["mo"] + 0.02 * max(0, e["sm"]), 0.02, 0.015 + 0.06 * e["mo"])
    for t in f["tears"]: t.hide_render = e["tear"] < 0.5
    f["sweat"].hide_render = e["sweat"] < 0.5
    for o in f.get("ojeras", []): o.hide_render = e.get("oj", 0) < 0.5
    for ch in f["cheeks"]: ch.scale = (0.05 * e["blush"], 0.02, 0.03 * e["blush"])

# ---------------- pelo, barba, anteojos ----------------
def build_hair(F, style, rgb, tag=""):
    m = toon("pelo", rgb, 0.55); o = []
    cap = lambda sz=0.28, y=0.06: o.append(sphere("pelo" + tag, (0, y, 0.13), (0.42, 0.37, sz), m, F))
    if style in ("corto", "colita", "largo"):
        cap()
        for i, (x, z, s) in enumerate(((-0.18, 0.32, 0.12), (0.0, 0.36, 0.14), (0.17, 0.31, 0.11), (-0.31, 0.17, 0.1), (0.31, 0.17, 0.1))):
            o.append(sphere(f"mechon{i}{tag}", (x, -0.05, z), (s, s * 0.9, s * 0.8), m, F, 0.012, 24))
    if style == "largo":
        o.append(sphere("melena" + tag, (0, 0.14, -0.12), (0.44, 0.3, 0.42), m, F))
        for sx in (-1, 1): o.append(sphere(f"lateral{sx}{tag}", (0.33 * sx, -0.04, -0.12), (0.11, 0.14, 0.3), m, F))
    if style == "colita":
        o.append(sphere("rodete" + tag, (0, 0.36, 0.24), (0.13, 0.12, 0.13), m, F))
    if style == "pelado":
        for sx in (-1, 1): o.append(sphere(f"costado{sx}{tag}", (0.35 * sx, 0.1, 0.02), (0.08, 0.17, 0.12), m, F))
    if style == "rapado":
        cap(0.24, 0.07)
    if style == "parado":
        cap(0.24)
        for i, (x, z, rx, ry) in enumerate(((-0.2, 0.33, 0, 25), (-0.07, 0.38, -10, 8), (0.07, 0.38, -10, -8), (0.2, 0.33, 0, -25), (0, 0.3, 30, 0))):
            bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.09, depth=0.22)
            c = bpy.context.object; c.name = f"punta{i}{tag}"; c.parent = F; c.location = (x, 0.02, z)
            c.rotation_euler = (math.radians(rx), math.radians(ry), 0)
            from toon import finish; finish(c, m, 0.012, 1); o.append(c)
    if style == "rulos":
        k = 0
        for ring, (z, r, n) in enumerate(((0.33, 0.12, 4), (0.24, 0.27, 9), (0.1, 0.38, 12))):
            for i in range(n):
                a = 2 * math.pi * i / n + ring * 0.3; y = math.sin(a) * r * 0.95
                if y < -0.2 and z < 0.2: continue
                o.append(sphere(f"rulo{k}{tag}", (math.cos(a) * r, y + 0.03, z), (0.1, 0.1, 0.1), m, F, 0.01, 16)); k += 1
    return o

def build_beard(F, kind, rgb, tag=""):
    m = toon("pelo", rgb, 0.55)
    if kind == "barba":
        sphere("barba" + tag, (0, -0.1, -0.27), (0.34, 0.27, 0.15), m, F)
    if kind in ("barba", "bigote"):
        for sx in (-1, 1):
            b = sphere(f"bigote{sx}{tag}", (0.05 * sx, -0.355, -0.15), (0.06, 0.025, 0.022), m, F, 0.008, 16)
            b.rotation_euler = (0, math.radians(-15 * sx), 0)

def build_glasses(F, rgb=(30, 26, 34), tag=""):
    m = flat("marco_anteojos", rgb)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.105, minor_radius=0.012, major_segments=40, minor_segments=8)
        t = bpy.context.object; t.name = f"lente{sx}{tag}"; t.parent = F
        t.location = (0.14 * sx, -0.37, 0.0); t.rotation_euler = (math.radians(90), 0, 0); t.data.materials.append(m)
    sphere("puente" + tag, (0, -0.375, 0.01), (0.04, 0.012, 0.012), m, F, 0, 12)
