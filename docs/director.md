# Director — cómo armar una historia

`kit3d/director.py` arma y renderiza una escena de varias tomas a partir de un guion en JSON. Es la pieza que usa el chat de Producción.

```
python3 -I kit3d/director.py escenas/mi_historia.json salida.mp4 [--ancho 540]
```
Renderiza a 540x960 y escala a 1080x1920 (se ve casi igual y tarda la mitad). Si el JSON trae `"audio"`, lo mezcla.
Si el render se corta (reinicio de la máquina), volver a correr el mismo comando con `--seguir`: retoma desde el último cuadro hecho. Un gag de 22 s tarda ~1 h 30 min.

## Estructura del JSON
```json
{
  "personajes": {
    "ana":   {"id": 34, "traje": "buzo"},
    "beto":  {"id": 12},
    "michi": {"criatura": "gato", "escala": 0.75}
  },
  "audio": "voz_antonio.mp3",
  "tomas": [ { ...toma... }, { ...toma... } ]
}
```

### Personajes
- Humanos: `id` del generador (mismo id = mismo personaje en todas las tomas). Se puede pisar: `tipo`, `piel`, `pelo` ([estilo, color]), `barba`, `anteojos`, `traje`, `gorro`, `estampado`.
- `salto`: multiplica la altura del salto (ej. 2.2 en el espacio).
- Criaturas: `{"criatura": "gato|perro|paloma|robot|monstruo|angel|diablito"}`, opcional `col` [r,g,b].
- `escala`: agranda o achica (ej. 0.75 para un gato al lado de un adulto).
- Antes de usar un id, mirar `docs/usados.md` para no repetir.

### Toma
| campo | qué es |
|--|--|
| `dur` | duración en segundos |
| `escenario`, `hora` | uno de `escenarios.ESCENARIOS` y `dia/tarde/noche` |
| `emocion` o `color` | solo para `fondo`: color según la emoción (feliz, triste, enojo, miedo, calma, sorpresa) o un [r,g,b] |
| `camara` | `plano`: general, medio, primer_plano · `a`: a quién mira (en general, sin `a`, usa la cámara del escenario) · `mov`: fijo, acercar, alejar, paneo |
| `en` | dónde arranca cada personaje `[x, y]`; solo aparecen los que están acá |
| `acciones` | lista ordenada por `t` (ver abajo) |
| `props` | `{"tipo": "celular", "mano": "ana", "rot": [x,y,z]}` o `{"tipo": "caja", "en": [x, y, z], "giro": grados}`, opcional `escala`; los animados usan `t` (ej. reloj que suena) y sus parámetros (`hora`, `dia`, `num`, `paginas`, `txt`) |
| `efectos` | `{"tipo": "signo", "t": 1, "sobre": "ana", "txt": "!"}` (sigue la cabeza) o `{"tipo": "poof", "t": 1, "en": [x, y, z]}`. Sobre la cabeza quedan bien: signo, globo (`txt`), nube_pensamiento (`txt`), bateria (`puntos`: [[t, %], ...]). En el espacio: lista (`items`), chat (`mensajes`: [[txt, 0/1]]), vapor, brillo, poof, impacto, humo, lluvia, confeti, cuenta_regresiva, barra |

### Acciones (todas con `quien` y `t`)
- `"anim"`: idle, caminar, correr, saltar, asustarse, senalar, agarrar, tropezar, caer (tropieza y queda tirado, ideal para remates), reir, llorar, bailar, celular, saludar, pensar.
- `"hasta": [x, y]` + `"dur"`: se mueve hasta ahí (con caminar/correr mira hacia donde va y al llegar queda en idle).
- `"expr"`: fija una expresión (neutral, feliz, risa, triste, llanto, enojo, sorpresa, miedo, duda, asco, sospecha).
- `"habla": segundos`: mueve la boca, para sincronizar con la voz.
- `"mira": "otro"`: gira el cuerpo hacia otro personaje.

Automático: si dos personajes quedan a menos de 0,55 m se separan solos; el prop de la mano se esconde en animaciones con los brazos arriba (asustarse, saltar, bailar, reír, llorar, saludar); en primer plano el signo queda más cerca de la cabeza.

## Voces (decisión del 03/12/2026)
- **Narrador principal: Antonio** (ElevenLabs). Reemplaza a Charlie.
- Los demás personajes que hablan usan las voces de **"Mis voces"** de la cuenta, en orden.
- En el JSON, `"narracion": [{"t": seg, "txt": "...", "voz": "narrador" | personaje}]`; `python3 tts/narrar.py escena.json` genera el mp3 (Antonio + Mis voces, con caché) y lo agrega como `audio`. Después se corre el director con `--seguir` y solo mezcla.
- `python3 tts/voces.py` lista las voces de la cuenta y arma `tts/voces.json`; después `voces.voz_de("narrador")` da Antonio y `voces.voz_de("personaje", 0/1/2…)` las otras. La clave va en `~/.secrets/eleven`, nunca en el repo.

## Cómo pasar de guion a JSON
1. Partir el guion en tomas de 1,5 a 4 s (un corte cada vez que cambia la idea o la emoción).
2. Ubicar en el audio de la voz el segundo donde arranca cada frase → ese es el `t` de las acciones de esa toma.
3. Alternar planos: general (situación) → primer plano (reacción) → medio (diálogo). Nunca dos generales seguidos.
4. Gancho en los primeros 1,5 s: primer plano con expresión fuerte o un efecto.
5. Probar una toma sola con un JSON de una toma y `dur` corta antes del render completo.

## Ejemplo
`escenas/prueba_director.json`: 3 tomas, 9 s, dos personajes y un gato (living de tarde).
`escenas/gag_lunes.json`: gag de 6 tomas (~22 s) con despertador, pila que sube y baja, calendario que pasa a SÁB, fondo por emoción y remate.
