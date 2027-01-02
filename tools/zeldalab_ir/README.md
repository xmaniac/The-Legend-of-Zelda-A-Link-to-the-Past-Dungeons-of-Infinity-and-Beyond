# Zelda IR y adaptador de entrada a DoIB

Esta carpeta contiene el contrato mínimo para pasar una región de Triforge a DoIB sin introducir un renderizador
paralelo. No depende de DoIB para leer o validar Zelda IR y no contiene datos de la ROM.

Antes de añadir pruebas, recetas o archivos, lee la [política de procedencia y distribución](POLITICA-DATOS.md).
La ROM y los recursos extraídos permanecen siempre en el equipo del usuario; este repositorio sólo versiona
código, documentación y metadatos agregados.

## Alcance verificado

El extractor, el IR y el adaptador están implementados y probados. El adaptador contiene recetas nativas para
tierra, hierba y caminos de tierra, verificadas con capturas de `beyond.exe` en el laboratorio limpio, y una primera
receta visual de agua. Solo transforma celdas con evidencia o una combinación cerrada y verificada; el resto se
rechaza y bloquea el plan. No inventa GID ni convierte un atributo sin evidencia visual en suelo.

El catálogo completo de los 24 atributos de `LinksHouse (0x2C)`, sus contextos, direcciones y posibles familias
nativas está en [`terrain_catalog.py`](terrain_catalog.py) y se explica en
[`CATALOGO-TERRENOS.md`](CATALOGO-TERRENOS.md). El adaptador consulta ese catálogo: un caso no cubierto por una
receta cerrada sigue bloqueado, con su estado explicado en `rejected`.
La matriz completa de escenarios, coordenadas, piezas, sustratos y resultados está en
[`INFORME-VERIFICACION-CAMINOS.md`](INFORME-VERIFICACION-CAMINOS.md).
El agua y las orillas se investigan aparte en [`INFORME-VERIFICACION-AGUA.md`](INFORME-VERIFICACION-AGUA.md):
la familia nativa queda `PARCIAL`; una receta visual concreta está habilitada y la semántica general sigue pendiente.
La revisión 3.3 halló que la campaña 3.2 usaba por error GID de césped de filas 86–87 en el interior. La fase 3.4
corrigió ese generador y repitió los seis pares control/agua: `--kinds` clasifica ahora toda la superficie como
`liquid` y no aparecen plantas dentro. Los estilos siguen siendo candidatos visuales generales sin equivalencia
completa; `kRiver` exterior queda pendiente con los GID corregidos.
La campaña 3.5 añadió veinte geometrías: dieciocho continuas, incluidas lagos irregulares, islas, curvas,
confluencias y cambios de anchura; el canal de una celda y un conector de dos celdas se fragmentan y quedan fuera del
conjunto continuo. La fase 3.6 habilita la primera receta conservadora: `kTemple`, piso 9 interior, para una ventana
compuesta por `0x08` y que forme un rectángulo o cuadrado de al menos 3 × 3 celdas. Sigue siendo una traducción
visual; `gameplay_verified=false`, `swim_only` y la dependencia de progresión permanecen en la IR.

`ZELDA_LAB_CLEAN_ROOM` activa el laboratorio propio: una entrada nueva en `global.Level.Rooms`, mapas vacíos y
sólo el terreno nativo indicado, antes de que el renderizador HD-2D construya el primer modelo. No reutiliza el
modelo ni los objetos de una habitación jugable. El valor `earth` produce la sala vacía; los valores `atlas35`,
`atlas88`, `edges35`, `edges88`, `path-pad35`, `path-l35`, `path-cross35`, `path-l88` y los escenarios `earth`
asociados documentan las piezas y combinaciones. El antiguo `ZELDA_LAB_NATIVE_FLOOR_PROBE` no se usa para las
nuevas pruebas. Los escenarios `water-earth-*` y `water-grass-*` prueban la máscara sobre ambos sustratos;
`ZELDA_LAB_WATER_FROM=left|right|top|bottom` aproxima a Link desde tierra para medir transitabilidad. Las capturas
quedan en `build/`, nunca en Git.

## Ejecutar

