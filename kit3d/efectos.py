# Efectos animados. Cada función crea el efecto y devuelve una función update(t) que lo deja en el instante t (s)
# medido desde que empieza. Fuera de su duración el efecto queda oculto.
import math, random, bpy
from toon import toon, flat, sphere, capsule, box, empty, finish, sin_lineas
from props import texto
import props

def _show(objs, v):
    for o in objs:
        o.hide_render = not v
        for ch in o.children_recursive: ch.hide_render = not v

def poof(loc, tag="", col=(250, 250, 250), dur=0.6, size=0.5):
    """Nube que aparece y se desvanece (aparición/desaparición de un personaje u objeto)."""
    P = empty("poof" + tag, loc); r = random.Random(tag); parts = []
    m = toon("poof", col, 0.82)
    for i in range(9):
        a = 2 * math.pi * i / 9 + r.random() * 0.4; e = r.uniform(-0.6, 0.8)
        d = (math.cos(a) * math.cos(e), -0.2, math.sin(e) + 0.3)
        parts.append((sphere(f"poof{i}{tag}", (0, 0, 0), (1, 1, 1), m, P, 0.01, 20), d, r.uniform(0.7, 1.2)))
    def update(t):
        u = t / dur; _show([P], 0 <= u <= 1)
        if not 0 <= u <= 1: return
        grow = min(1, u * 6) * (1 - u) ** 0.6; spread = 0.3 + 0.7 * (1 - (1 - u) ** 3)
        for o, d, k in parts:
            o.location = tuple(size * spread * c for c in d); o.scale = (size * 0.3 * k * grow,) * 3
    update.root = P
    return update

def brillo(loc, tag="", col=(255, 215, 60), size=0.25):
    """Destello de 4 puntas que titila (algo valioso, idea, limpio)."""
    P = empty("brillo" + tag, loc); m = flat("brillo_fx", col, 1.6)
    for i, rot in enumerate((0, 90)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=4, radius=1, depth=0.01)
        o = bpy.context.object; o.name = f"brillo{i}{tag}"; o.parent = P
        o.rotation_euler = (math.radians(90), math.radians(rot), 0); o.scale = (0.18, 1, 1)
        finish(o, m, 0.0, 0)
    def update(t):
        k = 0.55 + 0.45 * abs(math.sin(t * 6)); P.scale = (size * k,) * 3; P.rotation_euler = (0, math.radians(20 * t), 0)
        _show([P], t >= 0)
    update.root = P
    return update

def impacto(loc, tag="", col=(255, 220, 60), col2=(255, 120, 40), size=0.6, dur=0.5):
    """Estrella de golpe/choque estilo cómic."""
    P = empty("impacto" + tag, loc)
    for j, (c, s, y) in enumerate(((col2, 1.0, 0.0), (col, 0.65, -0.01))):
        bm_v = []; n = 10
        for i in range(2 * n):
            rr = s if i % 2 == 0 else s * 0.5; a = math.pi * i / n
            bm_v.append((math.cos(a) * rr, y, math.sin(a) * rr))
        me = bpy.data.meshes.new(f"estrella{j}{tag}"); me.from_pydata(bm_v + [(0, y, 0)], [], [(k, (k + 1) % (2 * n), 2 * n) for k in range(2 * n)])
        o = bpy.data.objects.new(f"estrella{j}{tag}", me); bpy.context.scene.collection.objects.link(o); o.parent = P
        me.materials.append(flat(f"impacto{j}", c, 1.2))
    def update(t):
        u = t / dur; _show([P], 0 <= u <= 1)
        if 0 <= u <= 1:
            k = math.sin(math.pi * min(1, u * 1.6)) if u < 0.6 else (1 - u) / 0.4 * 0.9
            P.scale = (size * max(0.01, k),) * 3; P.rotation_euler = (0, math.radians(15 * u), 0)
    update.root = P
    return update

