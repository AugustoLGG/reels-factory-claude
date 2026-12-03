# Catálogo de assets — estilo 3D toon (kit3d/)

Estilo aprobado el 02/12/2026: modelos 3D con sombreado plano de 2-3 tonos (cel-shading), contorno exterior (casco invertido) y contornos internos (Freestyle) en brazos, ojos, boca y nariz. Luz de día cálida.
Render con Blender como módulo de Python (`bpy` 5.3, paquete oficial de la Blender Foundation en PyPI), motor EEVEE.

## Módulos
| Archivo | Qué tiene |
|--|--|
| `kit3d/toon.py` | Materiales toon/flat, contornos, primitivas (sphere, capsule, box, polyline), luz de día y render |
| `kit3d/cuerpos.py` | 6 cuerpos humanos con el mismo rig |
| `kit3d/caras.py` | Caras por partes, 13 expresiones (con ojeras), 7 peinados, barba/bigote, anteojos, paletas de piel y pelo |
| `kit3d/animaciones.py` | 14 animaciones que funcionan en cualquier cuerpo |
| `kit3d/ropa.py` | 17 trajes por capas, 6 gorros, estampados (rayas, lunares, cuadros), mangas/pantalón cortos, mochila |
| `kit3d/props.py` | 25 props (8 animados) y `en_mano(R, prop, i)` para que cualquier personaje lo agarre |
| `kit3d/efectos.py` | 15 efectos animados: globo de diálogo, nube de pensamiento, pila sobre la cabeza, lista numerada, chat, vapor, poof, brillo, impacto, humo, lluvia, confeti, signos de cómic, cuenta regresiva y barra de porcentaje |
| `kit3d/escenarios.py` | 19 escenarios (dormitorio, living, cocina, calle, aula, oficina, super, laboratorio, hospital, espacio, fondo, carcel, desierto, bosque, playa, cancha, banco, techo, piel) × 3 horas (día, tarde, noche), con capas de profundidad |
| `kit3d/escena_prueba.py` | Escena de 5 s por escenario: un personaje entra caminando y hace una acción |
| `kit3d/criaturas.py` | Gato, perro, paloma, robot, monstruo, ángel, diablito y ácaro con el mismo rig (todas las animaciones y expresiones sirven) |
| `kit3d/director.py` | Arma y renderiza escenas de varias tomas desde un guion JSON (ver `docs/director.md`) |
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
neutral, feliz, risa, triste, llanto, enojo, sorpresa, miedo, duda, asco, sospecha, cansado (ojeras y párpados caídos), sonrisa_falsa (sonrisa con cejas preocupadas y gota). Se pueden mezclar: `caras.expr("neutral", "miedo", 0.5)`.
- Piel (`caras.PIEL`): clara, durazno, trigo, canela, morena, oscura.
- Pelo (`caras.PELO`): negro, castano, rubio, colorado, gris, blanco, azul, rosa.
- Peinados: corto, pelado, largo, colita, parado, rulos, rapado. Extras: bigote, barba, anteojos.

### Ropa — `ropa.vestir(R, traje, arriba, abajo, gorro, estampado, color2, calzado, mangas, piernas, mochila)`
Trajes (pulidos 03/12: traje con solapas, bata con solapas y bolsillos (sin cierre), héroe con emblema, guantes y botas, cocinero con delantal y pañuelo): casual, remera_short, buzo (capucha + bolsillo), campera (con cierre), camisa (cuello + corbata), traje, escolar, vestido, pijama (lunares), medico (bata + cruz), policia (+ gorra), preso (naranja), cocinero (+ gorro), obrero (chaleco + casco), deportivo (rayas + short), heroe (capa + antifaz, diseño propio), cientifico (bata).
Gorros (`ropa.poner_gorro`): gorra, lana, sombrero, cocinero, policia, casco. El pelo de arriba se oculta solo debajo del gorro.
Estampados: rayas, lunares, cuadros (en cualquier color con `color2`).

### Props — `props.CATALOGO`
reloj_digital (titila y vibra al sonar), bateria (`set_bateria(P, %)`), celular_app (app + dedo que toca), calendario (pasa hojas con `paginas`), registradora (cajón y ticket), ramo, taza, guirnalda (temporada), celular (pantalla con chat), llaves, billete (o fajo con `n`), moneda, maletin, caja, cartel (con texto), pizza, hamburguesa, manzana, vaso, botella, silla, mesa, sillon, puerta, auto.
Anclas: todos apoyan en el piso en (0,0,0) salvo los chicos, que se agarran con `props.en_mano(R, prop, 1)`. Los animados registran su `update(t)` en `props.UPD[nombre]` (el director los mueve solo).

