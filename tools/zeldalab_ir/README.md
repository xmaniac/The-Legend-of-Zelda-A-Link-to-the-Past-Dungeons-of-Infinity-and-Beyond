# Zelda IR y adaptador de entrada a DoIB

Esta carpeta contiene el contrato mínimo para pasar una región de Triforge a DoIB sin introducir un renderizador
paralelo. No depende de DoIB para leer o validar Zelda IR y no contiene datos de la ROM.

Antes de añadir pruebas, recetas o archivos, lee la [política de procedencia y distribución](POLITICA-DATOS.md).
La ROM y los recursos extraídos permanecen siempre en el equipo del usuario; este repositorio sólo versiona
código, documentación y metadatos agregados.

## Alcance verificado

El extractor, el IR y el adaptador están implementados y probados. El adaptador contiene recetas nativas para
tierra, hierba y caminos de tierra, verificadas con capturas de `beyond.exe` en el laboratorio limpio. Solo
transforma celdas de `floor.ordinary` con anotación visual explícita; el resto se rechaza y bloquea el plan. No
inventa GID ni convierte un atributo sin evidencia visual en suelo.

El catálogo completo de los 24 atributos de `LinksHouse (0x2C)`, sus contextos, direcciones y posibles familias
nativas está en [`terrain_catalog.py`](terrain_catalog.py) y se explica en
[`CATALOGO-TERRENOS.md`](CATALOGO-TERRENOS.md). El adaptador consulta ese catálogo: un caso `IDENTIFICADA` o
`PARCIAL` sigue bloqueado, con su estado explicado en `rejected`; sólo las recetas `VERIFICADA` se habilitan.

`ZELDA_LAB_CLEAN_ROOM` activa el laboratorio propio: una entrada nueva en `global.Level.Rooms`, mapas vacíos y
sólo el terreno nativo indicado, antes de que el renderizador HD-2D construya el primer modelo. No reutiliza el
modelo ni los objetos de una habitación jugable. El valor `earth` produce la sala vacía; los valores `atlas35`,
`atlas88`, `edges35`, `edges88`, `path-pad35`, `path-l35`, `path-cross35`, `path-l88` y los escenarios `earth`
asociados documentan las piezas y combinaciones. El antiguo `ZELDA_LAB_NATIVE_FLOOR_PROBE` no se usa para las
nuevas pruebas. Las capturas quedan en `build/`, nunca en Git.

## Ejecutar

Desde la raíz de `Dungeons-of-Infinity-ZeldaLab`:

```sh
python -B tools/zeldalab_ir/triforge_extractor.py PROBE.json salida.ir.json --at 384 336 --size 32 32 --visual-map mapa_visual.json
python -B tools/zeldalab_ir/doib_adapter.py salida.ir.json --plan plan.json
python -B -m unittest discover -s tools/zeldalab_ir -p "test_*.py"
python -B tools/zeldalab_ir/terrain_catalog.py
```

El segundo comando devuelve cero cuando todas las celdas tienen receta y tres cuando el plan queda bloqueado.
`PROBE.json` es la extracción local de Triforge descrita en `docs/research/DOIB-RENDERIZADOR-NATIVO-INFORME.md`;
no se guarda en este repositorio.

## Formato `zlab-ir/1.0`

El documento es JSON canónico. `source_screen` identifica la autoridad y el origen; `window` sitúa el recorte en
coordenadas locales; `cells` enumera cada celda de 8 × 8 píxeles en orden de fila. Cada celda contiene posición
local y global, tamaño, atributo hexadecimal, semántica, colisión, dirección si procede y `visual_material`.

Una celda no contiene GID, nombre de mapa, instancia ni objeto de DoIB. `validate` rechaza versiones extrañas,
dimensiones incoherentes, celdas duplicadas o fuera de ventana, desalineación, coordenadas globales incorrectas,
cambios de semántica y cualquier campo `gid`.

El atributo original y la interpretación visual son datos distintos. `0x00` y `0x48` son piso transitable, pero
el atributo no dice si el dibujo es césped o camino de tierra; por eso la extracción cruda deja su
`visual_material` en `null`. `annotate_visual` añade `earth`, `grass`, `path_on_grass`, `path_on_earth` o
`path_start_on_grass` a todas las celdas de piso ordinario desde una observación explícita, sin cambiar
colisiones ni coordenadas. El agua profunda `0x08` conserva el material semántico `water`.

## Extracción

`triforge_extractor.py` lee la matriz `Attributes8` de 64 × 64 del probe local de `AreaId.LinksHouse`. Exige el
origen global `(2048,2560)`, una ventana alineada de 8 píxeles y enteramente contenida en el área. La salida es
determinista: dos extracciones del mismo probe producen los mismos bytes canónicos y el mismo SHA-256.

