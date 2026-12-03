# Ropa por capas sobre el rig común: trajes (arriba/abajo/extras), estampados, mangas/pantalón cortos, gorros y calzado.
# Uso: ropa.vestir(R, "buzo", arriba=(r,g,b), gorro="gorra", estampado="rayas")
import math, bpy
from toon import toon, flat, pattern, sphere, capsule, box, empty, finish

def _o(R, base, sx=None):
    return bpy.data.objects.get(f"{base}{'' if sx is None else sx}{R['tag']}")

def _paint(o, m):
    if o is not None: o.data.materials[0] = m

def _cone(name, parent, loc, r1, r2, depth, m, outline=0.016):
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r1, radius2=r2, depth=depth)
    o = bpy.context.object; o.name = name; o.parent = parent; o.location = loc
    return finish(o, m, outline, 0)

def _cyl(name, parent, loc, r, depth, m, outline=0.014):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r, depth=depth)
    o = bpy.context.object; o.name = name; o.parent = parent; o.location = loc
    b = o.modifiers.new("bv", "BEVEL"); b.width = min(r, depth) * 0.2; b.segments = 3
    return finish(o, m, outline, 0)

def _solapas(R, col):
    d = R["d"]; tw, td, th = d["tw"], d["td"], d["th"]
    for sx in (-1, 1):
        o = sphere(f"solapa{sx}{R['tag']}", (tw * 0.17 * sx, -td * 1.06, th * 1.38), (0.06, 0.02, th * 0.32), toon("solapa", col, 0.7), R["body"], 0.008)
        o.rotation_euler = (0, math.radians(-22 * sx), 0)

def _estrella(name, parent, loc, r, col, n=5):
    v = [(0, 0, 0)]
    for i in range(2 * n):
        rr = r if i % 2 == 0 else r * 0.45; a = math.pi / 2 + math.pi * i / n
        v.append((math.cos(a) * rr, 0, math.sin(a) * rr))
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], [(0, 1 + k, 1 + (k + 1) % (2 * n)) for k in range(2 * n)])
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent; o.location = loc
    me.materials.append(flat(name, col, 1.1)); return o

def dk(c, k=0.75): return tuple(int(v * k) for v in c)

# Cada traje: colores por defecto (arriba, abajo) y extras.
TRAJES = {
    "casual":      dict(arriba=(92, 130, 210), abajo=(70, 90, 150)),
    "remera_short":dict(arriba=(250, 200, 80), abajo=(80, 120, 200), mangas="cortas", piernas="cortas"),
    "buzo":        dict(arriba=(235, 95, 90), abajo=(60, 60, 72), extras=["capucha", "bolsillo"]),
    "campera":     dict(arriba=(245, 245, 240), abajo=(50, 70, 120), extras=["campera"], campera=(120, 90, 70)),
    "camisa":      dict(arriba=(245, 245, 250), abajo=(60, 60, 72), extras=["cuello", "corbata", "botones"]),
    "traje":       dict(arriba=(245, 245, 250), abajo=(45, 45, 60), extras=["campera", "pechera", "corbata"], campera=(45, 45, 60)),
    "escolar":     dict(arriba=(245, 245, 250), abajo=(120, 120, 135), extras=["cuello", "corbata"], corbata=(40, 70, 150)),
    "vestido":     dict(arriba=(230, 120, 170), abajo=(230, 120, 170), extras=["falda"], piernas="piel"),
    "pijama":      dict(arriba=(120, 160, 230), abajo=(120, 160, 230), estampado="lunares", color2=(250, 245, 230)),
    "medico":      dict(arriba=(160, 220, 210), abajo=(160, 220, 210), extras=["bata", "cruz"]),
    "policia":     dict(arriba=(50, 70, 130), abajo=(40, 50, 90), extras=["placa", "cinto"], gorro="policia"),
    "preso":       dict(arriba=(255, 140, 50), abajo=(255, 140, 50), extras=["cinto"]),
    "cocinero":    dict(arriba=(250, 250, 250), abajo=(60, 60, 72), extras=["delantal", "botones"], gorro="cocinero"),
    "obrero":      dict(arriba=(250, 140, 40), abajo=(70, 90, 150), extras=["chaleco"], gorro="casco"),
    "deportivo":   dict(arriba=(60, 190, 120), abajo=(250, 250, 250), mangas="cortas", piernas="cortas", estampado="rayas_v", color2=(250, 250, 250)),
    "heroe":       dict(arriba=(70, 110, 220), abajo=(70, 110, 220), extras=["capa", "antifaz", "cinto"], capa=(220, 50, 60)),
    "cientifico":  dict(arriba=(120, 170, 220), abajo=(60, 60, 72), extras=["bata"], anteojos_lab=True),
}
GORROS = ["gorra", "lana", "sombrero", "cocinero", "policia", "casco"]

