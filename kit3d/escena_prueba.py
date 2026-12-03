# Escena de prueba de 5 s por escenario: un personaje del generador entra caminando y hace una acción.
# Uso: python3 -I kit3d/escena_prueba.py ESCENARIO HORA SALIDA_DIR [f0 f1] [ancho]
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import toon, escenarios, generador, animaciones as an, efectos, caras

esc, hora, out = sys.argv[1], sys.argv[2], sys.argv[3]
f0 = int(sys.argv[4]) if len(sys.argv) > 4 else 1; f1 = int(sys.argv[5]) if len(sys.argv) > 5 else 150
W = int(sys.argv[6]) if len(sys.argv) > 6 else 540
ELENCO = {"dormitorio": 21, "living": 34, "cocina": 47, "calle": 58, "aula": 63, "oficina": 71, "super": 82,
          "laboratorio": 90, "hospital": 95, "espacio": 104, "fondo": 111, "carcel": 120, "desierto": 127, "bosque": 133,
          "playa": 141, "cancha": 150, "banco": 158, "techo": 166, "piel": 0}
ACCION = {"dormitorio": "asustarse", "living": "reir", "cocina": "agarrar", "calle": "senalar", "aula": "senalar",
          "oficina": "agarrar", "super": "agarrar", "laboratorio": "asustarse", "hospital": "reir", "espacio": "saltar", "fondo": "bailar",
          "carcel": "llorar", "desierto": "asustarse", "bosque": "pensar", "playa": "bailar", "cancha": "saltar", "banco": "agarrar",
          "techo": "senalar", "piel": "idle"}
TRAJE = {"carcel": "preso", "playa": "remera_short", "cancha": "deportivo", "banco": "traje", "techo": "obrero", "oficina": "traje", "laboratorio": "cientifico", "hospital": "medico", "espacio": "heroe", "aula": "escolar"}
if esc == "calle" and hora == "noche": ACCION["calle"] = "llorar"

S = toon.reset(); toon.setup_render(S, W, W * 16 // 9, samples=4, line_px=3.6 * W / 1080)
info = escenarios.build(esc, hora)
import criaturas
acaros = [criaturas.acaro(f"_ac{i}", (x, y, 0.1), escala=0.7) for i, (x, y) in enumerate(((-0.6, 0.6), (0.5, 1.2), (1.2, 0.2)))] if esc == "piel" else []
R = generador.personaje(ELENCO[esc], loc=info["entrada"], **({"traje": TRAJE[esc], "gorro": None} if esc in TRAJE else {}))
cam = bpy.data.cameras.new("cam"); cam.lens = 30; co = bpy.data.objects.new("cam", cam); S.collection.objects.link(co); S.camera = co
tgt = toon.empty("cam_tgt", info["cam"][1]); tc = co.constraints.new("TRACK_TO"); tc.target = tgt
fx = efectos.signo((info["spot"][0] + 0.25, info["spot"][1] - 0.2, 2.2 + info["spot"][2]), "!", "_s", size=0.8) if ACCION[esc] == "asustarse" else None
rain = efectos.lluvia((0, -0.5, 1.6), "_ll", w=4.5, h=3.6, n=70) if hora == "noche" and esc == "calle" else None
extra = []
if esc == "laboratorio": extra.append((efectos.humo((-0.7, 1.8, 1.4), "_lab"), 0.0))
if esc == "fondo":
    extra.append((efectos.cuenta_regresiva((0.4, -0.3, 1.85), 3, "_cr", (255, 255, 255), 0.6), 0.3))
    extra.append((efectos.barra((-0.1, -0.3, 2.2), "_bar", w=0.8, dur=3.0), 1.6))
if esc == "piel": R["root"].scale = (0.001,) * 3                 # en la piel no hay persona: solo ácaros
if esc == "espacio": R["base"]["salto"] = 2.2          # gravedad lunar
if esc == "espacio": extra.append((efectos.brillo((1.2, 0.5, 2.0), "_esp", size=0.35), 0.0))
os.makedirs(out, exist_ok=True)
sm = an.sm
for f in range(f0, f1 + 1):
    t = (f - 1) / 30; walk = 1.6
    p = sm(t / walk); e0, s0 = info["entrada"], info["spot"]
    R["base"]["loc"] = tuple(e0[i] + (s0[i] - e0[i]) * p for i in range(3))
    turn = sm((t - walk + 0.2) / 0.4)
    R["base"]["yaw"] = math.radians(80 * (1 - turn) - 15 * turn)
    if t < walk: an.pose(R, "caminar", t)
    else: an.pose(R, ACCION[esc], t - walk + (0 if ACCION[esc] != "asustarse" else 0.0))
    if fx: fx(t - walk - 0.85)
    if rain: rain(t)
    for k, (P, up) in enumerate(acaros):
        up(t); P.location.x = [-0.6, 0.5, 1.2][k] + 0.25 * math.sin(t * 0.8 + k); P.rotation_euler.z = 0.4 * math.cos(t * 0.8 + k)
    for up, t0 in extra: up(t - t0)
    (cx, cy, cz), tg = info["cam"]
    k = sm(t / 5.0)
    co.location = (cx - 0.3 + 0.5 * k, cy + 0.5 * k, cz)
    tgt.location = (tg[0] + (R["base"]["loc"][0] - s0[0]) * 0.4, tg[1], tg[2])
    toon.render_still(S, f"{out}/f_{f:04d}.png")
