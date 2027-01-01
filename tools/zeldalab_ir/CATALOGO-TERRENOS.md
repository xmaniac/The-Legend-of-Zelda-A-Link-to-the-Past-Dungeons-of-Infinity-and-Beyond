# Catálogo de terrenos de `LinksHouse` para DoIB

Este informe cierra la primera fase del catálogo: los 24 atributos originales de `AreaId.LinksHouse (0x2C)` están
clasificados, localizados en `0x2C`, relacionados con su comportamiento de Triforge y confrontados con las familias
nativas de DoIB. El catálogo ejecutable es `terrain_catalog.py`; el adaptador lo consulta y no mantiene una segunda
lista de significados.

La conclusión práctica es deliberadamente limitada: **tierra, hierba y caminos de tierra tienen recetas nativas
verificadas**. Los caminos se probaron por separado y combinados en el laboratorio limpio. Hay familias nativas
localizadas para agua, muros, árboles y setos, pero ninguna se activa hasta disponer de una captura controlada.
Taludes, bordes de salto y piedras redondas levantables carecen todavía de una correspondencia cerrada.

## 1. Resultado por estado

| Estado | Atributos de `0x2C` | Qué significa aquí |
|---|---:|---|
| VERIFICADA | 0 de 24 | Ningún atributo completo queda verificado por sí solo. Las recetas verificadas son correspondencias de `floor.ordinary` más un material y, para caminos, una vecindad anotados. |
| IDENTIFICADA | 4 | `01`, `02`, `27` y `08`: existe una familia, coordenada o sistema nativo localizado, pendiente de prueba visual. |
| PARCIAL | 3 | `00`, `48` y `50`: se resuelve sólo una parte del significado o de sus estados. |
| DESCONOCIDA | 17 | Los dieciséis códigos direccionales de talud y borde y la piedra levantable `52`. |
| INCOMPATIBLE | 0 | No se demostró que ningún caso sea irresoluble; sencillamente faltan recetas o pruebas. |

La clasificación de un atributo no impide que una de sus recetas esté verificada. `00` y `48` son `PARCIAL`
porque también representan caminos, flores y bordes de materiales; dentro de ese caso parcial, las recetas de
tierra `(44,34)` y hierba `(94,86)` sí son `VERIFICADA` en `native_candidates`.

## 2. Fuentes y método

La semántica original se leyó en `Triforge/src/Triforge.Game/ZeldaGame/TileDetect.cs` y en las comprobaciones de
movimiento de `Player.cs`, `Extensions/LinkMoving.cs` y `Ancilla_ancilla.cs`. No se ejecutó ni modificó la
simulación de Triforge.

Los recuentos y contextos proceden del CSV auditado de la pantalla `0x2C`, de 64 × 64 celdas de 8 × 8 píxeles. Se
calcularon componentes conexos por vecindad de cuatro lados para cada código. Los intervalos del informe son las
cajas envolventes de esos componentes, no una nueva máscara de colisión ni una copia de la matriz original.

La investigación nativa se hizo sobre este repositorio: `game/scripts/__Dungeon_Draw_Floors.gml`,
`__Dungeon_Draw_Water.gml`, `__Header.gml` y `__Tiles.gml`, y en el motor `engine/view/sheet.cpp`,
`room_cells.cpp`, `ground_reader.cpp`, `ground_styles.cpp`, `room_builder.cpp`, `relief_builder.cpp`, `slopes.cpp`,
`walls.cpp` y `meadow_builder.cpp`. La fórmula nativa es `GID = 156 × fila + columna`.

## 3. Catálogo de los 24 atributos originales

### 3.1 Piso, sólidos, agua y obstáculos

