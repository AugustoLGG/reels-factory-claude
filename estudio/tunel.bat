@echo off
REM Publica el estudio en https://estudio.brainboomshorts.online a través de Cloudflare Tunnel (sin abrir puertos).
cloudflared tunnel run estudio
pause