def vestir(R, traje="casual", arriba=None, abajo=None, gorro=None, estampado=None, color2=None, calzado=None,
           mangas=None, piernas=None, mochila=False):
    T = TRAJES[traje]; d = R["d"]; tag = R["tag"]
    up = arriba or T["arriba"]; lo = abajo or T["abajo"]
    est = estampado or T.get("estampado"); c2 = color2 or T.get("color2", (250, 250, 250))
    if est:
        kind = {"rayas_v": "rayas"}.get(est, est)
        mUp = pattern(f"arriba_{est}", up, c2, kind, 9.0 if kind != "lunares" else 7.0)
    else:
        mUp = toon("arriba", up, 0.75)
    mLo = pattern(f"abajo_{est}", lo, c2, "lunares", 7.0) if est == "lunares" else toon("abajo", lo, 0.75)
    skin = _o(R, "cabeza").data.materials[0]
    _paint(_o(R, "torso"), mUp)
    for sx in (-1, 1):
        for p in ("brazo", "codo_m", "antebrazo"): _paint(_o(R, p, sx), mUp)
        for p in ("muslo", "rodilla_m", "pierna"): _paint(_o(R, p, sx), mLo)
    _paint(_o(R, "cadera"), mLo)
    if (mangas or T.get("mangas")) == "cortas":
        for sx in (-1, 1): _paint(_o(R, "antebrazo", sx), skin); _paint(_o(R, "codo_m", sx), skin)
    pz = piernas or T.get("piernas")
    if pz in ("cortas", "piel"):
        for sx in (-1, 1):
            _paint(_o(R, "pierna", sx), skin); _paint(_o(R, "rodilla_m", sx), skin)
            if pz == "piel": _paint(_o(R, "muslo", sx), skin)
    if calzado:
        for sx in (-1, 1): _paint(_o(R, "pie", sx), toon("calzado", calzado, 0.7))
    body, hips = R["body"], R["hips"]; tw, td, th = d["tw"], d["td"], d["th"]
    for x in T.get("extras", []):
        if x == "capucha":
            sphere("capucha" + tag, (0, td * 0.85, th * 1.72), (tw * 0.7, td * 0.55, th * 0.3), toon("arriba", dk(up, 0.9), 0.75), body)
        elif x == "bolsillo":
            sphere("bolsillo" + tag, (0, -td * 0.93, th * 0.6), (tw * 0.55, 0.035, th * 0.2), toon("arriba", dk(up, 0.85), 0.75), body, 0.01)
        elif x == "campera":
            cc = T.get("campera", (120, 90, 70))
            sphere("campera" + tag, (0, 0.01, th * 0.97), (tw * 1.07, td * 1.06, th * 1.03), toon("campera", cc, 0.7), body)
            sphere("cierre" + tag, (0, -td * 1.04, th * 1.05), (0.012, 0.012, th * 0.72), toon("cierre", dk(cc, 0.55), 0.7), body, 0)
            if traje == "traje": _solapas(R, dk(cc, 0.8))
            for sx in (-1, 1):
                for p in ("brazo", "codo_m", "antebrazo"): _paint(_o(R, p, sx), toon("campera", cc, 0.7))
        elif x == "cuello":
            for sx in (-1, 1):
                o = sphere(f"cuello{sx}{tag}", (tw * 0.16 * sx, -td * 0.72, th * 1.72), (0.07, 0.03, 0.045), toon("cuello", (250, 250, 252), 0.8), body, 0.008)
                o.rotation_euler = (math.radians(-30), 0, math.radians(25 * sx))
        elif x == "pechera":
            sphere("pechera" + tag, (0, -td * 1.02, th * 1.42), (tw * 0.28, 0.05, th * 0.32), mUp, body, 0.008)
        elif x == "corbata":
            col = T.get("corbata", (200, 40, 60)); m = toon("corbata", col, 0.7); k = 1.12 if "campera" in T.get("extras", []) else 1.0
            sphere("nudo" + tag, (0, -td * 0.98 * k, th * 1.62), (0.035, 0.025, 0.03), m, body, 0.008)
            sphere("corbata" + tag, (0, -td * 1.05 * k, th * 1.2), (0.045, 0.02, th * 0.36), m, body, 0.008)
        elif x == "botones":
            for i, z in enumerate((1.4, 1.05, 0.7)):
                sphere(f"boton{i}{tag}", (0, -td * 1.0, th * z), (0.022, 0.012, 0.022), toon("boton", (230, 190, 80), 0.7), body, 0.004, 12)
        elif x == "falda":
            _cone("falda" + tag, hips, (0, 0, th * 0.05), tw * 1.3, tw * 0.85, th * 0.9, mLo)
        elif x == "bata":
            w = toon("bata", (250, 250, 252), 0.8)
            sphere("bata" + tag, (0, 0.01, th * 0.97), (tw * 1.07, td * 1.06, th * 1.03), w, body)
            sphere("cierre" + tag, (0, -td * 1.04, th * 1.05), (0.01, 0.012, th * 0.72), toon("cierre", (180, 180, 190), 0.7), body, 0)
            _solapas(R, (235, 235, 240))
            for sx in (-1, 1): box(f"bolsillo_b{sx}{tag}", (tw * 0.5 * sx, -td * 0.93, th * 1.25), (0.1, 0.02, 0.07), toon("bata_b", (235, 235, 240), 0.8), 0.006, 0.01, body)
            _cone("faldon" + tag, hips, (0, 0, -d["lt"] * 0.55), tw * 1.08, tw * 0.98, d["lt"] * 1.3, w)
            for sx in (-1, 1):
                for p in ("brazo", "codo_m", "antebrazo"): _paint(_o(R, p, sx), w)
        elif x == "cruz":
            m = flat("cruz", (220, 50, 60))
            box("cruz_v" + tag, (tw * 0.45, -td * 1.0, th * 1.35), (0.025, 0.02, 0.08), m, 0, 0, body)
            box("cruz_h" + tag, (tw * 0.45, -td * 1.0, th * 1.35), (0.08, 0.02, 0.025), m, 0, 0, body)
        elif x == "placa":
            sphere("placa" + tag, (tw * 0.45, -td * 0.98, th * 1.3), (0.045, 0.015, 0.05), toon("oro", (240, 200, 70), 0.7), body, 0.006, 16)
        elif x == "cinto":
            _cyl("cinto" + tag, hips, (0, 0, th * 0.42), tw * 0.9, 0.07, toon("cinto", (40, 32, 36), 0.7))
            box("hebilla" + tag, (0, -td * 0.92, th * 0.42), (0.08, 0.03, 0.06), toon("oro", (240, 200, 70), 0.7), 0.006, 0.01, hips)
        elif x == "delantal":
            box("delantal" + tag, (0, -td * 1.02, th * 0.55), (tw * 1.05, 0.03, th * 1.15), toon("delantal", (235, 235, 240), 0.8), 0.01, 0.03, body)
            sphere("panuelo" + tag, (0, -td * 0.55, th * 1.72), (tw * 0.45, td * 0.5, 0.05), toon("panuelo", (220, 50, 60), 0.7), body, 0.01)
        elif x == "chaleco":
            sphere("chaleco" + tag, (0, 0.01, th * 0.97), (tw * 1.06, td * 1.05, th * 1.0), toon("chaleco", (255, 220, 40), 0.75), body)
            for z in (0.7, 1.15):
                sphere(f"reflectivo{z}{tag}", (0, -td * 0.25, th * z), (tw * 1.075, td * 0.85, 0.035), flat("reflectivo", (230, 230, 235)), body, 0)
        elif x == "capa":
            m = toon("capa", T.get("capa", (220, 50, 60)), 0.7)
            o = box("capa" + tag, (0, td * 1.08, th * 0.75), (tw * 2.1, 0.03, th * 1.6 + d["lt"] * 1.2), m, 0.012, 0.01, body)
            o.rotation_euler = (math.radians(10), 0, 0)
            _estrella("emblema" + tag, body, (0, -td * 1.04, th * 1.2), 0.09, (255, 215, 60))
            for sx in (-1, 1):
                _paint(_o(R, "mano", sx), m); _paint(_o(R, "pie", sx), m)
        elif x == "antifaz":
            F = R["face"]["root"]
            sphere("antifaz" + tag, (0, -0.25, 0.02), (0.36, 0.1, 0.1), flat("antifaz", (30, 30, 40)), F, 0.008)
    g = gorro or T.get("gorro")
    if g: poner_gorro(R, g)
    if mochila:
        mm = toon("mochila", (60, 120, 90), 0.7)
        box("mochila" + tag, (0, td * 1.1, th * 1.0), (tw * 1.2, td * 0.7, th * 1.0), mm, 0.014, 0.06, body)
    return R

