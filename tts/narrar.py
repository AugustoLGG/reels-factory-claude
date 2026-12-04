# Arma el audio de una escena del director a partir de su campo "narracion" (voz de Antonio + "Mis voces").
# Uso: python3 tts/narrar.py escenas/gag_lunes.json   -> escenas/gag_lunes_voz.mp3 y le agrega "audio" al JSON
# Cada línea: {"t": segundo absoluto del video, "txt": "...", "voz": "narrador" | nombre de personaje}
# Opcional: "voces": {"personaje": "Nombre de la voz"} en el JSON fija la voz de un personaje (o del narrador).
# Los personajes que hablan reciben una voz de "Mis voces" según el orden en que aparecen.
# Necesita ~/.secrets/eleven (clave sk_...) y tts/voces.json (python3 tts/voces.py). Cachea cada frase en tts/cache/.
import json, os, sys, subprocess, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voces

SR = 44100
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")

def tts(txt, voice_id, estabilidad=0.45, estilo=0.35):
    os.makedirs(CACHE, exist_ok=True)
    mp = os.path.join(CACHE, hashlib.md5((voice_id + txt).encode()).hexdigest()[:12] + ".mp3")
    if not os.path.exists(mp):
        body = json.dumps({"text": txt, "model_id": "eleven_multilingual_v2",
                           "voice_settings": {"stability": estabilidad, "similarity_boost": 0.8, "style": estilo}})
        r = subprocess.run(["curl", "-sS", "-f", "-m", "90", "-o", mp, "-X", "POST",
                            f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
                            "-H", "xi-api-key: " + voces._clave(), "-H", "Content-Type: application/json", "-d", body])
        if r.returncode != 0: sys.exit(f"Falló la voz para: {txt}")
    return mp

def duracion(mp):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)

def narrar(ruta):
    esc = json.load(open(ruta)); lineas = esc.get("narracion", [])
    if not lineas: sys.exit("La escena no tiene 'narracion'.")
    total = sum(t["dur"] for t in esc["tomas"])
    orden = {}; entradas = []
    for ln in sorted(lineas, key=lambda x: x["t"]):
        quien = ln.get("voz", "narrador")
        fija = esc.get("voces", {}).get(quien)                    # "voces": {"elsa": "Ines"} elige una voz por nombre
        if fija: vid = voces.voz_por_nombre(fija)
        else: vid = voces.voz_de("narrador") if quien == "narrador" else voces.voz_de("personaje", orden.setdefault(quien, len(orden)))
        mp = tts(ln["txt"], vid); d = duracion(mp)
        print(f"{ln['t']:5.1f}s  {quien:10s} {d:4.1f}s  {ln['txt']}")
        entradas.append((ln["t"], mp))
    salida = os.path.splitext(ruta)[0] + "_voz.mp3"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-t", f"{total:.2f}", "-i", f"anullsrc=r={SR}:cl=mono"]
    filt = []; mix = ["[0]"]
    for k, (t0, mp) in enumerate(entradas):
        cmd += ["-i", mp]; filt.append(f"[{k + 1}]adelay={int(t0 * 1000)}|{int(t0 * 1000)}[a{k}]"); mix.append(f"[a{k}]")
    filt.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0,loudnorm=I=-16:TP=-1.5[out]")
    cmd += ["-filter_complex", ";".join(filt), "-map", "[out]", "-ar", str(SR), salida]
    subprocess.run(cmd, check=True)
    esc["audio"] = os.path.relpath(salida, os.getcwd()); json.dump(esc, open(ruta, "w"), ensure_ascii=False, indent=1)
    print("Listo:", salida, "(agregado como 'audio' en la escena)")

if __name__ == "__main__":
    narrar(sys.argv[1])
