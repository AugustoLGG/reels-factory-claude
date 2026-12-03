# Animales y criaturas con el MISMO rig que los humanos (root, hips, body, head, hombros+codos, caderas+rodillas),
# así todas las animaciones de animaciones.py y las expresiones de caras.py funcionan también acá.
#   gato(tag, color), perro(tag, color), paloma(tag), robot(tag), monstruo(tag, color), angel(tag), diablito(tag)
import math, bpy
from toon import toon, flat, pattern, sphere, capsule, box, empty, finish, polyline
import caras, cuerpos, ropa

def _hide(R, *names):
    for n in names:
        for sx in ("", -1, 1):
            o = bpy.data.objects.get(f"{n}{sx}{R['tag']}")
            if o is not None: o.hide_render = True

def _cone(name, parent, loc, r1, r2, depth, m, rot=(0, 0, 0), outline=0.012):
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r1, radius2=r2, depth=depth)
    o = bpy.context.object; o.name = name; o.parent = parent; o.location = loc; o.rotation_euler = rot
    return finish(o, m, outline, 0)

def _cola(R, parent, loc, segs, r, m, curva=25, base_rot=-40):
    """Cola de varios segmentos que se curva hacia arriba; R['tail'] es el pivote que se mueve."""
    T = empty("cola" + R["tag"], loc, parent); T.rotation_euler = (math.radians(base_rot), 0, 0); R["tail"] = T
    p = T
    for i, L in enumerate(segs):
        capsule(f"cola{i}{R['tag']}", (0, 0, L), L, r * (1 - 0.12 * i), m, p, 0.012).rotation_euler = (math.radians(180), 0, 0)
        nxt = empty(f"cola_j{i}{R['tag']}", (0, 0, L * 0.92), p); nxt.rotation_euler = (math.radians(-curva), 0, 0); p = nxt
    return p

# ---------------- cuadrúpedos ----------------
ESPECIES = {
    "gato":  dict(hr=0.30, tw=0.19, td=0.36, th=0.19, L=0.34, lr=0.055),
    "perro": dict(hr=0.31, tw=0.22, td=0.42, th=0.22, L=0.42, lr=0.07),
}

