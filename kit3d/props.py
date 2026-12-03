# Props 3D toon. Cada función devuelve un 'empty' raíz con las piezas adentro (medidas en metros; el niño mide ~1.6).
# en_mano(R, prop, i) pone el prop en la mano i (0 = izquierda, 1 = derecha) de cualquier personaje.
import math, os, bpy
from toon import toon, flat, sphere, capsule, box, empty, finish, INK

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "Bangers-Regular.ttf")

def _cyl(name, parent, loc, r, depth, m, outline=0.01, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth)
    o = bpy.context.object; o.name = name; o.parent = parent; o.location = loc; o.rotation_euler = rot
    return finish(o, m, outline, 0)

def texto(name, parent, txt, loc, size, rgb=(30, 20, 30), rot=(math.radians(90), 0, 0), extrude=0.01):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = txt; cu.size = size; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    cu.extrude = extrude
    try: cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    except Exception: pass
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    o.parent = parent; o.location = loc; o.rotation_euler = rot
    cu.materials.append(flat("texto_" + name, rgb)); return o

def celular(tag="", pantalla="chat"):
    P = empty("celular" + tag)
    box("cel_cuerpo" + tag, (0, 0, 0), (0.12, 0.018, 0.23), toon("cel", (40, 40, 50), 0.7), 0.006, 0.012, P)
    box("cel_pantalla" + tag, (0, -0.0095, 0.004), (0.104, 0.002, 0.198), flat("pantalla", (235, 240, 250), 1.1), 0, 0, P)
    if pantalla == "chat":
        for i, (x, z, w, col) in enumerate(((-0.018, 0.07, 0.06, (255, 255, 255)), (0.02, 0.035, 0.055, (130, 220, 140)),
                                            (-0.012, 0.0, 0.07, (255, 255, 255)), (0.022, -0.04, 0.05, (130, 220, 140)))):
            box(f"burbuja{i}{tag}", (x, -0.0115, z), (w, 0.002, 0.025), flat(f"burb{col}", col, 1.05), 0, 0.004, P)
    return P

def llaves(tag=""):
    P = empty("llaves" + tag); met = toon("metal", (200, 200, 210), 0.7); oro = toon("oro", (240, 200, 70), 0.7)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.03, minor_radius=0.005)
    a = bpy.context.object; a.name = "aro" + tag; a.parent = P; a.rotation_euler = (math.radians(90), 0, 0); finish(a, met, 0.003, 0)
    for i, (m, ang) in enumerate(((met, -20), (oro, 25))):
        k = empty(f"llave{i}{tag}", (0, 0, -0.03), P); k.rotation_euler = (0, math.radians(ang), 0)
        _cyl(f"cabeza_llave{i}{tag}", k, (0, 0, -0.02), 0.022, 0.008, m, 0.004, (math.radians(90), 0, 0))
        box(f"pala{i}{tag}", (0, 0, -0.07), (0.012, 0.006, 0.07), m, 0.003, 0.002, k)
        box(f"diente{i}{tag}", (0.01, 0, -0.09), (0.012, 0.006, 0.015), m, 0.003, 0.002, k)
    return P

def billete(tag="", n=1):
    P = empty("billetes" + tag)
    for i in range(n):
        b = box(f"billete{i}{tag}", (0, 0, 0.004 * i), (0.16, 0.08, 0.003), toon("billete", (120, 200, 120), 0.8), 0.004, 0, P)
        b.rotation_euler = (0, 0, math.radians(4 * ((i * 7) % 5 - 2)))
        box(f"billete_c{i}{tag}", (0, 0, 0.004 * i + 0.0018), (0.05, 0.05, 0.001), flat("billete_c", (200, 240, 190)), 0, 0, P)
    return P

def moneda(tag=""):
    P = empty("moneda" + tag)
    _cyl("moneda_c" + tag, P, (0, 0, 0), 0.04, 0.008, toon("oro", (240, 200, 70), 0.7), 0.004, (math.radians(90), 0, 0))
    return P

def maletin(tag="", col=(110, 70, 50)):
    P = empty("maletin" + tag); m = toon("maletin", col, 0.7)
    box("maletin_c" + tag, (0, 0, 0), (0.45, 0.13, 0.32), m, 0.012, 0.03, P)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.012)
    h = bpy.context.object; h.name = "manija" + tag; h.parent = P; h.location = (0, 0, 0.17); h.rotation_euler = (math.radians(90), 0, 0)
    finish(h, toon("negro", (30, 30, 36), 0.7), 0.006, 0)
    for sx in (-1, 1): box(f"traba{sx}{tag}", (0.14 * sx, -0.068, 0.11), (0.04, 0.01, 0.03), toon("oro", (240, 200, 70), 0.7), 0.004, 0.004, P)
    return P

