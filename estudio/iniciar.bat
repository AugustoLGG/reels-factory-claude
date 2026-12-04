@echo off
REM Estudio BrainBoom Shorts. Cambiá el mail por el tuyo (el mismo que pusiste en Cloudflare Access).
set ESTUDIO_EMAIL=brainboomshorts.online@gmail.com
cd /d "%~dp0.."
start "" http://localhost:8765
py -3.13 estudio\estudio.py
pause
