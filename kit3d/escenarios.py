# Escenarios 3D toon con capas de profundidad (frente / personaje / fondo / exterior) y variantes de hora.
# Uso: info = escenarios.build("living", "noche")  -> dict con 'spot' (dónde parar al personaje),
#      'cam' (cámara sugerida: ubicación y objetivo) y 'entrada' (de dónde entra caminando).
import math, random, bpy
from toon import toon, flat, pattern, sphere, capsule, box, empty, finish, c, sin_lineas
import props

HORAS = {
    #        sol energía, color sol,      ángulo,      mundo,          cielo ventana,   lámparas
    "dia":   dict(e=3.0, col=(1, .95, .85), rot=(50, -25, -35), world=(250, 235, 220), sky=(140, 205, 250), lamp=0.0),
    "tarde": dict(e=2.4, col=(1, .62, .4), rot=(75, -20, -60), world=(255, 185, 140), sky=(255, 170, 120), lamp=0.4),
    "noche": dict(e=0.9, col=(.55, .6, 1), rot=(55, -25, -35), world=(90, 95, 150), sky=(35, 45, 100), lamp=1.0),
}
ESCENARIOS = ["dormitorio", "living", "cocina", "calle", "aula", "oficina", "super", "laboratorio", "hospital", "espacio", "fondo", "carcel", "desierto", "bosque", "playa", "cancha", "banco", "techo", "piel"]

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
    p = bpy.data.lights.new("lamp", "POINT"); p.energy = energy * H["lamp"] * 0.55; p.color = col; p.shadow_soft_size = 1.5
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

EMOCION = {"feliz": (255, 205, 90), "triste": (110, 150, 220), "enojo": (235, 90, 80), "miedo": (150, 110, 200),
           "calma": (140, 210, 160), "sorpresa": (255, 150, 200), "neutral": (230, 225, 215)}

