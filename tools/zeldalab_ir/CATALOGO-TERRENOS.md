# Catálogo de terrenos de `LinksHouse` para DoIB

Este informe cierra la primera fase del catálogo: los 24 atributos originales de `AreaId.LinksHouse (0x2C)` están
clasificados, localizados en `0x2C`, relacionados con su comportamiento de Triforge y confrontados con las familias
nativas de DoIB. El catálogo ejecutable es `terrain_catalog.py`; el adaptador lo consulta y no mantiene una segunda
lista de significados.

La conclusión práctica es deliberadamente limitada: **tierra, hierba y caminos de tierra tienen recetas nativas
verificadas**. Los caminos se probaron por separado y combinados en el laboratorio limpio. El agua nativa se pintó
en capturas controladas, pero la lámina exterior queda `PARCIAL`: no reproduce el aspecto azul esperado y carece de
la colisión y progresión de `swim_only`. El [informe de agua](INFORME-VERIFICACION-AGUA.md) separa ambas medidas.
Hay familias localizadas para muros, árboles y setos, pero ninguna se activa hasta disponer de una receta cerrada.
Taludes, bordes de salto y piedras redondas levantables carecen todavía de una correspondencia cerrada.

## 1. Resultado por estado

| Estado | Atributos de `0x2C` | Qué significa aquí |
|---|---:|---|
| VERIFICADA | 0 de 24 | Ningún atributo completo queda verificado por sí solo. Las recetas verificadas son correspondencias de `floor.ordinary` más un material y, para caminos, una vecindad anotados. |
| IDENTIFICADA | 3 | `01`, `02` y `27`: existe una familia, coordenada o sistema nativo localizado, pendiente de prueba visual. |
| PARCIAL | 4 | `00`, `48`, `08` y `50`: se resuelve sólo una parte del significado, del aspecto o de sus estados. |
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
| `00` | Piso normal | Sí | `walkable`; `normal_tiles` | 1.459 | Red ordinaria: suelo abierto, jardines, claros y corredor sur | Tierra, hierba y las geometrías de camino documentadas abajo verificadas con anotación y vecindad. Mezclas finas y sustratos mixtos pendientes. **PARCIAL** |
| `48` | Piso normal; además registra `destruction_aftermath` | Sí | `walkable`; el atributo no describe el dibujo | 1.028 | Pradera noroeste, jardines, riberas y corredores | Las mismas recetas verificadas; no se deduce el material por ser `48`. **PARCIAL** |
| `01` | Muro sólido de arquitectura, roca u otra masa | No | `blocked`; `R14`, `Kind.Wall` | 499 | Muros de la casa `x=144…240, y=184…256`; fachadas y bordes por toda la pantalla | Familias de muros y relieve de `RoomBuilder`; no hay pieza única por código. **IDENTIFICADA** |
| `02` | Igual a `01` en la colisión leída | No | `blocked`; `R14`, `Kind.Wall` | 157 | Frentes de la casa `y=256…272`; bordes de caminos y taludes | Misma familia nativa que `01`; el código no basta para elegir muro, roca o prop. **IDENTIFICADA** |
| `27` | Masa de arbolado, troncos o setos no interactivos | No | `blocked`; `R14` y `misc`; no pertenece al grupo levantable | 161 | Noroeste boscoso y tocones al suroeste de la casa `x=48…120, y=176…272` | Bloque nativo de árboles del pueblo `(93,76)`, 8 × 10; falta huella, variante y colisión. **IDENTIFICADA** |
| `08` | Agua profunda | No: requiere capacidad de nado | `swim_only`; `Kind.Water`, `tiledetect_deepwater` | 283 | Un cuerpo al este: `x=424…512, y=0…336` | Máscara procedural `Liquid::kBlue` y doce bordes; seis estilos y dieciocho geometrías continuas demostrados como render, sin `oWall` ni progresión. **PARCIAL** |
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
| `temple.water-lower.blue-rectangular-basin.v1` | Agua visual para `0x08`; jugabilidad pendiente | `TMID_Floor_Lower` + `TMID_Water_Lower` | Sustrato `(44,52)`; agua `(86,0)` y doce bordes | `8156 8157 / 8312 8313`; interior `86 87 / 242 243` | Rectángulo o cuadrado de al menos 3 × 3; doce casos de borde nativos |

