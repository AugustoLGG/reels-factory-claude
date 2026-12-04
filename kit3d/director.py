# Director: arma y renderiza una escena de varias tomas a partir de un guion declarativo (JSON o dict).
# Uso: python3 -I kit3d/director.py escena.json salida.mp4 [--ancho 540] [--solo-toma N] [--seguir] [--prueba]
#      --seguir: si el render se cortó, retoma desde el último cuadro hecho
#
# Formato (ver docs/director.md para el detalle):
# {
#   "personajes": {"ana": {"id": 34}, "michi": {"criatura": "gato"}, "beto": {"id": 12, "traje": "buzo"}},
#   "audio": "voz.mp3",                       # opcional: se mezcla al final
#   "tomas": [
#     {"dur": 3.0, "escenario": "living", "hora": "tarde",
#      "camara": {"plano": "general|medio|primer_plano", "a": "ana", "mov": "fijo|acercar|alejar|seguir|paneo"},
#      "en": {"ana": [0, 0.4], "michi": [1.2, 0.3]},          # dónde arranca cada uno (x, y); los que no están, no aparecen
#      "acciones": [
#        {"quien": "ana", "t": 0, "anim": "celular"},
#        {"quien": "michi", "t": 0.5, "anim": "caminar", "hasta": [0.5, 0.3], "dur": 1.5},
#        {"quien": "ana", "t": 2.0, "expr": "sorpresa"},
#        {"quien": "ana", "t": 2.0, "habla": 1.0},                # mueve la boca 1 s (para sincronizar con la voz)
#        {"quien": "ana", "t": 0, "mira": "michi"}],
#      "props": [{"tipo": "celular", "mano": "ana"}],
#      "efectos": [{"tipo": "signo", "t": 2.0, "sobre": "ana", "txt": "!"}, {"tipo": "poof", "t": 1, "en": [0, 0.4, 0.5]}]}
#   ]
# }
import sys, os, math, json, subprocess, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import toon, escenarios, generador, animaciones as an, efectos, caras, props, criaturas, ropa

OFFSET = {"signo": (0.18, 2.6), "nube_pensamiento": (0.45, 3.2), "globo": (-0.45, 3.0), "bateria": (0.0, 3.0)}   # (x, alto en radios de cabeza)
SEGUIR = "--seguir" in sys.argv
PRUEBA = "--prueba" in sys.argv   # --prueba: un solo cuadro (el del medio) por toma, sin armar el mp4
PLANOS = {"general": (4.6, 1.0, 0.0), "medio": (2.5, 0.0, 0.0), "primer_plano": (1.3, 0.0, 0.0)}   # distancia, altura fija (general) o cara

def _personaje(nombre, spec, loc):
    tag = f"_{nombre}"
    if "criatura" in spec:
        fn = getattr(criaturas, spec["criatura"]); kw = {k: tuple(v) for k, v in spec.items() if k in ("col",)}
        R = fn(tag, loc=loc, **kw)
    else:
        over = {k: v for k, v in spec.items() if k in ("tipo", "piel", "pelo", "barba", "anteojos", "traje", "gorro", "estampado")}
        if "pelo" in over: over["pelo"] = tuple(over["pelo"])
        R = generador.personaje(spec.get("id", sum(map(ord, nombre))), loc=loc, **over)
    return R

def _acciones_de(toma, quien):
    return sorted([a for a in toma.get("acciones", []) if a["quien"] == quien], key=lambda a: a["t"])

def _estado(toma, quien, t, start):
    """Devuelve (pos, anim, t_anim, expr, habla, mira, moviendo_dir) para un personaje en el instante t."""
    pos = list(start); anim, t0, expr, habla, mira, mov = "idle", 0.0, None, False, None, None
    for a in _acciones_de(toma, quien):
        if a["t"] > t: break
        if "anim" in a:
            anim, t0 = a["anim"], a["t"]
        if "hasta" in a:
            dur = a.get("dur", 1.5); u = min(1.0, (t - a["t"]) / dur); u2 = an.sm(u)
            ini = list(pos); fin = a["hasta"]
            pos = [ini[0] + (fin[0] - ini[0]) * u2, ini[1] + (fin[1] - ini[1]) * u2]
            if u < 1: mov = (fin[0] - ini[0], fin[1] - ini[1])
            elif anim in ("caminar", "correr"): anim, t0 = "idle", a["t"] + dur
        if "expr" in a: expr = a["expr"]
        if "habla" in a and t < a["t"] + a["habla"]: habla = True
        if "mira" in a: mira = a["mira"]
    return pos, anim, t - t0, expr, habla, mira, mov

