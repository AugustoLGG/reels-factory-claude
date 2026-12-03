# Escenarios 3D toon con capas de profundidad (frente / personaje / fondo / exterior) y variantes de hora.
# Uso: info = escenarios.build("living", "noche")  -> dict con 'spot' (dónde parar al personaje),
#      'cam' (cámara sugerida: ubicación y objetivo) y 'entrada' (de dónde entra caminando).
import math, random, bpy
from toon import toon, flat, pattern, sphere, capsule, box, empty, finish, c, sin_lineas
import props

HORAS = {
    #        sol energía, color sol,      ángulo,      mundo,          cielo ventana,   lámparas
    "dia":   dict(e=3.0, col=(1, .95, .85), rot=(50, -25, -35), world=(250, 235, 220), sky=(140, 205, 250), lamp=0.0),
    "tarde": dict(e=2.6, col=(1, .72, .5), rot=(75, -20, -60), world=(250, 200, 170), sky=(255, 170, 120), lamp=0.4),
    "noche": dict(e=0.9, col=(.55, .6, 1), rot=(55, -25, -35), world=(90, 95, 150), sky=(35, 45, 100), lamp=1.0),
}
ESCENARIOS = ["dormitorio", "living", "cocina", "calle"]

def luz(S, hora):
    H = HORAS[hora]
    sun = bpy.data.lights.new("sol", "SUN"); sun.energy = H["e"]; sun.color = H["col"]
    so = bpy.data.objects.new("sol", sun); S.collection.objects.link(so)
    so.rotation_euler = tuple(math.radians(v) for v in H["rot"])
    W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True
    W.node_tree.nodes["Background"].inputs[0].default_value = c(*H["world"]); W.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    return H

def lampara(loc, H, col=(1, .8, .55), energy=90):
    if H["lamp"] <= 0: return
    p = bpy.data.lights.new("lamp", "POINT"); p.energy = energy * H["lamp"]; p.color = col; p.shadow_soft_size = 0.4
    o = bpy.data.objects.new("lamp", p); bpy.context.scene.collection.objects.link(o); o.location = loc

def ventana(x, z, w, h, H, y=2.13, astro=True):
    box("marco_v", (x, y, z), (w, 0.08, h), toon("marco", (245, 240, 235), 0.8), 0.012, 0.02)
    box("vidrio_v", (x, y - 0.05, z), (w - 0.14, 0.02, h - 0.14), flat("cielo_" + str(H["sky"]), H["sky"], 1.1), 0, 0)
    box("cruz_v1", (x, y - 0.07, z), (0.05, 0.03, h - 0.14), toon("marco", (245, 240, 235), 0.8), 0.006, 0)
    box("cruz_v2", (x, y - 0.07, z), (w - 0.14, 0.03, 0.05), toon("marco", (245, 240, 235), 0.8), 0.006, 0)
    if astro:
        noche = H["lamp"] >= 1
        sphere("astro", (x + w * 0.2, y - 0.065, z + h * 0.2), (0.12, 0.01, 0.12), flat("astro", (255, 245, 200) if noche else (255, 235, 140), 2.0), None, 0, 24)
        if noche:
            r = random.Random(1)
            for i in range(5):
                sphere(f"estrella{i}", (x + r.uniform(-w / 2.6, w / 2.6), y - 0.066, z + r.uniform(-h / 2.6, h / 2.6)), (0.015, 0.005, 0.015), flat("estrella", (255, 255, 230), 3), None, 0, 8)
        else:
            for i, (dx, dz) in enumerate(((-0.2, 0.25), (0.15, -0.2))):
                sphere(f"nube{i}", (x + dx, y - 0.066, z + dz), (0.12, 0.005, 0.05), flat("nube", (255, 255, 255), 1.2), None, 0, 16)

def cuadro(x, z, y=2.14, col=(120, 180, 140)):
    box("cuadro_m", (x, y, z), (0.6, 0.04, 0.45), toon("marco_c", (90, 70, 60), 0.7), 0.01, 0.01)
    box("cuadro_i", (x, y - 0.025, z), (0.5, 0.01, 0.35), flat("lamina", col, 1.0), 0, 0)
    sphere("cuadro_sol", (x + 0.12, y - 0.032, z + 0.08), (0.05, 0.005, 0.05), flat("sol_c", (255, 220, 90)), None, 0, 12)