| Código | Significado en Triforge | ¿Transitable? | Colisión y estado | Celdas | Contextos observados en `0x2C` | Posible equivalencia DoIB y estado |
|---|---|---|---|---:|---|---|
| `00` | Piso normal | Sí | `walkable`; `normal_tiles` | 1.459 | Red ordinaria: suelo abierto, jardines, claros y corredor sur | Tierra, hierba y caminos `(35,76)`/`(88,76)` verificados con anotación y vecindad. Mezclas finas y diagonales pendientes. **PARCIAL** |
| `48` | Piso normal; además registra `destruction_aftermath` | Sí | `walkable`; el atributo no describe el dibujo | 1.028 | Pradera noroeste, jardines, riberas y corredores | Las mismas recetas verificadas; no se deduce el material por ser `48`. **PARCIAL** |
| `01` | Muro sólido de arquitectura, roca u otra masa | No | `blocked`; `R14`, `Kind.Wall` | 499 | Muros de la casa `x=144…240, y=184…256`; fachadas y bordes por toda la pantalla | Familias de muros y relieve de `RoomBuilder`; no hay pieza única por código. **IDENTIFICADA** |
| `02` | Igual a `01` en la colisión leída | No | `blocked`; `R14`, `Kind.Wall` | 157 | Frentes de la casa `y=256…272`; bordes de caminos y taludes | Misma familia nativa que `01`; el código no basta para elegir muro, roca o prop. **IDENTIFICADA** |
| `27` | Masa de arbolado, troncos o setos no interactivos | No | `blocked`; `R14` y `misc`; no pertenece al grupo levantable | 161 | Noroeste boscoso y tocones al suroeste de la casa `x=48…120, y=176…272` | Bloque nativo de árboles del pueblo `(93,76)`, 8 × 10; falta huella, variante y colisión. **IDENTIFICADA** |
| `08` | Agua profunda | No a pie; se nada con el equipo de nado | `swim_only`; `Kind.Water`, `tiledetect_deepwater` | 283 | Un cuerpo al este: `x=424…512, y=0…336` | Agua azul `(86,0)`, 2 × 2, y doce bordes localizados en `TMID_Water_*`. **IDENTIFICADA** |
| `50` | Vegetación u obstáculo interactivo | No mientras está presente | `blocked_while_present`; levantable, ranura 4, y dashable | 100 | Cuatro grupos de setos o matas y cuatro matas circulares aisladas del norte | Arte de setos del pueblo `(40,76)`, 5 × 6. Faltan los estados, la interacción y la retirada. **PARCIAL** |
| `52` | Piedra redonda u obstáculo levantable | No mientras está presente | `blocked_while_present`; levantable, ranura 2, no dashable | 20 | Dos grupos frontales en `x=128…160` y `x=208…256`, `y=320…336` | No hay piedra redonda nativa levantable con huella y dos estados probados. **DESCONOCIDA** |

`01` y `02` producen la misma respuesta de muro en `TileDetect.cs`. La diferencia visual entre piedra, revoque,
tejado, tronco o borde no se deduce del byte. `50` y `52` tampoco son muros permanentes: un `oWall` fijo perdería
el cambio de estado que el mapa original sí expresa.

### 3.2 Taludes direccionales `10–13` y `18–1B`

Los ocho valores pertenecen a `Kind.Slope`. Los dos bits bajos eligen el perfil de la tabla
`{4, 0, 6, 2}`. El grupo `18–1B` además marca `tiledetect_diagonal_tile`; `Player.cs` usa esa marca al corregir
la posición en ambos ejes. Por eso no son «casillas caminables» ni una imagen plana: la dirección pertenece a la
colisión.

| Código | Selector | `diag_state` | Marca diagonal | Celdas | Contexto resumido | Estado nativo |
|---|---:|---:|---|---:|---|---|
| `10` | 0 | 4 | No | 12 | Ribera noreste y remate suroeste del camino | **DESCONOCIDA** |
| `11` | 1 | 0 | No | 14 | Tramos diagonales de la ribera este | **DESCONOCIDA** |
| `12` | 2 | 6 | No | 24 | Esquinas y transiciones de taludes del norte, este y sur | **DESCONOCIDA** |
| `13` | 3 | 2 | No | 24 | Perfiles aislados del noroeste, este y sur | **DESCONOCIDA** |
| `18` | 0 | 4 | Sí | 20 | Faja noreste y celdas sueltas al oeste y al sur | **DESCONOCIDA** |
| `19` | 1 | 0 | Sí | 14 | Ribera este y una celda del oeste | **DESCONOCIDA** |
| `1A` | 2 | 6 | Sí | 35 | Curvas del este y grupo del suroeste | **DESCONOCIDA** |
| `1B` | 3 | 2 | Sí | 27 | Perfiles de ribera y remates meridionales y occidentales | **DESCONOCIDA** |