Desde la raíz de `Dungeons-of-Infinity-ZeldaLab`:

```sh
python -B tools/zeldalab_ir/triforge_extractor.py PROBE.json salida.ir.json --at 384 336 --size 32 32 --visual-map mapa_visual.json
python -B tools/zeldalab_ir/doib_adapter.py salida.ir.json --plan plan.json
python -B tools/zeldalab_ir/doib_adapter.py salida.ir.json --water-style kTemple --plan plan_agua.json
python -B -m unittest discover -s tools/zeldalab_ir -p "test_*.py"
python -B tools/zeldalab_ir/terrain_catalog.py
```

Los comandos del adaptador devuelven cero cuando todas las celdas tienen receta y tres cuando el plan queda
bloqueado. `--water-style` acepta los siete candidatos; solo `kTemple` puede aplicar la receta rectangular actual y
los demás estilos se rechazan de forma explícita.
`PROBE.json` es la extracción local de Triforge descrita en `docs/research/DOIB-RENDERIZADOR-NATIVO-INFORME.md`;
no se guarda en este repositorio.

## Formato `zlab-ir/1.1`

El documento es JSON canónico. `source_screen` identifica la autoridad y el origen; `window` sitúa el recorte en
coordenadas locales; `cells` enumera cada celda de 8 × 8 píxeles en orden de fila. Cada celda contiene posición
local y global, tamaño, atributo hexadecimal, semántica, colisión, dirección si procede y `visual_material`.

Una celda no contiene GID, nombre de mapa, instancia ni objeto de DoIB. `validate` rechaza versiones extrañas,
dimensiones incoherentes, celdas duplicadas o fuera de ventana, desalineación, coordenadas globales incorrectas,
cambios de semántica y cualquier campo `gid`.

El atributo original y la interpretación visual son datos distintos. `0x00` y `0x48` son piso transitable, pero
el atributo no dice si el dibujo es césped o camino de tierra; por eso la extracción cruda deja su
`visual_material` en `null`. `annotate_visual` añade el sustrato o camino observado a todas las celdas de piso
ordinario, sin cambiar colisiones ni coordenadas. Los materiales de camino son `path_on_earth` (familia 35),
`path_start_on_grass` (familia 88), las dos variantes de cinta interior `path_ribbon_on_*` y los pares no
compatibles `path_on_grass` y `path_start_on_earth`, que se rechazan de forma explícita. `0x08` es `deep_water`:
conserva `visual_material=water`, `collision=swim_only` y `water_access`, bloqueada sin `swimming_ability` y nadable
con ella. `0x09` es `shallow_water`, `walkable` y con `water_access.progression_gated=false`. La IR no deduce el objeto
concreto de nado ni el contexto o gráfico original; el adaptador conserva la dependencia aunque no la pueda ejecutar
todavía.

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
| `08` | `deep_water` | `swim_only` | — |
| `09` | `shallow_water` | `walkable` | — |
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
variantes que `TemplateObjGID.Dirt` elige. `growth_of` identifica las coordenadas `35..39` como `kGrowsSoilEdge`
y las `88..92` como `kGrowsEdge`; por eso el par nativo es familia 35 sobre tierra y familia 88 sobre césped.

| Receta | Sustrato | Familia de borde | Piezas habilitadas |
|---|---|---|---|
| `village.path.water-lower.35-76-on-earth` | Tierra `(44,34)` | `(35..39,76..80)` | Interior compartido; `Edge3` rectas, `Edge1` esquinas, `Edge2` hombros redondeados para anchos 2 y 3; diagonal suave de ancho 3 |
| `start.path.water-lower.88-76-on-grass` | Hierba `(94,86)` | `(88..92,76..80)` | Interior compartido; `Edge3`, `Edge1` y hombros `Edge2` para extremos de ancho 3 |
| `interior.path.water-lower.35-76.on-{grass,earth}` | Hierba o tierra | Sólo rellenos interiores | Cinta recta de una celda, con extremos cuadrados y sin borde orgánico |

