# Catálogo de assets — estilo 3D toon (kit3d/)

Estilo aprobado el 02/12/2026: modelos 3D con sombreado plano de 2-3 tonos (cel-shading), contorno exterior (casco invertido) y contornos internos (Freestyle) en brazos, ojos, boca y nariz. Luz de día cálida.
Render con Blender como módulo de Python (`bpy` 5.3, paquete oficial de la Blender Foundation en PyPI), motor EEVEE.

## Módulos
| Archivo | Qué tiene |
|--|--|
| `kit3d/toon.py` | Materiales toon/flat, contornos, primitivas (sphere, capsule, box, polyline), luz de día y render |
| `kit3d/cuerpos.py` | 6 cuerpos humanos con el mismo rig |
| `kit3d/caras.py` | Caras por partes, 11 expresiones, 7 peinados, barba/bigote, anteojos, paletas de piel y pelo |
| `kit3d/animaciones.py` | 11 animaciones que funcionan en cualquier cuerpo |
| `kit3d/generador.py` | `personaje(id)`: elenco nuevo y reproducible a partir de un número |
| `kit3d/hojas.py` | Genera las hojas de prueba de este catálogo |

## Rig común (todos los cuerpos)
`root` (piso, giro, caídas) › `hips` (altura, squash & stretch) › `body` (inclinación) › `head` y `hombro±1` › `codo±1`; `hips` › `cadera±1` › `rodilla±1`.
Ayudantes en `animaciones.py`: `arm(R, i, adelante, costado, codo)`, `leg(R, i, muslo, rodilla)`, `crouch(R, 0..1)` (se agacha sin que los pies se hundan).
Las animaciones solo tocan estos pivotes y escalan con `dims`, por eso sirven en cualquier cuerpo.

## Fichas

### Cuerpos — `cuerpos.TIPOS`
| id | cabeza | alto aprox. | notas | compatibilidad |
|--|--|--|--|--|
| nino | 0.40 | 1.6 | cabezón, piernas cortas | todas las animaciones |
| adolescente | 0.36 | 1.9 | | todas |
| adulto | 0.34 | 2.2 | | todas |
| flaco | 0.33 | 2.3 | | todas |
| robusto | 0.35 | 2.1 | torso ancho | todas |
| mayor | 0.34 | 2.0 | encorvado 10° | todas |

Ancla de cámara: la cara está a `hips + th*1.68 + hr*0.88` del piso (en el nino, 1.24). Para plano medio, apuntar a esa altura.

### Caras — `caras.EXPR`
neutral, feliz, risa, triste, llanto, enojo, sorpresa, miedo, duda, asco, sospecha. Se pueden mezclar: `caras.expr("neutral", "miedo", 0.5)`.
- Piel (`caras.PIEL`): clara, durazno, trigo, canela, morena, oscura.
- Pelo (`caras.PELO`): negro, castano, rubio, colorado, gris, blanco, azul, rosa.
- Peinados: corto, pelado, largo, colita, parado, rulos, rapado. Extras: bigote, barba, anteojos.

### Ropa (versión inicial)
Color de arriba, de abajo y de calzado por personaje (paletas en `generador.py`). Las prendas por capas (buzos, camperas, vestidos, uniformes, disfraces, gorros) van en el bloque 2.

### Animaciones — `animaciones.ANIMS`
idle (cambia el peso de pierna), caminar, correr, saltar (con anticipación y amortiguación), asustarse (manos a la cabeza), señalar (otra mano en la cintura), agarrar (se agacha de verdad), tropezar (frena con las manos), reír (manos a la panza), llorar (manos a la cara), bailar. Todas usan codos y rodillas, y cada una trae su expresión y su parpadeo.

### Generador
`generador.personaje(id)` arma cuerpo, piel, peinado y color de pelo, barba, anteojos y ropa. El mismo id da siempre el mismo personaje. `generador.describir(ficha)` lo resume en una línea.

## Hojas de prueba
- Cuerpos: `docs/hojas/cuerpos.jpg`
- Expresiones: `docs/hojas/caras.jpg`
- Elenco #1 a #12: `docs/hojas/elenco.jpg`
- Animaciones: `docs/hojas/animaciones.jpg` (un cuadro cada 0,5 s)

Para regenerarlas: `python3 -I kit3d/hojas.py cuerpos|caras|elenco|anim SALIDA`.

## Rendimiento (2 núcleos, sin GPU)
Hoja 1920x1080 con 12 personajes: ~20 s por cuadro. Toma vertical 1080x1920 con escenario: ~20 s por cuadro con contornos. Con muchos personajes la RAM se va: las esferas van sin subdivisión, con 32 segmentos y sombreado suave.

## Pendiente (próximos bloques)
2. Ropa por capas y props. 3. Escenarios 3D (dormitorio ya probado en `prueba_toon.py`). 4. Animales y criaturas. 5. Efectos (poof, brillo, impacto, lluvia).