def cuadrupedo(tag, especie="gato", col=(240, 160, 80), col2=(255, 240, 220), rayas=False, loc=(0, 0, 0)):
    e = ESPECIES[especie]; lt = e["L"] / 2
    d = dict(hr=e["hr"], tw=e["tw"], td=e["td"], th=e["th"], L=e["L"], lr=e["lr"], A=e["L"], ar=e["lr"], hunch=0, lt=lt, ua=lt, quad=True)
    mFur = pattern(f"pelaje_{especie}", col, tuple(int(v * 0.75) for v in col), "rayas", 10.0) if rayas else toon("pelaje", col, 0.72)
    mFur2 = toon("pelaje2", col2, 0.75)
    R = dict(tag=tag, tipo=especie, d=d)
    R["root"] = root = empty("root" + tag, loc)
    hz = 2 * lt + 0.06
    R["hips"] = hips = empty("hips" + tag, (0, 0, hz), root)
    R["body"] = body = empty("body" + tag, (0, 0, 0), hips)
    sphere("torso" + tag, (0, 0, e["th"] * 0.35), (e["tw"], e["td"], e["th"]), mFur, body)
    sphere("panza" + tag, (0, -0.02, e["th"] * 0.05), (e["tw"] * 0.8, e["td"] * 0.8, e["th"] * 0.6), mFur2, body, 0.01)
    R["head"] = head = empty("head" + tag, (0, -e["td"] * 0.85, e["th"] * 0.9), body)
    hc = empty("head_c" + tag, (0, -e["hr"] * 0.25, e["hr"] * 0.75), head)
    sphere("cabeza" + tag, (0, 0, 0), (e["hr"] * 1.08, e["hr"] * 0.95, e["hr"] * 0.92), mFur, hc)
    R["face"] = f = caras.build_face(hc, col, tuple(int(v * 0.6) for v in col), e["hr"] / 0.4, tag)
    F = f["root"]; _hide(R, "oreja", "nariz")
    nose = toon("hocico", (40, 30, 36) if especie == "perro" else (240, 130, 140), 0.7)
    if especie == "gato":
        for sx in (-1, 1):
            _cone(f"oreja_g{sx}{tag}", F, (0.24 * sx, 0.02, 0.33), 0.13, 0.0, 0.26, mFur, (0, math.radians(-18 * sx), 0))
            _cone(f"oreja_i{sx}{tag}", F, (0.24 * sx, -0.05, 0.32), 0.07, 0.0, 0.17, toon("oreja_in", (250, 170, 180), 0.75), (0, math.radians(-18 * sx), 0), 0)
            for k, dz in enumerate((0.03, -0.02)):
                polyline(f"bigote{sx}{k}{tag}", [(0.12 * sx, -0.33, -0.1 + dz), (0.32 * sx, -0.3, -0.07 + dz * 2.5)], flat("bigote", (40, 30, 36)), 0.006, F)
        sphere("nariz_g" + tag, (0, -0.37, -0.1), (0.04, 0.025, 0.03), nose, F, 0.006, 16)
        _cola(R, body, (0, e["td"] * 0.92, e["th"] * 0.5), (0.18, 0.16, 0.14), 0.04, mFur, 28, -50)
    else:
        sphere("trompa" + tag, (0, -0.36, -0.14), (0.19, 0.2, 0.13), mFur2, F, 0.014)
        sphere("nariz_p" + tag, (0, -0.55, -0.07), (0.06, 0.04, 0.045), nose, F, 0.008, 16)
        for sx in (-1, 1):
            o = sphere(f"oreja_p{sx}{tag}", (0.4 * sx, 0.02, -0.08), (0.09, 0.06, 0.3), toon("oreja_p", tuple(int(v * 0.6) for v in col), 0.7), F)
            o.rotation_euler = (0, math.radians(-12 * sx), 0)
        sphere("lengua" + tag, (0.04, -0.42, -0.25), (0.06, 0.04, 0.08), toon("lengua", (240, 110, 130), 0.75), F, 0.008, 16)
        _cola(R, body, (0, e["td"] * 0.95, e["th"] * 0.5), (0.14, 0.12), 0.045, mFur, 20, -60)
    R["arms"], R["elbows"], R["legs"], R["knees"] = [], [], [], []
    for sx in (-1, 1):
        for front in (True, False):
            y = -e["td"] * 0.55 if front else e["td"] * 0.55
            top = empty(f"{'hombro' if front else 'cadera'}{sx}{tag}", (e["tw"] * 0.6 * sx, y, 0), body if front else hips)
            capsule(f"{'brazo' if front else 'muslo'}{sx}{tag}", (0, 0, 0.02), lt + 0.02, e["lr"], mFur, top)
            j = empty(f"{'codo' if front else 'rodilla'}{sx}{tag}", (0, 0, -lt), top)
            capsule(f"{'antebrazo' if front else 'pierna'}{sx}{tag}", (0, 0, 0), lt, e["lr"] * 0.92, mFur, j)
            sphere(f"{'mano' if front else 'pie'}{sx}{tag}", (0, -0.02, -lt - 0.02), (e["lr"] * 1.2, e["lr"] * 1.4, e["lr"] * 0.8), mFur2, j)
            (R["arms"] if front else R["legs"]).append(top); (R["elbows"] if front else R["knees"]).append(j)
    R["base"] = dict(hz=hz, loc=tuple(loc), hunch=0)
    return R

def gato(tag, col=(240, 160, 80), rayas=True, loc=(0, 0, 0)): return cuadrupedo(tag, "gato", col, (255, 240, 225), rayas, loc)
def perro(tag, col=(200, 140, 90), loc=(0, 0, 0)): return cuadrupedo(tag, "perro", col, (250, 235, 210), False, loc)