def _separar(Rs, minimo=0.55):
    """Si dos personajes quedan encimados, los separa en x (mitad cada uno) para que no se tapen."""
    L = [R for R, _ in Rs.values()]
    for i in range(len(L)):
        for j in range(i + 1, len(L)):
            a, b = L[i]["base"]["loc"], L[j]["base"]["loc"]
            m = minimo * (0.6 if L[i]["d"].get("quad") or L[j]["d"].get("quad") else 1.0)
            dx, dy = b[0] - a[0], b[1] - a[1]; dist = math.hypot(dx, dy)
            if dist < m:
                push = (m - dist) / 2 * (1 if dx >= 0 else -1)
                L[i]["root"].location.x -= push; L[j]["root"].location.x += push

def render_toma(toma, elenco, out_dir, W=540, f_ini=1, revisar=False):
    S = toon.reset(); toon.setup_render(S, W, W * 16 // 9, samples=4, line_px=3.6 * W / 1080)
    col = toma.get("color") or (escenarios.EMOCION.get(toma["emocion"]) if "emocion" in toma else None)
    info = escenarios.build(toma["escenario"], toma.get("hora", "dia"), col); z0 = info["spot"][2]
    Rs = {}
    for q, p in toma.get("en", {}).items():
        R = _personaje(q, elenco[q], (p[0], p[1], z0))
        if "escala" in elenco[q]: R["root"].scale = (elenco[q]["escala"],) * 3
        if "salto" in elenco[q]: R["base"]["salto"] = elenco[q]["salto"]
        Rs[q] = (R, list(p))
    pupd = []
    for k, pr in enumerate(toma.get("props", [])):
        kw = {a: (tuple(map(tuple, v)) if a == "paginas" else v) for a, v in pr.items() if a not in ("tipo", "mano", "lado", "en", "escala", "t", "rot", "giro")}
        o = getattr(props, pr["tipo"])(f"_p{k}", **kw)
        if "mano" in pr:
            Rs[pr["mano"]][0].setdefault("en_mano", []).append(o)
            props.en_mano(Rs[pr["mano"]][0], o, pr.get("lado", 1), rot=tuple(math.radians(v) for v in pr.get("rot", (-75, 0, 0))), off=(0, -0.09, -0.04)); o.scale = (1.6,) * 3
        else:
            o.location = tuple(pr.get("en", (0, 0, 0))); o.rotation_euler.z = math.radians(pr.get("giro", 0))
        if "escala" in pr: o.scale = (pr["escala"],) * 3
        if o.name in props.UPD: pupd.append((props.UPD[o.name], pr.get("t", 0)))
    fx = []
    for k, e in enumerate(toma.get("efectos", [])):
        R = Rs[e["sobre"]][0] if "sobre" in e else None
        loc = tuple(e.get("en", (0, 0, 1)))
        kw = {a: v for a, v in e.items() if a not in ("tipo", "t", "sobre", "en")}
        if "puntos" in kw: kw["puntos"] = [tuple(p) for p in kw["puntos"]]
        if "mensajes" in kw: kw["mensajes"] = [tuple(m) for m in kw["mensajes"]]
        up = getattr(efectos, e["tipo"])(loc, tag=f"_fx{k}", **kw)
        fx.append((up, e, R, getattr(up, "root", None)))
    cam = bpy.data.cameras.new("cam"); cam.lens = 30; co = bpy.data.objects.new("cam", cam); S.collection.objects.link(co); S.camera = co
    tgt = toon.empty("cam_tgt", (0, 0, 1)); tc = co.constraints.new("TRACK_TO"); tc.target = tgt
    C = toma.get("camara", {}); plano = C.get("plano", "general"); quien = C.get("a"); mov = C.get("mov", "fijo")
    n = int(round(toma["dur"] * 30)); frames = []
    for k in ([n // 2] if PRUEBA else range(n)):
        t = k / 30
        for q, (R, start) in Rs.items():
            pos, anim, ta, expr, habla, mira, mv = _estado(toma, q, t, start)
            R["base"]["loc"] = (pos[0], pos[1], z0)
            if mv: yaw = math.atan2(mv[0], -mv[1])
            elif mira and mira in Rs:
                o = Rs[mira][0]["base"]["loc"]; yaw = math.atan2(o[0] - pos[0], -(o[1] - pos[1])) * 0.75
            else: yaw = math.radians(-12)
            R["base"]["yaw"] = yaw
            an.pose(R, anim, ta)
            for o in R.get("en_mano", []):                    # el prop de la mano se guarda en animaciones de brazos arriba
                vis = anim not in ("asustarse", "saltar", "bailar", "reir", "llorar", "saludar")
                for x in [o] + list(o.children_recursive): x.hide_render = not vis
            if expr or habla:
                e = caras.expr(expr or "neutral")
                if habla: e["mo"] = max(e["mo"], 0.25 + 0.45 * abs(math.sin(t * 13)))
                caras.set_expr(R["face"], e)
        _separar(Rs)
        bpy.context.view_layer.update()
        for up, e, R, root in fx:
            if R is not None and root is not None:                       # el efecto sigue la cabeza del personaje
                h = R["head"].matrix_world.translation; hr = R["d"]["hr"]
                dx, dz = OFFSET.get(e["tipo"], (0.18, 2.6))
                if plano == "primer_plano": dz *= 0.65; dx *= 0.7
                root.location = (h.x + dx, h.y - 0.3, h.z + hr * dz)
            up(t - e.get("t", 0))
        for up, t0 in pupd: up(t - t0)
        # cámara
        dist, hfix, _ = PLANOS[plano]
        if quien and quien in Rs:
            R = Rs[quien][0]; h = R["head"].matrix_world.translation
            fx_, fy_ = h.x, h.y; tz = (h.z + R["d"]["hr"] * 0.8) if plano != "general" else max(0.9, h.z * 0.6)
        else:
            fx_, fy_ = info["cam"][1][0], info["cam"][1][1]; tz = info["cam"][1][2]
        u = an.sm(t / max(0.1, toma["dur"]))
        d = dist * {"acercar": 1.35 - 0.35 * u, "alejar": 1.0 + 0.35 * u}.get(mov, 1.0)
        side = {"paneo": -0.6 + 1.2 * u}.get(mov, 0.15)
        if plano == "general" and not quien:
            (cx, cy, cz), _t = info["cam"]; co.location = (cx + side * 0.5, cy - 0.9 * (d / dist), cz + 0.15); tgt.location = (fx_, fy_, tz)
        else:
            co.location = (fx_ + side * d * 0.4, fy_ - d, tz + 0.15 * d); tgt.location = (fx_, fy_, tz)
        p = f"{out_dir}/f_{f_ini + k:05d}.png"
        if not (SEGUIR and os.path.exists(p) and os.path.getsize(p) > 0): toon.render_still(S, p)   # --seguir: retoma un render cortado
        frames.append(p)
    return frames

def render(escena, salida, W=540, solo=None):
    tmp = salida + "_cuadros"
    if not SEGUIR: shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp, exist_ok=True)
    f = 1; elenco = escena["personajes"]
    for i, toma in enumerate(escena["tomas"]):
        if solo is not None and i != solo: f += int(round(toma["dur"] * 30)); continue
        print(f"toma {i + 1}/{len(escena['tomas'])}", flush=True)
        hechos = render_toma(toma, elenco, tmp, W, f)
        f += int(round(toma["dur"] * 30)) if PRUEBA else len(hechos)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-start_number", "1", "-i", f"{tmp}/f_%05d.png"]
    if escena.get("audio") and os.path.exists(escena["audio"]): cmd += ["-i", escena["audio"], "-shortest", "-c:a", "aac"]
    cmd += ["-vf", "scale=1080:1920:flags=lanczos", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", salida]
    if solo is None and not PRUEBA: subprocess.run(cmd, check=True)
    return tmp

if __name__ == "__main__":
    esc = json.load(open(sys.argv[1])); out = sys.argv[2]
    W = int(sys.argv[sys.argv.index("--ancho") + 1]) if "--ancho" in sys.argv else 540
    solo = int(sys.argv[sys.argv.index("--solo-toma") + 1]) if "--solo-toma" in sys.argv else None
    render(esc, out, W, solo)