def planta(loc, s=1.0):
    P = empty("planta", loc); P.scale = (s,) * 3
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.16, radius2=0.2, depth=0.3)
    o = bpy.context.object; o.parent = P; o.location = (0, 0, 0.15); finish(o, toon("maceta", (210, 110, 70), 0.72), 0.01, 0)
    for i, (x, y, z, r) in enumerate(((0, 0, 0.5, 0.22), (-0.12, 0.03, 0.42, 0.15), (0.13, -0.02, 0.45, 0.16), (0.02, 0.0, 0.68, 0.14))):
        sphere(f"hoja{i}", (x, y, z), (r, r, r * 0.9), toon("planta", (90, 175, 90), 0.7), P, 0.012, 20)
    return P

def cuarto(H, piso=(176, 118, 82), pared=(255, 214, 170), pared2=(240, 190, 150), tablas=True):
    box("piso", (0, 0.5, -0.05), (8, 6, 0.1), toon("piso", piso, 0.7, False), 0, 0)
    if tablas:
        for i in range(-8, 9): box(f"tabla{i}", (i * 0.5, 0.5, 0.001), (0.012, 6, 0.002), flat("junta", tuple(int(v * .7) for v in piso)), 0, 0)
    box("pared_fondo", (0, 2.2, 1.8), (8, 0.1, 3.8), toon("pared", pared, 0.85, False), 0, 0)
    box("zocalo", (0, 2.14, 0.08), (8, 0.05, 0.16), toon("zocalo", (240, 236, 250), 0.8, False), 0, 0)
    box("pared_izq", (-2.6, 0.5, 1.8), (0.1, 6, 3.8), toon("pared2", pared2, 0.85, False), 0, 0)

