# Escena de prueba de 5 s por escenario: un personaje del generador entra caminando y hace una acción.
# Uso: python3 -I kit3d/escena_prueba.py ESCENARIO HORA SALIDA_DIR [f0 f1] [ancho]
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import toon, escenarios, generador, animaciones as an, efectos, caras

esc, hora, out = sys.argv[1], sys.argv[2], sys.argv[3]
f0 = int(sys.argv[4]) if len(sys.argv) > 4 else 1; f1 = int(sys.argv[5]) if len(sys.argv) > 5 else 150
W = int(sys.argv[6]) if len(sys.argv) > 6 else 540
ELENCO = {"dormitorio": 21, "living": 34, "cocina": 47, "calle": 58}
ACCION = {"dormitorio": "asustarse", "living": "reir", "cocina": "agarrar", "calle": "senalar"}
if esc == "calle" and hora == "noche": ACCION["calle"] = "llorar"

S = toon.reset(); toon.setup_render(S, W, W * 16 // 9, samples=4, line_px=3.6 * W / 1080)
info = escenarios.build(esc, hora)
R = generador.personaje(ELENCO[esc], loc=info["entrada"])
cam = bpy.data.cameras.new("cam"); cam.lens = 30; co = bpy.data.objects.new("cam", cam); S.collection.objects.link(co); S.camera = co
tgt = toon.empty("cam_tgt", info["cam"][1]); tc = co.constraints.new("TRACK_TO"); tc.target = tgt
fx = efectos.signo((info["spot"][0] + 0.25, info["spot"][1] - 0.2, 2.2 + info["spot"][2]), "!", "_s", size=0.8) if ACCION[esc] == "asustarse" else None
rain = efectos.lluvia((0, -0.5, 1.6), "_ll", w=4.5, h=3.6, n=70) if hora == "noche" and esc == "calle" else None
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
    (cx, cy, cz), tg = info["cam"]
    k = sm(t / 5.0)
    co.location = (cx - 0.3 + 0.5 * k, cy + 0.5 * k, cz)
    tgt.location = (tg[0] + (R["base"]["loc"][0] - s0[0]) * 0.4, tg[1], tg[2])
    toon.render_still(S, f"{out}/f_{f:04d}.png")
