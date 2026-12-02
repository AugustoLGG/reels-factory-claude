import json, sys, numpy as np, soundfile as sf
SR = 44100
BEATS = [
    ("Mi gato tiene un trabajo secreto.", 0.5),
    ("Todas las noches, a las tres de la mañana, se escapa por la ventana.", 0.5),
    ("Y vuelve a las cinco, agotado… y con una corbata.", 0.6),
    ("Hoy me hice el dormido… y lo seguí.", 0.5),
    ("En pijama, descalzo, cruzando tres techos.", 0.5),
    ("Hasta que se metió por una rejilla.", 0.6),
    ("Bajé despacio, y escuché voces.", 0.6),
    ("Cincuenta gatos, sentados en círculo.", 0.6),
    ("Mi gato entró, y todos se pusieron de pie.", 0.6),
    ("Golpeó la mesa y dijo: hoy puntuamos a los humanos.", 0.6),
    ("En la pizarra, el ranking de dueños.", 0.5),
    ("El primero tenía nueve. Le cocinaba pollo todos los días.", 0.6),
    ("El último… era yo. Un cuatro sobre diez.", 0.8),
    ("El motivo: compra la comida barata… y no comparte la cama.", 0.7),
    ("Mi gato me miró directo a los ojos. Sabía que yo estaba ahí.", 0.8),
    ("Mañana me evalúan de nuevo. Ya compré pollo.", 0.7),
    ("¿Y tu gato cuánto te puso? Comentá tu nota.", 1.4),
]
if __name__ == "__main__":
    import subprocess, hashlib, os
    KEY = open(os.path.expanduser("~/.secrets/eleven")).read().strip()
    NARR, CAT = "cjVigY5qzO86Huf0OWal", "IKne3meq5aSn9XLyUdCD"
    def synth(txt, voice, st=0.45, sty=0.35):
        h = hashlib.md5((voice + txt).encode()).hexdigest()[:10]; mp = f"el_{h}.mp3"
        if not os.path.exists(mp):
            body = json.dumps({"text": txt, "model_id": "eleven_multilingual_v2", "voice_settings": {"stability": st, "similarity_boost": 0.8, "style": sty}})
            r = subprocess.run(["curl", "-sS", "-f", "-m", "90", "-o", mp, "-X", "POST", f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128",
                                "-H", "xi-api-key: " + KEY, "-H", "Content-Type: application/json", "-d", body])
            assert r.returncode == 0, txt
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", mp, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
        a = np.frombuffer(raw, "float32").copy(); nz = np.where(np.abs(a) > 0.01)[0]
        return a[max(0, nz[0] - 800): nz[-1] + 2000] if len(nz) else a
    class K:
        def create(self, txt, **kw):
            if txt.startswith("Golpeó"):
                a = synth("Golpeó la mesa y dijo:", NARR); b = synth("¡Hoy puntuamos a los humanos!", CAT, 0.35, 0.6)
                return np.concatenate([a, np.zeros(int(0.2 * SR), "float32"), b]), SR
            return synth(txt, NARR), SR
    k = K()
    t = 0.3; tl = []; clips = []
    for txt, tail in BEATS:
        s, r = k.create(txt, voice="em_alex", speed=1.05, lang="es")
        s = np.interp(np.arange(int(len(s) * SR / r)) / SR * r, np.arange(len(s)), s).astype("float32")
        d = len(s) / SR
        tl.append({"t0": t, "d": d, "t1": t + d + tail, "text": txt}); clips.append((t, s)); t += d + tail
    total = t + 0.2; n = int(total * SR)
    vox = np.zeros(n, "float32")
    for t0, s in clips:
        a = int(t0 * SR); vox[a:a + len(s)] += s[: n - a]
    for off, txt in ((0.9, "Miau… ¿empezamos?"), (1.7, "¡Silencio, ya viene!")):
        c = synth(txt, CAT, 0.4, 0.5) * 0.55; a0 = int((tl[6]["t0"] + off) * SR); vox[a0:a0 + len(c)] += c[: n - a0]
    vox = vox / np.abs(vox).max() * 0.9
    json.dump({"beats": tl, "total": total}, open("timeline2.json", "w"), ensure_ascii=False, indent=1)
    rng = np.random.default_rng(11)
    a = np.zeros(n, "float32")
    def add(t0, w, amp=1.0):
        s = int(t0 * SR)
        if s >= n or s < 0: return
        w = w[: n - s]; a[s:s + len(w)] += w * amp
    def tone(f, dur, amp=0.3, dec=8, fm=0):
        x = np.arange(int(dur * SR)) / SR
        return amp * np.sin(2 * np.pi * f * x + fm * np.sin(2 * np.pi * f * 2 * x)) * np.exp(-x * dec)
    def noise(dur, amp=0.3, dec=10, ker=20):
        x = np.arange(int(dur * SR)) / SR
        return np.convolve(rng.normal(0, 1, len(x)), np.ones(ker) / ker, "same") * amp * np.exp(-x * dec)
    def sweep(f0, f1, dur, amp=0.25):
        x = np.arange(int(dur * SR)) / SR
        return amp * np.sin(2 * np.pi * np.cumsum(f0 + (f1 - f0) * x / dur) / SR) * np.sin(np.pi * x / dur)
    def meow(t0, f=600, amp=0.12):
        x = np.arange(int(0.45 * SR)) / SR
        ff = f + 260 * np.sin(np.pi * x / 0.45) ** 2 + 12 * np.sin(2 * np.pi * 8 * x)
        add(t0, amp * np.sin(2 * np.pi * np.cumsum(ff) / SR) * np.sin(np.pi * x / 0.45) ** 0.6)
    B = [b["t0"] for b in tl]; E = [b["t1"] for b in tl]
    # música: pad menor + pulso + arpegio misterioso
    prog = [(0, [110, 130.8, 164.8]), (1, [87.3, 110, 130.8]), (2, [98, 123.5, 146.8]), (3, [110, 130.8, 164.8])]
    for bar, t0 in enumerate(np.arange(0, total, 4.0)):
        for f in prog[bar % 4][1]:
            x = np.arange(int(4.2 * SR)) / SR
            add(t0, 0.03 * np.sin(2 * np.pi * f * x) * np.minimum(1, x / 0.6) * np.minimum(1, (4.2 - x) / 0.8))
        for j in range(8): add(t0 + j * 0.5, tone(prog[bar % 4][1][j % 3] * 4, 0.4, 0.035, 7, 0.3))
    for t0 in np.arange(0.4, total, 0.5): add(t0, tone(55, 0.25, 0.05, 10))
    add(B[1] + 1.4, sweep(300, 900, 0.5, 0.15)); add(B[1] + 1.4, noise(0.5, 0.1, 3, 40))
    for j, f in enumerate((523, 659, 784)): add(B[2] + 2.5 + j * 0.1, tone(f, 0.5, 0.15, 5))
    add(B[3] + 1.0, sweep(250, 700, 0.2, 0.2)); add(B[3] + 1.25, sweep(700, 350, 0.2, 0.2))
    for j in range(5): add(B[4] + 0.3 + j * 0.45, noise(0.07, 0.25, 40, 8))
    add(B[5] + 1.0, sweep(900, 200, 0.5, 0.15)); add(B[5] + 1.5, noise(0.2, 0.5, 20, 6))
    for j in range(8): add(B[6] + 0.4 + j * 0.27, tone(130 + 35 * (j % 3), 0.2, 0.05, 12, 1.2))
    for j in range(6): meow(B[7] + 0.2 + j * 0.45, 500 + 70 * (j % 4), 0.07)
    add(B[8] + 0.7, noise(0.5, 0.35, 5, 80))
    for j in range(5): meow(B[8] + 1.4 + j * 0.15, 650 + 90 * j, 0.06)
    add(B[9] + 1.1, tone(70, 0.5, 0.6, 5)); add(B[9] + 1.1, noise(0.15, 0.6, 30, 6))
    for j in range(5): add(B[10] + 0.3 + j * 0.25, noise(0.08, 0.2, 35, 4))
    for j, f in enumerate((523, 659, 784, 1047)): add(B[11] + 2.4 + j * 0.09, tone(f, 0.6, 0.18, 5))
    for j, f in enumerate((294, 277, 262, 233)): add(B[12] + 1.9 + j * 0.25, tone(f, 0.55, 0.16, 4, 0.3))
    add(B[14] + 1.5, tone(80, 0.6, 0.6, 5)); add(B[14] + 1.5, tone(1500, 0.5, 0.08, 6, 1))
    add(B[15] + 0.3, noise(1.2, 0.12, 1.5, 6))
    meow(B[16] + 1.3, 620, 0.2)
    for j, f in enumerate((784, 988, 1175)): add(B[16] + 1.7 + j * 0.1, tone(f, 0.5, 0.15, 5))
    duck = np.convolve((np.abs(vox) > 0.02).astype("float32"), np.ones(int(0.2 * SR)) / int(0.2 * SR), "same")
    mix = np.clip(vox + a * (0.95 - 0.4 * np.clip(duck, 0, 1)), -0.98, 0.98)
    sf.write("gato_mix.wav", mix, SR)
    print(round(total, 1), [round(b["t0"], 1) for b in tl])