La primera receta de agua es `temple.water-lower.blue-rectangular-basin.v1`, bajo el contrato independiente
`zlab-water-recipes/1.0`. Reproduce el mosaico nativo de `kTemple` sobre una ventana IR compuesta sólo por agua
profunda que forme un rectángulo o cuadrado alineado y de al menos 3 × 3 celdas. La ventana debe contener la balsa
completa; `Water_Lower` fuera de ella debe permanecer seco para que la detección nativa de bordes vea un cuerpo aislado:

| Capa | Contenido | GID |
|---|---|---|
| `TMID_Floor_Lower` (sustrato) | Bloque `kTemple` `(44,52)`, fase por paridad de la celda IR | `8156 8157 / 8312 8313` |
| `TMID_Water_Lower` (superficie) | Interior nativo `(86..87, 0..1)` | `86 87 / 242 243` |
| `TMID_Water_Lower` (borde) | Ocho lados y esquinas convexas del rectángulo; tabla completa de doce casos | `398 400 399 556 401 554 557 555` y casos interiores `402 403 558 559` |

El estilo se selecciona en el runtime con `Level::Index` 9 y una sala interior no `Village`; escribir el piso o estos
tiles por separado no basta. El adaptador emite los datos y declara la condición, pero no modifica el nivel. La
columna del interior sigue la posición relativa dentro de la balsa y la fila sigue la coordenada nativa de destino,
no el origen mundial de Triforge. El lecho sigue la paridad local de la IR. La receta visual está verificada para esa
combinación concreta; `gameplay_verified=false` y no se emiten instancias, vegetación ni colliders.

La receta no se aproxima a otros casos. `kPool`, `kSewer`, `kPrison`, `kMoat`, `kLair` y `kRiver` se rechazan con su
estado de catálogo; una ventana mixta o con forma no rectangular queda `PARCIAL`; el agua de una o dos celdas en
cualquier eje es `INCOMPATIBLE`; `0x09` sigue fuera de la receta. Cualquier rechazo conserva `native_maps={}`,
`native_instances=[]` y `native_colliders=[]`.

Las capturas limpias verifican rectángulo, L, cruz, extremos redondeados de ancho 2 sobre tierra y de ancho 3
sobre ambos sustratos, cinta diagonal de ancho 3 sobre tierra y cintas interiores de una celda. La familia 88
sobre tierra queda `INCOMPATIBLE`: su arte contiene el ribete verde de césped y produce un borde escalonado.
La familia 35 sobre césped queda `PARCIAL`: se dibuja, pero el motor la registra como arista de suelo y no es el
par nativo; el adaptador no la usa. También se rechazan el extremo de ancho 2 sobre césped, la diagonal de la
familia 88 por quedar escalonada, las cintas interiores dobladas, los sustratos mixtos, los casos de lados
opuestos y cualquier celda sin su vecindad completa.

Un plan bloqueado enumera cada semántica rechazada, cuántas celdas afecta, ejemplos con atributo y posición y el
motivo concreto. Tampoco emite mapas, instancias ni colliders parciales.

## Pruebas

`test_contract.py`, `test_catalog.py`, `test_water_adapter.py` y `test_provenance.py` usan únicamente la biblioteca
estándar y datos sintéticos; no copian la rejilla original al repo.
Comprueba coordenadas, dimensiones, los veinticuatro atributos de `0x2C` más `0x09` de mazmorra, bits direccionales, colisiones, rechazo de
atributos no soportados, imposibilidad de introducir GID, reproducibilidad, las dos recetas exactas y que un plan
bloqueado no emita nada. También comprueba que el catálogo cubra 4.096 celdas, que sus estados y GID coincidan con
las fuentes nativas. Las 50 pruebas cubren ambos tipos de agua, los siete estilos candidatos, las veinte geometrías y
sus límites, la regresión de filas de agua del laboratorio, `water_access`, las recetas de caminos y la política de
datos. Las doce pruebas de agua nuevas fijan la receta rectangular y cuadrada, los doce predicados de borde, las dos
capas y sus posiciones, la fase nativa, la clasificación azul y el lecho sin `Matter::kGrass`, la reproducibilidad,
los rechazos sin mapas parciales y la CLI. Ningún plan bloqueado emite trabajo parcial.
