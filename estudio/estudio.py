# Estudio local de BrainBoom Shorts: elegir/editar una escena, generar voz, previsualizar y renderizar desde el navegador.
# Corre en tu PC (127.0.0.1:8765). Para verlo desde afuera se publica con Cloudflare Tunnel + Cloudflare Access (login).
# Uso:  python estudio/estudio.py         (en Windows: estudio\iniciar.bat)
#
# Seguridad: el servidor solo escucha en 127.0.0.1. Si el pedido llega por el túnel (Host != localhost),
# exige el encabezado que pone Cloudflare Access con tu mail (variable ESTUDIO_EMAIL). Sin Access configurado, no entra nadie de afuera.
import os, sys, json, glob, subprocess, time, re, shutil
from starlette.applications import Starlette
from starlette.responses import HTMLResponse, JSONResponse, FileResponse, PlainTextResponse
from starlette.routing import Route
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
import uvicorn

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESCENAS = os.path.join(RAIZ, "escenas")
SALIDAS = os.path.join(RAIZ, "salidas")
PY = sys.executable
EMAIL = os.environ.get("ESTUDIO_EMAIL", "").strip().lower()
os.makedirs(SALIDAS, exist_ok=True)
TRABAJOS = {}   # nombre -> dict(proc, tipo, inicio, log)

def _nombre(n):
    n = re.sub(r"[^a-zA-Z0-9_\-]", "", n or "")
    if not n: raise ValueError("nombre inválido")
    return n

class Guardia(BaseHTTPMiddleware):
    async def dispatch(self, req, call_next):
        host = (req.headers.get("host") or "").split(":")[0]
        if host not in ("localhost", "127.0.0.1"):
            mail = (req.headers.get("cf-access-authenticated-user-email") or "").lower()
            if not EMAIL or mail != EMAIL:
                return PlainTextResponse("Acceso denegado (falta login de Cloudflare Access).", 403)
        return await call_next(req)

def total_cuadros(esc):
    return sum(int(round(t["dur"] * 30)) for t in esc["tomas"])

async def lista(req):
    out = []
    for p in sorted(glob.glob(os.path.join(ESCENAS, "*.json"))):
        n = os.path.splitext(os.path.basename(p))[0]
        try: esc = json.load(open(p, encoding="utf-8")); dur = sum(t["dur"] for t in esc["tomas"]); tit = esc.get("titulo", n)
        except Exception as e: esc, dur, tit = {}, 0, f"(error: {e})"
        mp4 = os.path.join(SALIDAS, n + ".mp4")
        out.append(dict(nombre=n, titulo=tit, dur=round(dur, 1), video=os.path.exists(mp4), voz="narracion" in esc, audio="audio" in esc))
    return JSONResponse(out)

async def escena(req):
    n = _nombre(req.path_params["n"]); p = os.path.join(ESCENAS, n + ".json")
    if req.method == "GET":
        return PlainTextResponse(open(p, encoding="utf-8").read() if os.path.exists(p) else "{}")
    txt = (await req.body()).decode("utf-8")
    try: json.loads(txt)
    except Exception as e: return JSONResponse({"error": f"JSON inválido: {e}"}, 400)
    open(p, "w", encoding="utf-8").write(txt); return JSONResponse({"ok": True})

def _lanzar(n, tipo, cmd):
    if n in TRABAJOS and TRABAJOS[n]["proc"].poll() is None:
        return JSONResponse({"error": "ya hay un trabajo corriendo para esta escena"}, 409)
    log = os.path.join(SALIDAS, f"{n}_{tipo}.log")
    proc = subprocess.Popen(cmd, cwd=RAIZ, stdout=open(log, "w", encoding="utf-8"), stderr=subprocess.STDOUT)
    TRABAJOS[n] = dict(proc=proc, tipo=tipo, inicio=time.time(), log=log)
    return JSONResponse({"ok": True})

async def render(req):
    n = _nombre(req.path_params["n"]); q = await req.json()
    ancho = int(q.get("ancho", 540)); seguir = q.get("seguir", True)
    cmd = [PY, "-I", os.path.join(RAIZ, "kit3d", "director.py"), os.path.join(ESCENAS, n + ".json"),
           os.path.join(SALIDAS, n + ".mp4"), "--ancho", str(ancho)] + (["--seguir"] if seguir else [])
    return _lanzar(n, "render", cmd)