### Efectos — `efectos.CATALOGO`
Cada uno devuelve `update(t)` (con `update.root` para moverlo): globo (diálogo con texto), nube_pensamiento, bateria (pila sobre la cabeza que sube o baja con `puntos`), lista (numerada, se completa), chat (mensajes que aparecen), vapor, poof (aparecer/desaparecer), brillo (titila), impacto (estrella de cómic), humo (sube), lluvia y confeti (en loop, sin contorno), signo ("!", "?", "!?" sobre la cabeza), cuenta_regresiva (3, 2, 1, ¡YA! con pop), barra (se llena con el % arriba).

### Escenarios — `escenarios.build(nombre, hora)`
Devuelve `spot` (dónde parar al personaje), `entrada` (desde dónde entra caminando) y `cam` (ubicación y objetivo de cámara sugeridos).
| id | capas (frente / medio / fondo / exterior) | paleta | anclas |
|--|--|--|--|
| dormitorio | silla en primer plano / alfombra, cama, mesita con velador / pared con ventana, estante con libros / cielo con sol o luna | pared durazno, piso madera | spot (0.1, 0.45) |
| living | plantas en primer plano / sillón, mesa ratona, alfombra / tele, cuadro, lámpara de pie / ventana | verde agua, piso claro | spot (-0.2, 0.4) |
| cocina | mesa y silla en primer plano / bajo mesada con puertas, anafe con olla / alacena, azulejos a cuadros, heladera | crema y verde, piso de baldosas | spot (-0.3, 0.9) |
| aula | pupitres en primer plano / escritorio con manzana / pizarrón con "2 + 2 = ?", reloj | verde claro, piso madera | spot (-0.4, 0.9) |
| oficina | mampara en primer plano / escritorio con monitor y taza / archivero, planta, ventanal | gris azulado | spot (0, 0.7) |
| super | changuito en primer plano / pasillo / góndolas con productos de colores, heladera, cartel "SÚPER" | crema, piso blanco | spot (0, 1.0) |
| laboratorio | caja en primer plano / mesada con frascos de colores y microscopio / pantalla con gráfico | blanco y celeste | spot (0.1, 0.6) |
| hospital | planta en primer plano / cama con barandas, suero / monitor "♥ 72", cortina, cuadro | verde agua | spot (0.1, 0.6) |
| espacio | roca en primer plano / suelo lunar con cráteres, bandera / planeta con anillo, Tierra, estrellas | azul noche y gris | spot (0.1, 0.5) |
| fondo | — / personaje con sombra / fondo plano de un color (para retos, textos y emociones) | por emoción: `escenarios.EMOCION` (feliz, triste, enojo, miedo, calma, sorpresa, neutral) | spot (0.1, 0.45) |
| carcel | rejas en primer plano / cucheta, inodoro / pared de ladrillo con ventanita enrejada | grises | spot (0, 0.7) |
| desierto | cactus en primer plano / arena, piedras, cactus / dunas, montañas planas, sol grande | arena y celeste | spot (0, 1.0) |
| bosque | tronco caído en primer plano / hongos, arbustos / pinos y árboles a distintas profundidades | verdes; lindo de tarde | spot (0, 1.0) |
| playa | pelota en primer plano / arena, toalla, sombrilla, palmera / mar con olas y orilla | arena, celeste | spot (0, 1.0) |
| cancha | pelota en primer plano / césped a franjas, círculo central, arco con red / tribuna con hinchada, torres de luz | verde; de noche con reflectores | spot (0, 1.0) |
| banco | fila con postes en primer plano / mostrador con ventanillas / bóveda redonda, cartel "BANCO", planta | crema y madera, piso de mármol | spot (0.2, 0.6) |
| techo | — / losa, paneles solares, tanque, antena / ciudad de fondo; de noche, luna y estrellas (azotea de noche) | gris y azul | spot (-0.3, 1.2) |
| piel | — / piel vista de muy cerca con células, poros y pelos gigantes / ácaros (`criaturas.acaro`) | rosados | para datos curiosos del cuerpo |
| calle | auto estacionado en primer plano / vereda, farol, árbol / fila de edificios con ventanas / skyline lejano y cielo | edificios pastel; de noche, ventanas prendidas, estrellas y farol | spot (0.3, 0.7), piso de vereda a 0.12 |

