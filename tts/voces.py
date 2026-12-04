# Voces de ElevenLabs para los videos. Regla (03/12/2026): narrador principal = "Antonio";
# los demás personajes usan las voces de "Mis voces" de la cuenta, en orden.
# Uso:  python3 tts/voces.py            -> lista las voces de la cuenta y arma tts/voces.json
#       from voces import voz_de(nombre_personaje, orden)  -> voice_id para usar en text-to-speech
# La clave vive en ~/.secrets/eleven y NUNCA se sube al repo.
import json, os, subprocess, sys

CFG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voces.json")
PRINCIPAL = "Antonio"

def _clave():
    return open(os.path.expanduser("~/.secrets/eleven")).read().strip()

def listar():
    """Pide a ElevenLabs las voces de la cuenta. 'Mis voces' = categorías cloned / generated / professional."""
    r = subprocess.run(["curl", "-sS", "-f", "-m", "30", "https://api.elevenlabs.io/v1/voices", "-H", "xi-api-key: " + _clave()],
                       capture_output=True, text=True)
    if r.returncode != 0: sys.exit("No pude leer las voces (¿clave o red?): " + r.stderr.strip())
    return json.loads(r.stdout)["voices"]

def armar():
    vs = listar()
    mias = [v for v in vs if v.get("category") in ("cloned", "generated", "professional")]
    ppal = next((v for v in vs if v["name"].strip().lower().startswith(PRINCIPAL.lower())), None)
    if ppal is None: sys.exit(f"No encontré la voz '{PRINCIPAL}' en la cuenta.")
    cfg = {"principal": {"nombre": ppal["name"], "id": ppal["voice_id"]},
           "mis_voces": [{"nombre": v["name"], "id": v["voice_id"]} for v in mias if v["voice_id"] != ppal["voice_id"]]}
    json.dump(cfg, open(CFG, "w"), ensure_ascii=False, indent=1)
    print(f"Principal: {cfg['principal']['nombre']}"); [print(" -", v["nombre"]) for v in cfg["mis_voces"]]

def voz_de(rol="narrador", orden=0):
    """Narrador -> Antonio. Otros personajes -> 'mis voces' en orden (0, 1, 2...)."""
    cfg = json.load(open(CFG))
    if rol == "narrador" or not cfg["mis_voces"]: return cfg["principal"]["id"]
    return cfg["mis_voces"][orden % len(cfg["mis_voces"])]["id"]

def voz_por_nombre(nombre):
    """Busca una voz de la cuenta por el comienzo del nombre (ej. "Ines", "El Faraón")."""
    cfg = json.load(open(CFG)); n = nombre.strip().lower()
    for v in [cfg["principal"]] + cfg["mis_voces"]:
        if v["nombre"].strip().lower().startswith(n): return v["id"]
    sys.exit(f"No encontré la voz '{nombre}' (corré python3 tts/voces.py).")

if __name__ == "__main__":
    armar()
