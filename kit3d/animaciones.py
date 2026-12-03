# Animaciones reutilizables. pose(R, nombre, t) deja el rig R en la pose del instante t (s) y aplica la expresión.
# Usan solo los pivotes comunes y escalan con las medidas del cuerpo, así sirven para cualquier personaje.
import math
import caras

ANIMS = ["idle", "caminar", "correr", "saltar", "asustarse", "senalar", "agarrar", "tropezar", "reir", "llorar", "bailar"]
CICLO = {"saltar": 1.5, "asustarse": 3.0, "tropezar": 3.0, "senalar": 3.0, "agarrar": 3.0}  # las demás son ciclos continuos

def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, t): return a + (b - a) * t
def rad(v): return math.radians(v)

def _reset(R):
    b = R["base"]; R["root"].location = b["loc"]; R["root"].rotation_euler = (0, 0, b.get("yaw", 0))
    R["hips"].location = (0, 0, b["hz"]); R["hips"].scale = (1, 1, 1); R["hips"].rotation_euler = (0, 0, 0)
    R["body"].rotation_euler = (rad(b["hunch"]), 0, 0); R["head"].rotation_euler = (rad(-b["hunch"] * 0.6), 0, 0)
    for i, a in enumerate(R["arms"]): a.rotation_euler = (0, rad(-6 * (-1, 1)[i]), 0)
    for l in R["legs"]: l.rotation_euler = (0, 0, 0)

def _squash(R, sq):
    R["hips"].scale = (1 / math.sqrt(sq), 1 / math.sqrt(sq), sq)

def _arms(R, ax, ay=(0, 0)):
    """ax: giro adelante(-)/atrás(+) por brazo; ay: abrir hacia el costado (grados, + = arriba)."""
    for i, a in enumerate(R["arms"]):
        sx = (-1, 1)[i]
        a.rotation_euler = (rad(ax[i]), rad(-(ay[i] + 6) * sx), 0)