DoIB dispone de un sistema real de relieve: `ReliefBuilder` convierte celdas sólidas en alturas y `Slopes`
construye las caras intermedias. Esa infraestructura no equivale todavía a una receta: falta decidir qué altura,
qué triángulos, qué material y qué regla de movimiento corresponden a cada selector de Triforge. No se inventó
una masa gris ni un collider inclinado alternativo.

### 3.3 Bordes de salto `28–2F`

Los ocho valores son `Kind.Ledge`, no `Kind.Wall`. El detector original reparte los bits de sus cuatro cuadrantes
en variables distintas. Desde el lado bajo el borde impide el paso; desde el lado alto puede iniciar un salto o
una caída en el sentido codificado. El selector `code & 7` que conserva la IR es una identificación del caso, no
una rosa de direcciones geográficas.

| Código | Selector IR | Variable de Triforge | Celdas | Contexto resumido | Estado nativo |
|---|---:|---|---:|---|---|
| `28` | 0 | `vertical_ledge`, bits bajos | 64 | Rimas horizontales largas en `y=448…456`, terraza y acantilados | **DESCONOCIDA** |
| `29` | 1 | `vertical_ledge`, bits altos | 24 | Rimas horizontales en `y=344…352` | **DESCONOCIDA** |
| `2A` | 2 | `horiz_up_horiz`, bits bajos | 10 | Franjas verticales `x=96…104` y `x=288…296` | **DESCONOCIDA** |
| `2B` | 3 | `horiz_up_horiz`, bits bajos | 48 | Costuras verticales largas de terraza, camino y acantilado | **DESCONOCIDA** |
| `2C` | 4 | `horiz_up_horiz`, bits altos | 13 | Esquinas y remates aislados | **DESCONOCIDA** |
| `2D` | 5 | `ledges_down_leftright`, bits bajos | 1 | Una celda en `x=120…128, y=344…352` | **DESCONOCIDA** |
| `2E` | 6 | `horiz_up_horiz`, bits altos | 48 | Grupos de esquinas al norte, sur y este | **DESCONOCIDA** |
| `2F` | 7 | `ledges_down_leftright`, bits bajos | 11 | Grupos diagonales del noreste, sudeste del camino y oeste | **DESCONOCIDA** |

Las 4.096 celdas se reparten exactamente entre los 24 valores. La suma de los recuentos de las tres tablas es
4.096. La IR conserva código, semántica, colisión y selector; no les atribuye GID ni un material que el dato no
demuestra.

## 4. Recetas y familias nativas descubiertas

### 4.1 Recetas verificadas visualmente

| Receta | Material | Capa | Bloque en la hoja | GID 2 × 2 | Geometría y crecimiento |
|---|---|---|---|---|---|
| `village.floor.lower.earth-44-34` | Tierra `Style::kGarden` bajo el cielo | `TMID_Floor_Lower` | `(44,34)` | `5348 5349 / 5504 5505` | Relieve de suelo, guijarros, sombras y luz nativos |
| `forest.floor.lower.grass-94-86` | `Matter::kGrass` | `TMID_Floor_Lower` | `(94,86)` | `13510 13511 / 13666 13667` | Superficie de pradera y crecimiento de `MeadowBuilder`; no crea collider |

Las dos usan la paridad de la celda IR para elegir la fase del bloque 2 × 2. Las capturas controladas que
sostienen el estado `VERIFICADA` son `doib_native_earth44_34_beyond.png`, `doib_native_grass94_86_beyond.png` y
la mezcla `doib_native_floor_mixture_beyond.png`. Las capturas nuevas se hicieron en una sala independiente.

### 4.2 Caminos verificados en el laboratorio limpio