async def preview(req):
    """Un cuadro por toma, a 270 de ancho: sirve para ver encuadres en segundos."""
    n = _nombre(req.path_params["n"]); esc = json.load(open(os.path.join(ESCENAS, n + ".json"), encoding="utf-8"))
    prev = {"personajes": esc["personajes"], "tomas": []}
    for t in esc["tomas"]:
        t = json.loads(json.dumps(t)); k = t["dur"] * 0.6; t["dur"] = 0.034
        for a in t.get("acciones", []): a["t"] -= k
        for a in t.get("efectos", []): a["t"] = a.get("t", 0) - k
        for a in t.get("props", []):
            a["t"] = a.get("t", 0) - k
            if "paginas" in a: a["paginas"] = [[p[0] - k] + p[1:] for p in a["paginas"]]
        prev["tomas"].append(t)
    pj = os.path.join(SALIDAS, n + "_preview.json"); json.dump(prev, open(pj, "w", encoding="utf-8"))
    cmd = [PY, "-I", os.path.join(RAIZ, "kit3d", "director.py"), pj, os.path.join(SALIDAS, n + "_preview.mp4"), "--ancho", "270"]
    return _lanzar(n, "preview", cmd)

async def voz(req):
    n = _nombre(req.path_params["n"])
    return _lanzar(n, "voz", [PY, os.path.join(RAIZ, "tts", "narrar.py"), os.path.join(ESCENAS, n + ".json")])

async def estado(req):
    n = _nombre(req.path_params["n"]); esc = json.load(open(os.path.join(ESCENAS, n + ".json"), encoding="utf-8"))
    tr = TRABAJOS.get(n); d = dict(corriendo=False, tipo=None, hechos=0, total=total_cuadros(esc), log="")
    carpeta = os.path.join(SALIDAS, n + ".mp4_cuadros")
    if tr:
        d.update(corriendo=tr["proc"].poll() is None, tipo=tr["tipo"], codigo=tr["proc"].poll(),
                 segundos=int(time.time() - tr["inicio"]))
        if tr["tipo"] == "preview": carpeta = os.path.join(SALIDAS, n + "_preview.mp4_cuadros"); d["total"] = len(esc["tomas"])
        try: d["log"] = "\n".join(l for l in open(tr["log"], encoding="utf-8", errors="ignore").read().splitlines()
                                   if "degenerated triangle" not in l and "EGL" not in l)[-1500:]
        except Exception: pass
    if os.path.isdir(carpeta): d["hechos"] = len([f for f in os.listdir(carpeta) if f.endswith(".png")])
    d["previews"] = sorted(os.path.basename(f) for f in glob.glob(os.path.join(SALIDAS, n + "_preview.mp4_cuadros", "*.png")))
    d["video"] = os.path.exists(os.path.join(SALIDAS, n + ".mp4"))
    return JSONResponse(d)

async def archivo(req):
    rel = req.path_params["rel"]; p = os.path.realpath(os.path.join(SALIDAS, rel))
    if not p.startswith(os.path.realpath(SALIDAS)) or not os.path.isfile(p): return PlainTextResponse("no existe", 404)
    return FileResponse(p)

async def cancelar(req):
    n = _nombre(req.path_params["n"]); tr = TRABAJOS.get(n)
    if tr and tr["proc"].poll() is None: tr["proc"].terminate()
    return JSONResponse({"ok": True})

async def inicio(req):
    return HTMLResponse(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html"), encoding="utf-8").read())

app = Starlette(routes=[
    Route("/", inicio), Route("/api/escenas", lista),
    Route("/api/escena/{n}", escena, methods=["GET", "PUT"]),
    Route("/api/render/{n}", render, methods=["POST"]), Route("/api/preview/{n}", preview, methods=["POST"]),
    Route("/api/voz/{n}", voz, methods=["POST"]), Route("/api/cancelar/{n}", cancelar, methods=["POST"]),
    Route("/api/estado/{n}", estado), Route("/archivo/{rel:path}", archivo),
], middleware=[Middleware(Guardia)])

if __name__ == "__main__":
    print("Estudio en http://localhost:8765  (Ctrl+C para cortar)")
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("ESTUDIO_PUERTO", 8765)), log_level="warning")