def humo(loc, tag="", col=(170, 170, 180), dur=2.0, n=7):
    """Bocanadas de humo que suben y se agrandan."""
    P = empty("humo" + tag, loc); r = random.Random("h" + tag); m = toon("humo", col, 0.8); parts = []
    for i in range(n):
        parts.append((sphere(f"humo{i}{tag}", (0, 0, 0), (1, 1, 1), m, P, 0.01, 20), i / n, r.uniform(-0.1, 0.1)))
    def update(t):
        _show([P], t >= 0)
        for o, ph, dx in parts:
            u = ((t / dur) + ph) % 1.0
            o.location = (dx + 0.08 * math.sin(u * 6 + ph * 9), 0, u * 0.9); s = 0.06 + 0.16 * u
            o.scale = (s * (1 - u ** 4),) * 3
    update.root = P
    return update

def lluvia(center, tag="", w=4.0, h=4.0, n=60, col=(150, 190, 240), vel=6.0):
    """Gotas que caen en loop dentro de un área w x h frente a la cámara."""
    P = empty("lluvia" + tag, center); r = random.Random("ll" + tag); m = flat("gota", col, 1.0); drops = []
    for i in range(n):
        o = capsule(f"gota{i}{tag}", (0, 0, 0.1), 0.2, 0.014, m, P, 0)
        drops.append((o, r.uniform(-w / 2, w / 2), r.uniform(-0.6, 0.6), r.random()))
    sin_lineas(P)
    def update(t):
        _show([P], t >= 0)
        for o, x, y, ph in drops:
            z = h / 2 - ((t * vel / h + ph) % 1.0) * h
            o.location = (x, y, z)
    update.root = P
    return update

def confeti(center, tag="", w=3.0, h=3.5, n=50):
    P = empty("confeti" + tag, center); r = random.Random("cf" + tag); bits = []
    cols = [(255, 90, 90), (255, 210, 60), (90, 200, 120), (90, 150, 255), (220, 110, 230)]
    for i in range(n):
        o = box(f"conf{i}{tag}", (0, 0, 0), (0.05, 0.005, 0.03), flat(f"conf{i % 5}", cols[i % 5], 1.05), 0, 0, P)
        bits.append((o, r.uniform(-w / 2, w / 2), r.uniform(-0.5, 0.5), r.random(), r.uniform(2, 6)))
    sin_lineas(P)
    def update(t):
        _show([P], t >= 0)
        for o, x, y, ph, sp in bits:
            u = (t * 0.35 + ph) % 1.0
            o.location = (x + 0.1 * math.sin(t * sp + ph * 9), y, h / 2 - u * h); o.rotation_euler = (t * sp, t * sp * 0.7, 0)
    update.root = P
    return update

def signo(loc, txt="!", tag="", col=(255, 220, 60), size=0.5, dur=None):
    """Signo de cómic sobre la cabeza: '!', '?', '!?', '...'"""
    P = empty("signo" + tag, loc)
    o = texto("signo_t" + tag, P, txt, (0, 0, 0), 1.0, col, extrude=0.04)
    sh = texto("signo_s" + tag, P, txt, (0.04, 0.03, -0.04), 1.0, (40, 20, 30), extrude=0.04)
    def update(t):
        vis = t >= 0 and (dur is None or t <= dur); _show([P], vis)
        if vis:
            pop = min(1, t / 0.15); k = pop * (1 + 0.25 * math.sin(math.pi * min(1, t / 0.3)))
            P.scale = (size * k,) * 3; P.rotation_euler = (0, math.radians(8 * math.sin(t * 7)), 0)
    update.root = P
    return update

def cuenta_regresiva(loc, desde=3, tag="", col=(255, 255, 255), size=0.9):
    """Número grande que cuenta hacia atrás (1 por segundo) con un pop en cada cambio; al final muestra '¡YA!'."""
    P = empty("cuenta" + tag, loc)
    o = texto("cuenta_t" + tag, P, str(desde), (0, 0, 0), 1.0, col, extrude=0.05)
    sh = texto("cuenta_s" + tag, P, str(desde), (0.05, 0.04, -0.05), 1.0, (40, 20, 30), extrude=0.05)
    def update(t):
        _show([P], t >= 0)
        if t < 0: return
        n = desde - int(t); txt = str(n) if n > 0 else "¡YA!"
        o.data.body = txt; sh.data.body = txt
        u = t % 1.0; k = 1 + 0.35 * math.exp(-u * 8)
        P.scale = (size * k,) * 3
    update.root = P
    return update