La prueba pedida es `(384,272)`, 96 × 96: 12 × 12 = 144 celdas. La primera celda está en mundo `(2432,2832)` y
la última en `(2520,2920)`; sus rectángulos de 8 píxeles cubren hasta `2527` y `2927`.

## Tabla de atributos originales

| Código | Semántica IR | Colisión | Dirección |
|---|---|---|---|
| `00`, `48` | `floor.ordinary` | `walkable` | — |
| `08` | `water.deep` | `swim_only` | — |
| `01`, `02` | `solid.architecture_or_rock` | `blocked` | — |
| `27` | `obstacle.woodland` | `blocked` | — |
| `50` | `obstacle.interactive_foliage` | `blocked_while_present` | — |
| `52` | `obstacle.round_stone` | `blocked_while_present` | — |
| `10`–`13`, `18`–`1B` | `grade.slope_directional` | `directional_surface` | dos bits bajos originales |
| `28`–`2F` | `grade.ledge_directional` | `directional_edge` | tres bits bajos originales |

La tabla es cerrada. Cualquier otro byte, incluso otro código real que aún no se haya clasificado, lanza
`unsupported Triforge attribute 0xNN`. No existe un valor por defecto.

## Adaptador y correspondencias

`doib_adapter.py` mantiene dos recetas base cerradas. Ambas escriben únicamente `TMID_Floor_Lower`, usan el patrón
nativo 2 × 2 con fase por celda, son transitables y no crean instancias ni colliders:

| Receta | Hoja | Patrón GID | Procedencia nativa |
|---|---|---|---|
| `village.floor.lower.earth-44-34` | `(44,34)` | `5348 5349 / 5504 5505` | `Dungeon_Draw_Floors`; `GroundReader` la interpreta como `kGarden` al aire libre |
| `forest.floor.lower.grass-94-86` | `(94,86)` | `13510 13511 / 13666 13667` | `Dungeon_Draw_Floors` para `DungeonLevel.Start`; `Sheet::matter` la marca `kGrass` y `MeadowBuilder` genera la pradera |

La capa superior provisional `(42,34)` no es una receta de hierba: no produjo una superficie verde en la prueba
controlada. El bloque `(94,86)` funciona por sí solo en `Floor_Lower`; añadirlo también a `Floor_Upper` no forma
parte de la receta verificada.

Los caminos se resolvieron con una matriz de vecinos en el laboratorio limpio. La capa `TMID_Water_Lower` lleva
el patrón `Style::kTrodden`; debajo, `TMID_Floor_Lower` conserva el sustrato nativo. El interior usa las nueve
variantes que `TemplateObjGID.Dirt` elige en `__Dungeon_Draw_FloorObjs.gml`; las aristas rectas y esquinas
convexas se eligieron entre las familias medidas:

| Receta | Sustrato | Familia de borde | Piezas habilitadas |
|---|---|---|---|
| `village.path.water-lower.35-76-on-grass` | Hierba `(94,86)` | `(35..39,76..80)` | Nueve rellenos, cuatro rectas, cuatro esquinas |
| `village.path.water-lower.35-76-on-earth` | Tierra `(44,34)` | `(35..39,76..80)` | Mismo conjunto para una L cerrada |
| `start.path.water-lower.88-76-on-grass` | Hierba `(94,86)` | `(88..92,76..80)` | Doce aristas `Start`; el interior sigue siendo familia 35 |

Las capturas limpias verifican un rectángulo redondeado, una L y una cruz. La variante `Start` sólo se habilita
sobre césped continuo: sobre tierra mostró un ribete verde escalonado. Se rechazan como `PARCIAL` las celdas de
camino sin margen de una celda, las rodeadas de un sustrato mixto, las diagonales, los extremos aislados y los
casos de lados opuestos. Las piezas `Edge1` no se habilitan hasta encontrar su geometría de uso.

Un plan bloqueado enumera cada semántica rechazada, cuántas celdas afecta, ejemplos con atributo y posición y el
motivo concreto. Tampoco emite mapas, instancias ni colliders parciales.

## Pruebas

`test_contract.py`, `test_catalog.py` y `test_provenance.py` usan únicamente la biblioteca estándar y datos
sintéticos; no copian la rejilla original al repo.
Comprueba coordenadas, dimensiones, los veinticuatro códigos clasificados, bits direccionales, colisiones, rechazo de
atributos no soportados, imposibilidad de introducir GID, reproducibilidad, las dos recetas exactas y que un plan
bloqueado no emita nada. También comprueba que el catálogo cubra 4.096 celdas, que sus estados y GID coincidan con
las fuentes nativas y que una familia sólo identificada, como el agua, nunca llegue a un plan parcial. Las 27
pruebas también cubren las recetas de caminos y la política de datos que acompaña a esta carpeta.