Las dos recetas de suelo usan la paridad de la celda IR para elegir la fase del bloque 2 × 2. Las capturas controladas que
sostienen el estado `VERIFICADA` son `doib_native_earth44_34_beyond.png`, `doib_native_grass94_86_beyond.png` y
la mezcla `doib_native_floor_mixture_beyond.png`. Las capturas nuevas se hicieron en una sala independiente.

La receta de agua tiene una verificación visual limitada a `kTemple`, piso 9 interior y una ventana completa de agua
profunda rectangular o cuadrada de al menos 3 × 3; esa ventana es la balsa entera y no se superpone a otro cuerpo de
agua. Escribe debajo el bloque de pavimento `(44,52)` y encima los GID
azules nativos; el interior sigue la columna relativa de la balsa y la fila nativa, mientras el lecho usa la paridad
local de la IR. El atributo general `0x08` y el estilo `kTemple` siguen `PARCIAL` e `IDENTIFICADO` como familias: la
receta concreta tiene `visual_verified=true` y `gameplay_verified=false`, no emite colliders y no crea vegetación.

### 4.2 Caminos verificados en el laboratorio limpio

`ZELDA_LAB_CLEAN_ROOM=earth` creó una entrada nueva en `global.Level.Rooms`, vació todos los mapas antes del
primer fotograma y pintó sólo suelo nativo. La captura `build/clean-lab-main-earth/shots/shot_320.png`, tomada con
el `main` actualizado, no contiene fachada, cofres ni muebles. Los escenarios de caminos parten de esa misma sala.

El interior compartido repite las nueve coordenadas de `TemplateObjGID.Dirt`: `(37,78)`, `(37,77)`, `(36,78)`,
`(38,78)`, `(37,79)`, `(35,76)`, `(39,76)`, `(35,77)` y `(39,77)`. Las doce piezas de borde de cada familia
no son doce formas equivalentes. `engine/view/growth.cpp` define para cada una una línea de separación y la
dirección hacia el interior del camino. Esa tabla permitió corregir la clasificación inicial:

| Borde | Recta `Edge3` 35 / 88 | Esquina convexa `Edge1` 35 / 88 | Hombro redondeado `Edge2` 35 / 88 |
|---|---|---|---|
| Norte | `(37,76)` / `(90,76)` | Noroeste `(36,77)` / `(89,77)` | Superior izquierdo `(36,76)` / `(89,76)` |
| Este | `(39,78)` / `(92,78)` | Noreste `(38,77)` / `(91,77)` | Superior derecho `(38,76)` / `(91,76)` |
| Sur | `(37,80)` / `(90,80)` | Suroeste `(36,79)` / `(89,79)` | Inferior izquierdo `(36,80)` / `(89,80)` |
| Oeste | `(35,78)` / `(88,78)` | Sureste `(38,79)` / `(91,79)` | Inferior derecho `(38,80)` / `(91,80)` |

Las piezas `Edge2` tienen normales casi verticales: SSE, SSW, NNE y NNW. Son los hombros de una terminación
redondeada, no esquinas de un rectángulo. La primera composición que las usó como esquinas se descartó al
descubrir la tabla de crecimiento; las capturas finales usan `Edge1` en esquinas y `Edge2` sólo en extremos
terminales comprobados.

`growth_of` asigna `kGrowsSoilEdge` a las coordenadas 35…39 y `kGrowsEdge` a 88…92. La selección de niveles de
`Dungeon_Draw_Floors` también elige hierba para `Start` y suelo de jardín para el pueblo. El par nativo es, por
tanto, **35 sobre tierra** y **88 sobre césped**. Las cuatro combinaciones se probaron en salas separadas:

| Familia / sustrato | Resultado visual | Estado |
|---|---|---|
| 35 sobre tierra | Recta, rectángulo, L, cruz, extremos de ancho 2 y 3 y diagonal de ancho 3 continuos | **VERIFICADA** |
| 88 sobre césped | Rectángulo, L y extremo redondeado de ancho 3 continuos; borde nativo festoneado | **VERIFICADA** |
| 35 sobre césped | Se dibuja y forma una superficie continua, pero el motor la registra como arista de suelo y el generador nativo no la elige bajo hierba | **PARCIAL**, no se usa |
| 88 sobre tierra | El arte de borde contiene el verde de césped; aparecen franjas verdes escalonadas sobre la tierra | **INCOMPATIBLE**; se usa 35 sobre tierra |

El ribete verde de 88 sobre tierra no se oculta ni se cubre: pertenece a los píxeles de esa familia. No existe
una receta de la familia 88 que lo elimine con las piezas estudiadas; la combinación nativa correcta es cambiar
a la familia 35.

