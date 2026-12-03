# Receta: reel 2.5D de ~50 s (probada con "El trabajo secreto de mi gato")

## Requisitos
python3: pillow, numpy, scipy, soundfile · ffmpeg · fuentes en ./fonts (Montserrat Black, Baloo2 ExtraBold) · key en ~/.secrets/eleven (nunca en el repo; solo permite TTS).
Voces ElevenLabs: narrador cjVigY5qzO86Huf0OWal · gato Charlie IKne3meq5aSn9XLyUdCD (usar Charlie también para narrar en los próximos videos).

## Pasos
1. GUION: 15-17 frases cortas (BEATS en tts/el_audio.py, con cola de silencio). Gancho en las primeras 5 palabras, intriga, giro, cierre que pide comentar. Total ≥50 s.
2. AUDIO: `python3 tts/el_audio.py` → mp3 por frase (cacheados por hash), recorta silencios, genera timeline2.json (duración de cada beat) y la mezcla (música/SFX sintéticos + ducking).
3. TOMAS: en kit/gato_video.py, función shot(b,u,D,t) por beat: devuelve (escena, cámara cx/cy/zoom, capas de sprites, overlays, shake, grade). 1 beat = 1 toma con acción (caminar, saltar, squash&stretch, poof). Cámara con interpolación y temblor.
4. ARTE (kit/kit.py): sprites sombreados por normales del alpha, fondos en capas con paralaje, bloom, viñeta, grano. Personajes: Lucho (head/body/arm) y gato (cat_sprite/tail). Escenarios: cuarto, techos, sótano.
5. TEXTOS: estilo A (subtítulos 2-3 palabras, MAYÚSCULAS, borde negro, palabra clave amarilla, 20 % más chicos) + píldora de hora estilo C. Sin onomatopeyas "PUM".
6. RENDER: `python3 kit/gato_video.py salida.mp4` (1080x1920, 30 fps, Pool(2), ~6 s de render por s de video; 51 s ≈ 5,5 min).
7. REVISIÓN: `python3 kit/check.py t0 t1 mosaico.jpg` → un cuadro cada 0,5 s; chequear encuadre, cortes, textos pisados, lógica de cada toma. Escuchar el audio.
8. PUBLICAR: título, descripción, 3-5 hashtags, marcar "contenido con IA".

## Errores ya resueltos (no repetir)
- Brazo tapando cara → IK con signo de codo según altura de mano.
- Vetas en sombreado → gaussian_filter de scipy, no blur de PIL.
- Overlays semitransparentes → canvas aparte (flat/flush); frame a RGBA antes de overlays, RGB al devolver.
- Rejilla pegada al borde y fondos visibles → rejilla en x 860-1050 + gradiente dark.
- Subtítulos de 4 renglones → frases de 2-3 palabras (chunks_of).
- Arte nuevo (personajes/escenarios) = usar Opus; reusar el kit existente alcanza con Sonnet.

## Biblioteca (siguiente)
Personajes y escenarios como módulos: cada uno en su archivo con función de sprite + ficha (nombre, paleta, expresiones). Registrar usos en docs/usados.md para no repetir combinación personaje+escenario. Meta: 8 personajes × 8 escenarios, rotar combinaciones.

## Estilo 3D toon (desde 02/12/2026)
Kit nuevo en `kit3d/` (Blender como módulo: `pip install --break-system-packages bpy`, Python 3.13). Ver `docs/catalogo.md`. Correr scripts con `python3 -I kit3d/ARCHIVO.py`.