# ---------------- ave ----------------
def paloma(tag, col=(170, 175, 195), loc=(0, 0, 0)):
    L = 0.24; lt = L / 2
    d = dict(hr=0.17, tw=0.2, td=0.22, th=0.24, L=L, lr=0.025, A=0.3, ar=0.05, hunch=0, lt=lt, ua=0.15)
    m = toon("plumas", col, 0.72); mL = toon("pata_ave", (240, 130, 90), 0.7)
    R = dict(tag=tag, tipo="paloma", d=d)
    R["root"] = root = empty("root" + tag, loc); hz = L + 0.04
    R["hips"] = hips = empty("hips" + tag, (0, 0, hz), root)
    R["body"] = body = empty("body" + tag, (0, 0, 0), hips)
    o = sphere("torso" + tag, (0, 0.03, 0.2), (0.2, 0.26, 0.24), m, body); o.rotation_euler = (math.radians(-20), 0, 0)
    sphere("pecho" + tag, (0, -0.1, 0.25), (0.15, 0.12, 0.16), toon("pecho_ave", (140, 120, 190), 0.72), body, 0.01)
    _cone("cola_ave" + tag, body, (0, 0.3, 0.12), 0.12, 0.02, 0.25, toon("cola_ave", tuple(int(v * 0.7) for v in col), 0.7), (math.radians(-70), 0, 0))
    R["head"] = head = empty("head" + tag, (0, -0.1, 0.42), body)
    hc = empty("head_c" + tag, (0, -0.02, 0.12), head)
    sphere("cabeza" + tag, (0, 0, 0), (0.17, 0.16, 0.16), m, hc)
    R["face"] = f = caras.build_face(hc, col, (80, 80, 100), 0.17 / 0.4, tag); _hide(R, "oreja", "nariz")
    _cone("pico" + tag, f["root"], (0, -0.42, -0.08), 0.07, 0.0, 0.18, toon("pico", (250, 190, 80), 0.7), (math.radians(90), 0, 0))
    R["arms"], R["elbows"] = [], []
    for sx in (-1, 1):
        sh = empty(f"hombro{sx}{tag}", (0.17 * sx, 0.0, 0.32), body)
        o = sphere(f"ala{sx}{tag}", (0, 0.04, -0.09), (0.05, 0.16, 0.12), m, sh); o.rotation_euler = (math.radians(15), 0, 0)
        el = empty(f"codo{sx}{tag}", (0, 0.06, -0.15), sh)
        sphere(f"punta_ala{sx}{tag}", (0, 0.06, -0.06), (0.04, 0.12, 0.07), toon("punta_ala", tuple(int(v * 0.6) for v in col), 0.7), el, 0.01)
        R["arms"].append(sh); R["elbows"].append(el)
    R["wings"] = list(R["elbows"])
    R["legs"], R["knees"] = [], []
    for sx in (-1, 1):
        hp = empty(f"cadera{sx}{tag}", (0.07 * sx, 0.02, 0.06), hips)
        capsule(f"muslo{sx}{tag}", (0, 0, 0), lt, 0.025, mL, hp, 0.008)
        kn = empty(f"rodilla{sx}{tag}", (0, 0, -lt), hp)
        capsule(f"pierna{sx}{tag}", (0, 0, 0), lt, 0.02, mL, kn, 0.008)
        for k, a in enumerate((-30, 0, 30)):
            o = capsule(f"dedo{sx}{k}{tag}", (0, 0, 0), 0.07, 0.012, mL, kn, 0.005)
            o.location = (0, 0, -lt - 0.01); o.rotation_euler = (math.radians(90), 0, math.radians(a))
        R["legs"].append(hp); R["knees"].append(kn)
    R["base"] = dict(hz=hz, loc=tuple(loc), hunch=0)
    return R

# ---------------- criaturas sobre el cuerpo humano ----------------
def robot(tag, col=(170, 185, 205), loc=(0, 0, 0)):
    R = cuerpos.build_human(tag, "adulto", col, ("ninguno", (40, 40, 50)), loc=loc)
    ropa.vestir(R, "casual", arriba=tuple(int(v * 0.8) for v in col), abajo=tuple(int(v * 0.65) for v in col), calzado=(60, 60, 70))
    F = R["face"]["root"]; _hide(R, "oreja", "nariz")
    capsule("antena" + tag, (0, 0, 0.62), 0.25, 0.015, toon("metal_o", (90, 90, 100), 0.7), F, 0.006)
    sphere("antena_luz" + tag, (0, 0, 0.66), (0.05,) * 3, flat("luz_roja", (255, 70, 70), 2.0), F, 0.006, 16)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.08, depth=0.08)
        o = bpy.context.object; o.name = f"tornillo{sx}{tag}"; o.parent = F; o.location = (0.4 * sx, 0, 0); o.rotation_euler = (0, math.radians(90), 0)
        finish(o, toon("metal_o", (90, 90, 100), 0.7), 0.008, 0)
    d = R["d"]
    box("panel" + tag, (0, -d["td"] * 1.0, d["th"] * 1.1), (d["tw"] * 0.8, 0.03, d["th"] * 0.5), toon("panel_r", (60, 70, 90), 0.7), 0.008, 0.01, R["body"])
    for i, cc in enumerate(((90, 230, 120), (255, 210, 60), (255, 90, 90))):
        sphere(f"led{i}{tag}", ((i - 1) * d["tw"] * 0.25, -d["td"] * 1.03, d["th"] * 1.1), (0.025, 0.012, 0.025), flat(f"led{i}", cc, 1.8), R["body"], 0, 12)
    return R

