# Animaciones reutilizables. pose(R, nombre, t) deja el rig R en la pose del instante t (s) y aplica la expresión.
# Usan solo los pivotes comunes (hombro+codo, cadera+rodilla, body, head) y escalan con las medidas del cuerpo,
# así sirven para cualquier personaje. Convención: rotación x negativa = hacia adelante (hacia cámara).
import math
import caras

ANIMS = ["idle", "caminar", "correr", "saltar", "asustarse", "senalar", "agarrar", "tropezar", "reir", "llorar", "bailar", "celular", "saludar", "pensar", "caer"]

def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, t): return a + (b - a) * t
def rad(v): return math.radians(v)

def _reset(R):
    b = R["base"]; R["root"].location = b["loc"]; R["root"].rotation_euler = (0, 0, b.get("yaw", 0))
    R["hips"].location = (0, 0, b["hz"]); R["hips"].scale = (1, 1, 1); R["hips"].rotation_euler = (0, 0, 0)
    R["body"].rotation_euler = (rad(b["hunch"]), 0, 0); R["head"].rotation_euler = (rad(-b["hunch"] * 0.6), 0, 0)
    for i, a in enumerate(R["arms"]): a.rotation_euler = (0, rad(-6 * (-1, 1)[i]), 0)
    for e in R["elbows"]: e.rotation_euler = (rad(-10), 0, 0)
    for l in R["legs"]: l.rotation_euler = (0, 0, 0)
    for k in R["knees"]: k.rotation_euler = (0, 0, 0)

def _squash(R, sq):
    R["hips"].scale = (1 / math.sqrt(sq), 1 / math.sqrt(sq), sq)

def arm(R, i, fwd, side=0.0, elbow=-10.0, twist=0.0):
    """fwd: hombro adelante(-)/atrás(+); side: abrir/levantar al costado (+ = arriba); elbow: doblar codo (- = flexión)."""
    sx = (-1, 1)[i]
    if R["d"].get("quad"):                       # cuadrúpedos: las patas de adelante no se abren y doblan hacia atrás
        side, twist, elbow = 0.0, 0.0, -elbow * 0.4
    R["arms"][i].rotation_euler = (rad(fwd), rad(-(side + 6) * sx), rad(twist * sx))
    R["elbows"][i].rotation_euler = (rad(elbow), 0, 0)

def leg(R, i, thigh, knee=0.0, side=0.0):
    """thigh: muslo adelante(-)/atrás(+); knee: doblar rodilla (+ = flexión normal)."""
    R["legs"][i].rotation_euler = (rad(thigh), rad(side * (-1, 1)[i]), 0)
    R["knees"][i].rotation_euler = (rad(knee), 0, 0)

def drop(R, thigh, knee):
    """Cuánto baja la cadera con la pierna en esa pose (para que los pies no se hundan ni floten)."""
    lt = R["d"]["lt"]; a = rad(-thigh); s = rad(knee) - a
    return lt * (1 - math.cos(a)) + lt * (1 - math.cos(s))

def crouch(R, amount):
    """Agacharse con las dos piernas (0..1); devuelve el ángulo de muslo usado."""
    th = -55 * amount; kn = 105 * amount
    for i in (0, 1): leg(R, i, th, kn)
    R["hips"].location.z -= drop(R, th, kn); R["body"].rotation_euler.x += rad(28 * amount)
    return th