`ZELDA_LAB_CLEAN_ROOM=earth` creó una entrada nueva en `global.Level.Rooms`, vació todos los mapas antes del
primer fotograma y pintó sólo suelo nativo. La captura `build/clean-lab-main-earth/shots/shot_320.png`, tomada con
el `main` actualizado, no contiene fachada, cofres ni muebles. Los escenarios de caminos parten de esa misma sala.

La familia `(35..39,76..80)` contiene nueve rellenos interiores, cuatro aristas rectas y cuatro esquinas convexas.
El interior repite las nueve coordenadas que usa `TemplateObjGID.Dirt`: `(37,78)`, `(37,77)`, `(36,78)`,
`(38,78)`, `(37,79)`, `(35,76)`, `(39,76)`, `(35,77)` y `(39,77)`. Las aristas se colocan en
`TMID_Water_Lower` sobre una base ya escrita en `TMID_Floor_Lower`:

| Borde ausente | Recta familia 35 | Recta familia 88 | Esquina de la familia 35 | Esquina de la familia 88 |
|---|---|---|---|---|
| Norte | `(37,76)` | `(90,76)` | Noroeste `(38,80)` | Noroeste `(91,80)` |
| Este | `(39,78)` | `(92,78)` | Noreste `(36,80)` | Noreste `(89,80)` |
| Sur | `(37,80)` | `(90,80)` | Suroeste `(38,76)` | Suroeste `(91,76)` |
| Oeste | `(35,78)` | `(88,78)` | Sureste `(36,76)` | Sureste `(89,76)` |

Se verificaron visualmente un rectángulo redondeado, una L y una cruz de cinco celdas de grosor. Las uniones
quedaron continuas, con el borde herbáceo nativo sobre césped y el borde de tierra y piedras sobre tierra. La
familia 88 sólo se habilitó sobre césped continuo: sobre la base de tierra produjo un ribete verde escalonado.

| Receta adaptadora | Sustrato | Capa del camino | Evidencia visual local |
|---|---|---|---|
| `village.path.water-lower.35-76-on-grass` | `(94,86)` | `TMID_Water_Lower` | `path-core35`, `path-pad35`, `path-cross35`, `path-l35` |
| `village.path.water-lower.35-76-on-earth` | `(44,34)` | `TMID_Water_Lower` | `path-l-earth35` |
| `start.path.water-lower.88-76-on-grass` | `(94,86)` | `TMID_Water_Lower` | `path-l88` |

`path-l-earth88` confirmó por qué no se habilita esa cuarta combinación. `Edge1`, los extremos de una sola
celda, los lados opuestos y las diagonales permanecen fuera del adaptador y bloquean el plan como `PARCIAL`.
Una celda de camino junto al borde de la ventana tampoco se interpreta como extremo: falta su vecindad.

### 4.3 Familias identificadas, aún no habilitadas

| Familia | Dónde aparece | Coordenadas o GID | Qué resuelve | Qué falta |
|---|---|---|---|---|
| Agua azul | `WaterTileS`, `Dungeon_Draw_Water` | `(86,0)`, 2 × 2: GID `86 87 / 242 243` | Lámina nativa reconocida por `Sheet::liquid` como `Liquid::kBlue` | Probar profundidad, lecho, animación, luz y colisión de agua |
| Aristas de agua | `Dungeon_Draw_Water_Borders` | Doce GID de la tabla siguiente | Clasificación de ocho lados y cuatro esquinas interiores | Probar cada caso, la paridad de fila y las uniones con la orilla de tierra |
| Setos del pueblo | `Sheet::kBlocks`, comentario *Village: hedges* | `(40,76)`, 5 × 6: cinco de vista superior y una fila frontal | Arte nativo de follaje recortado | Cuerpo físico, huella y estados entero, levantado o destruido |
| Árboles del pueblo | `Sheet::kBlocks`, bloque `(93,76)`, 8 × 10 | GID `11.949…13.360` como rectángulo de arte | Familia de árboles y hojas reconocida por `Matter::kLeaves` | Selección de variante, escala, tronco y colisión por huella |
| Arquitectura y relieve | `Sheet::wall_kind`, `kHouseWalls`; `RoomBuilder` | Rectángulo de arte `(101,76)`, 17 × 18; muros y relieve sin GID único | Casas, muros y volúmenes nativos | Clasificar cada masa `01/02`, su planta, altura, huecos y material |
| Relieve procedural | `ReliefBuilder`, `Slopes`, `Walls`, `MeadowBuilder` | Sin GID único; nace de celdas de muro y altura | Volumen, inclinación, iluminación, sombra y vegetación de coronación | Convertir los selectores de Triforge y reproducir su movimiento |

