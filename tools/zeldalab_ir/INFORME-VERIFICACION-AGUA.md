# Verificación de agua y orillas en el laboratorio nativo

> **Corrección de las fases 3.3 y 3.4.** Las capturas de la fase 3.2 no contenían una lámina de agua en el interior: el
> generador del laboratorio escribió por error GID de césped de las filas 86–87. Sólo los ribetes de las filas 2–3
> eran líquido. Por tanto, las explicaciones de 3.2 sobre `kRiver`, el interior transparente, el lecho y las plantas de
> cada estilo quedan **invalidadas como descripción del agua**. La campaña sigue siendo evidencia válida del ribete y de
> la clasificación del error, pero no de una superficie completa. 3.3 encontró la causa y 3.4 corrigió una línea del
> GML, recompiló una vez y repitió la campaña. Los resultados vigentes son los de
> [Fase 3.4](#fase-34-validación-con-los-gids-correctos).
> La [fase 3.5](#fase-35-geometrías-irregulares-ríos-y-orillas) amplió después la validación a veinte geometrías.

Este informe registra la investigación de la fase 3 sobre `beyond.exe` y el código nativo. Tras corregir el generador
de prueba, 3.4 demuestra que seis estilos pintan superficies completas con su agua nativa; `kRiver` exterior sigue
pendiente de repetir. La equivalencia jugable de `0x08` no está verificada y el adaptador no convierte agua.

## Dos verificaciones independientes

| Dimensión | Resultado actual | Significado |
|---|---|---|
| `visual_verified` | `false` | Se pintan las piezas, pero la superficie exterior queda oscurecida, conserva vegetación y muestra un contorno de tierra o césped que no coincide con el agua azul de ALttP. |
| `gameplay_verified` | `false` | DoIB no crea `oWall` desde el agua ni mantiene un estado `swim_only`. Link entra y sale atravesando la máscara. |

La IR conserva `semantic=deep_water`, `collision=swim_only`, `visual_material=water` y `water_access`:
`requirement=swimming_ability`, `without=blocked`, `with=swim_only`, `progression_gated=true`. El atributo original
no identifica el objeto concreto que concede la capacidad; la IR no inventa uno. La progresión se conserva como
dependencia de capacidad y queda para la fase de adaptación jugable.

## Máscara nativa y geometría

`GetTileID(columna, fila) = fila * 156 + columna`. `Sheet::liquid` reconoce como `Liquid::kBlue` las columnas
86..91 y las filas 0..3. La familia base es el bloque 2 × 2 `(86,0)` y las doce piezas de borde ocupan las filas 2
y 3. `__Dungeon_Draw_Water.gml` no dibuja un sprite de agua aislado: escribe esos GID en `TMID_Water_Lower` o
`TMID_Water_Upper`. El motor los recoge como formas de líquido, calcula una máscara y pinta el líquido con sus
shaders procedurales. En una sala exterior de nivel 6 usa `kRiver`; el lecho nativo sigue participando en el color.

| Caso de `Dungeon_Draw_Water_Borders` | Condición de vecinos | Coordenada | GID | Lectura |
|---:|---|---|---:|---|
| 1 | sin oeste ni norte | `(86,2)` | 398 | esquina exterior noroeste |
| 2 | sin norte, con oeste y este | `(88,2)` | 400 | borde norte recto |
| 3 | sin norte ni este | `(87,2)` | 399 | esquina exterior noreste |
| 4 | sin oeste, con norte y sur | `(88,3)` | 556 | borde oeste recto |
| 5 | sin este, con norte y sur | `(89,2)` | 401 | borde este recto |
| 6 | sin oeste ni sur | `(86,3)` | 554 | esquina exterior suroeste |
| 7 | sin sur, con oeste y este | `(89,3)` | 557 | borde sur recto |
| 8 | sin este ni sur | `(87,3)` | 555 | esquina exterior sureste |
| 9 | falta diagonal noroeste, con norte y oeste | `(90,2)` | 402 | esquina interior noroeste |
| 10 | falta diagonal noreste, con norte y este | `(91,2)` | 403 | esquina interior noreste |
| 11 | falta diagonal suroeste, con sur y oeste | `(90,3)` | 558 | esquina interior suroeste |
| 12 | falta diagonal sureste, con sur y este | `(91,3)` | 559 | esquina interior sureste |

Las condiciones se copiaron en su orden nativo: las esquinas interiores posteriores pueden sustituir un caso
anterior. El relleno usa `(86..87, 86..87)`: fase de columna relativa a la región de agua y fase de fila según la
coordenada absoluta de sala. Las capturas y el laboratorio usan esa fórmula. Un canal de una celda no recibe dos
hombros laterales con este algoritmo; por eso no se afirma que esa silueta sea una receta cerrada.

## Matriz ejecutada

Todas las salas se crearon con `ZELDA_LAB_CLEAN_ROOM`, vehículo `beyond.exe` recompilado desde esta rama, datos
originales descargados temporalmente por el propio programa en `build/`, `--strict`, semilla 6 y pantalla
1280 × 960. Las capturas están en directorios `build/water-run-*` y `build/water-enter-*`, ignorados por Git.

| Prueba | Sustrato | Contenido de agua | Resultado observado | Estado |
|---|---|---|---|---|
| `water-earth-uniform` | tierra `(44,34)` | sala completa con relleno y bordes perimetrales | No aparece una lámina azul: sólo ruido y zonas oscurecidas sobre el suelo; faltan orillas visibles en el encuadre. | `PARCIAL` |
| `water-earth-atlas` | tierra | 16 piezas aisladas: cuatro interiores y doce bordes | Las piezas aisladas no forman una superficie legible; no se usa como receta. | `PARCIAL` |
| `water-earth-rect` | tierra | rectángulo, columnas 8..23 y filas 6..19 | Contorno oscuro continuo con escalones; interior marrón con flores y hierba del lecho. | `PARCIAL` |
| `water-grass-rect` | césped `(94,86)` | el mismo rectángulo | Contorno verde oscuro; el interior sigue siendo verde y conserva vegetación. No es una superficie azul cerrada. | `PARCIAL` |
| `water-earth-lake` / `water-grass-lake` | tierra / césped | unión de cuatro discos irregulares | La máscara sigue el contorno, pero muestra escalones y el mismo lecho coloreado. | `PARCIAL` |
| `water-earth-channel-h` / `-v` | tierra | franja recta de dos celdas | Aparece una banda oscura continua; no hay marcas de flujo ni color azul que permitan llamarla río verificado. | `PARCIAL` |
| `water-earth-bend` | tierra | codo de dos celdas | La unión se pinta continua; el artefacto de color del lecho sigue presente. | `PARCIAL` |
| `water-earth-branch` | tierra | cruce de dos franjas | La máscara se conecta en la intersección; no se habilitó como rama utilizable. | `PARCIAL` |
| `water-earth-channel-h` estrecho | tierra | una celda de alto | La regla nativa de doce casos no ofrece hombros simétricos; no se declara compatible. | `BLOQUEADO` |

No se probó agua sobre camino en una receta admitida: caminos y agua comparten `TMID_Water_Lower` en esta
arquitectura y no existe precedencia demostrada para la misma celda. Tampoco se tomaron como receta las esquinas,
luces o plantas que proceden del sustrato o del crecimiento de `MeadowBuilder`; precisamente su aparición sobre la
máscara impide declarar cerrada la semejanza visual.

## Transitabilidad real

Link se colocó en el centro del rectángulo y se mantuvo dirección derecha entre los pasos 80 y 160 de una sesión
controlada. La captura `build/water-run-earth-rect-walk/shots/shot_320.png` lo muestra fuera del agua, al otro lado.
También se probaron cuatro aproximaciones desde tierra: oeste pulsando derecha, este pulsando izquierda, norte
pulsando abajo y sur pulsando arriba. Las cuatro capturas `build/water-enter-{left,right,top,bottom}/shots/shot_190.png`
muestran a Link dentro del rectángulo sin detenerse en la orilla.

Esto coincide con el código: el movimiento de `oLink` consulta `oWall`; `Dungeon_Draw_Water` sólo escribe tiles y
ninguna de esas piezas crea un colisionador. En ALttP `0x08` es agua profunda: sin capacidad de nado la entrada está
bloqueada; con ella Link nada. DoIB puede aproximarse al aspecto mediante sus formas nativas, pero actualmente no
reproduce el acceso ni la progresión. No se modificó el movimiento ni se añadió nado u objeto nuevo.

## Agua de mazmorra: misma familia, otra apariencia y otra semántica posible

La inspección de capturas de ALttP con piscinas azules no permite asignarles `0x08` o `0x09` por el color. En
`Triforge/src/Triforge.Game/ZeldaGame/TileDetect.cs`, `0x08` alimenta `tiledetect_deepwater` y `0x09` alimenta
`tiledetect_shallow_water`. `Player.cs` reproduce el chapoteo de `0x09`, pero conserva la marcha normal; para
`0x08` entra en `kPlayerState_Swimming` y puede quedar restringido por la capacidad de nado. `LinkMoving.KindOf`
clasifica `0x08` como agua, mientras que `0x09` cae en el comportamiento ordinario de suelo. `0x0b` es distinto:
actúa como muro bajo techo y como agua en exteriores. La forma, el brillo o el patrón de piedras visibles no
sustituyen al atributo que decide el comportamiento.

DoIB no necesita otra familia de GID para las piscinas de mazmorra: `look_of` en `engine/view/water.cpp` selecciona
el aspecto de `Liquid::kBlue` según el piso y si es exterior. El piso 0 usa `kMoat`; 3, `kPrison`; 5, `kSewer`;
6 exterior, `kRiver`; 6 interior y los pisos sin caso propio, `kPool`; 9, `kTemple`; y 11, `kLair`. `kRiver`,
`kPool`, `kMoat` y los lechos de cuenca declaran una imagen de fondo procedural; `kPrison`, `kSewer`, `kTemple` y `kLair`
dejan `ground[3]` en cero y permiten que participe el suelo situado debajo. Además, `FreePools` reconoce películas y
charcos libres por la forma dibujada, no solamente por el color. La piscina clara de mazmorra es, por tanto, otra
variante visual del mismo líquido de motor, no automáticamente otra semántica de Zelda.

En las salas generadas por DoIB, `Dungeon_Draw_Water` sigue escribiendo únicamente tiles. `OnWaterTile` se usa para
`InWater`, salpicaduras, enemigos y objetos; `oLink` sigue comprobando `oWall` para desplazarse. Una piscina puede
parecer intransitable porque la rodeen muros, desniveles o huecos, pero el líquido nativo no aporta por sí mismo un
estado de nado, un requisito de flippers ni una profundidad jugable. Esta conclusión es de código y de las pruebas
del laboratorio con `Liquid::kBlue`; no se infiere que una captura concreta de ALttP sea somera o profunda.

La IR 1.1 conserva ambos atributos aunque `0x09` no aparezca en la ventana auditada de `LinksHouse`: `0x08` es
`deep_water` y `0x09`, `shallow_water`. Ambos guardan material, colisión y acceso por separado; el contexto queda
explícitamente en `unknown` y `source_graphic` en `null` porque el atributo no los identifica. El adaptador rechaza
ambos hasta obtener una sonda de mazmorra y recetas controladas. Tampoco se implementan flippers, nado, corrientes,
inundaciones ni cambios de nivel de agua.

### Estilos de `Liquid::kBlue` en el motor

| Estilo | Selección en `look_of` | Lecho | Relación con el suelo inferior y lectura |
|---|---|---|---|
| `kRiver` | azul, piso 6 exterior | propio: `ground` imagen 1 | Es el estilo observado en el laboratorio exterior. Su fluido y lecho procedurales se mezclan con el sustrato de la sala; no se declara equivalente al azul de ALttP. |
| `kPool` | azul, piso 6 interior y pisos sin caso propio | propio: imagen 1 | Capturado en piso 1 interior: velo teal suave, ribete oscuro y relieve inferior aún legible; aparecen plantas dentro. |
| `kMoat` | azul, piso 0 | propio: imagen 1 | Capturado en piso 0: el prado domina dentro y fuera; sólo un contorno oscuro y plantas marcan el agua. |
| `kPrison` | azul, piso 3 | ninguno (`ground={}`) | Capturado en piso 3: adoquines cálidos visibles con un tinte gris azulado tenue y ribete azul oscuro. |
| `kSewer` | azul, piso 5 | ninguno | Capturado en piso 5: suelo ondulado gris azulado visible bajo una película fría muy tenue. |
| `kTemple` | azul, piso 9 | ninguno | Capturado en piso 9: superficie azul clara y transparente, la más próxima a una piscina que muestra el pavimento; plantas dentro. |
| `kLair` | azul, piso 11 | ninguno | Capturado en piso 11: película índigo muy oscura sobre adoquines morados; apenas cambia el color del control. |

Todos son aspectos procedurales de la misma familia `Liquid::kBlue`; el motor calcula la silueta desde los GID,
la pinta con shaders dependientes de tiempo y luz y no crea colisionadores. `FreePools` sólo interviene en líquidos
libres o películas sin lecho propio: puede calcular un desnivel visual de hasta cuatro píxeles sobre el suelo, pero
ese dato es de render y no de movimiento. Los estilos con lecho propio no usan esa lámina libre. Que una variante
deje ver más o menos pavimento no la convierte en `0x08` o `0x09` de Zelda.

### Matriz de candidatos

| Semántica Zelda | Estilo DoIB candidato | Visual | Jugabilidad |
|---|---|---|---|
| Agua profunda exterior `0x08` | `kRiver` sobre tierra o césped | `PARCIAL`: la máscara se pinta, pero conserva lecho y vegetación y no logra aquí la superficie azul esperada; `visual_verified=false` | `swim_only` con progresión; DoIB permite atravesarla y no tiene estado equivalente: `gameplay_verified=false` |
| Agua somera `0x09` | `kTemple` y `kPool` son candidatos visuales tras la campaña; ninguno verificado | `IDENTIFICADO`: ambos producen un velo claro sobre el pavimento, pero no se deduce la semántica del color | Triforge la marca caminable con chapoteo; que DoIB permita cruzar tiles azules no demuestra esta semántica: `gameplay_verified=false` |
| Piscina interior | `kPool` y `kTemple` para agua clara; `kLair` sólo para cámara oscura | Capturados control/agua y `--kinds`; `visual_verified=false` para Zelda | Pendiente; el render no aporta colisión ni nado |
| Foso o canal | `kMoat`, `kPrison`, `kSewer`, `kLair` según piso | Los cuatro capturados; ninguno reproduce por sí solo un foso azul cerrado ni queda verificado | Pendiente; los bordes de sala no son colisión del líquido |

## Fase 3.2: hipótesis exterior posteriormente invalidada

**Aviso:** esta sección conserva la hipótesis que se sostuvo antes del trazado de 3.3. No es la causa del resultado;
el relleno exterior también usó los GID erróneos descritos en Fase 3.3. No deben usarse sus conclusiones sobre
`kRiver`, el lecho o `MeadowBuilder` como diagnóstico vigente.

La sala `water-earth-uniform` se comparó con la sala de control `earth`, ejecutadas por separado con el mismo
`beyond.exe`, semilla 6, pantalla, iluminación y relleno inferior `(44,34)`. La segunda no recibió ninguna escritura
en `TMID_Water_Lower`. También se tomaron capturas `--kinds` de ambas. Las imágenes están en
`build/water-run-water-earth-uniform/shots/shot_320.png`, `build/water-kinds-uniform/shots/` y
`build/water-control-earth-kinds/shots/`; son evidencia local ignorada por Git.

La cadena nativa observada es ésta:

1. `NovaZeldaLab_CleanRoomWater` escribe los GID azules en `TMID_Water_Lower`. `RoomCells::read_grid` comprueba
   `Sheet::liquid` y añade `kCellWater`; el registro de `beyond.exe` confirma que se construyen los shaders
   `shore`/`wide shore`. La máscara sí llega al renderizador.
2. La sala de control conserva el mismo suelo y la misma luz, pero sólo muestra la vegetación rala del estilo
   `kGarden`. Al cubrir la sala con el relleno azul aparecen muchos más grupos verdes, también en el interior del
   rectángulo y de los canales.
3. `--kinds` permite distinguir el origen. En la sala con agua, el color azul reservado a `PixelKind::kLiquid`
   domina una franja de borde; el interior queda clasificado como `ground`, y los grupos verdes como `plant`
   (su forma coincide con hierba y flores nativas). No son píxeles azules del líquido ni una textura externa.
4. En exterior y piso 6, `look_of(Liquid::kBlue, 6, outdoors)` elige `kRiver`. Su `LiquidLook` contiene un lecho
   procedural cálido (`ground = {0.62, 0.53, 0.38, 1}`), además de absorción, reflexión y luz. `ground[3] > 0` hace
   `has_bed=true`. En `FreePools::kinds`, el azul con lecho propio no pasa al tratamiento libre de película/charco.
   `RoomBuilder` construye con esa variante la lámina exterior y el lecho; el agua y la escena se componen en los
   pases procedurales. Por eso el resultado es marrón/verdoso, muestra la vegetación de la escena y no una lámina
   azul continua, aunque las piezas se hayan escrito correctamente.

La causa no es un GID equivocado, una hoja mal descodificada ni falta de recompilación. Es la selección y
composición de `kRiver` en este suelo exterior uniforme. Cambiar sus constantes de color, añadir una capa azul por
encima o desactivar `MeadowBuilder` serían soluciones paralelas o retoques arbitrarios, prohibidos por esta fase.
Tampoco se puede escoger `kPool` o `kTemple` solamente cambiando el piso de `global.Level`: son aspectos del motor
que dependen de contexto real y deben medirse en salas limpias de su piso, con el renderizador sin cambiar.

Las capturas exteriores anteriores siguen siendo la evidencia de `kRiver`, siempre `PARCIAL`; ninguna se promociona
a `visual_verified`.

## Campaña aislada de los seis estilos: evidencia de ribetes

**Aviso de 3.3:** las cifras y paletas siguientes describen lo que se dibujó, pero el interior del rectángulo era
el falso césped producido por el error de GID. Las variantes de estilo se seleccionaron y sus ribetes son evidencia
válida; las frases de esta sección que atribuyen al agua el interior, las plantas o un lecho completo están
invalidadas. La lectura corregida está en Fase 3.3.

El laboratorio ganó una tabla que fija, antes del primer render de la sala nueva, tanto `global.Level.Index` como
`TemplateClass=0` y `TemplateSubClass=0`. Lo segundo hace que `Level::find_room` calcule `is_outdoors=false`; cambiar
sólo el índice no bastaría. La iluminación de sala se dejó en el ajuste neutro del laboratorio (`Lighting=false`),
por lo que esta campaña compara materiales y líquidos con luz de laboratorio, no el grado de oscuridad de una partida
real. Cada estilo se ejecutó en un proceso nuevo con semilla 6, pantalla 1280 × 960, `--strict` y datos originales
cacheados sólo en `build/`. El `kinds_320.png` de cada corrida es la clasificación del motor, no un dibujo externo.

| Estilo / escenario | Piso y condición de selección | Bloque inferior nativo | Control y agua |
|---|---|---|---|
| `kPool` / `water-style-pool-{control,water}` | piso 1 de los que caen en `default`; interior forzado | `(44,4)` | `build/water-3.2-pool-control`, `build/water-3.2-pool-water` |
| `kTemple` / `water-style-temple-{control,water}` | piso 9; interior forzado | `(44,52)` | `build/water-3.2-temple-control`, `build/water-3.2-temple-water` |
| `kSewer` / `water-style-sewer-{control,water}` | piso 5; interior forzado | `(44,28)` | `build/water-3.2-sewer-control`, `build/water-3.2-sewer-water` |
| `kPrison` / `water-style-prison-{control,water}` | piso 3; interior forzado | `(44,16)` | `build/water-3.2-prison-control`, `build/water-3.2-prison-water` |
| `kMoat` / `water-style-moat-{control,water}` | piso 0; el caso `kMoat` no depende de exterior | `(94,86)`, propio del piso inicial | `build/water-3.2-moat-control`, `build/water-3.2-moat-water` |
| `kLair` / `water-style-lair-{control,water}` | piso 11; interior forzado | `(44,64)` | `build/water-3.2-lair-control`, `build/water-3.2-lair-water` |

La máscara de agua es el mismo rectángulo de 16 × 14 celdas en los seis casos. El máster de las capturas se guarda
sólo en `build/styles-water-actual.png` y `build/styles-water-kinds.png`; cada carpeta enlazada conserva además
`shots/shot_320.png` y `shots/kinds_320.png`. Los doce procesos terminaron con código 0.

### Observaciones por estilo

- **`kPool`:** el control es un pavimento azul-verde con figuras romboidales, muy reflectante. El agua añade una
  película teal transparente, algo más apagada, con ribete oscuro continuo; la geometría del pavimento se sigue
  leyendo dentro. El motor declara lecho procedural propio, pero el resultado no oculta el relieve inferior. Es un
  candidato para piscina interior clara; no para un lago exterior profundo sin más pruebas.
- **`kTemple`:** el control es azul luminoso. El agua forma la superficie más claramente azul de la campaña: un velo
  limpio y transparente con borde azul oscuro, algo irregular en algunos lados, mientras el dibujo del pavimento
  continúa debajo. `has_bed=false` encaja con el suelo visible. Es el mejor candidato visual para piscina clara o
  posible agua somera de mazmorra, siempre como hipótesis sujeta a semántica y movimiento.
- **`kSewer`:** el control tiene piedra ondulada gris azulada. El agua añade un tinte gris azulado muy leve y un
  contorno oscuro parcialmente interrumpido; el suelo sigue siendo el protagonista. Puede servir para un canal
  húmedo de alcantarilla, pero por sí solo no comunica agua azul ni foso profundo.
- **`kPrison`:** el control es un empedrado cálido. El agua apenas desplaza el color medio; se reconoce sobre todo
  por un ribete azul grisáceo y una sombra tenue. El pavimento inferior participa claramente. Sirve como superficie
  húmeda o inundada ambiental, no como agua azul principal.
- **`kMoat`:** el control es el prado verde; dentro del agua éste sigue dominando, con el mismo tipo de hierba y
  flores y un contorno oscuro. Aunque el motor lo asocie al foso del castillo y declare lecho propio, esta sala
  aislada verde no reproduce visualmente un foso azul. No se propone como receta de foso.
- **`kLair`:** el control es oscuro, morado y pedregoso. El agua produce una película índigo muy oscura, próxima al
  color del control, con ribete azul negro y algunos tramos discontinuos. Podría servir para una cámara oscura, pero
  la diferencia es demasiado sutil para declararla agua azul equivalente.

### Clasificación `--kinds` y límites

Se muestreó una rejilla regular de 4 píxeles sobre cada `kinds_320.png`; los valores son muestras, no recuentos de
píxeles físicos. `ground`, `liquid` y `plant` usan los colores exactos de `PixelKind`.

| Estilo | Muestras `ground` control / agua | Muestras `liquid` control / agua | Muestras `plant` control / agua | RGB medio interior control → agua |
|---|---:|---:|---:|---|
| `kPool` | 75.542 / 71.985 | 0 / 2.865 | 0 / 692 | (107,6 · 139,2 · 138,4) → (105,7 · 135,8 · 130,7) |
| `kTemple` | 75.542 / 72.557 | 0 / 2.293 | 0 / 692 | (128,8 · 147,7 · 188,7) → (124,8 · 145,0 · 179,7) |
| `kSewer` | 75.482 / 73.158 | 0 / 1.692 | 60 / 692 | (88,8 · 100,3 · 103,8) → (87,9 · 100,5 · 101,9) |
| `kPrison` | 75.542 / 72.614 | 0 / 2.236 | 0 / 692 | (136,6 · 108,3 · 82,3) → (131,2 · 109,9 · 81,9) |
| `kMoat` | 71.207 / 68.637 | 0 / 2.866 | 4.335 / 4.039 | (103,3 · 172,6 · 61,8) → (101,8 · 169,8 · 61,2) |
| `kLair` | 75.542 / 72.844 | 0 / 2.006 | 0 / 692 | (80,3 · 74,0 · 86,4) → (79,9 · 76,7 · 84,7) |

La lectura coincide con la campaña exterior: en los seis estilos, `liquid` se concentra en el ribete y el interior
continúa clasificado como `ground`. En todos aparecen flores/hierba clasificadas como `plant` dentro del agua que no
estaban en los controles de piedra. `kMoat` ya tiene mucha vegetación de prado en el control y el agua sólo cambia
ligeramente el recuento. Esto no es una propiedad deseable de Zelda: es una limitación observada de la composición
actual de `Liquid::kBlue` en el laboratorio. En los seis el agua es translúcida o de contraste bajo; no hay una
superficie opaca azul que oculte el fondo. `kRiver` había mostrado el mismo acoplamiento con la escena.

La campaña no promociona ningún estilo: `rendered=true` sólo significa que el candidato se ejecutó y comparó. Todos
conservan `visual_verified=false` y `gameplay_verified=false`. No hay todavía una receta satisfactoria para
`deep_water` y sólo `kTemple`/`kPool` quedan como candidatos para el aspecto claro de `shallow_water`; ningún
resultado autoriza a convertir `0x09` en ellos ni a declarar equivalencia jugable.

## Fase 3.3: por qué el interior no era agua

Esta fase fue sólo lectura y trazado. No se modificó GML, shaders, motor, adaptador ni IR y no se recompiló. La causa
es un error de los datos de prueba, no una propiedad de `Water`, `GroundReader` o `FreePools`.

### Causa confirmada: los GID interiores eran césped

`NovaZeldaLab_CleanRoomWaterTile`, en `game/scripts/NovaZeldaLabCleanRoom.gml`, devuelve para el relleno:

```gml
GetTileID(86 + (_x mod 2), 86 + ((((_room.y div 8) + _y) mod 2)))
```

El segundo argumento de `GetTileID` es la fila. La fórmula nativa de `Dungeon_Draw_Water` sólo añade la paridad a la
**columna**; la fila es `(TileY / 8) mod 2`, es decir, 0 o 1. El laboratorio sumó 86 también a la fila. Escribió:

| Fase | GID escrito | Coordenada real | Qué es |
|---|---:|---|---|
| columna 86, fila 0 | 13.502 | `(86,86)` | arte de césped |
| columna 87, fila 0 | 13.503 | `(87,86)` | arte de césped |
| columna 86, fila 1 | 13.658 | `(86,87)` | arte de césped |
| columna 87, fila 1 | 13.659 | `(87,87)` | arte de césped |

Los cuatro GID correctos del bloque son `86`, `87`, `242` y `243`, en `(86..87, 0..1)`. Los doce bordes se seguían
escribiendo con `GetTileID(86..91, 2..3)` y eran correctos. Por eso había un ribete líquido real alrededor de un
interior que nunca fue agua.

La contradicción es comprobable en el código:

1. `Sheet::liquid` sólo devuelve `Liquid::kBlue` para columnas 86..103 y filas menores que 4. Las filas 86–87 no
   pasan la condición.
2. `Sheet::kPatches` declara `{84, 86, 17, 8, Matter::kGrass}`. Las cuatro coordenadas erróneas caen dentro y
   `Sheet::matter` devuelve `Matter::kGrass`.
3. `RoomCells::read_grid` añade `kCellWater` sólo si `Sheet::liquid` reconoce el tile. En el relleno erróneo no lo
   añade. En cambio, el tile no vacío de `WaterLower` sí añade `kCellBed`.
4. `RoomCells::read_matters` lee `WaterLower` antes que `FloorLower`. El tile erróneo tiene materia `kGrass`, por lo
   que sustituye a la materia del pavimento para esa celda.
5. `GroundReader::Maps::read` lee también el mapa de agua como capa de suelo cuando el tile no es líquido ni queda
   omitido por `is_pool`. El resultado es arte de césped superpuesto al pavimento y una `GroundPlan` con materia de
   hierba.

Así, el píxel marrón/verde del interior y su vegetación no son una decisión de composición de `kRiver` o `kPool`:
son el pavimento nativo más tiles de césped colocados por la prueba. Las diferencias interiores medidas en 3.2 no
comparaban superficies de agua entre estilos. Sólo los colores y formas de los ribetes comparaban de verdad los estilos.

### Origen confirmado de los píxeles `plant`

Los grupos verdes adicionales eran geometría procedural real de `MeadowBuilder`, no reflejos, no un lecho del líquido
y no arte generado por `LiquidLook`.

- `MeadowBuilder::read_tile` calcula `ground.free = !hidden && !(cell & (wall | way | water)) && ...`. Sin
  `kCellWater`, el falso césped queda libre. Con `ground.matter == Matter::kGrass`, activa `ground.grass` y pone
  `has_lawn_=true`.
- `MeadowBuilder::grow_tile` recorre cada celda con hierba y añade matas, briznas, tréboles y flores mediante
  `Planter`; no depende del estilo del líquido. Su tirada espacial usa posición, semilla de sala y estado del suelo.
- El resultado se convierte en `model.meadow_mesh` en `RoomBuilder::kMeadowMesh`. `Standing::draw_meadow` lo dibuja con
  `ShaderSet::kMeadow`.
- Al pedir `--kinds`, `Kinds::exchange` sustituye `kMeadow`, `kPlant` y sus variantes por `kIsPlant`, que devuelve
  `PIXEL_PLANT`. Los píxeles verdes son, por tanto, la clasificación correcta de una malla de vegetación existente.

Esto explica que los recuentos de `plant` fuesen casi idénticos en estilos de piedra distintos: todos recibían el
mismo bloque de césped erróneo y el mismo tipo de lawn. `kMoat` ya tenía mucha vegetación en el control porque su
sala de piso 0 usa el bloque de pradera `(94,86)`; su diferencia no era una propiedad vegetal de `kMoat`.

### Qué dibujó realmente `Water` en aquellas capturas

`Water` recibió únicamente las doce piezas de borde válidas. Construyó `shapes_` a partir de sus grabaciones de
tiles, calculó las canvas de forma/anchura/suavidad en `Water::draw_canvases` y generó la máscara `shore`. El estilo
se seleccionó de verdad: `RoomBuilder` toma `model.floor = level.floor()` y
`RoomTiles::is_outdoors = place.is_outdoors`; `look_of(kBlue, floor, outdoors)` eligió `kPool`, `kTemple`,
`kSewer`, `kPrison`, `kMoat` o `kLair` según el escenario. Los ribetes mostraron sus paletas y bordes, de modo que
esa parte de la campaña permanece válida.

El interior no estaba en `shapes_`: sus tiles no eran líquidos. `Water` no pinta ella sola una capa opaca final. El
fragment shader de `ShaderSet::kRelief` muestrea la canvas `Water` en `shore`; `kPour` consulta el color del suelo/
lecho, calcula profundidad, absorción, red de luz y color; `kOnWater` incorpora cielo, lámparas, reflejos y brillos.
El fragmento final se mezcla dentro del mismo shader de relieve. En nuestro caso `shore.r` valía cero en el interior
y sólo era positiva en la franja de borde; por eso el agua real quedó limitada al ribete.

`Kinds` no provocó el problema. `kIsRelief` declara `PIXEL_LIQUID` sólo donde hay líquido (`Wet.x > 0`), la cara es
suficientemente horizontal (`face.z > 0.93`) y la forma muestreada de `Water` supera el umbral. En el interior no
había cobertura; devolver `PIXEL_GROUND` era exacto. `PIXEL_PLANT` procedía de la malla de meadow ya descrita.

### Recorrido real de los datos en la campaña errónea

```text
GML de prueba
├─ relleno interior: GetTileID(86..87, 86..87)
│  └─ Sheet::liquid = kNone; Sheet::matter = kGrass
│     └─ RoomCells: sin kCellWater; con kCellBed; matter = kGrass
│        ├─ GroundReader: lee el tile como arte de suelo
│        ├─ MeadowBuilder: free && kGrass -> has_lawn -> Planter -> meadow_mesh
│        │  └─ Standing::draw_meadow (kMeadow) -> Kinds kIsPlant -> PIXEL_PLANT
│        └─ Relief/ground (pared de agua sin cobertura) -> Kinds kIsRelief -> PIXEL_GROUND
└─ doce bordes: GetTileID(86..91, 2..3)
   └─ Sheet::liquid = kBlue -> RoomCells kCellWater -> RoomModel.liquids[0]=kBlue
      ├─ look_of(piso, exterior) elige el estilo
      └─ Water::draw_shapes/canvases -> shore.r > 0 sólo en el borde
         └─ Relief kPour/kOnWater en el borde -> Kinds kIsRelief -> PIXEL_LIQUID
```

### Responsabilidades comprobadas

| Componente | Responsabilidad | Papel en el fallo |
|---|---|---|
| `NovaZeldaLabCleanRoom.gml` | Elige escenario, piso, sustrato y GID de prueba | **Origen:** suma la paridad a la fila y escribe césped como relleno |
| `Sheet::liquid/matter/is_film` | Reconoce líquidos y materia del dibujo | Prueba objetiva: los GID interiores no son líquido; son `kGrass` |
| `RoomCells` | Marca `kCellWater`, materia, lecho y líquido de sala | Los bordes activan agua; el falso interior no recibe `kCellWater` |
| `GroundReader` | Pinta imágenes de suelo y describe el piso | Superpone arte de césped; no inventa agua |
| `FreePools` | Profundidad/charco libre para líquidos sin lecho propio | Sólo podía ver bordes película; no causó el interior ni lo rellenó |
| `MeadowBuilder` | Convierte `Ground.matter/free` en vegetación procedural | **Origen directo de `plant`:** reaccionó al césped erróneo, no al líquido |
| `Water` | Formas, orillas, canvas y uniformes del aspecto | Trabajó sólo con los bordes válidos; no sustituye tiles ausentes |
| `Relief` (`kPour`, `kOnWater`) | Compone superficie, fondo, reflejos y luz dentro del shader del suelo | No recibió cobertura interior; `PIXEL_GROUND` era correcto |
| `Kinds` | Clasifica lo que realmente se dibujó | No causó el fallo ni confundió plantas: eran `kMeadow` reales |

### Papel de `FreePools` y comportamiento esperado con GID correctos

Lo siguiente es una predicción de lectura, no una captura nueva:

- Con el bloque correcto `(86..87,0..1)`, `Sheet::liquid` reconocería todo el interior y
  `RoomCells::read_grid` pondría `kCellWater`. `MeadowBuilder::read_tile` devolvería `free=false` y
  `grass=false`, por lo que el lawn falso no debería generarse en esas celdas.
- `RoomBuilder::tiles_of` fija `tiles.has_bed = look_of(kBlue, floor, outdoors).has_bed()`, que es
  `LiquidLook::ground[3] > 0`. `kRiver`, `kPool` y `kMoat` lo tienen; `kPrison`, `kSewer`, `kTemple` y `kLair` no.
- `FreePools::kinds` omite el azul con lecho propio. Para los estilos sin lecho propio, las piezas de borde de filas
  2–3 son `is_film` y siembran `kFree`; la propagación puede pasar a piezas `kBuilt` vecinas. `FreePools::read`
  construye entonces la lámina de profundidad variable sobre el suelo real, no el arte bruto del tile.
- Después `Relief::kPour` decide el fondo. Si `Ground.a > 0`, usa el lecho procedural del `LiquidLook`; si es cero,
  parte del color del suelo inferior y le aplica transparencia, absorción, ondas y red de luz. El resultado visual
  exacto de los seis estilos con cobertura interior completa sigue **pendiente de captura**.

### Hipótesis descartadas y pendientes

Descartadas por el código y las capturas existentes: GID de borde incorrectos, fallo de `shore`, `kRiver` como causa
de las plantas, transparencia deliberada que deja ver el suelo en el interior, plantas generadas por `LiquidLook`,
reflejos clasificados erróneamente como `plant`, error de `Kinds` y corrupción de la caché de compilación.

Pendiente hasta nueva captura: apariencia real de la lámina completa de cada estilo, resultado visual de las piezas
interiores animadas `(86..87,0..1)`, calidad de las uniones y confirmación de que el falso lawn desaparece. No se
promociona ni se culpa a ningún estilo antes de esa prueba.

### Alternativas técnicas para la siguiente fase

| Alternativa | Componentes | Complejidad y riesgo | Valoración |
|---|---|---|---|
| Corregir sólo el generador GML de prueba | `NovaZeldaLabCleanRoom.gml`: fila `((room.y div 8 + y) mod 2)` sin sumar 86 | Muy baja; no toca motor ni juego normal | **Primera acción obligatoria.** Repetir controles y estilos antes de cualquier cambio de renderer |
| Reutilizar otro `LiquidLook` nativo | Datos de escenario/piso real y `look_of`; sin cambio de motor si se elige contexto real | Baja en código, alta incertidumbre visual | Sólo tras capturas correctas. No fingir un piso cambiando únicamente una constante si el contexto de sala no corresponde |
| Separar lecho y superficie | `Water`/`LiquidLook`, `relief_shaders.h` y posiblemente `GroundReader` | Alta; afecta todas las aguas y calidades | No justificada mientras el problema sea el generador de prueba |
| Ajustar clasificación de celdas interiores | `RoomCells`, `GroundReader` o `Kinds` | Alta; puede ocultar síntoma y regresar suelos | Innecesaria: con GID correctos `kCellWater` y la materia ya están definidas |
| Máscara de cobertura distinta | `Water::draw_shapes`, canvas de forma y shaders de orilla | Muy alta; cambia geometría procedural para todos los juegos | Sólo considerar si las piezas correctas dejan huecos que no puedan resolverse con reglas nativas |
| Contexto Zelda explícito sobre el renderer existente | IR/adaptador futuro + `RoomBuilder::tiles_of`, `Water::look_in` o una variante de `LiquidLook` | Alta; requiere API y pruebas de regresión amplias | Posible fase posterior si el contexto real de DoIB no ofrece un estilo adecuado. No implementar ahora |

El punto correcto inmediato es el generador de datos de prueba. Después se vuelve a medir el render nativo sin
retocar colores, orden de capas, shaders ni clasificación. Sólo si el agua real sigue sin satisfacer la especificación
tendrá sentido discutir una adaptación en `Water`/`Relief`; nunca en `Kinds`, que sólo diagnostica.

## Fase 3.4: validación con los GID correctos

La única modificación funcional fue en `NovaZeldaLab_CleanRoomWaterTile`:

```diff
- GetTileID(86 + (_x mod 2), 86 + (((_room.y div 8) + _y) mod 2))
+ GetTileID(86 + (_x mod 2), (((_room.y div 8) + _y) mod 2))
```

No se modificaron motor, shaders, otras funciones GML, IR, reglas de conversión ni recetas. Se hizo una sola
compilación incremental y las doce ejecuciones posteriores terminaron con código 0.

### Validación previa de datos

El sistema de tiles confirma `GID = fila × 156 + columna` y `Sheet::liquid` reconoce azul en columnas 86..103 y
filas 0..3. `Sheet::kPatches` sólo asigna `Matter::kGrass` a `{84,86,17,8}`.

| Columna | Fila | GID | `Sheet::liquid` | `Sheet::matter` |
|---:|---:|---:|---|---|
| 86 | 0 | 86 | `Liquid::kBlue` | `kNone`, no `kGrass` |
| 87 | 0 | 87 | `Liquid::kBlue` | `kNone`, no `kGrass` |
| 86 | 1 | 242 | `Liquid::kBlue` | `kNone`, no `kGrass` |
| 87 | 1 | 243 | `Liquid::kBlue` | `kNone`, no `kGrass` |

La simulación estática del rectángulo de 16 × 14 celdas dio 224 celdas: 168 de relleno interior con esos cuatro
GID y 56 bordes con los casos 1–8, todos usando filas líquidas 2–3. `RoomCells::read_grid` comprueba `Sheet::liquid`
en `TMID_Water_Lower`, por lo que toda cobertura reconocida recibe `kCellWater`. El código ya no contiene la suma de
86 a la fila; una prueba automática nueva fija esta regresión.

### Doce ejecuciones nuevas

Se repitieron los seis pares control/agua en procesos nuevos, semilla 6, 1280 × 960, `--strict`, `--kinds`, luz
neutra del laboratorio y el mismo sustrato dentro de cada par. Cada proceso produjo `shot_320.png` y
`kinds_320.png` en `build/water-3.4-{pool,temple,sewer,prison,moat,lair}-{control,water}`. Las capturas erróneas
`water-3.2-*` permanecen aparte y no se usan para evaluar superficies.

En los seis escenarios con agua, la forma azul de `--kinds` cubre el rectángulo interior completo, sin celdas de
`ground` dentro. Ya no hay píxeles `plant` dentro del agua en ninguno. La vegetación legítima permanece fuera:
`kMoat` conserva el prado de su control alrededor del estanque; `kSewer` conserva unas pocas plantas exteriores de su
sala. Si el relleno hubiera seguido siendo el césped erróneo, esas marcas aparecerían dentro con la misma firma que
en 3.2; ya no lo hacen.

Se repitió la rejilla de muestreo cada 4 píxeles de 3.2. `ground/liquid/plant` son muestras exactas de `PixelKind`;
el RGB medio usa la misma región interior y no pretende ser una métrica perceptual.

| Estilo | `ground` control / agua | `liquid` control / agua | `plant` control / agua | RGB medio control → agua |
|---|---:|---:|---:|---|
| `kPool` | 75.542 / 59.380 | 0 / 16.175 | 0 / 0 | (107,6 · 139,2 · 138,4) → (78,8 · 96,0 · 172,7) |
| `kTemple` | 75.542 / 59.802 | 0 / 15.753 | 0 / 0 | (128,8 · 147,7 · 188,7) → (78,7 · 99,4 · 185,6) |
| `kSewer` | 75.482 / 60.043 | 0 / 15.467 | 60 / 45 | (88,8 · 100,3 · 103,8) → (77,6 · 92,5 · 151,2) |
| `kPrison` | 75.542 / 59.773 | 0 / 15.782 | 0 / 0 | (136,6 · 108,3 · 82,3) → (82,6 · 94,2 · 132,2) |
| `kMoat` | 71.207 / 56.034 | 0 / 16.174 | 4.335 / 3.347 | (103,3 · 172,6 · 61,8) → (54,3 · 78,4 · 136,6) |
| `kLair` | 75.542 / 59.815 | 0 / 15.740 | 0 / 0 | (80,3 · 74,0 · 86,4) → (65,3 · 81,7 · 131,8) |

La cobertura líquida muestreada subió de 1.692–2.866 muestras en las capturas erróneas a 15.467–16.175, y el
desplazamiento medio hacia azul es ahora claro en todos los estilos. La reducción de muestras `ground` es compatible
con que el plano de agua pase a ocupar esa cobertura; las muestras de hierba exterior bajan en `kSewer`/`kMoat`
porque parte de la región muestreada ahora es agua y el prado queda fuera de ella, no porque el líquido lo genere.

### Evaluación visual corregida

| Estilo | Superficie observada | Lecho, transparencia y orilla | Candidatura visual, no equivalencia |
|---|---|---|---|
| `kPool` | Azul periwinkle intenso y uniforme, con volumen suave y reflejos de Link. | `own_bed=true`; el dibujo romboidal del control queda oculto dentro. Ribete oscuro grueso, redondeado y continuo. | Fuerte candidato a piscina profunda o recipiente interior; posible referencia exterior profunda, siempre como candidato. |
| `kTemple` | Azul claro violáceo, luminoso y translúcido. | `own_bed=false`; el pavimento romboidal sigue visible a través del agua. Contorno irregular y suavemente ondulado. | Mejor candidato visual para agua somera de mazmorra, piscina clara o canal de templo. |
| `kSewer` | Azul violáceo medio, algo más frío y oscuro que `kTemple`. | Sin lecho propio; la piedra ondulada y la iluminación cálida inferior siguen presentes. Orilla irregular, a veces poco marcada. | Candidato a canal o cámara inundada de alcantarilla; conserva bien el pavimento original. |
| `kPrison` | Azul medio translúcido sobre un suelo cálido; el contraste de color es fuerte. | Sin lecho propio; adoquines y luz ámbar se reconocen bajo el agua. Borde azul oscuro irregular. | Buen candidato a lámina poco profunda sobre pavimento o celda inundada; no para agua azul opaca. |
| `kMoat` | Azul real profundo y saturado, el más oscuro de los azules opacos. | `own_bed=true`; oculta por completo el prado dentro del contorno, mientras éste permanece fuera. Ribete verde oscuro fino y definido. | Candidato visual principal a lago exterior, foso o agua profunda; falta probar `kRiver` correcto y contexto exterior real. |
| `kLair` | Azul violáceo oscuro y translúcido. | Sin lecho propio; adoquines morados y luz cálida al fondo siguen visibles. Contorno oscuro irregular. | Candidato a piscina de cámara oscura o agua poco profunda de guarida. |

Las seis muestran continuidad interior, variación de profundidad/color y reflejos que antes no podían evaluarse. Las
superficies opacas de `kPool`/`kMoat` ocultan el pavimento; las cuatro restantes permiten verlo. La diferencia coincide
con `has_bed` y con la composición descrita en 3.3. Las instantáneas demuestran el aspecto en luz neutra; no miden por
sí solas velocidad de animación, comportamiento con oleaje, cambios de cámara, noche, luces móviles ni integración
en una habitación jugable completa.

`kRiver` exterior no se incluyó en esta campaña de seis y sus capturas anteriores quedan invalidadas. Sigue siendo
candidato pendiente de una prueba con los GID corregidos. `kMoat` es ahora una alternativa visual fuerte para agua
exterior profunda, pero no se convierte en equivalencia por parecerse al azul de ALttP.

### Límites y estado

- `visual_verified=false` y `gameplay_verified=false` para todos. Se ha superado la validación técnica de que el
  render nativo recibe y pinta agua real; falta el conjunto de evidencia requerido para promocionar una receta.
- `0x08` sigue siendo `deep_water/swim_only` y `0x09`, `shallow_water/walkable`. No se implementó nado ni se cambió
  la transitabilidad. Los estilos se proponen desde su aspecto, no desde su colisión inexistente.
- Siguen pendientes las uniones y combinaciones exteriores con los GID corregidos, `kRiver`, contextos de cámara y
  luz, animación observada y la adaptación jugable posterior.

## Fase 3.5: geometrías irregulares, ríos y orillas

La campaña se preparó entera en una sola edición GML y se compiló una vez de forma incremental. No se tocaron motor,
shaders, simulación, recetas de suelo/path, IR ni reglas de aceptación de agua. Se usó el generador de agua ya
corregido de 3.4, proceso nuevo por escenario, semilla 6, 1280 × 960, `--strict`, `--kinds` y luz neutra.

### Configuración

- **Matriz de formas:** las veinte geometrías se ejecutaron en `kTemple`, piso 9 interior, bloque nativo
  `(44,52)`. El agua es translúcida y deja ver el pavimento, lo que permite juzgar interior, huecos, uniones y
  solapes. `water-geom-rect-temple` es el rectángulo de 16 × 14 de la campaña anterior.
- **Comparación de estilos:** `kPool`, `kTemple`, `kSewer` y `kLair` se ejecutaron sobre el lago `irregular`
  con el mismo bloque `(44,16)` en los cuatro casos. El tono de sala y el suelo circundante siguen cambiando con el
  piso; “mismo bloque” no significa iluminación idéntica. Es una comparación controlada del líquido, no una igualdad
  absoluta del entorno.
- **Casos concretos:** `kMoat` usó `islands` sobre su bloque de prado `(94,86)`, y `kPrison` usó `inlets` sobre
  `(44,16)`.
- **Link:** en `linked` y `puddles` su figura tapaba parte de la composición. Se repitieron dos corridas con
  `ZELDA_LAB_WATER_FROM=left`, que lo coloca en el lago izquierdo o fuera de las charcas. Ambas versiones se conservan
  en `build/water-3.5-*`.

Todas las corridas terminaron con código 0. Los másters locales son `build/geom-3.5-lakes.png`,
`geom-3.5-rivers.png`, sus dos variantes `-kinds.png` y `geom-3.5-compare.png`. Cada carpeta individual contiene
`shots/shot_320.png` y `shots/kinds_320.png`.

### Matriz de geometrías en kTemple

| Geometría | Interior y continuidad observados | Lectura y aplicación candidata |
|---|---|---|
| `rect` | Rectángulo continuo; esquinas y lados suavizados por el agua. | Lago rectangular; los lados se leen algo enmarcados frente a formas orgánicas. |
| `square` | Cuadrado continuo, sin huecos. | Piscina o lago cuadrado. |
| `irregular` | Unión de lóbulos, silueta continua y suavemente sinuosa. | **Fuerte candidato a lago exterior.** La orilla irregular se integra mejor que el rectángulo. |
| `tips` | Salientes superior, derecho, izquierdo e inferior conectados al cuerpo. | Bahías con penínsulas; los estrechamientos revelan hombros algo angulosos, pero no se rompen. |
| `inlets` | Cuatro entrantes secos; bahías y cabos unidos sin huecos. | **Buen candidato a orillas naturales**, ensenadas y lagos con recortes. |
| `islands` | Dos islas interiores quedan fuera de la máscara líquida; el agua las rodea por completo. En `kTemple` se ve el pavimento seco de ambas. | **Candidato a islas.** La rejilla de 8 px produce contornos de isla escalonados; pueden suavizarse con formas mayores. |
| `corners` | Tres rectángulos solapados forman una escalera continua con múltiples esquinas cóncavas y convexas. | Masas escalonadas y costas quebradas; es fiel a la máscara escalonada, no una curva libre. |
| `puddles` | Cuatro componentes independientes, todos `liquid`: 3 × 3, elipse pequeña, 2 × 2 y 1 × 1. La ovalada y la de 3 × 3 se leen como charcas; las menores quedan como motas. | Charcas grandes: sí. 1–2 celdas: técnicamente agua, visualmente insuficientes como charco. |
| `separate` | Dos lagos sin conexión; ninguna celda líquida entre ambos. | Dos cuerpos independientes. |
| `linked` | **NO CONTINUO.** El conector horizontal de dos celdas no forma un istmo: `--kinds` muestra los dos lagos más tres gotas azules aisladas en el centro. | Conector de dos celdas no soportado como unión de balsas. No se aproxima con relleno. |
| `river-h` | Banda horizontal continua de cuatro celdas, con riberas onduladas y extremos suavizados. | **Río horizontal viable.** |
| `river-v` | Banda vertical continua de cuatro celdas, misma calidad de orilla. | **Río vertical viable.** |
| `river-diag` | Diagonal continua sin huecos, pero con pellizcos, cambios de grosor y escalones festoneados. | El motor la permite; **no** produce aún una diagonal tan regular y suave como las rectas. |
| `canal-narrow` | **NO CONTINUO.** Un canal de una celda se convierte en una línea brillante de pavimento con pequeños tramos azules separados en `--kinds`. | No usar como canal de una celda. Es una limitación real de la combinación de doce casos. |
| `canal-wide` | Franja de seis celdas continua, con orillas festoneadas suaves. | **Canal ancho viable.** |
| `curve` | Codo de cuatro celdas: tramo horizontal y vertical unidos; esquinas interior/exterior redondeadas. | **Curva de río viable.** |
| `fork` | T de cuatro celdas: brazo horizontal y ramal vertical enlazados sin corte. | **Bifurcación en T viable.** |
| `confluence` | Dos brazos de tres celdas entran en un tronco vertical y salen por un canal horizontal; la unión es continua. | **Confluencia viable**, aunque de contorno geométrico y anguloso. |
| `terminations` | Cápsula horizontal con extremos redondeados continuos. | **Terminaciones redondeadas viables.** |
| `width-change` | Gran balsa que pasa a un canal de tres celdas. No hay hueco; los hombros del estrechamiento quedan bruscos y facetados. | Cambio de anchura viable; la transición visual puede requerir formas más graduales. |

La matriz ejecutada confirma **18 formas continuas** y dos roturas topológicas. “Continuo” describe la cobertura del
líquido en el encuadre; no promociona la silueta a resultado artístico ideal. Los casos estrechos enseñan el límite:
el algoritmo nativo de bordes resuelve franjas suficientemente anchas, pero una máscara de una celda y un puente de
dos celdas entre cuerpos producen piezas que no cubren el recorrido.

### Diagnóstico de las roturas

`canal-narrow` y `linked` no fallan por los GID: todos sus tiles escritos son líquidos válidos. Fallan al pasar la
máscara por las reglas de los doce bordes: las celdas interiores de una franja demasiado estrecha satisfacen casos de
esquina o ribete que pertenecen a piezas de agua discontinuas; el `shader` sólo puede construir sobre la cobertura
resultante. `--kinds` lo hace visible porque las muestras líquidas del canal estrecho son sólo 742 frente a 5.928–17.702
de las formas anchas conectadas. En `linked`, las dos balsas siguen siendo dos componentes líquidos y el supuesto
conector se reduce a tres lóbulos separados. Ampliar el ancho del conector es una hipótesis para otra iteración; no se
afirma que dos celdas representen a todas las uniones posibles.

### Qué dicen `--kinds` y los controles

- Las veinte máscaras se clasificaron como `liquid` donde el render dibujó agua. No hubo `plant` dentro de ninguna
  forma sobre `kTemple`.
- En la comparación compartida, `kSewer` conservó 45 muestras `plant`, todas fuera del agua como ya ocurría en su
  control. Los otros tres estilos compartidos dieron cero.
- `geom-islands-moat` dio 3.207 muestras `plant`, repartidas entre el prado exterior y las dos islas secas. El
  rectángulo azul de `--kinds` tiene dos huecos marrones en su interior; no hay planta clasificada sobre líquido.
- Las cubetas de muestreo cada 4 píxeles son orientativas y dependen del tamaño del objeto y de la oclusión de Link;
  no se usan como porcentaje de calidad. La continuidad se comprobó además en la imagen `kinds` completa y a tamaño real.

### Comparación de estilos sobre la misma geometría

| Estilo y configuración | Lago irregular observado | Valoración visual |
|---|---|---|
| `kPool`, `(44,16)` compartido | Azul periwinkle casi opaco, volumen suave y ribete gris oscuro continuo; oculta el pavimento interior. | Mejor para piscina profunda o balsa de agua profunda. El contorno es limpio y redondeado, pero grueso. |
| `kTemple`, `(44,16)` compartido | Azul vivo translúcido; el suelo se ve a través y la orilla ondulada sigue con fidelidad los lóbulos. | **El más natural para agua somera, lagos claros y bahías.** |
| `kSewer`, `(44,16)` compartido | Azul más apagado y grisáceo, algo más transparente; fuera, el pavimento ondulado ya era oscuro. | Bueno para canal inundado de mazmorra; el agua pierde protagonismo frente al suelo. |
| `kLair`, `(44,16)` compartido | Azul violáceo oscuro y tenue; el contraste con el pavimento morado es bajo. | Adecuado a cámaras oscuras; débil como agua principal iluminada. |
| `kMoat`, `islands`, `(94,86)` nativo | Azul real intenso y opaco; el prado forma dos islas verdes secas bien visibles y continúa por todo el exterior. | **Fuerte candidato exterior a lago con islas o foso.** El azul es más profundo que `kPool`; el entorno verde permanece legítimamente fuera. |
| `kPrison`, `inlets`, `(44,16)` nativo | Azul translúcido sobre adoquín cálido; los cuatro entrantes secos se leen con claridad y el agua refleja la luz inferior. | Buen candidato a ensenadas poco profundas o cámara inundada; el contraste cálido/frío es intencionado y atractivo. |

Los contornos oscuros observados en 3.4 son comportamiento nativo de esta composición. No son ya el ribete falso de
3.2: en `kTemple` proceden de la máscara suavizada, el ribete/bank del shader, la atenuación de borde y la humedad del
suelo. En una máscara rectangular se perciben como marco; en `irregular`, `inlets` e `islands` siguen la forma y se
integran mejor. Los estilos opacos `kPool`/`kMoat` muestran un halo y un ribete más gruesos, propios de su lecho. Los
escalones de islas, diagonales y salientes proceden de la resolución de celda de 8 píxeles y no se ocultan.

### Candidatos para Zelda y límites

| Aplicación | Geometrías y estilo visual candidato | Estado |
|---|---|---|
| Lagos exteriores | `irregular`, `inlets`, `tips`; `kMoat` para masa azul profunda o `kTemple` para agua clara | Candidato visual; falta integración exterior y `kRiver` corregido |
| Ríos y corrientes | `river-h/v`, `curve`, `terminations`; `kTemple` o `kSewer` | Candidato visual para tramos anchos 3–6 |
| Charcas | Formas desde aproximadamente 3 × 3; `kTemple` | Parcial: 1–2 celdas no tienen lectura útil |
| Islas | `islands` con `kTemple` para agua clara o `kMoat` para agua opaca | Candidato visual; contornos escalonados a esta resolución |
| Puentes y pasos estrechos | Sólo pasos de agua exterior de al menos 3 celdas de ancho; falta probar el puente como objeto | Parcial; no se infiere soporte de puentes |
| Piscinas interiores | `kPool`, `kTemple`, `kPrison`, `kLair` | Buenos candidatos por carácter/depósito, sin equivalencia |
| Fosos | `kMoat`, `kPool` | Candidato visual opaco; sin colisión ni progresión |

En la campaña 3.5, ninguno de los veinte casos cambió por sí solo a `visual_verified=true` ni a
`gameplay_verified=true`. Faltan movimiento observado, contexto exterior real, variedad de luz/cámara, transiciones
hacia caminos y suelo exterior, reglas completas para uniones estrechas y la adaptación de acceso/progresión.

## Fase 3.6: traductor de agua Zelda IR → DoIB

La primera receta de traducción está implementada en Python y no requirió compilar GML, motor ni shaders. El
contrato del adaptador sube a `zlab-ir-to-doib/1.7`; la receta se versiona aparte como
`zlab-water-recipes/1.0`. El catálogo general continúa en `zlab-terrain-catalog/1.3` y el atributo `0x08` sigue
`PARCIAL`: sólo una combinación cerrada tiene receta visual, no toda la familia de agua.

### Receta, selección y forma

La receta habilitada es `temple.water-lower.blue-rectangular-basin.v1`. Acepta una ventana IR cuya totalidad sea
`deep_water` con `visual_material=water`, cuyas dimensiones formen un rectángulo alineado a celdas de 8 píxeles y
con al menos tres columnas y tres filas. Un cuadrado cumple la misma condición y se registra como geometría
`square`; el resto se registra como `rectangular_basin`. La ventana completa constituye una única lámina continua.
La ventana debe contener la balsa entera y `Water_Lower` debe estar seco fuera de ella cuando actúe la detección
nativa de bordes; el plan no pretende recortar un rectángulo dentro de otro cuerpo de agua.

El estilo no se deduce del atributo `0x08`. `kTemple` es una decisión de destino y el runtime debe seleccionarlo con
`Level::Index=9` y una sala interior no `Village` (`TemplateClass=0`, `TemplateSubClass=0` en el laboratorio). El
plan declara esas condiciones en `recipes[receta].selection` y `equivalence.water_styles.kTemple` sigue siendo un
candidato general sin equivalencia completa. El adaptador no modifica el nivel ni pretende que escribir un piso o
unos tiles baste para elegir el líquido.

### Dos capas y reglas nativas

La traducción escribe las dos capas por separado y conserva exactamente la posición local de cada celda:

| Capa | Papel | Contenido | GID |
|---|---|---|---|
| `TMID_Floor_Lower` | Sustrato de pavimento visible | Bloque nativo `(44,52)`, 2 × 2, con fase `(local.x/8 mod 2, local.y/8 mod 2)` | `8156 8157 / 8312 8313` |
| `TMID_Water_Lower` | Superficie líquida | Interior `Liquid::kBlue` `(86..87,0..1)`, columna relativa a la balsa y fila de la sala nativa | `86 87 / 242 243` |
| `TMID_Water_Lower` | Doce bordes de `Dungeon_Draw_Water_Borders` | Tabla cerrada de ocho lados/esquinas convexas y cuatro esquinas interiores | `398 400 399 556 401 554 557 555` y `402 403 558 559` |

Una balsa rectangular sólo alcanza los ocho casos exteriores. Los cuatro GID de esquina interior permanecen en la
tabla porque forman parte de la regla nativa de doce casos y están cubiertos por pruebas unitarias; su emisión no
está habilitada para geometrías cóncavas. La correspondencia de los doce casos se contrasta con el catálogo y con
`__Dungeon_Draw_Water.gml`; no se infiere por color.

`kTemple` tiene `own_bed=false`: esta capa inferior es el pavimento nativo que el agua translúcida deja ver, no un
lecho procedural propio del líquido. La separación de capas de la receta conserva esa composición; no se atribuye a
`kTemple` el lecho de `kPool` o `kMoat`.

El relleno interior necesita dos paridades distintas. La columna es la posición relativa dentro del rectángulo, como
`_x mod 2` en `Dungeon_Draw_Water`. La fila es `((room.origin.y + local.y) / 8) mod 2`; el destino fijado por el plan
empieza en `y=512`, fase par, de modo que el origen mundial de la pantalla de Triforge no altera el mosaico. El lecho
sí conserva la fase local de la IR que usan las recetas de suelo existentes. Las pruebas usan un origen mundial de
fila impar y una columna de balsa impar para distinguir ambos casos.

Los GID de agua se mantienen dentro de las columnas 86–91 y filas 0–3, que `Sheet::liquid` clasifica como
`Liquid::kBlue` y `Sheet::is_film` reconoce en las filas 2–3. El lecho `(44,52)` queda fuera del rectángulo
`{84, 86, 17, 8}` que `Sheet::matter` marca como `Matter::kGrass`; por eso `MeadowBuilder` no añade vegetación. La
receta no emite una capa de plantas, `native_instances=[]` ni `native_colliders=[]`. Esta ausencia está respaldada
por las capturas limpias 3.4/3.5 con `--kinds`, sin `plant` dentro de `kTemple`.

### Contrato del plan y rechazos

Un plan válido tiene `status=ready`, `mapped_water_cells` igual al número de celdas de agua, dos mapas con una
escritura por celda y `water_translation` con receta, estilo, geometría, dimensiones y número de celdas. La receta
figura en `equivalence.visual_verified` y en `recipes`; nunca figura en `equivalence.gameplay_verified`. La lista de
estilos mantiene `visual_verified=false` en el nivel general y añade `verified_visual_recipes` sólo a `kTemple`.
`water_matrix[0x08]` sigue teniendo `visual_verified=false` como semántica completa y enlaza la receta concreta.

| Entrada | Resultado | Motivo |
|---|---|---|
| Ventana 100 % `0x08`, rectangular o cuadrada, dimensiones ≥ 3 × 3, destino `kTemple` | `ready` | Traduce lecho y agua con la receta anterior |
| Cualquier estilo de destino distinto de `kTemple` | `blocked`; `IDENTIFICADO` o el estado general de `kRiver` | No se sustituye por `kTemple`; los siete estilos se evalúan por separado |
| Ventana mixta, con piso seco, forma irregular o hueco interior | `blocked`; `PARCIAL` | La receta sólo cubre una ventana completa; hacen falta sustrato y transición |
| Una o dos celdas en cualquiera de los dos ejes | `blocked`; `INCOMPATIBLE` | El mínimo es 3 × 3; no se dibuja una balsa o un canal que el nativo fragmenta |
| Sólo `0x09` | `blocked`; `PARCIAL` | Agua somera caminable distinta; no existe receta que conserve su semántica |

Todo rechazo conserva `native_maps={}`, `native_instances=[]`, `native_colliders=[]` y
`water_translation.recipe=null`. La CLI ofrece `--water-style` con los siete candidatos y sólo aplica la receta
cuando se pide `kTemple`; los demás se diagnostican. No hay aproximaciones silenciosas ni mapas parciales.

### Pruebas y límites

La batería estándar pasa con **50 pruebas**: las 38 anteriores siguen activas y se añaden 12 en
`test_water_adapter.py`. Las nuevas comprueban rectángulo 4 × 3 y cuadrado 3 × 3, las dos capas, GID y coordenadas,
los ocho bordes que usa un rectángulo, los doce predicados nativos, las paridades de lecho y agua, los seis estilos
rechazados, ventanas mixtas, dimensiones 1 y 2, `0x09`, acceso `swim_only`, clasificación azul, lecho fuera de
`Matter::kGrass`, ausencia de instancias o colliders, reproducibilidad y la opción de CLI. También se ejecutan las
pruebas de contrato, catálogo, procedencia y todas las recetas de tierra, césped y caminos de la fase anterior.

La receta visual se apoya en las capturas reales de `beyond.exe` 3.4/3.5 del mismo bloque nativo, los mismos GID y
las mismas reglas de borde y paridad; no se declara equivalencia por una semejanza de color. En esta fase no se
volvió a cargar un plan generado por el adaptador dentro de `beyond.exe`: el plan no es todavía un importador de sala
completo. Tampoco están habilitados otros estilos, `kRiver` exterior, formas irregulares, islas, ríos, curvas o
confluencias aunque se hayan observado continuas en el laboratorio.

`gameplay_verified=false` sigue siendo deliberado. No se añadió nado, objeto de acceso, colisión, `oWall` ni
transición. La IR conserva `collision=swim_only`, `water_access.requirement=swimming_ability`,
`without=blocked`, `with=swim_only` y `progression_gated=true`; el plan no modifica esas celdas ni las presenta como
terreno transitable. La fase 3.6 entrega la primera traducción automática de una combinación visual verificada, no
cierra la investigación completa del agua ni su adaptación jugable.