def pose(R, name, t, blink=True):
    _reset(R); H = R["hips"]; B = R["body"]; Hd = R["head"]
    e = caras.expr("neutral")
    if name == "idle":
        w = math.sin(t * 1.3)                                         # cambio de peso de una pierna a otra
        H.location.x += 0.025 * w; H.rotation_euler.y = rad(3 * w)
        leg(R, 0, -4 * max(0, w), 10 * max(0, w)); leg(R, 1, -4 * max(0, -w), 10 * max(0, -w))
        H.location.z -= 0.004 * abs(w)
        B.rotation_euler.x += rad(1.5 * math.sin(t * 2.2)); B.rotation_euler.y = rad(-2 * w)
        Hd.rotation_euler.z = rad(6 * math.sin(t * 0.9)); Hd.rotation_euler.y = rad(2 * w)
        arm(R, 0, 3 * math.sin(t * 2.2), 0, -12 - 4 * max(0, w)); arm(R, 1, -3 * math.sin(t * 2.2), 0, -12 - 4 * max(0, -w))
    elif name in ("caminar", "correr"):
        run = name == "correr"; f = 2.4 if run else 1.7; ph = t * 2 * math.pi * f
        A_th, A_kn, A_ar = (55, 95, 55) if run else (28, 45, 26)
        for i in (0, 1):
            p = ph + math.pi * i
            th = -A_th * math.sin(p)                                   # muslo
            kn = A_kn * max(0.0, math.cos(p)) ** 1.5 + (8 if not run else 20)   # rodilla dobla en la fase de vuelo
            leg(R, i, th, kn)
            arm(R, i, A_ar * math.sin(p), 4 if run else 0, -85 if run else -18 - 12 * max(0, -math.sin(p)))
        bob = abs(math.sin(ph))
        H.location.z += (0.07 if run else 0.025) * bob * R["d"]["lt"] / 0.25 - (0.05 if run else 0.01)
        B.rotation_euler.x += rad(16 if run else 3) + rad(2 * math.cos(ph * 2))
        B.rotation_euler.z = rad(7 * math.sin(ph)); H.rotation_euler.z = rad(-6 * math.sin(ph))   # torsión hombros/cadera
        Hd.rotation_euler.z = rad(-4 * math.sin(ph)); Hd.rotation_euler.x += rad(-6 if run else 0)
        if run: e = caras.expr("feliz")
    elif name == "saltar":
        u = t % 1.6; jz, sq = 0, 1
        if u < 0.3:                                                     # anticipación: se agacha y lleva brazos atrás
            c = sm(u / 0.3); crouch(R, 0.7 * c)
            for i in (0, 1): arm(R, i, 45 * c, 0, -20)
        elif u < 0.9:                                                   # vuelo
            v = (u - 0.3) / 0.6; jz = 0.6 * R["base"].get("salto", 1.0) * math.sin(math.pi * v); sq = 1 + 0.12 * math.sin(math.pi * v)
            tuck = math.sin(math.pi * v) ** 2
            for i in (0, 1): leg(R, i, -30 * tuck, 70 * tuck); arm(R, i, -40, 150 * math.sin(math.pi * v), -20)
            e = caras.expr("feliz")
        elif u < 1.2:                                                   # aterrizaje con amortiguación
            v = (u - 0.9) / 0.3; c = math.sin(math.pi * v) * 0.6; crouch(R, c)
            for i in (0, 1): arm(R, i, -20 * c, 30 * c, -30)
        H.location.z += jz; _squash(R, sq)
    elif name == "asustarse":
        u = t % 3.0
        if u < 0.8: pose(R, "idle", t, blink); return
        v = u - 0.8; jz = 0
        if v < 0.12: crouch(R, 0.35 * sm(v / 0.12))
        elif v < 0.45:
            w = (v - 0.12) / 0.33; jz = 0.32 * math.sin(math.pi * w)
            for i in (0, 1): leg(R, i, -20 * math.sin(math.pi * w), 50 * math.sin(math.pi * w))
        elif v < 0.7: crouch(R, 0.45 * math.sin(math.pi * (v - 0.45) / 0.25))
        else:                                                           # queda temblando, rodillas flojas
            crouch(R, 0.18 + 0.03 * math.sin(t * 40))
        H.location.z += jz
        up = sm(v / 0.15); tr = 5 * math.sin(t * 45) * (1 if v > 0.5 else 0)
        for i in (0, 1): arm(R, i, -15 * up, 140 * up + tr * (-1, 1)[i], -30 * up)   # brazos arriba, temblando
        B.rotation_euler.x -= rad(10 * up); Hd.rotation_euler.x -= rad(8 * up)
        e = caras.expr("neutral", "miedo" if v > 0.6 else "sorpresa", sm(v / 0.12))
    elif name == "senalar":
        u = t % 3.0; p = sm((u - 0.3) / 0.35) * (1 - sm((u - 2.5) / 0.4))
        arm(R, 0, -88 * p + 3 * math.sin(t * 6) * p, 18 * p, -10 + 8 * p)            # brazo estirado
        arm(R, 1, 10 * p, 25 * p, -100 * p, 40 * p)                                   # mano en la cintura
        leg(R, 0, -14 * p, 10 * p); leg(R, 1, 6 * p, 6 * p)
        B.rotation_euler.x += rad(-4 * p); B.rotation_euler.z = rad(-14 * p); Hd.rotation_euler.z = rad(-10 * p)
        e = caras.expr("neutral", "sorpresa" if u < 1.4 else "feliz", p)
    elif name == "agarrar":
        u = t % 3.0; reach = sm((u - 0.2) / 0.5) * (1 - sm((u - 1.0) / 0.45)); hold = sm((u - 1.0) / 0.45) * (1 - sm((u - 2.5) / 0.4))
        crouch(R, 0.75 * reach)
        for i in (0, 1): arm(R, i, -55 * reach - 50 * hold, -8 * hold, -15 * reach - 95 * hold, -10 * hold)
        Hd.rotation_euler.x += rad(15 * reach)
        e = caras.expr("duda" if reach > hold else "feliz")
    elif name in ("tropezar", "caer"):                                   # caer = tropieza y se queda tirado
        u = t % 3.0 if name == "tropezar" else t
        if u < 0.5: pose(R, "caminar", u, blink); return
        v = u - 0.5; fall = sm(v / 0.35); up = sm((v - 1.6) / 0.6) if name == "tropezar" else 0.0; k = fall * (1 - up)
        R["root"].rotation_euler.x = rad(80 * k)
        R["root"].location.y = R["base"]["loc"][1] - 0.15 * k
        for i in (0, 1):
            arm(R, i, -140 * k + 10 * math.sin(v * 25) * (1 - fall), 25 * (1 - fall) + 15 * k, -40 * k)   # manos para frenar
            leg(R, i, (25 if i else -5) * k, (60 if i else 20) * k)
        Hd.rotation_euler.x -= rad(25 * k)
        e = caras.expr("sorpresa") if v < 0.6 else caras.expr(("llanto" if v < 1.5 else "duda") if name == "tropezar" else "cansado")
    elif name == "reir":
        k = abs(math.sin(t * 9)); H.location.z += 0.015 * k; _squash(R, 1 + 0.03 * k)
        B.rotation_euler.x -= rad(6 + 5 * k); Hd.rotation_euler.x = rad(-14 - 6 * k)
        for i in (0, 1): arm(R, i, -25, -10, -95 - 8 * k)                              # manos a la panza
        leg(R, 0, -6, 12); leg(R, 1, 4, 6)
        e = caras.expr("risa")
    elif name == "llorar":
        s = math.sin(t * 7); B.rotation_euler.x += rad(14 + 3 * s); Hd.rotation_euler.x = rad(16 + 3 * s)
        H.location.z += 0.008 * abs(s)
        for i in (0, 1): arm(R, i, -70 + 4 * s * (-1, 1)[i], 8, -125)                  # manos a la cara
        leg(R, 0, -4, 14); leg(R, 1, -4, 14); H.location.z -= drop(R, -4, 14)
        e = caras.expr("llanto")
    elif name == "bailar":
        ph = t * 2 * math.pi * 1.2; s = math.sin(ph); c = math.cos(ph)
        B.rotation_euler.y = rad(10 * s); H.location.x += 0.05 * s; H.rotation_euler.y = rad(-6 * s)
        Hd.rotation_euler.y = rad(-10 * s); Hd.rotation_euler.x = rad(-6 * abs(c))
        bounce = abs(c); crouch(R, 0.18 * bounce)
        arm(R, 0, -30, 70 + 60 * max(0, s), -70 + 40 * max(0, s))
        arm(R, 1, -30, 70 + 60 * max(0, -s), -70 + 40 * max(0, -s))
        lift = max(0, s)
        leg(R, 0, -25 * lift, 50 * lift + 18 * bounce, 6); leg(R, 1, -25 * max(0, -s), 50 * max(0, -s) + 18 * bounce, 6)
        e = caras.expr("feliz")
    elif name == "celular":                                             # mira el celular en la mano derecha
        pose(R, "idle", t, blink); arm(R, 1, -30, 4, -78, -10); Hd.rotation_euler.x += rad(18)
        e = caras.expr("neutral"); e["pz"] = -0.03; e["eo"] = 0.85
    elif name == "saludar":
        pose(R, "idle", t, blink); w = math.sin(t * 10)
        arm(R, 1, -10, 150, -35 + 25 * w); Hd.rotation_euler.z = rad(-6)
        e = caras.expr("feliz")
    elif name == "pensar":
        pose(R, "idle", t, blink); arm(R, 1, -35, -12, -130); arm(R, 0, -20, -10, -95)
        Hd.rotation_euler.y = rad(8); e = caras.expr("duda"); e["pz"] = 0.03
    if R.get("tail"):                            # cola: se mueve sola (más rápido si está contento o corre)
        fast = name in ("correr", "bailar", "saltar", "reir")
        R["tail"].rotation_euler.z = rad((25 if fast else 12) * math.sin(t * (14 if fast else 5)))
    if R.get("wings") and name in ("saltar", "asustarse", "bailar", "correr"):
        for w in R["wings"]: w.rotation_euler.y = rad(35 * math.sin(t * 22) * (-1 if w.location.x < 0 else 1))
    if blink and e["cl"] < 0.5 and (t % 3.1) < 0.09: e["eo"] = 0.08
    caras.set_expr(R["face"], e)