def pose(R, name, t, blink=True):
    _reset(R); d = R["d"]; L = d["L"]; H = R["hips"]; B = R["body"]; Hd = R["head"]
    e = caras.expr("neutral")
    if name == "idle":
        B.rotation_euler.x += rad(1.5 * math.sin(t * 2.2)); _squash(R, 1 + 0.015 * math.sin(t * 2.2))
        Hd.rotation_euler.z = rad(6 * math.sin(t * 0.9)); _arms(R, (3 * math.sin(t * 2.2), -3 * math.sin(t * 2.2)))
    elif name in ("caminar", "correr"):
        run = name == "correr"; f = 2.6 if run else 1.8; ph = t * 2 * math.pi * f
        amp_l, amp_a = (50, 65) if run else (28, 28)
        H.location.z += (0.06 if run else 0.025) * abs(math.sin(ph)) * (L / 0.3) ** 0.5
        B.rotation_euler.x += rad(14 if run else 3) + rad(3 * math.sin(ph * 2))
        B.rotation_euler.z = rad(5 * math.sin(ph))
        for i, l in enumerate(R["legs"]): l.rotation_euler.x = rad(amp_l * math.sin(ph + math.pi * i))
        _arms(R, (-amp_a * math.sin(ph + math.pi), -amp_a * math.sin(ph)))
        if run: e = caras.expr("feliz")
    elif name == "saltar":
        u = t % 1.5; jz, sq = 0, 1
        if u < 0.25: sq = 1 - 0.2 * sm(u / 0.25); _arms(R, (25 * sm(u / 0.25),) * 2)
        elif u < 0.85:
            v = (u - 0.25) / 0.6; jz = 0.55 * math.sin(math.pi * v); sq = 1 + 0.18 * math.sin(math.pi * v)
            _arms(R, (-20, -20), (140 * math.sin(math.pi * v),) * 2)
            for i, l in enumerate(R["legs"]): l.rotation_euler.x = rad(-25 * math.sin(math.pi * v))
            e = caras.expr("feliz")
        elif u < 1.0: sq = 1 - 0.16 * math.sin(math.pi * (u - 0.85) / 0.15)
        H.location.z += jz; _squash(R, sq)
    elif name == "asustarse":
        u = t % 3.0
        if u < 0.8: pose(R, "idle", t, blink); return
        v = u - 0.8; jz, sq = 0, 1
        if v < 0.1: sq = 1 - 0.18 * sm(v / 0.1)
        elif v < 0.45: w = (v - 0.1) / 0.35; jz = 0.3 * math.sin(math.pi * w); sq = 1 + 0.16 * math.sin(math.pi * w)
        elif v < 0.57: sq = 1 - 0.12 * math.sin(math.pi * (v - 0.45) / 0.12)
        H.location.z += jz; _squash(R, sq)
        up = sm(v / 0.15); tr = 6 * math.sin(t * 40) * (1 if v > 0.5 else 0)
        _arms(R, (-20 * up, -20 * up), (150 * up + tr, 150 * up - tr))
        B.rotation_euler.x -= rad(8 * up); Hd.rotation_euler.x -= rad(6 * up)
        H.location.x += 0.008 * math.sin(t * 60) * (1 if v > 0.5 else 0)
        e = caras.expr("neutral", "miedo" if v > 0.6 else "sorpresa", sm(v / 0.12))
    elif name == "senalar":
        u = t % 3.0; p = sm((u - 0.3) / 0.35) * (1 - sm((u - 2.5) / 0.4))
        _arms(R, (-88 * p + 3 * math.sin(t * 6) * p, 4), (20 * p, 0))
        B.rotation_euler.x += rad(-4 * p); B.rotation_euler.z = rad(-10 * p); Hd.rotation_euler.z = rad(-12 * p)
        e = caras.expr("neutral", "sorpresa" if u < 1.4 else "feliz", p)
    elif name == "agarrar":
        u = t % 3.0; reach = sm((u - 0.2) / 0.5) * (1 - sm((u - 1.0) / 0.4)); hold = sm((u - 1.0) / 0.4) * (1 - sm((u - 2.5) / 0.4))
        B.rotation_euler.x += rad(30 * reach); H.location.z -= 0.08 * reach * (L / 0.5)
        for l in R["legs"]: l.rotation_euler.x = rad(-12 * reach)
        _arms(R, (-60 * reach - 75 * hold,) * 2, (-14 * hold,) * 2)
        e = caras.expr("duda" if reach > hold else "feliz")
    elif name == "tropezar":
        u = t % 3.0
        if u < 0.5: pose(R, "caminar", u, blink); return
        v = u - 0.5; fall = sm(v / 0.35); up = sm((v - 1.6) / 0.6)
        tilt = 82 * fall * (1 - up)
        R["root"].rotation_euler.x = rad(tilt)
        R["root"].location.y = R["base"]["loc"][1] - 0.15 * fall * (1 - up)
        _arms(R, (-120 * fall * (1 - up) + 10 * math.sin(v * 25) * (1 - fall),) * 2, (30 * (1 - fall),) * 2)
        for i, l in enumerate(R["legs"]): l.rotation_euler.x = rad((20 if i else -10) * fall * (1 - up))
        e = caras.expr("sorpresa") if v < 0.6 else caras.expr("llanto" if v < 1.5 else "duda")
    elif name == "reir":
        k = abs(math.sin(t * 9)); H.location.z += 0.02 * k; _squash(R, 1 + 0.04 * k)
        B.rotation_euler.x -= rad(6 + 4 * k); Hd.rotation_euler.x = rad(-12 - 6 * k)
        _arms(R, (-35, -35), (-18, -18))
        e = caras.expr("risa")
    elif name == "llorar":
        s = math.sin(t * 7); B.rotation_euler.x += rad(10 + 2 * s); Hd.rotation_euler.x = rad(14 + 3 * s)
        H.location.z += 0.01 * abs(s); _arms(R, (-135 + 4 * s, -135 - 4 * s), (-25, -25))
        e = caras.expr("llanto")
    elif name == "bailar":
        ph = t * 2 * math.pi * 1.2; s = math.sin(ph)
        B.rotation_euler.y = rad(10 * s); H.location.x += 0.05 * s; H.location.z += 0.03 * abs(math.cos(ph))
        Hd.rotation_euler.y = rad(-8 * s)
        _arms(R, (-20, -20), (120 * max(0, s) + 20, 120 * max(0, -s) + 20))
        for i, l in enumerate(R["legs"]): l.rotation_euler.y = rad(12 * s); l.rotation_euler.x = rad(-25 * max(0, s if i else -s))
        e = caras.expr("feliz")
    if blink and e["cl"] < 0.5 and (t % 3.1) < 0.09: e["eo"] = 0.08
    caras.set_expr(R["face"], e)