def barra(loc, tag="", w=1.6, h=0.18, col=(90, 200, 120), fondo=(255, 255, 255), dur=3.0, meta=1.0):
    """Barra de porcentaje que se llena hasta 'meta' (0..1) en 'dur' segundos, con el número arriba."""
    P = empty("barra" + tag, loc)
    box("barra_f" + tag, (0, 0.02, 0), (w, 0.02, h), flat("barra_fondo", fondo, 1.0), 0.008, 0, P)
    B = empty("barra_piv" + tag, (-w / 2, 0, 0), P)
    box("barra_l" + tag, (0.5, 0, 0), (1.0, 0.02, h * 0.8), flat("barra_llena" + tag, col, 1.1), 0, 0, B)
    pct = texto("barra_t" + tag, P, "0%", (0, -0.01, h * 1.2), h * 1.6, (40, 20, 30), extrude=0.0)
    def update(t):
        _show([P], t >= 0)
        if t < 0: return
        v = meta * (1 - (1 - min(1, t / dur)) ** 3)
        B.scale = (max(0.001, v * w * 0.98), 1, 1); pct.data.body = f"{int(round(v * 100))}%"
    update.root = P
    return update

def _globo_base(P, w, h, tag, col=(255, 255, 255)):
    m = toon("globo" + str(col), col, 0.9)
    sphere("globo_c" + tag, (0, 0, 0), (w / 2, 0.04, h / 2), m, P, 0.012, 32)
    return m

def globo(loc, tag="", txt="¡Hola!", size=1.0, lado=1):
    """Globo de diálogo de cómic con texto (sobre un personaje)."""
    P = empty("globo" + tag, loc); w = max(0.6, 0.12 * len(txt) + 0.3)
    m = _globo_base(P, w, 0.34, tag)
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.08, radius2=0, depth=0.02, location=(-0.12 * lado, 0, -0.2), rotation=(math.radians(90), 0, math.radians(180)))
    o = bpy.context.object; o.parent = P; o.scale = (1, 1.5, 1); finish(o, m, 0.008, 0)
    texto("globo_t" + tag, P, txt, (0, -0.06, 0), 0.19, (30, 20, 30), extrude=0.0)
    def update(t):
        _show([P], t >= 0)
        if t >= 0: k = min(1, t / 0.15); P.scale = (size * (k + 0.15 * math.sin(math.pi * k)),) * 3
    update.root = P
    return update

def nube_pensamiento(loc, tag="", txt="...", size=1.0):
    """Nube de pensamiento con burbujitas que aparecen desde la cabeza."""
    P = empty("nube_p" + tag, loc); m = toon("nube_p", (255, 255, 255), 0.9)
    w = max(0.6, 0.11 * len(txt) + 0.3)
    for i, (x, z, r) in enumerate(((-w * 0.3, 0.02, 0.18), (0, 0.08, 0.22), (w * 0.3, 0.02, 0.18), (-w * 0.15, -0.08, 0.17), (w * 0.15, -0.08, 0.17))):
        sphere(f"nube_b{i}{tag}", (x, 0.02, z), (r * w / 0.6, 0.04, r), m, P, 0.012, 24)
    dots = [sphere(f"nube_d{i}{tag}", (-0.25 - 0.1 * i, 0.02, -0.25 - 0.12 * i), (0.05 - 0.012 * i,) * 3, m, P, 0.008, 16) for i in range(3)]
    texto("nube_t" + tag, P, txt, (0, -0.06, 0.0), 0.19, (30, 20, 30), extrude=0.0)
    def update(t):
        _show([P], t >= 0)
        if t < 0: return
        for i, d in enumerate(dots): d.hide_render = t < 0.1 * (2 - i)
        k = min(1, max(0, (t - 0.25) / 0.2)); P.scale = (size,) * 3
        for ch in P.children:
            if ch.name.startswith(("nube_b", "nube_t")): ch.hide_render = k <= 0
    update.root = P
    return update