Resultados por geometría:

| Geometría | Familia y sustrato | Evidencia local de `beyond.exe` | Estado |
|---|---|---|---|
| Rectas, rectángulo, esquinas `Edge1`, L y cruz | 35 / tierra y 88 / césped | `corrected-path-l-earth35`, `corrected-path-l88`, `final-path-cross-earth35`, `final-path-cross88` | **VERIFICADA** sólo para los pares nativos |
| Extremo redondeado de ancho 3 | 35 / tierra y 88 / césped | `lab-path-cap3-earth35`, `lab-path-cap3-88` | **VERIFICADA** |
| Extremo redondeado de ancho 2 | 35 / tierra | `lab-path-cap2-earth35` | **VERIFICADA** |
| Extremo de ancho 2 | 88 / césped | `lab-path-cap2-88`: puntos de tierra separados por césped | **INCOMPATIBLE** para esa silueta |
| Diagonal de tres celdas desplazada una por fila | 35 / tierra | `lab-path-diag-earth35`: cinta continua y suave | **VERIFICADA** |
| La misma diagonal | 88 / césped | `lab-path-diag88`: escalones dentados, no una curva suave | **INCOMPATIBLE** para curva suave |
| Cinta recta de una celda con rellenos interiores | 35 / tierra y 35 / césped | `lab-path-single-earth35`, `lab-path-single-35`: cinta recta, extremos cuadrados, sin ribete orgánico | **VERIFICADA** como receta interior; vueltas y extremos redondeados de una celda no existen en este juego de piezas |
| Ancho 2 sobre césped con borde orgánico | 88 / césped | No cierra el camino | **INCOMPATIBLE** |
| Mezcla de sustratos alrededor de una arista o ventana sin margen | Cualquiera | No probada de forma exhaustiva | **PARCIAL**, bloqueada |

El adaptador 1.7 traduce una L, intersecciones y ramas mediante vecindad. En un extremo vertical de ancho 2 o
3 reconoce el tramo terminal y sustituye las esquinas por hombros `Edge2`; en el interior mantiene `Edge1` y
`Edge3`. La diagonal suave sólo se acepta con familia 35 sobre tierra. Una cinta de una celda debe anotarse con
`path_ribbon_on_grass` o `path_ribbon_on_earth`, usa exclusivamente rellenos interiores y debe ser recta. Si una
pieza necesita otra, el plan queda bloqueado sin emitir mapas parciales.

### 4.3 Familias identificadas, aún no habilitadas

| Familia | Dónde aparece | Coordenadas o GID | Qué resuelve | Qué falta |
|---|---|---|---|---|
| Agua azul | `WaterTileS`, `Dungeon_Draw_Water` | `(86,0)`, 2 × 2: GID `86 87 / 242 243` | Máscara nativa reconocida por `Sheet::liquid` como `Liquid::kBlue`; con GML corregido cubre todo el interior en la campaña 3.4 | La receta rectangular `kTemple` está verificada visualmente; la familia general sigue `PARCIAL`: faltan animación, contexto exterior, otras formas y `kRiver` |
| Aristas de agua | `Dungeon_Draw_Water_Borders` | Doce GID de la tabla siguiente | Clasificación de ocho lados y cuatro esquinas interiores; los bordes 3.4 forman ribetes continuos alrededor de seis superficies completas | Sólo la tabla de doce casos está incorporada a la receta rectangular; otras formas, uniones y la colisión siguen pendientes |
| Setos del pueblo | `Sheet::kBlocks`, comentario *Village: hedges* | `(40,76)`, 5 × 6: cinco de vista superior y una fila frontal | Arte nativo de follaje recortado | Cuerpo físico, huella y estados entero, levantado o destruido |
| Árboles del pueblo | `Sheet::kBlocks`, bloque `(93,76)`, 8 × 10 | GID `11.949…13.360` como rectángulo de arte | Familia de árboles y hojas reconocida por `Matter::kLeaves` | Selección de variante, escala, tronco y colisión por huella |
| Arquitectura y relieve | `Sheet::wall_kind`, `kHouseWalls`; `RoomBuilder` | Rectángulo de arte `(101,76)`, 17 × 18; muros y relieve sin GID único | Casas, muros y volúmenes nativos | Clasificar cada masa `01/02`, su planta, altura, huecos y material |
| Relieve procedural | `ReliefBuilder`, `Slopes`, `Walls`, `MeadowBuilder` | Sin GID único; nace de celdas de muro y altura | Volumen, inclinación, iluminación, sombra y vegetación de coronación | Convertir los selectores de Triforge y reproducir su movimiento |