Horas (`escenarios.HORAS`): **día** (sol cálido, cielo celeste), **tarde** (luz naranja baja, cielo durazno, lámparas a media potencia), **noche** (luz azulada, lámparas y farol prendidos, estrellas).
Ayudantes: `ventana()`, `cuadro()`, `planta()`, `lampara()`, `cuarto()` para armar escenarios nuevos rápido.

### Animaciones — `animaciones.ANIMS`
idle (cambia el peso de pierna), caminar, correr, saltar (con anticipación y amortiguación), asustarse (brazos arriba y tiembla), señalar (otra mano en la cintura), agarrar (se agacha de verdad), tropezar (frena con las manos), reír (manos a la panza), llorar (manos a la cara), bailar, celular (mira el celular en la mano), saludar, pensar. Todas usan codos y rodillas, y cada una trae su expresión y su parpadeo.

### Criaturas — `criaturas.CATALOGO`
| id | tipo | notas |
|--|--|--|
| gato | cuadrúpedo | orejas, bigotes, cola que se mueve sola; `col` y `rayas` (atigrado) |
| perro | cuadrúpedo | orejas caídas, hocico, lengua, cola |
| paloma | ave bípeda | alas = brazos (aletean al saltar o asustarse), pico, patas con dedos |
| robot | humanoide | antena con luz, tornillos, panel con leds |
| monstruo | humanoide (niño) | cuernos, dientes, manchas, panza; `col` |
| angel | humanoide | aureola, alas, túnica blanca (diseño propio) |
| diablito | humanoide (niño) | rojo, cuernos oscuros, cola con punta (diseño propio) |
| acaro | bicho de 8 patas | `acaro(tag, loc, escala)` devuelve (raíz, update(t)) que mueve las patas; para el primer plano de piel |
Cuadrúpedos: las patas de adelante usan los "brazos" del rig y no se abren al costado. Al lado de un adulto conviene `escala` 0.7-0.8.

### Generador
`generador.personaje(id)` arma cuerpo, piel, peinado y color de pelo, barba, anteojos y ropa. El mismo id da siempre el mismo personaje. `generador.describir(ficha)` lo resume en una línea.

## Hojas de prueba
- Cuerpos: `docs/hojas/cuerpos.jpg`
- Expresiones: `docs/hojas/caras.jpg`
- Elenco #1 a #12: `docs/hojas/elenco.jpg`
- Animaciones: `docs/hojas/animaciones.jpg` (un cuadro cada 0,5 s)
- Escenarios: `docs/hojas/escenarios.jpg` (dormitorio, living, cocina, calle día y noche), `docs/hojas/escenarios2.jpg` (aula, oficina, super, laboratorio, hospital, espacio, fondo) y `docs/hojas/escenarios3.jpg` (cárcel, desierto, bosque, playa, cancha, banco, techo, piel)
- Criaturas: `docs/hojas/criaturas.jpg` y `docs/hojas/criaturas_anim.jpg`
- Assets nuevos (03/12 noche): `docs/hojas/nuevos.jpg`
- Ropa: `docs/hojas/ropa.jpg` · Props: `docs/hojas/props.jpg` · Efectos: `docs/hojas/efectos.jpg`

Para regenerarlas: `python3 -I kit3d/hojas.py cuerpos|caras|elenco|ropa|props|anim|efectos|criaturas|criaturas_anim SALIDA`.

## Rendimiento (2 núcleos, sin GPU)
**Truco clave:** renderizar a 540x960 y escalar a 1080x1920 con lanczos (ffmpeg) se ve casi igual (el dibujo es plano) y tarda ~9 s por cuadro con escenario completo en vez de ~20 s. Un reel de 30 s se renderiza en ~2 h.
El generador elige traje, gorro y estampado (los uniformes mantienen sus colores). Hoja 1920x1080 con 12 personajes: ~20 s por cuadro. Toma vertical 1080x1920 con escenario: ~20 s por cuadro con contornos. Con muchos personajes la RAM se va: las esferas van sin subdivisión, con 32 segmentos y sombreado suave.

## Mejoras del 03/12 (noche)
Lámparas interiores más suaves (sin manchones), tarde más naranja, bata más corta, nariz sin puntitos, ojos menos salidos de perfil, salto escalable (`base['salto']`, ej. 2.2 en el espacio), reflectores de la cancha con halo, patas de ácaro más gruesas.

## Pendiente
La biblioteca cubre los 9 tipos de historia del análisis. Lo próximo es usarla desde Producción con el director (`docs/director.md`) y sumar assets a medida que los guiones los pidan.