def bateria(loc, tag="", puntos=((0, 5),), size=1.0):
    """Pila sobre la cabeza que cambia de nivel: puntos = [(t, %), ...] (interpola entre puntos)."""
    P = props.bateria(tag, puntos[0][1]); P.location = loc; pts = sorted(tuple(p) for p in puntos)
    def update(t):
        _show([P], t >= 0)
        if t < 0: return
        v = pts[-1][1] if t >= pts[-1][0] else pts[0][1]
        for (t0, a), (t1, b) in zip(pts, pts[1:]):
            if t0 <= t <= t1: v = a + (b - a) * (t - t0) / max(0.01, t1 - t0); break
        props.set_bateria(P, v); P.scale = (size,) * 3
    update.root = P
    return update

def lista(loc, tag="", items=("Uno", "Dos", "Tres"), cada=0.8, size=1.0, tilde=True):
    """Lista numerada que se completa de a un ítem; con tilde verde al aparecer."""
    P = empty("lista" + tag, loc); rows = []
    for i, it in enumerate(items):
        z = -0.32 * i
        b = box(f"lista_f{i}{tag}", (0, 0.02, z), (1.9, 0.02, 0.26), flat("lista_f", (255, 255, 255), 1.0), 0.008, 0.04, P)
        n = texto(f"lista_n{i}{tag}", P, f"{i + 1}.", (-0.8, -0.01, z), 0.17, (220, 60, 60), extrude=0.0)
        t_ = texto(f"lista_t{i}{tag}", P, it, (0.05, -0.01, z), 0.15, (30, 20, 30), extrude=0.0)
        ok = texto(f"lista_ok{i}{tag}", P, "OK", (0.8, -0.01, z), 0.13, (60, 180, 90), extrude=0.0) if tilde else None
        rows.append((b, n, t_, ok))
    def update(t):
        _show([P], t >= 0); P.scale = (size,) * 3
        for i, (b, n, t_, ok) in enumerate(rows):
            vis = t >= i * cada
            for o in (b, n, t_): o.hide_render = not vis
            if ok is not None: ok.hide_render = not (t >= i * cada + 0.35)
    update.root = P
    return update

def chat(loc, tag="", mensajes=(("Hola", 0), ("¿Todo bien?", 1)), cada=0.9, size=1.0):
    """Mensajes de chat que van apareciendo (0 = izquierda gris, 1 = derecha verde)."""
    P = empty("chat" + tag, loc); rows = []
    for i, (txt, lado) in enumerate(mensajes):
        w = max(0.5, 0.1 * len(txt) + 0.2); x = (0.45 - w / 2) if lado else (-0.45 + w / 2)
        col = (150, 225, 160) if lado else (240, 240, 245)
        b = box(f"chat_b{i}{tag}", (x, 0.02, -0.3 * i), (w, 0.02, 0.22), flat(f"chat{lado}", col, 1.0), 0.008, 0.08, P)
        t_ = texto(f"chat_t{i}{tag}", P, txt, (x, -0.01, -0.3 * i), 0.13, (30, 20, 30), extrude=0.0)
        rows.append((b, t_))
    def update(t):
        _show([P], t >= 0); P.scale = (size,) * 3
        n = int(t / cada) + 1 if t >= 0 else 0
        for i, (b, t_) in enumerate(rows): b.hide_render = t_.hide_render = i >= n
    update.root = P
    return update

def vapor(loc, tag="", size=1.0):
    """Hilitos de vapor (taza caliente)."""
    P = empty("vapor" + tag, loc); m = toon("vapor", (245, 245, 250), 0.9); parts = []
    for i in range(5): parts.append(sphere(f"vapor{i}{tag}", (0, 0, 0), (1, 1, 1), m, P, 0.004, 16))
    sin_lineas(P)
    def update(t):
        _show([P], t >= 0)
        for i, o in enumerate(parts):
            u = ((t * 0.7) + i / 5) % 1.0
            o.location = (0.02 * math.sin(u * 9 + i), 0, u * 0.25 * size); s = (0.02 + 0.03 * u) * size * (1 - u ** 3)
            o.scale = (s, s, s * 1.3)
    update.root = P
    return update


CATALOGO = ["globo", "nube_pensamiento", "bateria", "lista", "chat", "vapor", "poof", "brillo", "impacto", "humo", "lluvia", "confeti", "signo", "cuenta_regresiva", "barra"]