Los GID de una familia rectangular son un rango de coordenadas de la hoja, no una receta utilizable tal cual. El
catálogo los guarda para poder inspeccionar la familia; el adaptador sólo escribe los patrones de recetas
`VERIFICADA`.

### 4.4 Agua nativa: familia localizada, equivalencia exterior parcial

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

La tabla resume las asignaciones `case 1…12` de `__Dungeon_Draw_Water.gml`. La revisión 3.3 confirmó que las
capturas `water-*` contenían un error de construcción: los bordes usaron las filas correctas 2–3, pero el relleno
interior escribió `GetTileID(86..87,86..87)` en vez de filas 0–1. Esos cuatro GID son arte de césped
(`Sheet::kPatches`, `Matter::kGrass`), no líquido. El ribete sí activó `Liquid::kBlue` y permitió seleccionar los
estilos; el interior fue suelo con meadow procedural, motivo por el que `--kinds` mostraba `ground` y `plant`.
La explicación anterior que culpaba a `kRiver`, `FreePools` o la composición del agua queda invalidada. El informe
[INFORME-VERIFICACION-AGUA.md](INFORME-VERIFICACION-AGUA.md) contiene el trazado completo y la corrección necesaria.

La fase 3.4 corrigió una sola línea GML, recompiló una vez y repitió los doce procesos. `--kinds` clasifica ahora
todo el rectángulo como `liquid`, sin `ground` ni `plant` en el interior. `kPool` y `kMoat`, con lecho propio, dan
superficies azules más profundas y opacas; `kTemple`, `kSewer`, `kPrison` y `kLair`, sin lecho propio, dejan ver el
pavimento con distinta transparencia. Son candidatos visuales fuertes para piscina profunda, agua somera, canal y
foso, pero ninguno se promociona: `visual_verified=false`, `gameplay_verified=false`. `kRiver` exterior se vuelve a
probar con los GID corregidos. Hasta 3.5, DoIB no aportaba `swim_only`; el adaptador 1.6 rechazaba `0x08` y `0x09`,
conservaba `water_access` y no emitía mapas.

La fase 3.5 probó veinte geometrías con `kTemple`: lagos rectangular, cuadrado, irregular, con salientes, entrantes,
islas y múltiples esquinas; charcas separadas; dos lagos independientes y un intento de unirlos; ríos horizontales,
verticales y diagonales; canales estrecho y ancho; curva, T, confluencia, terminaciones y cambio de anchura. Dieciocho
fueron continuas. El canal de una celda y el conector de dos celdas entre lagos se rompieron en componentes líquidos
separados. Las charcas de 2 × 2 o menos apenas se leen. La comparación de `kPool/kTemple/kSewer/kLair` sobre una
misma forma y bloque confirmó que la opacidad y el carácter de cada estilo se mantienen; `kMoat` con islas y
`kPrison` con entrantes dieron candidatos exteriores e interiores especialmente claros. La campaña no activó por sí
sola ninguna conversión.

La fase 3.6 implementa la primera receta automática, `temple.water-lower.blue-rectangular-basin.v1`, con contrato
`zlab-water-recipes/1.0`. Acepta exclusivamente una ventana IR completa de `0x08` que sea rectángulo o cuadrado
alineado de al menos 3 × 3. Emite el lecho `(44,52)` en `Floor_Lower` y los GID interiores o de borde en
`Water_Lower`. El adaptador sube a `zlab-ir-to-doib/1.7`, añade `water_translation` y deja la receta en
`visual_verified`, nunca en `gameplay_verified`. La IR conserva `swim_only` y `water_access.progression_gated=true`.

Los siete estilos siguen siendo recetas potencialmente distintas. Sólo `kTemple` tiene una combinación habilitada;
los otros seis se rechazan sin sustituirlos por `kTemple`. Las ventanas mixtas o irregulares quedan bloqueadas, los
anchos de una o dos celdas son `INCOMPATIBLE`, `0x09` no se mezcla con `0x08` y cualquier bloqueo deja los mapas,
instancias y colliders vacíos. El estilo continúa siendo una condición del runtime: piso 9 y sala interior no
`Village`; escribir los tiles no configura el nivel.

## 5. Transiciones y problemas abiertos

