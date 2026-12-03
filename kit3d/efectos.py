# Efectos animados. Cada función crea el efecto y devuelve una función update(t) que lo deja en el instante t (s)
# medido desde que empieza. Fuera de su duración el efecto queda oculto.
import math, random, bpy
from toon import toon, flat, sphere, capsule, box, empty, finish, sin_lineas
from props import texto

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
    return update

CATALOGO = ["poof", "brillo", "impacto", "humo", "lluvia", "confeti", "signo"]