def build(name, hora="dia", color=None):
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
    elif name == "aula":
        cuarto(H, piso=(200, 170, 130), pared=(215, 235, 200), pared2=(195, 220, 185))
        box("pizarron", (0.2, 2.12, 1.55), (2.6, 0.06, 1.2), toon("pizarron", (50, 90, 70), 0.75), 0.014, 0.01)
        box("marco_piz", (0.2, 2.14, 1.55), (2.75, 0.04, 1.35), toon("madera", (150, 96, 70), 0.65), 0.012, 0.01)
        props.texto("tiza", None, "2 + 2 = ?", (0.2, 2.08, 1.6), 0.38, (245, 245, 235), extrude=0.0)
        box("escritorio_p", (1.6, 1.4, 0.4), (1.2, 0.6, 0.8), toon("madera", (150, 96, 70), 0.65), 0.014, 0.03)
        o = props.manzana("_a"); o.location = (1.8, 1.4, 0.8); o.scale = (1.3,) * 3
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.22, depth=0.04, location=(-1.6, 2.13, 2.5), rotation=(math.radians(90), 0, 0))
        finish(bpy.context.object, toon("reloj", (250, 250, 250), 0.8), 0.01, 0)
        box("aguja1", (-1.6, 2.1, 2.56), (0.02, 0.01, 0.13), flat("aguja", (30, 30, 36)), 0, 0)
        box("aguja2", (-1.53, 2.1, 2.5), (0.15, 0.01, 0.02), flat("aguja", (30, 30, 36)), 0, 0)
        for i, x in enumerate((-1.4, 1.5)):                                                                   # pupitres de frente
            m = props.mesa(f"_pup{i}", col=(200, 150, 100), w=0.8, dprof=0.55); m.location = (x, -0.9, 0); m.scale = (1, 1, 0.85)
            s2 = props.silla(f"_pup{i}"); s2.location = (x, -0.35, 0); s2.rotation_euler = (0, 0, math.radians(180))
        lampara((0, 0.5, 2.6), H, energy=150)
        info.update(spot=(-0.4, 0.9, 0), entrada=(-1.4, 0.7, 0), cam=((0.2, -4.6, 1.7), (-0.1, 1.0, 1.15)))
    elif name == "oficina":
        cuarto(H, piso=(150, 160, 175), pared=(225, 230, 240), pared2=(205, 212, 228), tablas=False)
        ventana(1.0, 1.7, 1.6, 1.4, H)
        box("escritorio", (-0.9, 1.55, 0.72), (1.6, 0.8, 0.06), toon("escritorio", (240, 240, 235), 0.8), 0.012, 0.01)
        for sx in (-1, 1): box(f"pata_e{sx}", (-0.9 + 0.75 * sx, 1.55, 0.36), (0.06, 0.7, 0.72), toon("metal", (90, 90, 100), 0.7), 0.008, 0.01)
        box("monitor", (-0.9, 1.75, 1.08), (0.7, 0.05, 0.42), toon("monitor", (40, 40, 50), 0.7), 0.01, 0.02)
        box("monitor_luz", (-0.9, 1.72, 1.08), (0.62, 0.01, 0.34), flat("monitor_luz", (110, 190, 255), 1.3), 0, 0)
        box("pie_mon", (-0.9, 1.78, 0.82), (0.08, 0.06, 0.16), toon("monitor", (40, 40, 50), 0.7), 0.006, 0.01)
        o = props.vaso("_o", liquido=(110, 70, 40)); o.location = (-0.35, 1.45, 0.75)
        box("archivero", (1.9, 1.85, 0.6), (0.6, 0.6, 1.2), toon("archivero", (150, 160, 175), 0.75), 0.012, 0.02)
        for k in range(3): box(f"cajon{k}", (1.9, 1.54, 0.25 + k * 0.38), (0.5, 0.02, 0.3), toon("archivero", (170, 180, 195), 0.75), 0.006, 0.01)
        planta((2.2, 1.0, 0), 1.3)
        box("panel", (1.7, -1.0, 0.75), (0.08, 1.6, 1.5), toon("panel", (120, 150, 190), 0.75), 0.014, 0.02)     # mampara de frente
        lampara((0, 0.6, 2.6), H, energy=140)
        info.update(spot=(0.0, 0.7, 0), entrada=(-1.4, 0.4, 0), cam=((0.2, -4.4, 1.6), (0.0, 1.0, 1.1)))
    elif name == "super":
        box("piso_s", (0, 1.0, -0.05), (12, 8, 0.1), toon("piso_s", (235, 235, 230), 0.8, False), 0, 0)
        for i in range(-12, 13): box(f"bx{i}", (i * 0.5, 1.0, 0.001), (0.01, 8, 0.002), flat("junta_s", (205, 205, 200)), 0, 0)
        box("pared_s", (0, 3.6, 1.9), (12, 0.1, 3.8), toon("pared_s", (250, 225, 160), 0.85, False), 0, 0)
        props.texto("cartel_s", None, "SÚPER", (0, 3.54, 3.0), 0.7, (220, 60, 60), extrude=0.02)
        r = random.Random(7); cols = [(230, 80, 70), (250, 200, 60), (90, 170, 230), (110, 200, 120), (240, 140, 60), (200, 120, 210), (250, 250, 250)]
        for g, gx in enumerate((-2.2, 2.2)):                                                                     # góndolas
            box(f"gondola{g}", (gx, 1.8, 0.9), (1.8, 0.6, 1.8), toon("gondola", (235, 235, 240), 0.8), 0.014, 0.02)
            for sh in range(4):
                z = 0.2 + sh * 0.42; box(f"estante{g}{sh}", (gx, 1.5, z), (1.8, 0.04, 0.03), toon("metal", (200, 200, 210), 0.75), 0.006, 0)
                x = gx - 0.8
                while x < gx + 0.8:
                    w = r.uniform(0.1, 0.2); h = r.uniform(0.18, 0.34); col = r.choice(cols)
                    box(f"prod{g}{sh}{x:.2f}", (x + w / 2, 1.58, z + 0.02 + h / 2), (w * 0.9, 0.2, h), toon(f"prod{col}", col, 0.75), 0.006, 0.01)
                    x += w
        box("heladera_s", (0, 3.2, 1.0), (2.0, 0.6, 2.0), toon("heladera_s", (200, 220, 235), 0.8), 0.014, 0.03)
        box("vidrio_s", (0, 2.89, 1.0), (1.85, 0.02, 1.8), flat("vidrio_s", (190, 230, 250), 1.05), 0.006, 0)
        for k in range(3):
            for j in range(5): box(f"leche{k}{j}", (-0.7 + j * 0.35, 3.1, 0.35 + k * 0.6), (0.15, 0.15, 0.3), toon(f"lec{j}", cols[(j + k) % 7], 0.75), 0.006, 0.01)
        # changuito en primer plano
        C = empty("changuito", (-1.2, -0.9, 0)); C.rotation_euler = (0, 0, math.radians(25))
        box("canasto", (0, 0, 0.75), (0.8, 0.5, 0.45), toon("canasto", (210, 60, 60), 0.72), 0.012, 0.02, C)
        box("manija_c", (0, 0.3, 1.05), (0.8, 0.04, 0.04), toon("metal", (60, 60, 70), 0.7), 0.006, 0.01, C)
        for sx in (-1, 1):
            for sy in (-1, 1): sphere(f"ruedita{sx}{sy}", (0.33 * sx, 0.2 * sy, 0.08), (0.07, 0.03, 0.07), toon("goma", (40, 40, 46), 0.7), C, 0.006, 16)
            capsule(f"pata_c{sx}", (0.33 * sx, 0, 0.55), 0.45, 0.02, toon("metal", (60, 60, 70), 0.7), C, 0.005)
        lampara((0, 1.0, 3.2), H, energy=180)
        info.update(spot=(0.0, 1.0, 0), entrada=(-1.0, 0.5, 0), cam=((0.2, -4.6, 1.7), (0.0, 1.4, 1.15)))
    elif name in ("laboratorio", "hospital"):
        lab = name == "laboratorio"
        cuarto(H, piso=(220, 230, 235), pared=(235, 245, 250) if lab else (215, 240, 235), pared2=(215, 230, 240) if lab else (195, 225, 220), tablas=False)
        for i in range(-8, 9): box(f"bl{i}", (i * 0.5, 0.5, 0.001), (0.01, 6, 0.002), flat("junta_l", (195, 205, 210)), 0, 0)
        if lab:
            box("mesada_l", (-0.4, 1.85, 0.45), (3.0, 0.6, 0.9), toon("mesada_l", (245, 245, 245), 0.8), 0.014, 0.02)
            box("tapa_l", (-0.4, 1.82, 0.92), (3.1, 0.68, 0.05), toon("tapa_l", (60, 60, 70), 0.7), 0.012, 0.01)
            for i, (x, col) in enumerate(((-1.5, (120, 220, 120)), (-1.1, (240, 90, 200)), (-0.7, (90, 170, 255)), (0.3, (255, 200, 60)))):
                bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.12, radius2=0.03, depth=0.26, location=(x, 1.8, 1.08))
                finish(bpy.context.object, toon("vidrio_l", (225, 240, 250), 0.85), 0.008, 0)
                bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.11, radius2=0.06, depth=0.12, location=(x, 1.8, 1.0))
                finish(bpy.context.object, flat(f"quimico{i}", col, 1.2), 0, 0)
                capsule(f"cuello_f{i}", (x, 1.8, 1.32), 0.12, 0.03, toon("vidrio_l", (225, 240, 250), 0.85), None, 0.006)
            M = empty("microscopio", (0.9, 1.8, 0.95))
            box("micro_base", (0, 0, 0.03), (0.3, 0.25, 0.06), toon("micro", (240, 240, 245), 0.8), 0.008, 0.01, M)
            capsule("micro_brazo", (0, 0.06, 0.45), 0.42, 0.04, toon("micro", (240, 240, 245), 0.8), M, 0.008)
            capsule("micro_tubo", (0, -0.05, 0.55), 0.25, 0.035, toon("micro_n", (50, 50, 60), 0.7), M, 0.008)
            box("pantalla_l", (1.2, 2.1, 1.75), (1.1, 0.06, 0.7), toon("monitor", (40, 40, 50), 0.7), 0.012, 0.02)
            box("grafico", (1.2, 2.06, 1.75), (1.0, 0.01, 0.6), flat("grafico", (40, 200, 140), 1.3), 0, 0)
            o = props.caja("_l", 0.45); o.location = (1.6, -0.7, 0)
        else:
            box("cama_h", (-1.3, 1.3, 0.45), (1.0, 2.0, 0.25), toon("cama_h", (250, 250, 252), 0.8), 0.014, 0.06)
            box("colchon_h", (-1.3, 1.3, 0.62), (0.95, 1.95, 0.14), toon("sabana_h", (170, 215, 235), 0.8), 0.012, 0.05)
            box("almohada_h", (-1.3, 2.05, 0.75), (0.7, 0.35, 0.14), toon("almohada", (255, 250, 240), 0.8), 0.012, 0.06)
            for sy in (-1, 1): box(f"baranda{sy}", (-0.78, 1.3 + 0.5 * sy, 0.8), (0.04, 0.7, 0.25), toon("metal", (200, 200, 210), 0.75), 0.006, 0.01)
            for sx in (-1, 1):
                for sy in (-1, 1): capsule(f"pata_h{sx}{sy}", (-1.3 + 0.42 * sx, 1.3 + 0.9 * sy, 0.35), 0.3, 0.03, toon("metal", (200, 200, 210), 0.75), None, 0.005)
            capsule("suero_pie", (-0.4, 1.9, 1.9), 1.9, 0.025, toon("metal", (200, 200, 210), 0.75))
            sphere("suero", (-0.4, 1.9, 1.75), (0.1, 0.05, 0.16), toon("suero", (210, 235, 250), 0.85), None, 0.008, 20)
            box("monitor_h", (0.4, 2.05, 1.6), (0.6, 0.15, 0.45), toon("monitor", (40, 40, 50), 0.7), 0.01, 0.02)
            box("ecg", (0.4, 1.97, 1.6), (0.5, 0.01, 0.35), flat("ecg", (30, 60, 50), 1.0), 0, 0)
            props.texto("ecg_t", None, "♥ 72", (0.4, 1.955, 1.6), 0.15, (80, 255, 150), extrude=0.0)
            box("cortina", (1.7, 1.2, 1.3), (0.05, 1.8, 2.4), pattern("cortina", (150, 200, 220), (180, 220, 235), "rayas", 4.0), 0.012, 0.02)
            cuadro(0.0, 2.2, col=(240, 190, 150))
            planta((-2.2, -0.8, 0), 1.5)
        lampara((0, 0.6, 2.6), H, energy=150)
        info.update(spot=(0.1, 0.6, 0), entrada=(-1.3, 0.3, 0), cam=((0.2, -4.4, 1.6), (0.0, 1.0, 1.1)))
    elif name == "espacio":
        S.world.node_tree.nodes["Background"].inputs[0].default_value = c(20, 20, 45)
        box("cielo_e", (0, 9, 3), (30, 0.1, 18), flat("cielo_e", (18, 16, 45), 1.0), 0, 0)
        r = random.Random(11)
        for i in range(90): sphere(f"st{i}", (r.uniform(-9, 9), 8.8, r.uniform(-2, 10)), (0.035,) * 3, flat("estrella", (255, 255, 230), 3), None, 0, 8)
        sphere("planeta", (-2.6, 8.0, 4.6), (1.6, 1.6, 1.6), toon("planeta", (240, 150, 90), 0.6), None, 0.03, 40)
        bpy.ops.mesh.primitive_torus_add(major_radius=2.5, minor_radius=0.12, location=(-2.6, 8.0, 4.6), rotation=(math.radians(70), math.radians(-15), 0))
        finish(bpy.context.object, toon("anillo", (250, 220, 150), 0.7), 0.01, 0)
        sphere("tierra", (3.0, 8.4, 6.0), (0.7, 0.7, 0.7), toon("tierra", (90, 150, 230), 0.6), None, 0.02, 32)
        sphere("tierra_c", (3.1, 7.75, 6.15), (0.35, 0.08, 0.25), toon("tierra_c", (110, 200, 110), 0.6), None, 0, 20)
        box("luna_suelo", (0, 1.0, -0.1), (30, 14, 0.2), toon("luna", (200, 200, 210), 0.7, False), 0, 0)
        for i in range(14):
            x, y, rr = r.uniform(-5, 5), r.uniform(-1.5, 6), r.uniform(0.2, 0.6)
            if abs(x) < 1.2 and -0.5 < y < 1.5: continue
            sphere(f"crater{i}", (x, y, 0.0), (rr, rr, 0.05), toon("crater", (160, 160, 175), 0.7), None, 0.01, 24)
        sphere("roca", (1.6, -0.6, 0.15), (0.4, 0.35, 0.3), toon("roca", (150, 150, 165), 0.65), None, 0.014, 20)
        capsule("bandera_m", (-1.4, 1.5, 1.6), 1.6, 0.025, toon("metal", (220, 220, 230), 0.75))
        box("bandera", (-1.1, 1.5, 1.4), (0.55, 0.02, 0.35), toon("bandera", (250, 200, 60), 0.75), 0.008, 0.005)
        info.update(spot=(0.1, 0.5, 0), entrada=(-1.4, 0.4, 0), cam=((0.2, -3.6, 1.5), (0.0, 1.0, 1.2)))
    elif name == "fondo":
        col = tuple(color) if color else (255, 205, 90)
        S.world.node_tree.nodes["Background"].inputs[0].default_value = c(*col)
        box("fondo_piso", (0, 1.0, -0.05), (20, 12, 0.1), flat("fondo_p", col, 1.0), 0, 0)
        box("fondo_pared", (0, 4.0, 3.0), (20, 0.1, 8), flat("fondo_w", col, 1.0), 0, 0)
        sphere("sombra", (0.1, 0.45, 0.001), (0.5, 0.35, 0.001), flat("sombra", (230, 175, 70), 1.0), None, 0, 32)
        info.update(spot=(0.1, 0.45, 0), entrada=(-1.4, 0.45, 0), cam=((0.0, -3.4, 1.3), (0.0, 0.6, 1.0)))
    elif name == "carcel":
        cuarto(H, piso=(150, 150, 155), pared=(185, 185, 190), pared2=(165, 165, 172), tablas=False)
        box("ladrillos", (0, 2.14, 1.8), (8, 0.02, 3.8), pattern("ladrillo", (185, 185, 190), (165, 165, 172), "cuadros", 3.0), 0, 0)
        box("ventanita", (0.9, 2.12, 2.4), (0.7, 0.06, 0.45), flat("cielo_" + str(H["sky"]), H["sky"], 1.1), 0.01, 0)
        for i in range(4): capsule(f"reja_v{i}", (0.65 + i * 0.17, 2.08, 2.62), 0.44, 0.015, toon("reja", (70, 70, 80), 0.7), None, 0.006)
        m = toon("cucheta", (110, 120, 130), 0.7)
        for z in (0.4, 1.3):
            box(f"cucheta{z}", (-1.5, 1.6, z), (1.0, 1.9, 0.12), m, 0.012, 0.02)
            box(f"colch{z}", (-1.5, 1.6, z + 0.1), (0.95, 1.85, 0.1), toon("colchon_c", (230, 225, 200), 0.78), 0.01, 0.04)
        for sx in (-1, 1): capsule(f"poste{sx}", (-1.5 + 0.48 * sx, 0.68, 1.6), 1.6, 0.03, m, None, 0.008)
        box("inodoro", (1.6, 1.8, 0.25), (0.45, 0.5, 0.5), toon("inodoro", (245, 245, 250), 0.8), 0.012, 0.1)
        for i in range(-6, 7): capsule(f"barrote{i}", (i * 0.36, -1.1, 3.0), 3.0, 0.035, toon("barrote", (60, 60, 72), 0.7), None, 0.01)   # rejas de frente
        box("travesano", (0, -1.1, 1.2), (5, 0.06, 0.08), toon("barrote", (60, 60, 72), 0.7), 0.01, 0.01)
        lampara((0, 0.6, 2.6), H, energy=100)
        info.update(spot=(0.0, 0.7, 0), entrada=(-1.2, 0.5, 0), cam=((0.2, -4.4, 1.6), (0.0, 1.0, 1.1)))
    elif name in ("desierto", "playa", "bosque", "cancha", "techo"):
        r = random.Random(name)
        box("cielo_x", (0, 12, 4), (40, 0.1, 18), flat("cielo_x", H["sky"], 1.0), 0, 0)
        if H["lamp"] >= 1:
            for i in range(20): sphere(f"star{i}", (r.uniform(-12, 12), 11.8, r.uniform(4, 11)), (0.05, 0.01, 0.05), flat("estrella", (255, 255, 230), 3), None, 0, 8)
        else:
            sphere("sol_x", (3.5, 11.7, 8.0), (0.9, 0.05, 0.9), flat("sol_x", (255, 230, 120), 2.0), None, 0, 32)
        info.update(spot=(0.0, 1.0, 0), entrada=(-1.4, 0.7, 0), cam=((0.3, -4.6, 1.7), (0.0, 1.3, 1.15)))
        if name == "desierto":
            box("arena", (0, 4, -0.05), (40, 18, 0.1), toon("arena", (240, 205, 140), 0.8, False), 0, 0)
            for i, (x, y, sx_, sz) in enumerate(((-4, 9, 5, 1.8), (3, 10, 6, 2.4), (8, 8, 4, 1.4), (-9, 7, 5, 1.6))):
                sphere(f"duna{i}", (x, y, 0), (sx_, 2.5, sz), toon("duna", (235, 190, 120), 0.75), None, 0.02, 32)
            for i in range(-3, 4): box(f"monte{i}", (i * 4, 11.5, 1.5), (3.8, 0.1, r.uniform(2, 4)), flat("monte", (210, 160, 140), 1.0), 0, 0)
            def cactus(x, y, s):
                m = toon("cactus", (90, 170, 90), 0.7)
                capsule(f"cac{x}", (x, y, 1.6 * s), 1.6 * s, 0.17 * s, m)
                for sx_ in (-1, 1):
                    capsule(f"cac_b{x}{sx_}", (x + 0.32 * s * sx_, y, (1.25 if sx_ < 0 else 1.05) * s), 0.45 * s, 0.1 * s, m)
                    box(f"cac_u{x}{sx_}", (x + 0.17 * s * sx_, y, (0.85 if sx_ < 0 else 0.65) * s), (0.35 * s, 0.18 * s, 0.18 * s), m, 0.012, 0.08 * s)
            cactus(-1.9, 1.8, 1.2); cactus(2.3, 3.5, 1.0); cactus(-1.6, -1.2, 0.9)                                   # el último, de frente
            for i in range(5): sphere(f"piedra{i}", (r.uniform(-3, 3), r.uniform(0.5, 4), 0.05), (r.uniform(0.1, 0.3),) * 2 + (0.12,), toon("piedra", (170, 140, 120), 0.7), None, 0.012, 16)
        elif name == "playa":
            box("arena", (0, 0.5, -0.05), (40, 6, 0.1), toon("arena", (245, 220, 160), 0.8, False), 0, 0)
            box("mar", (0, 7, -0.02), (40, 9, 0.02), toon("mar", (80, 170, 220), 0.85, False), 0, 0)
            box("orilla", (0, 3.4, -0.01), (40, 0.6, 0.02), flat("espuma", (240, 250, 255), 1.0), 0, 0)
            for i in range(14): box(f"ola{i}", (r.uniform(-8, 8), r.uniform(4.5, 10), 0.01), (r.uniform(0.6, 1.4), 0.06, 0.01), flat("espuma", (240, 250, 255), 1.0), 0, 0)
            capsule("palo_som", (2.0, 2.4, 2.2), 2.2, 0.03, toon("palo", (240, 240, 240), 0.8))
            bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=1.0, radius2=0.02, depth=0.45, location=(2.0, 2.4, 2.3))
            finish(bpy.context.object, pattern("sombrilla", (230, 70, 70), (250, 250, 250), "rayas", 6.0), 0.012, 0)
            box("toalla", (1.1, 1.2, 0.01), (0.8, 1.6, 0.01), pattern("toalla", (80, 140, 230), (250, 220, 80), "rayas", 6.0), 0.006, 0)
            tr = empty("palmera", (-2.4, 2.4, 0)); p = tr
            for i in range(5):
                capsule(f"tronco_p{i}", (0, 0, 0.6), 0.6, 0.12 - 0.012 * i, toon("tronco_p", (170, 120, 80), 0.7), p, 0.01).location = (0, 0, 0.3)
                n2 = empty(f"tp{i}", (0, 0, 0.58), p); n2.rotation_euler = (0, math.radians(7), 0); p = n2
            for k in range(6):
                h = empty(f"hoja_p{k}", (0, 0, 0.1), p); h.rotation_euler = (math.radians(55), 0, math.radians(60 * k))
                sphere(f"hoja_pm{k}", (0, 0.55, 0), (0.18, 0.6, 0.04), toon("hoja_p", (80, 170, 80), 0.7), h, 0.01, 20)
            sphere("pelota", (-0.9, -0.6, 0.18), (0.18,) * 3, pattern("pelota", (250, 250, 250), (240, 80, 80), "rayas", 9.0), None, 0.01, 24)
        elif name == "bosque":
            box("pasto", (0, 5, -0.05), (40, 20, 0.1), toon("pasto", (120, 190, 100), 0.8, False), 0, 0)
            for i in range(26):
                x, y = r.uniform(-7, 7), r.uniform(1.8, 11)
                if abs(x) < 1.2 and y < 3: continue
                s2 = r.uniform(0.8, 1.5); tr = toon("tronco", (130, 90, 60), 0.7)
                capsule(f"tr{i}", (x, y, 1.4 * s2), 1.4 * s2, 0.12 * s2, tr)
                if r.random() < 0.5:
                    for k in range(3): bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.8 * s2 - 0.18 * k, radius2=0, depth=0.9 * s2, location=(x, y, (1.2 + 0.5 * k) * s2)); finish(bpy.context.object, toon("pino", (60, 140, 80), 0.7), 0.014, 0)
                else:
                    sphere(f"copa_b{i}", (x, y, 1.9 * s2), (0.8 * s2,) * 3, toon("copa_b", (90, 170, 90), 0.7), None, 0.014, 24)
            for i in range(6): sphere(f"arbusto{i}", (r.uniform(-3, 3), r.uniform(1.2, 2.5), 0.2), (0.4, 0.3, 0.3), toon("arbusto", (80, 160, 80), 0.7), None, 0.012, 20)
            for i in range(4):
                x, y = r.uniform(-1.8, 1.8), r.uniform(0.6, 1.6); capsule(f"hongo_p{i}", (x, y, 0.15), 0.15, 0.03, toon("hongo_p", (250, 240, 220), 0.8), None, 0.006)
                sphere(f"hongo{i}", (x, y, 0.17), (0.1, 0.1, 0.06), pattern("hongo", (230, 60, 60), (255, 255, 255), "lunares", 25.0), None, 0.008, 20)
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.25, depth=2.0, location=(1.2, -1.0, 0.25), rotation=(0, math.radians(90), math.radians(20)))
            finish(bpy.context.object, toon("tronco", (130, 90, 60), 0.7), 0.014, 0)                                   # tronco caído de frente
        elif name == "cancha":
            box("cesped", (0, 4, -0.05), (40, 20, 0.1), pattern("cesped", (90, 170, 80), (110, 190, 95), "rayas", 0.6), 0, 0)
            box("linea_m", (0, 2.4, 0.003), (14, 0.08, 0.004), flat("linea", (250, 250, 250)), 0, 0)
            bpy.ops.mesh.primitive_torus_add(major_radius=1.8, minor_radius=0.04, location=(0, 2.4, 0.003)); o = bpy.context.object; o.scale = (1, 1, 0.02); finish(o, flat("linea", (250, 250, 250)), 0, 0)
            w = toon("arco", (250, 250, 250), 0.85)
            for sx in (-1, 1): capsule(f"palo_a{sx}", (2.6 + 1.2 * sx, 4.0, 1.4), 1.4, 0.05, w)
            o = capsule("travesano_a", (2.6 - 1.2, 4.0, 1.4), 2.4, 0.05, w); o.rotation_euler = (0, math.radians(-90), 0); o.location = (2.6, 4.0, 1.4)
            box("red", (2.6, 4.5, 0.7), (2.4, 0.02, 1.4), pattern("red", (235, 235, 240), (190, 200, 210), "cuadros", 12.0), 0, 0)
            for k in range(5):
                box(f"tribuna{k}", (0, 8 + k * 0.6, 0.4 + k * 0.5), (16, 0.6, 0.8 + k * 1.0), toon("tribuna", (150, 160, 180), 0.75), 0.012, 0)
                for j in range(40): sphere(f"hincha{k}{j}", (-7.8 + j * 0.4 + r.uniform(-0.1, 0.1), 7.75 + k * 0.6, 0.85 + k * 1.0), (0.12,) * 3, flat(f"hincha{j % 5}", [(230, 80, 80), (80, 130, 230), (250, 210, 70), (250, 250, 250), (120, 200, 120)][(j + k) % 5]), None, 0, 10)
            for sx in (-1, 1):
                capsule(f"torre{sx}", (6.5 * sx, 7.0, 6.0), 6.0, 0.1, toon("metal", (120, 120, 130), 0.7))
                box(f"reflector{sx}", (6.5 * sx, 6.9, 6.2), (1.0, 0.1, 0.6), flat("reflector", (255, 250, 220), 4.0 if H["lamp"] else 1.2), 0.01, 0)
                if H["lamp"]:
                    for k, rr in enumerate((1.0, 1.6)):
                        sin_lineas(sphere(f"halo{sx}{k}", (6.5 * sx, 6.85, 6.2), (rr, 0.02, rr * 0.7), flat(f"halo{k}", (255, 245, 200) if k == 0 else (200, 200, 170), 1.0), None, 0, 32))
                if H["lamp"]:
                    sp = bpy.data.lights.new("ref", "SPOT"); sp.energy = 2500; sp.spot_size = math.radians(70)
                    o = bpy.data.objects.new("ref", sp); bpy.context.scene.collection.objects.link(o); o.location = (6.5 * sx, 6.5, 6.0); o.rotation_euler = (math.radians(-55), math.radians(30 * sx), 0)
            sphere("pelota", (-0.9, -0.5, 0.16), (0.16,) * 3, pattern("pelota", (250, 250, 250), (40, 40, 46), "cuadros", 14.0), None, 0.01, 24)
            info.update(spot=(0.0, 1.0, 0), entrada=(-1.4, 0.7, 0), cam=((0.2, -4.4, 1.6), (0.0, 1.4, 1.2)))
        elif name == "techo":
            if H["lamp"] >= 1:
                sphere("luna_t", (-3.0, 11.6, 7.5), (0.8, 0.05, 0.8), flat("luna", (255, 245, 210), 2.2), None, 0, 32)
                sphere("luna_c", (-2.75, 11.55, 7.7), (0.15, 0.03, 0.15), flat("crater_l", (235, 225, 190), 1.6), None, 0, 16)
            box("losa", (0, 1.5, -0.05), (12, 7, 0.1), toon("losa", (190, 185, 180), 0.8, False), 0, 0)
            box("borde", (0, 4.9, 0.25), (12, 0.2, 0.5), toon("borde", (220, 210, 200), 0.8), 0.012, 0.02)
            for i in range(3):
                for j in range(2):
                    P = empty(f"panel{i}{j}", (-2.4 + i * 1.6, 2.8 + j * 1.2, 0.35)); P.rotation_euler = (math.radians(-25), 0, 0)
                    box(f"panel_c{i}{j}", (0, 0, 0), (1.4, 1.0, 0.05), toon("panel_s", (40, 70, 140), 0.75), 0.01, 0.01, P)
                    for k in range(1, 4): box(f"pl{i}{j}{k}", (-0.7 + k * 0.35, 0, 0.03), (0.015, 1.0, 0.01), flat("grilla", (170, 190, 230)), 0, 0, P)
                    capsule(f"pata_p{i}{j}", (-2.4 + i * 1.6, 3.2 + j * 1.2, 0.5), 0.5, 0.03, toon("metal", (150, 150, 160), 0.7))
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.5, depth=1.2, location=(2.6, 1.6, 0.6))
            finish(bpy.context.object, toon("tanque", (80, 110, 170), 0.72), 0.014, 0)
            capsule("antena_t", (-3.0, 1.0, 2.2), 2.2, 0.03, toon("metal", (150, 150, 160), 0.7))
            cols = [(240, 170, 120), (170, 200, 230), (240, 220, 150), (200, 160, 200)]
            for i in range(-4, 5): box(f"edif_l{i}", (i * 2.0, 9.0, 1.0), (1.9, 1.0, r.uniform(2.5, 6.0)), toon(f"edl{i % 4}", cols[i % 4], 0.78), 0.012, 0)
            info.update(spot=(-0.3, 1.2, 0), entrada=(-1.5, 0.8, 0), cam=((0.3, -3.6, 1.8), (0.0, 1.6, 1.1)))
    elif name == "banco":
        cuarto(H, piso=(230, 225, 215), pared=(235, 225, 200), pared2=(220, 210, 185), tablas=False)
        box("marmol", (0, 0.5, 0.001), (8, 6, 0.002), pattern("marmol", (235, 230, 220), (215, 210, 200), "cuadros", 2.0), 0, 0)
        props.texto("cartel_b", None, "BANCO", (0, 2.13, 2.9), 0.45, (40, 70, 140), extrude=0.02)
        box("mostrador", (0.7, 1.6, 0.55), (3.2, 0.5, 1.1), toon("mostrador", (120, 80, 60), 0.7), 0.014, 0.02)
        for i in range(3):
            box(f"vidrio_b{i}", (-0.3 + i * 1.0, 1.4, 1.55), (0.85, 0.02, 0.9), toon("vidrio_b", (210, 235, 245), 0.9), 0.006, 0)
            box(f"marco_b{i}", (-0.3 + i * 1.0, 1.4, 2.02), (0.95, 0.06, 0.06), toon("mostrador", (120, 80, 60), 0.7), 0.006, 0.01)
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.85, depth=0.2, location=(-1.8, 2.05, 1.2), rotation=(math.radians(90), 0, 0))
        finish(bpy.context.object, toon("boveda", (160, 165, 175), 0.7), 0.016, 0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.18, depth=0.1, location=(-1.8, 1.92, 1.2), rotation=(math.radians(90), 0, 0))
        finish(bpy.context.object, toon("oro", (240, 200, 70), 0.7), 0.008, 0)
        for k in range(4):
            o = capsule(f"rayo{k}", (-1.8, 1.88, 1.2), 0.5, 0.025, toon("oro", (240, 200, 70), 0.7), None, 0.006)
            o.location = (-1.8, 1.88, 1.2); o.rotation_euler = (0, math.radians(45 + 90 * k), 0)
        for i, x in enumerate((-1.2, -0.2, 0.8)):                                                                        # fila con postes
            capsule(f"poste_f{i}", (x, -0.4, 0.9), 0.9, 0.04, toon("oro", (240, 200, 70), 0.7))
            if i < 2: o = capsule(f"cinta_f{i}", (x, -0.4, 0.85), 1.0, 0.025, toon("cinta_f", (200, 40, 60), 0.7)); o.rotation_euler = (0, math.radians(-90), 0); o.location = (x + 0.5, -0.4, 0.85)
        planta((2.3, 1.7, 0), 1.4)
        lampara((0, 0.6, 2.8), H, energy=140)
        info.update(spot=(0.2, 0.6, 0), entrada=(-1.3, 0.4, 0), cam=((0.2, -4.4, 1.6), (0.0, 1.0, 1.15)))
    elif name == "piel":
        S.world.node_tree.nodes["Background"].inputs[0].default_value = c(255, 225, 200)
        r = random.Random(5); sk = toon("piel_g", (245, 195, 165), 0.8, False)
        box("piel_base", (0, 3, -0.1), (30, 16, 0.2), sk, 0, 0)
        for i in range(60):
            x, y = r.uniform(-6, 6), r.uniform(-1.5, 9); s2 = r.uniform(0.4, 1.1)
            sphere(f"celula{i}", (x, y, -0.05), (s2, s2 * 0.9, 0.18), toon("celula", (240, 185, 155), 0.78), None, 0.012, 24)
        for i in range(16):
            x, y = r.uniform(-5, 5), r.uniform(-0.5, 8)
            sphere(f"poro{i}", (x, y, 0.08), (0.14, 0.12, 0.02), flat("poro", (170, 110, 90)), None, 0.006, 20)
            o = capsule(f"pelo_g{i}", (x, y, 2.2), 2.2, 0.06, toon("pelo_g", (90, 60, 45), 0.7), None, 0.01)
            o.rotation_euler = (math.radians(r.uniform(-25, 25)), math.radians(r.uniform(-25, 25)), 0)
        box("cielo_p", (0, 10, 3), (30, 0.1, 12), flat("cielo_p", (255, 215, 190), 1.0), 0, 0)
        info.update(spot=(0.0, 0.8, 0.1), entrada=(-1.5, 0.6, 0.1), cam=((0.0, -3.4, 1.4), (0.0, 1.2, 0.5)))
    return info