**Tierra y hierba.** La ventana de 32 × 32 px usó una clase visual por celda. La captura demuestra que ambas
superficies coexisten y que el render nativo funciona, pero una curva que entra y sale de una celda de 8 × 8 se
convierte en un escalón de esa rejilla. Es suficiente para la primera receta y no para fijar la silueta exacta de
todo el camino.

**Caminos sobre césped y tierra.** `Style::kTrodden` se superpone en `TMID_Water_Lower`; `GroundReader` lee sus
píxeles parciales y deja ver el sustrato. Están verificados el rectángulo, las rectas, `Edge1`, `Edge2` en
extremos, la L, la cruz, la diagonal suave 35/tierra y las cintas interiores rectas de una celda. La familia 88
no sirve sobre tierra; no cierra extremos de ancho 2 ni produce una diagonal suave sobre césped. Tampoco se
resuelven una frontera que mezcle sustratos alrededor de la misma pieza, las vueltas de una cinta de una celda ni
un extremo redondeado de esa cinta interior.

**Taludes, esquinas y acantilados.** `Slopes` calcula alturas a partir de la distancia a celdas sólidas y de la
cercanía al piso; `MeadowBuilder::grow_cliff` coloca vegetación en la coronación. La geometría es continua y no
una colección de sprites. Por eso una receta debe describir alturas y material, no limitarse a un GID por código
original.

**Agua y orillas.** La lámina, doce aristas y reconocimiento como líquido están demostrados en seis estilos y
dieciocho geometrías. La receta rectangular `kTemple` ya se traduce; siguen pendientes las demás formas y estilos,
los conectores de una y dos celdas, las uniones con todos los sustratos y caminos, `kRiver` exterior corregido, la
animación observada y la regla de nado. Una imagen de orilla no crea automáticamente un borde transitable.

**Tres o más superficies.** `GroundReader` ya sabe leer capas con píxeles parciales y `GroundForm` construye el
relieve. No existe todavía una receta de precedencia para una celda que contenga, por ejemplo, hierba, camino y
agua. La IR 1.0 sólo permite un `visual_material` por celda y no puede expresar esa mezcla con honestidad.

**Obstáculos con estado.** `50` y `52` son sólidos mientras están presentes. Levantar, dashear o destruir cambia
la colisión. La IR actual conserva `blocked_while_present`, pero el adaptador no emite objetos, colliders ni una
máquina de estados porque ninguno de esos ciclos está verificado en DoIB.

## 6. Pruebas y límites de esta entrega

Hay 50 pruebas estándar. Verifican los 24 códigos, la suma de 4.096 celdas, estados, selectores, GID de tierra,
hierba y caminos, las nueve variantes interiores, las matrices de aristas y esquinas, capas base y `Water_Lower`,
extremos, cruces, ramas, cintas interiores, diagonal suave, rechazos por borde, sustrato o familia incorrecta, la
receta de agua, sus doce bordes, dos capas, fases, GID líquidos, ausencia de vegetación y rechazos sin mapas
parciales. Otras dos pruebas
comprueban que la carpeta pública sólo contiene fuente y documentos y que la política de procedencia sigue escrita.

El contrato del plan sube a `zlab-ir-to-doib/1.7` y el catálogo a `zlab-terrain-catalog/1.3`. Cada rechazo incluye
estado, motivo y ejemplos. El adaptador escribe tierra, hierba, caminos verificados y la receta visual de agua
descrita; muros, relieve, setos, árboles y obstáculos siguen bloqueados. El agua conserva `water_access` con requisito
`swimming_ability`, bloqueo sin él y `swim_only` con él; `gameplay_verified` sigue pendiente.

Se tomaron capturas nuevas con `beyond.exe` código 0 y `--strict` para la sala vacía, los atlas de ambas familias,
los rellenos interiores, el rectángulo, la L, la cruz, los bordes de ambas familias, los extremos de ancho 2 y 3,
la diagonal de ancho 3 y las cintas interiores de una celda sobre césped y tierra.
Se repitieron la sala vacía y la L después de compilar el `main` actualizado `8a37bbe7`. Arquitectura y relieve
permanecen como `IDENTIFICADA`; la familia de agua queda `PARCIAL` con la receta rectangular visual habilitada y la
equivalencia jugable pendiente.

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
un significado, recuento y contexto, y cada hueco nativo tiene un estado honesto. Los caminos quedan cerrados para
las geometrías y combinaciones enumeradas; la conversión sistemática de la pantalla completa seguirá bloqueada
mientras orillas, relieve, obstáculos y las distintas superficies que comparten una celda no superen sus pruebas.