def caja(tag="", lado=0.5):
    P = empty("caja" + tag); m = toon("carton", (200, 150, 100), 0.72)
    box("caja_c" + tag, (0, 0, lado / 2), (lado, lado, lado), m, 0.014, 0.01, P)
    box("cinta" + tag, (0, 0, lado + 0.001), (lado * 0.18, lado * 1.002, 0.004), toon("cinta_caja", (230, 200, 150), 0.8), 0, 0, P)
    return P

def cartel(tag="", txt="¡OJO!", col=(255, 240, 200)):
    P = empty("cartel" + tag)
    capsule("palo" + tag, (0, 0.05, 1.2), 1.2, 0.025, toon("madera", (150, 100, 70), 0.7), P)
    box("tabla" + tag, (0, 0, 1.25), (0.7, 0.04, 0.4), toon("tabla", col, 0.8), 0.012, 0.02, P)
    texto("cartel_txt" + tag, P, txt, (0, -0.03, 1.25), 0.26)
    return P

def pizza(tag=""):
    P = empty("pizza" + tag)
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.16, radius2=0.16, depth=0.025)
    o = bpy.context.object; o.name = "porcion" + tag; o.parent = P; o.scale = (1.0, 0.6, 1); finish(o, toon("queso", (255, 205, 80), 0.75), 0.008, 0)
    sphere("borde_pizza" + tag, (-0.08, 0, 0.006), (0.022, 0.088, 0.02), toon("masa", (220, 150, 80), 0.7), P, 0.006, 16)
    for i, (x, y) in enumerate(((0.0, 0.02), (0.05, -0.02), (-0.04, -0.02))):
        _cyl(f"pepperoni{i}{tag}", P, (x, y, 0.014), 0.018, 0.005, toon("pepperoni", (200, 60, 50), 0.7), 0.003)
    return P

def hamburguesa(tag=""):
    P = empty("hamburguesa" + tag)
    for i, (z, r, h, col) in enumerate(((0.0, 0.1, 0.035, (220, 150, 80)), (0.03, 0.105, 0.03, (110, 60, 40)),
                                         (0.052, 0.108, 0.012, (255, 200, 60)), (0.065, 0.11, 0.012, (120, 200, 90)))):
        _cyl(f"capa{i}{tag}", P, (0, 0, z), r, h, toon(f"burg{i}", col, 0.72), 0.006)
    sphere("pan_top" + tag, (0, 0, 0.08), (0.1, 0.1, 0.06), toon("pan", (230, 160, 80), 0.72), P, 0.008)
    return P

def manzana(tag="", col=(220, 50, 50)):
    P = empty("manzana" + tag)
    sphere("manzana_c" + tag, (0, 0, 0.06), (0.065, 0.065, 0.06), toon("manzana", col, 0.72), P, 0.008)
    capsule("cabo" + tag, (0, 0, 0.14), 0.03, 0.006, toon("cabo", (100, 70, 40), 0.7), P, 0.003)
    sphere("hoja" + tag, (0.025, 0, 0.13), (0.025, 0.006, 0.012), toon("hoja", (90, 180, 80), 0.72), P, 0.004, 12)
    return P

def vaso(tag="", liquido=(120, 190, 255)):
    P = empty("vaso" + tag)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.04, radius2=0.05, depth=0.12, end_fill_type="NOTHING")
    o = bpy.context.object; o.name = "vaso_c" + tag; o.parent = P; o.location = (0, 0, 0.06)
    finish(o, toon("vidrio", (225, 240, 250), 0.85), 0.005, 0)
    _cyl("liquido" + tag, P, (0, 0, 0.045), 0.042, 0.08, toon("liquido", liquido, 0.8), 0)
    return P

def botella(tag="", col=(110, 200, 140)):
    P = empty("botella" + tag); m = toon("botella", col, 0.78)
    _cyl("botella_c" + tag, P, (0, 0, 0.1), 0.045, 0.2, m, 0.006)
    _cyl("pico" + tag, P, (0, 0, 0.23), 0.02, 0.07, m, 0.005)
    _cyl("tapa" + tag, P, (0, 0, 0.27), 0.022, 0.02, toon("tapa", (230, 60, 60), 0.7), 0.004)
    _cyl("etiqueta" + tag, P, (0, 0, 0.1), 0.0465, 0.07, flat("etiqueta", (250, 250, 240)), 0)
    return P

def silla(tag="", col=(170, 110, 70)):
    P = empty("silla" + tag); m = toon("silla", col, 0.7)
    box("asiento" + tag, (0, 0, 0.45), (0.45, 0.45, 0.06), m, 0.012, 0.02, P)
    box("respaldo_s" + tag, (0, 0.2, 0.75), (0.45, 0.05, 0.55), m, 0.012, 0.02, P)
    for sx in (-1, 1):
        for sy in (-1, 1): box(f"pata{sx}{sy}{tag}", (0.19 * sx, 0.19 * sy, 0.21), (0.05, 0.05, 0.42), m, 0.008, 0.01, P)
    return P