def monstruo(tag, col=(140, 200, 90), loc=(0, 0, 0), cuernos=True):
    R = cuerpos.build_human(tag, "nino", col, ("ninguno", (40, 40, 50)), loc=loc)
    ropa.vestir(R, "casual", arriba=col, abajo=col, calzado=tuple(int(v * 0.7) for v in col))
    F = R["face"]["root"]; d = R["d"]
    sphere("panza_m" + tag, (0, -d["td"] * 0.62, d["th"] * 0.8), (d["tw"] * 0.7, d["td"] * 0.5, d["th"] * 0.7), toon("panza_m", (250, 240, 200), 0.78), R["body"], 0.01)
    for sx in (-1, 1):
        if cuernos: _cone(f"cuerno{sx}{tag}", F, (0.2 * sx, 0.0, 0.36), 0.07, 0.0, 0.2, toon("cuerno", (250, 245, 225), 0.75), (0, math.radians(-20 * sx), 0))
        box(f"diente{sx}{tag}", (0.035 * sx, -0.345, -0.25), (0.04, 0.02, 0.05), toon("diente", (255, 255, 255), 0.85), 0.004, 0.005, F)
    for i, (x, z) in enumerate(((-0.22, 0.2), (0.25, 0.12), (0.05, 0.3))):
        sphere(f"mancha{i}{tag}", (x, -0.3 if abs(x) < 0.2 else -0.25, z), (0.05, 0.02, 0.05), toon("mancha", tuple(int(v * 0.75) for v in col), 0.7), F, 0, 12)
    return R

def angel(tag, loc=(0, 0, 0)):
    R = cuerpos.build_human(tag, "adulto", "clara", ("rulos", "rubio"), loc=loc)
    ropa.vestir(R, "vestido", arriba=(250, 250, 255), abajo=(250, 250, 255), calzado=(240, 230, 200))
    F = R["face"]["root"]; d = R["d"]
    bpy.ops.mesh.primitive_torus_add(major_radius=0.26, minor_radius=0.03)
    o = bpy.context.object; o.name = "aureola" + tag; o.parent = F; o.location = (0, 0.02, 0.62); finish(o, flat("aureola", (255, 225, 90), 1.8), 0.006, 0)
    W = []
    for sx in (-1, 1):
        w = empty(f"ala_piv{sx}{tag}", (0.12 * sx, d["td"] * 0.9, d["th"] * 1.35), R["body"])
        o = sphere(f"ala_a{sx}{tag}", (0.28 * sx, 0.05, 0.1), (0.3, 0.05, 0.4), toon("ala_a", (255, 255, 255), 0.82), w)
        o.rotation_euler = (0, math.radians(-30 * sx), 0); W.append(w)
    R["wings"] = W
    return R

def diablito(tag, loc=(0, 0, 0)):
    R = monstruo(tag, (220, 60, 60), loc, cuernos=False)
    F = R["face"]["root"]
    for sx in (-1, 1): _cone(f"cuerno_d{sx}{tag}", F, (0.22 * sx, 0.0, 0.34), 0.06, 0.0, 0.18, toon("cuerno_d", (60, 30, 40), 0.7), (0, math.radians(-25 * sx), 0))
    tip = _cola(R, R["hips"], (0, R["d"]["td"] * 0.8, R["d"]["th"] * 0.3), (0.2, 0.18), 0.025, toon("pelaje", (220, 60, 60), 0.72), 35, -70)
    _cone("punta_cola" + tag, tip, (0, 0, 0.2), 0.06, 0.0, 0.1, toon("cuerno_d", (60, 30, 40), 0.7), (0, 0, 0))
    return R

def acaro(tag, loc=(0, 0, 0), col=(235, 225, 210), escala=0.35):
    """Ácaro de caricatura (para datos curiosos del cuerpo). Devuelve (raíz, update(t)) que mueve las 8 patas."""
    P = empty("acaro" + tag, loc); P.scale = (escala,) * 3; m = toon("acaro", col, 0.75)
    sphere("acaro_c" + tag, (0, 0, 0.45), (0.45, 0.6, 0.35), m, P, 0.02)
    for sx in (-1, 1):
        sphere(f"acaro_o{sx}{tag}", (0.15 * sx, -0.55, 0.6), (0.1, 0.06, 0.12), toon("ojo", (255, 255, 255), 0.85, False), P, 0.012, 16)
        sphere(f"acaro_p{sx}{tag}", (0.15 * sx, -0.6, 0.6), (0.05, 0.03, 0.06), flat("pupila", (20, 14, 20)), P, 0, 12)
    legs = []
    for sx in (-1, 1):
        for k in range(4):
            L = empty(f"acaro_l{sx}{k}{tag}", (0.38 * sx, -0.35 + k * 0.24, 0.4), P)
            o = capsule(f"acaro_pata{sx}{k}{tag}", (0, 0, 0), 0.6, 0.075, toon("acaro_pata", (200, 180, 160), 0.7), L, 0.014); L.rotation_euler = (0, math.radians(55 * sx), 0)
            legs.append((L, sx, k))
    def update(t):
        for L, sx, k in legs: L.rotation_euler = (math.radians(20 * math.sin(t * 12 + k * 1.6 + (sx > 0) * 3.1)), math.radians(55 * sx), 0)
        P.location.z = loc[2] + 0.02 * abs(math.sin(t * 12))
    return P, update

CATALOGO = ["gato", "perro", "paloma", "robot", "monstruo", "angel", "diablito", "acaro"]