def poner_gorro(R, g, col=None):
    """Gorros en coordenadas de la cabeza base (radio 0.4)."""
    F = R["face"]["root"]; tag = R["tag"]
    for ch in F.children:                         # el pelo de arriba queda debajo del gorro
        if ch.name.startswith(("punta", "rulo", "mechon", "rodete")) and ch.location.z > 0.15: ch.hide_render = True
    if g == "gorra":
        m = toon("gorra", col or (220, 60, 60), 0.7)
        sphere("gorra" + tag, (0, 0.02, 0.15), (0.43, 0.41, 0.3), m, F)
        sphere("visera" + tag, (0, -0.36, 0.17), (0.26, 0.2, 0.03), m, F, 0.012)
    elif g == "lana":
        m = toon("lana", col or (90, 160, 220), 0.7)
        sphere("lana" + tag, (0, 0.02, 0.24), (0.44, 0.41, 0.33), m, F)
        _cyl("borde" + tag, F, (0, 0.02, 0.15), 0.44, 0.1, toon("lana2", dk(col or (90, 160, 220), 0.8), 0.7))
        sphere("pompon" + tag, (0, 0.02, 0.59), (0.1, 0.1, 0.1), toon("pompon", (250, 250, 250), 0.8), F)
    elif g == "sombrero":
        m = toon("sombrero", col or (140, 100, 70), 0.7)
        _cyl("ala" + tag, F, (0, 0.02, 0.2), 0.62, 0.03, m)
        _cyl("copa" + tag, F, (0, 0.02, 0.36), 0.33, 0.3, m)
        _cyl("cinta" + tag, F, (0, 0.02, 0.25), 0.335, 0.06, toon("cinta", (40, 30, 36), 0.7), 0.006)
    elif g == "cocinero":
        w = toon("gorro_coc", (252, 252, 252), 0.82)
        _cyl("gorro_coc" + tag, F, (0, 0.02, 0.33), 0.33, 0.28, w)
        sphere("puff" + tag, (0, 0.02, 0.56), (0.42, 0.42, 0.2), w, F)
    elif g == "policia":
        m = toon("gorra_pol", col or (40, 50, 90), 0.7)
        _cyl("gorra_pol" + tag, F, (0, 0.02, 0.24), 0.41, 0.16, m)
        sphere("plato" + tag, (0, 0.02, 0.35), (0.47, 0.47, 0.08), m, F)
        sphere("visera_pol" + tag, (0, -0.34, 0.19), (0.24, 0.17, 0.025), toon("negro", (30, 30, 36), 0.7), F, 0.01)
        sphere("escudo" + tag, (0, -0.4, 0.27), (0.05, 0.02, 0.05), toon("oro", (240, 200, 70), 0.7), F, 0.006, 16)
    elif g == "casco":
        m = toon("casco", col or (255, 210, 40), 0.72)
        sphere("casco" + tag, (0, 0.02, 0.16), (0.45, 0.43, 0.36), m, F)
        sphere("ala_casco" + tag, (0, -0.02, 0.1), (0.5, 0.5, 0.04), m, F, 0.012)
