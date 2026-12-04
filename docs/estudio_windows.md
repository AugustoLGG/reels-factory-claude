# Estudio en tu PC (Windows) — instalación

El estudio es una página que corre en tu PC: elegís una escena, generás la voz, ves una vista previa y renderizás el video con tu placa de video. Desde afuera se entra por **https://estudio.brainboomshorts.online** con login de Cloudflare (solo tu mail).

## 1. Programas (una sola vez)
Abrí **PowerShell** y pegá:
```
winget install Python.Python.3.13 Git.Git Gyan.FFmpeg Cloudflare.cloudflared
```
Cerrá y volvé a abrir PowerShell.

## 2. Bajar el proyecto e instalar
```
cd $HOME
git clone https://github.com/AugustoLGG/reels-factory-claude
cd reels-factory-claude
py -3.13 -m pip install -r estudio\requisitos.txt
```
(`bpy` es Blender como módulo, pesa ~400 MB.)

## 3. Clave de ElevenLabs (solo voces)
```
mkdir $HOME\.secrets
Set-Content -NoNewline $HOME\.secrets\eleven "sk_TU_CLAVE"
```
Nunca se sube al repo.

## 4. Probar en local
Hacé doble clic en `estudio\iniciar.bat` (ya tiene tu mail). Se abre http://localhost:8765.
Probá **Vista previa rápida** en `gag_lunes` (un cuadro por toma) y después **Renderizar video**. Anotá cuánto tarda: es la medida clave.

## 5. Publicarlo con login (Cloudflare)
En PowerShell, dentro de la carpeta del proyecto:
```
cloudflared tunnel login                 # elegís brainboomshorts.online en el navegador
cloudflared tunnel create estudio
cloudflared tunnel route dns estudio estudio.brainboomshorts.online
```
Creá el archivo `C:\Users\TU_USUARIO\.cloudflared\config.yml` con:
```
tunnel: estudio
credentials-file: C:\Users\TU_USUARIO\.cloudflared\<ID-DEL-TUNEL>.json
ingress:
  - hostname: estudio.brainboomshorts.online
    service: http://localhost:8765
  - service: http_status:404
```
Login (obligatorio, sin esto el estudio rechaza todo lo que venga de afuera):
1. https://one.dash.cloudflare.com → **Access → Applications → Add an application → Self-hosted**.
2. Dominio: `estudio.brainboomshorts.online`.
3. Política: **Allow** → **Emails** → `brainboomshorts.online@gmail.com`. Método de login: **One-time PIN** (te llega un código al mail).

Para usarlo: doble clic en `estudio\iniciar.bat` y en `estudio\tunel.bat`. Entrás desde el celular a https://estudio.brainboomshorts.online.

## Seguridad
- El estudio solo escucha en tu PC (127.0.0.1); no abre puertos.
- Si alguien llega por el dominio sin pasar el login de Cloudflare con tu mail, recibe "Acceso denegado".
- No guardes la clave de ElevenLabs en el repo ni en el JSON.

## Placa de video (RX 550)
Es una placa de entrada (2 GB). Igual tiene que ser bastante más rápida que el servidor actual (~9 s por cuadro). Medimos con el gag y decidimos.