def build(name, hora="dia"):
    S = bpy.context.scene; H = luz(S, hora); info = dict(spot=(0.1, 0.45, 0), entrada=(-0.9, 0.45, 0),
                                                       cam=((0.0, -3.0, 1.25), (0.0, 0.6, 0.85)))
    if name == "dormitorio":
        cuarto(H)
        ventana(0.9, 1.75, 1.1, 1.3, H)
        box("cama_base", (-1.55, 1.25, 0.22), (1.3, 1.9, 0.36), toon("madera", (150, 96, 70), 0.65), 0.015, 0.05)
        box("colchon", (-1.55, 1.25, 0.48), (1.22, 1.82, 0.2), toon("sabana", (245, 245, 255), 0.75), 0.012, 0.08)
        box("frazada", (-1.55, 0.95, 0.6), (1.28, 1.25, 0.08), toon("frazada", (235, 110, 110), 0.65), 0.012, 0.04)
        box("almohada", (-1.55, 1.95, 0.66), (0.8, 0.35, 0.14), toon("almohada", (255, 250, 240), 0.8), 0.012, 0.07)
        box("respaldo", (-1.55, 2.15, 0.75), (1.35, 0.1, 1.1), toon("madera", (150, 96, 70), 0.65), 0.015, 0.05)
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.9, depth=0.02, location=(0.2, 0.6, 0.01))
        finish(bpy.context.object, toon("alfombra", (240, 190, 90), 0.75, False), 0.01, 0)
        box("mesita", (1.75, 1.7, 0.3), (0.55, 0.5, 0.6), toon("madera", (150, 96, 70), 0.65), 0.012, 0.04)
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.2, radius2=0.12, depth=0.25, location=(1.75, 1.7, 0.98))
        finish(bpy.context.object, flat("pantalla", (255, 220, 150), 1.6 if H["lamp"] else 1.0), 0.01, 0)
        capsule("velador_pie", (1.75, 1.7, 0.88), 0.28, 0.035, toon("metal", (90, 80, 100), 0.7))
        lampara((1.75, 1.55, 1.0), H)
        box("estante", (-0.9, 2.08, 1.6), (0.9, 0.22, 0.05), toon("madera", (150, 96, 70), 0.65), 0.01, 0.01)
        for i, (x, h, col) in enumerate(((-1.2, 0.28, (220, 80, 80)), (-1.1, 0.24, (80, 140, 220)), (-1.0, 0.3, (250, 200, 80)))):
            box(f"libro{i}", (x, 2.06, 1.62 + h / 2), (0.07, 0.18, h), toon(f"libro{i}", col, 0.72), 0.006, 0.005)
        o = props.silla("_frente"); o.location = (1.5, -1.0, 0); o.rotation_euler = (0, 0, math.radians(30))   # capa de frente
    elif name == "living":
        cuarto(H, piso=(200, 160, 120), pared=(200, 225, 210), pared2=(180, 210, 195))
        ventana(-1.3, 1.75, 1.0, 1.3, H)
        cuadro(0.9, 1.9)
        o = props.sillon("_l"); o.location = (0.9, 1.6, 0)
        box("mesa_ratona", (0.9, 0.85, 0.22), (1.0, 0.55, 0.08), toon("madera", (150, 96, 70), 0.65), 0.012, 0.02)
        for sx in (-1, 1):
            for sy in (-1, 1): box(f"pata_r{sx}{sy}", (0.9 + 0.42 * sx, 0.85 + 0.2 * sy, 0.09), (0.05, 0.05, 0.18), toon("madera", (150, 96, 70), 0.65), 0.006, 0.01)
        o = props.vaso("_l"); o.location = (0.75, 0.85, 0.26)
        box("mueble_tv", (-1.6, 1.0, 0.3), (0.5, 1.2, 0.6), toon("mueble", (240, 235, 225), 0.8), 0.012, 0.03)
        tv = box("tv", (-1.55, 1.0, 1.0), (0.08, 1.0, 0.6), toon("tv", (40, 40, 50), 0.7), 0.012, 0.02); tv.rotation_euler = (0, 0, math.radians(0))
        box("tv_pantalla", (-1.5, 1.0, 1.0), (0.02, 0.9, 0.5), flat("tv_luz", (120, 200, 255) if H["lamp"] else (60, 70, 90), 1.2), 0, 0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1.0, depth=0.02, location=(0.6, 0.9, 0.01))
        finish(bpy.context.object, toon("alfombra_l", (220, 120, 100), 0.75, False), 0.01, 0)
        capsule("lampara_pie", (2.0, 1.8, 1.5), 1.5, 0.03, toon("metal", (90, 80, 100), 0.7))
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.25, radius2=0.15, depth=0.3, location=(2.0, 1.8, 1.6))
        finish(bpy.context.object, flat("pantalla_l", (255, 230, 170), 1.6 if H["lamp"] else 1.0), 0.01, 0)
        lampara((2.0, 1.6, 1.5), H)
        planta((-2.1, 1.9, 0), 1.2); planta((-1.7, -1.1, 0), 1.6)                                           # capa de frente
        info.update(spot=(-0.2, 0.4, 0), entrada=(-1.1, 0.3, 0))
    elif name == "cocina":
        cuarto(H, piso=(235, 235, 240), pared=(255, 240, 200), pared2=(245, 225, 185), tablas=False)
        for i in range(-8, 9): box(f"baldosa_x{i}", (i * 0.5, 0.5, 0.001), (0.01, 6, 0.002), flat("junta_c", (200, 200, 210)), 0, 0)
        for j in range(-6, 7): box(f"baldosa_y{j}", (0, 0.5 + j * 0.5, 0.001), (8, 0.01, 0.002), flat("junta_c", (200, 200, 210)), 0, 0)
        box("azulejos", (0.3, 2.14, 1.25), (3.6, 0.02, 0.6), pattern("azulejo", (170, 215, 230), (250, 250, 250), "cuadros", 6.0), 0, 0)
        mm = toon("mueble_c", (110, 170, 150), 0.72); mesada = toon("mesada", (240, 240, 235), 0.8)
        box("bajo_mesada", (0.3, 1.85, 0.43), (3.6, 0.6, 0.86), mm, 0.014, 0.02)
        box("mesada", (0.3, 1.82, 0.89), (3.7, 0.68, 0.06), mesada, 0.012, 0.01)
        for i in range(5):
            x = -1.15 + i * 0.72; box(f"puerta_b{i}", (x, 1.54, 0.43), (0.66, 0.02, 0.76), mm, 0.008, 0.01)
            sphere(f"tirador{i}", (x + 0.25, 1.52, 0.65), (0.02, 0.02, 0.02), toon("metal", (200, 200, 210), 0.7), None, 0.004, 12)
        box("alacena", (0.3, 2.0, 2.05), (3.6, 0.35, 0.7), mm, 0.014, 0.02)
        box("heladera", (-1.9, 1.75, 1.0), (0.85, 0.75, 2.0), toon("heladera", (235, 240, 245), 0.8), 0.014, 0.06)
        box("manija_h", (-1.55, 1.36, 1.3), (0.04, 0.04, 0.5), toon("metal", (200, 200, 210), 0.7), 0.006, 0.01)
        box("anafe", (1.0, 1.82, 0.93), (0.7, 0.55, 0.03), toon("anafe", (40, 40, 46), 0.7), 0.008, 0.005)
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.16, depth=0.18, location=(1.0, 1.82, 1.04))
        finish(bpy.context.object, toon("olla", (220, 70, 60), 0.72), 0.01, 0)
        o = props.manzana("_c"); o.location = (-0.2, 1.75, 0.92); o.scale = (1.4,) * 3
        o = props.botella("_c"); o.location = (0.25, 1.85, 0.92)
        o = props.mesa("_c", w=1.1, dprof=0.8); o.location = (1.2, -0.3, 0)                               # capa de frente
        o = props.silla("_c"); o.location = (1.9, -0.3, 0); o.rotation_euler = (0, 0, math.radians(90))
        lampara((0.3, 0.8, 2.6), H, energy=120)
        info.update(spot=(-0.3, 0.9, 0), entrada=(-1.2, 0.5, 0), cam=((0.2, -2.9, 1.3), (-0.1, 0.9, 0.9)))
    elif name == "calle":
        noche = H["lamp"] >= 1
        box("vereda", (0, 0.9, 0.06), (14, 2.2, 0.12), toon("vereda", (200, 195, 190), 0.8, False), 0.01, 0.01)
        for i in range(-14, 15): box(f"junta_v{i}", (i * 0.5, 0.9, 0.121), (0.012, 2.2, 0.002), flat("junta_v", (165, 160, 155)), 0, 0)
        box("calle", (0, -2.0, 0), (14, 3.6, 0.02), toon("asfalto", (90, 92, 100), 0.8, False), 0, 0)
        for i in range(-6, 7): box(f"raya{i}", (i * 1.3, -2.0, 0.012), (0.6, 0.1, 0.002), flat("raya", (250, 240, 200)), 0, 0)
        r = random.Random(3); cols = [(240, 170, 120), (170, 200, 230), (240, 220, 150), (200, 160, 200), (160, 210, 170)]
        for i, x in enumerate(range(-6, 7, 2)):
            h = r.uniform(3.0, 4.6); col = cols[i % len(cols)]
            box(f"edificio{i}", (x, 2.6, h / 2), (1.95, 1.2, h), toon(f"edif{i}", col, 0.75), 0.016, 0.02)
            for fy in range(int(h / 0.9)):
                for fx in (-0.45, 0.45):
                    lit = noche and r.random() < 0.6
                    box(f"vent{i}{fy}{fx}", (x + fx, 1.99, 0.8 + fy * 0.9), (0.45, 0.02, 0.5),
                        flat("vent_on", (255, 220, 130), 1.6) if lit else flat("vent_off", H["sky"] if not noche else (50, 60, 100)), 0.006, 0)
        for i in range(-3, 4):                                                                               # skyline lejano
            box(f"lejano{i}", (i * 2.4 + 0.7, 6.5, 3.5), (2.2, 0.2, r.uniform(4.5, 8)), flat("lejano", tuple(int(v * 0.8) for v in H["sky"]), 1.0), 0, 0)
        if noche:
            for i in range(14): sphere(f"star{i}", (r.uniform(-7, 7), 7, r.uniform(5, 9)), (0.03, 0.01, 0.03), flat("estrella", (255, 255, 230), 3), None, 0, 8)
        box("cielo", (0, 7.2, 4), (20, 0.1, 12), flat("cielo_calle", H["sky"], 1.0), 0, 0)
        capsule("farol_poste", (1.8, 0.3, 2.6), 2.5, 0.05, toon("farol", (60, 60, 70), 0.7))
        sphere("farol_luz", (1.8, 0.3, 2.65), (0.16, 0.16, 0.12), flat("farol_luz", (255, 235, 160), 2.5 if noche else 1.0), None, 0.01)
        if noche:
            p = bpy.data.lights.new("farol", "SPOT"); p.energy = 400; p.color = (1, .85, .6); p.spot_size = math.radians(80)
            o = bpy.data.objects.new("farol", p); bpy.context.scene.collection.objects.link(o); o.location = (1.8, 0.3, 2.5)
        capsule("tronco", (-2.2, 1.4, 1.3), 1.3, 0.1, toon("tronco", (130, 90, 60), 0.7))
        for i, (x, z, s) in enumerate(((0, 1.8, 0.6), (-0.35, 1.55, 0.45), (0.35, 1.6, 0.45))):
            sphere(f"copa{i}", (-2.2 + x, 1.4, z), (s, s, s * 0.9), toon("copa", (90, 170, 90) if not noche else (60, 110, 80), 0.7), None, 0.014, 24)
        o = props.auto("_calle"); o.location = (-2.9, -1.1, 0); o.rotation_euler = (0, 0, math.radians(200))   # capa de frente
        info.update(spot=(0.3, 0.7, 0.12), entrada=(-1.6, 0.7, 0.12), cam=((0.7, -4.6, 1.7), (0.2, 0.8, 1.1)))
    return info
