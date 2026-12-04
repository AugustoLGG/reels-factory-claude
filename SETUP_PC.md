# Instrucciones para Claude Code en la PC de Augusto (Windows)

Sos Claude Code corriendo en la PC de Augusto (Windows, placa AMD RX 550). Tu tarea: dejar funcionando el **estudio de BrainBoom Shorts** en esta PC, publicado con login en **https://estudio.brainboomshorts.online**, y medir cuánto tarda en renderizar. Hacé todo vos con la terminal (PowerShell) y pedile a Augusto solo lo que requiera su navegador o una clave.

Reglas: español rioplatense y mensajes cortos. Revisá el código de cualquier herramienta antes de usarla. No saltes bloqueos de red. **Nunca** escribas claves en el repo, en commits ni en archivos JSON. Si algo falla dos veces, pará y contale a Augusto qué pasó.

## 0. Contexto
- Repo: https://github.com/AugustoLGG/reels-factory-claude (privado; si `git clone` pide login, que Augusto lo haga en el navegador).
- `kit3d/`: biblioteca 3D toon (Blender como módulo `bpy`). Catálogo en `docs/catalogo.md`.
- `kit3d/director.py`: arma un video vertical desde un guion JSON (`escenas/*.json`). Guía: `docs/director.md`.
- `tts/voces.py` y `tts/narrar.py`: voz con ElevenLabs. Narrador principal: **Antonio**; otros personajes: las voces de "Mis voces" de la cuenta.
- `estudio/`: página web local (Starlette) para elegir escenas, generar voz, vista previa y render. Solo escucha en 127.0.0.1:8765. Si un pedido llega por el dominio, exige el login de Cloudflare Access con `brainboomshorts.online@gmail.com`.
- Dominio `brainboomshorts.online` ya está en Cloudflare.

## 1. Programas
```powershell
winget install -e --id Python.Python.3.13
winget install -e --id Git.Git
winget install -e --id Gyan.FFmpeg
winget install -e --id Cloudflare.cloudflared
```
Abrí una terminal nueva y comprobá: `py -3.13 --version`, `git --version`, `ffmpeg -version`, `cloudflared --version`.

## 2. Proyecto
```powershell
cd $HOME
git clone https://github.com/AugustoLGG/reels-factory-claude
cd reels-factory-claude
py -3.13 -m pip install -r estudio\requisitos.txt
py -3.13 -c "import bpy; print(bpy.app.version_string)"
```

## 3. Clave de ElevenLabs
Pedile a Augusto su clave (empieza con `sk_`, permisos: Text to Speech y Voices lectura). Guardala así, **fuera del repo**:
```powershell
New-Item -ItemType Directory -Force $HOME\.secrets | Out-Null
Set-Content -NoNewline $HOME\.secrets\eleven "<CLAVE>"
```
Después:
- `py -3.13 tts\voces.py` → arma `tts\voces.json` con Antonio + "Mis voces". Si responde que falta el permiso `voices_read`, pedile a Augusto el **Voice ID de Antonio** (ElevenLabs → Voices → Antonio → Copy voice ID) y creá `tts\voces.json` a mano:
  `{"principal": {"nombre": "Antonio", "id": "<ID>"}, "mis_voces": []}`
- Opcional: plugin de ElevenLabs para Claude Code (guía oficial https://github.com/elevenlabs/plugin/blob/main/INSTALL.md):
  `claude plugin marketplace add elevenlabs/plugin`, `claude plugin install elevenlabs@elevenlabs`, `claude mcp login plugin:elevenlabs:elevenlabs` (Augusto aprueba en el navegador).

## 4. Prueba local y medición (lo más importante)
1. `estudio\iniciar.bat` (ya tiene el mail). Se abre http://localhost:8765.
2. En la página: escena `gag_lunes` → **Vista previa rápida**. Debe dar 6 imágenes.
3. **Generar voz (Antonio)** → crea `escenas\gag_lunes_voz.mp3` y lo agrega como `audio` al JSON.
4. **Renderizar video**. Anotá los segundos por cuadro que muestra la página (el servidor en la nube tardaba ~9 s por cuadro; el gag son 645 cuadros).
5. Si EEVEE no usa la placa o falla por memoria (la RX 550 tiene 2 GB), probá con `--ancho 432` o cerrá otros programas, y contale a Augusto.

## 5. Publicar con login (Cloudflare)
```powershell
cloudflared tunnel login          # Augusto elige brainboomshorts.online en el navegador
cloudflared tunnel create estudio
cloudflared tunnel route dns estudio estudio.brainboomshorts.online
```
Creá `$HOME\.cloudflared\config.yml` (usá el ID y la ruta del .json que mostró `tunnel create`):
```yaml
tunnel: estudio
credentials-file: C:\Users\<USUARIO>\.cloudflared\<ID-DEL-TUNEL>.json
ingress:
  - hostname: estudio.brainboomshorts.online
    service: http://localhost:8765
  - service: http_status:404
```
Login (lo hace Augusto en https://one.dash.cloudflare.com, guialo paso a paso):
Access → Applications → Add an application → **Self-hosted** → dominio `estudio.brainboomshorts.online` → política **Allow** → **Emails** → `brainboomshorts.online@gmail.com` → login **One-time PIN**.

Probá: `estudio\tunel.bat` y abrir https://estudio.brainboomshorts.online desde el celular → debe pedir el código del mail y después mostrar el estudio. Sin login tiene que dar "Acceso denegado".

Opcional: que arranquen solos con Windows (`cloudflared service install` y una tarea programada para `estudio\iniciar.bat`), solo si Augusto lo pide.

## 6. Al terminar
Escribile a Augusto un resumen de máx. 300 palabras: qué quedó andando, segundos por cuadro medidos, cuánto tardó el gag, problemas y qué falta. Si cambiaste código, commit y push al repo (sin claves).