def mesa(tag="", col=(190, 130, 85), w=1.2, dprof=0.7):
    P = empty("mesa" + tag); m = toon("mesa", col, 0.7)
    box("tapa_mesa" + tag, (0, 0, 0.75), (w, dprof, 0.06), m, 0.012, 0.02, P)
    for sx in (-1, 1):
        for sy in (-1, 1): box(f"pata_m{sx}{sy}{tag}", ((w / 2 - 0.06) * sx, (dprof / 2 - 0.06) * sy, 0.36), (0.06, 0.06, 0.72), m, 0.008, 0.01, P)
    return P

def sillon(tag="", col=(110, 150, 210)):
    P = empty("sillon" + tag); m = toon("sillon", col, 0.72); m2 = toon("almohadon", tuple(min(255, int(v * 1.12)) for v in col), 0.75)
    box("sillon_base" + tag, (0, 0, 0.25), (1.6, 0.8, 0.4), m, 0.014, 0.08, P)
    box("sillon_resp" + tag, (0, 0.32, 0.65), (1.6, 0.2, 0.6), m, 0.014, 0.08, P)
    for sx in (-1, 1): box(f"brazo_s{sx}{tag}", (0.72 * sx, 0, 0.55), (0.18, 0.8, 0.35), m, 0.014, 0.07, P)
    for sx in (-1, 1): box(f"almohadon{sx}{tag}", (0.32 * sx, -0.05, 0.5), (0.6, 0.6, 0.14), m2, 0.012, 0.06, P)
    return P

def puerta(tag="", col=(150, 95, 65)):
    P = empty("puerta" + tag)
    box("marco_p" + tag, (0, 0, 1.1), (1.0, 0.12, 2.2), toon("marco_p", (245, 240, 235), 0.8), 0.012, 0.02, P)
    box("hoja_p" + tag, (0, -0.02, 1.08), (0.86, 0.1, 2.12), toon("puerta", col, 0.72), 0.012, 0.02, P)
    sphere("picaporte" + tag, (0.32, -0.09, 1.05), (0.035, 0.035, 0.035), toon("oro", (240, 200, 70), 0.7), P, 0.006, 16)
    return P

def auto(tag="", col=(230, 70, 60)):
    P = empty("auto" + tag); m = toon("auto", col, 0.72)
    box("carroceria" + tag, (0, 0, 0.55), (3.6, 1.6, 0.6), m, 0.018, 0.18, P)
    box("cabina" + tag, (0.15, 0, 1.05), (1.9, 1.45, 0.6), m, 0.018, 0.15, P)
    vid = toon("ventana", (170, 215, 245), 0.85)
    for sy in (-1, 1):
        box(f"ventana_l{sy}{tag}", (0.15, 0.73 * sy, 1.06), (1.6, 0.02, 0.42), vid, 0, 0.04, P)
    box("parabrisas" + tag, (-0.82, 0, 1.06), (0.02, 1.3, 0.42), vid, 0, 0.04, P)
    box("luneta" + tag, (1.12, 0, 1.06), (0.02, 1.3, 0.42), vid, 0, 0.04, P)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _cyl(f"rueda{sx}{sy}{tag}", P, (1.15 * sx, 0.78 * sy, 0.34), 0.34, 0.24, toon("goma", (40, 40, 46), 0.7), 0.014, (math.radians(90), 0, 0))
            _cyl(f"llanta{sx}{sy}{tag}", P, (1.15 * sx, 0.91 * sy, 0.34), 0.16, 0.02, toon("llanta", (200, 200, 210), 0.75), 0.006, (math.radians(90), 0, 0))
    for sy in (-1, 1):
        sphere(f"faro{sy}{tag}", (-1.8, 0.55 * sy, 0.62), (0.03, 0.14, 0.1), flat("faro", (255, 250, 200), 1.5), P, 0.006, 16)
    return P

CATALOGO = ["celular", "llaves", "billete", "moneda", "maletin", "caja", "cartel", "pizza", "hamburguesa", "manzana",
            "vaso", "botella", "silla", "mesa", "sillon", "puerta", "auto"]

def en_mano(R, prop, i=1, rot=(0, 0, 0), off=(0, -0.03, -0.02)):
    """Pone el prop en la mano i del personaje R (se mueve con el codo)."""
    el = R["elbows"][i]; ua = R["d"]["ua"]
    prop.parent = el; prop.location = (off[0], off[1], -ua - 0.03 + off[2]); prop.rotation_euler = rot
    return prop