Los GID de una familia rectangular son un rango de coordenadas de la hoja, no una receta utilizable tal cual. El
catálogo los guarda para poder inspeccionar la familia; el adaptador sólo escribe los patrones de recetas
`VERIFICADA`.

### 4.4 Fronteras de agua localizadas

Para `WaterTileS = 86`, el agua base usa las filas 0 y 1. El algoritmo nativo sustituye una celda de agua por
uno de doce bordes según sus ocho vecinos:

| Caso | Coordenada | GID | Caso | Coordenada | GID |
|---|---|---:|---|---|---:|
| Superior izquierda | `(86,2)` | 398 | Esquina interior superior izquierda | `(90,2)` | 402 |
| Superior | `(88,2)` | 400 | Esquina interior superior derecha | `(91,2)` | 403 |
| Superior derecha | `(87,2)` | 399 | Esquina interior inferior izquierda | `(90,3)` | 558 |
| Izquierda | `(88,3)` | 556 | Esquina interior inferior derecha | `(91,3)` | 559 |
| Derecha | `(89,2)` | 401 | Inferior | `(89,3)` | 557 |
| Inferior izquierda | `(86,3)` | 554 | Inferior derecha | `(87,3)` | 555 |

La tabla resume las asignaciones `case 1…12` de `__Dungeon_Draw_Water.gml`. No es todavía una receta de río o
orilla: el algoritmo es de interior y usa la paridad de la fila absoluta para el agua base. Tampoco se habilitó
`0x08` en el adaptador.

## 5. Transiciones y problemas abiertos

**Tierra y hierba.** La ventana de 32 × 32 px usó una clase visual por celda. La captura demuestra que ambas
superficies coexisten y que el render nativo funciona, pero una curva que entra y sale de una celda de 8 × 8 se
convierte en un escalón de esa rejilla. Es suficiente para la primera receta y no para fijar la silueta exacta de
todo el camino.

**Caminos sobre césped y tierra.** `Style::kTrodden` se superpone en `TMID_Water_Lower`; `GroundReader` lee sus
píxeles parciales y deja ver el sustrato en los bordes. El interior y las uniones de una L y una cruz están
verificados. No lo están el arte `Edge1`, las trayectorias de una celda de ancho, las diagonales ni una frontera
que mezcle césped y tierra alrededor de la misma pieza.

**Taludes, esquinas y acantilados.** `Slopes` calcula alturas a partir de la distancia a celdas sólidas y de la
cercanía al piso; `MeadowBuilder::grow_cliff` coloca vegetación en la coronación. La geometría es continua y no
una colección de sprites. Por eso una receta debe describir alturas y material, no limitarse a un GID por código
original.

**Agua y orillas.** La lámina, doce aristas y reconocimiento como líquido están localizados. Siguen pendientes el
lecho, la profundidad visual, la transición desde tierra, el material de ribera y la regla de nado. Una imagen de
orilla no crea automáticamente un borde transitable.

**Tres o más superficies.** `GroundReader` ya sabe leer capas con píxeles parciales y `GroundForm` construye el
relieve. No existe todavía una receta de precedencia para una celda que contenga, por ejemplo, hierba, camino y
agua. La IR 1.0 sólo permite un `visual_material` por celda y no puede expresar esa mezcla con honestidad.

**Obstáculos con estado.** `50` y `52` son sólidos mientras están presentes. Levantar, dashear o destruir cambia
la colisión. La IR actual conserva `blocked_while_present`, pero el adaptador no emite objetos, colliders ni una
máquina de estados porque ninguno de esos ciclos está verificado en DoIB.

## 6. Pruebas y límites de esta entrega

Hay 27 pruebas estándar. Verifican los 24 códigos, la suma de 4.096 celdas, estados, selectores, GID de tierra,
hierba y caminos, las nueve variantes interiores, las matrices de aristas y esquinas, capas base y `Water_Lower`,
rechazos por borde o sustrato incompleto y que ningún plan bloqueado emita mapas parciales. Otras dos pruebas
comprueban que la carpeta pública sólo contiene fuente y documentos y que la política de procedencia sigue escrita.

El contrato del plan sube a `zlab-ir-to-doib/1.4` y el catálogo a `zlab-terrain-catalog/1.1`. Cada rechazo incluye
estado, motivo y ejemplos. El adaptador escribe únicamente tierra, hierba y las tres recetas de camino verificadas;
agua, muros, relieve, setos, árboles y obstáculos siguen bloqueados.

Se tomaron capturas nuevas con `beyond.exe` código 0 y `--strict` para la sala vacía, los atlas de ambas familias,
los rellenos interiores, el rectángulo, la L, la cruz, los bordes de ambas familias y las bases de césped y tierra.
Se repitieron la sala vacía y la L después de compilar el `main` actualizado `8a37bbe7`. Agua, árboles, setos,
arquitectura y relieve permanecen como `IDENTIFICADA`.

El laboratorio limpio sólo se activa con `ZELDA_LAB_CLEAN_ROOM`; el camino normal no lo usa y no se tocó el
exterior, el interior ni las transiciones de la casa. Las capturas y los atlas extraídos para inspección están en
`build/`, ignorados por Git. La [política de procedencia](POLITICA-DATOS.md) prohíbe publicarlos o versionar
datos reales de la ROM y queda enlazada desde `AGENTS.md`.

## 7. Arquitectura propuesta para el conversor definitivo

1. **Zelda IR describe el original.** Conserva atributo, colisión y dirección, sin GID. Añade pronto una observación
   de superficie por píxel o por máscara de subcelda cuando corresponda; un nombre de material por celda no expresa
   tres superficies ni una curva exacta.
2. **El catálogo separa semántica de arte.** Una entrada original puede tener varias recetas visuales y una receta
   puede usar varias capas. La anotación `earth`/`grass` sigue siendo evidencia externa obligatoria para el piso
   ordinario.
3. **Sólo `VERIFICADA` se compila.** Las demás entradas sirven para planificar y rechazar con un estado explícito.
   Un cambio de estado exige una captura reproducible y una prueba de movimiento, no una edición del JSON.
4. **El solucionador trabaja por vecindad.** Agrupa superficies, aristas y esquinas de subcelda; elige piezas según
   fase y vecinos; y ordena capas como base de suelo, camino parcial, agua, borde y follaje. Las esquinas convexas,
   cóncavas y los encuentros triples necesitan entradas propias.
5. **La colisión se compila aparte del dibujo.** Cada receta declara si es suelo sin collider, masa sólida, agua
   con estado de nado, superficie direccional o borde de salto. Para `50` y `52` declara además el objeto, la huella
   y las transiciones al retirarlo. Un `oWall` genérico nunca es una traducción suficiente.
6. **La validación tiene dos puertas.** La primera es estructural: GID existentes, capas válidas, fases y cobertura
   total. La segunda es visual y de movimiento: una sala propia, sin restos de otra sala, con captura de `beyond.exe`
   y una prueba de recorrido o interacción. Sólo entonces la correspondencia pasa a `VERIFICADA`.

Con este catálogo ya no hay que empezar desde cero para interpretar una pantalla: cada atributo de `LinksHouse` tiene
un significado, recuento y contexto, y cada hueco nativo tiene un estado honesto. La conversión sistemática de la
pantalla completa seguirá bloqueada mientras caminos, orillas, relieve, obstáculos y salas limpias no superen sus
pruebas.
