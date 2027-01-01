# Verificación de agua y orillas en el laboratorio nativo

Este informe registra la investigación de la fase 3 sobre `beyond.exe` y el código nativo. La conclusión no es un
cierre completo: la familia y su máscara están identificadas y ejecutadas, pero la semejanza visual exterior y la
equivalencia jugable de `0x08` no están verificadas. El adaptador no convierte agua.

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
| `kPool` | azul, piso 6 interior y pisos sin caso propio | propio: imagen 1 | Piscina con lecho procedural oscuro; es candidata a piscina de interior, pendiente de captura controlada. |
| `kMoat` | azul, piso 0 | propio: imagen 1 | Foso oscuro del castillo; candidato a foso o canal, sin ensayo aislado de esta fase. |
| `kPrison` | azul, piso 3 | ninguno (`ground={}`) | El suelo inferior participa y el agua tiñe la superficie; candidato para prisión o zonas inundadas, sin equivalencia verificada. |
| `kSewer` | azul, piso 5 | ninguno | Alcantarilla coloreada por el líquido sobre el suelo; candidato a canal de alcantarillas, pendiente de prueba. |
| `kTemple` | azul, piso 9 | ninguno | Agua clara de templo que deja ver el suelo; candidato visual más cercano a una piscina que muestra el pavimento, no verificado aquí. |
| `kLair` | azul, piso 11 | ninguno | Agua de guarida sobre el suelo; candidato a piscina o canal, sin ensayo aislado. |

Todos son aspectos procedurales de la misma familia `Liquid::kBlue`; el motor calcula la silueta desde los GID,
la pinta con shaders dependientes de tiempo y luz y no crea colisionadores. `FreePools` sólo interviene en líquidos
libres o películas sin lecho propio: puede calcular un desnivel visual de hasta cuatro píxeles sobre el suelo, pero
ese dato es de render y no de movimiento. Los estilos con lecho propio no usan esa lámina libre. Que una variante
deje ver más o menos pavimento no la convierte en `0x08` o `0x09` de Zelda.

### Matriz de candidatos

| Semántica Zelda | Estilo DoIB candidato | Visual | Jugabilidad |
|---|---|---|---|
| Agua profunda exterior `0x08` | `kRiver` sobre tierra o césped | `PARCIAL`: la máscara se pinta, pero conserva lecho y vegetación y no logra aquí la superficie azul esperada; `visual_verified=false` | `swim_only` con progresión; DoIB permite atravesarla y no tiene estado equivalente: `gameplay_verified=false` |
| Agua somera `0x09` | ninguno verificado; `kTemple` o `kPool` sólo como hipótesis tras capturas de mazmorra | `NO VERIFICADO`; no se deduce del azul ni se copia el estilo exterior | Triforge la marca caminable con chapoteo; que DoIB permita cruzar tiles azules no demuestra esta semántica: `gameplay_verified=false` |
| Piscina interior | `kPool` para lecho propio; `kTemple` para suelo visible | `IDENTIFICADO`, sin captura controlada en esta ronda | Pendiente; el render no aporta colisión ni nado |
| Foso o canal | `kMoat`, `kPrison`, `kSewer`, `kLair` según piso | `IDENTIFICADO`, sin correspondencia uno a uno | Pendiente; los bordes de sala no son colisión del líquido |

## Fase 3.2: causa del aspecto exterior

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

Resultado de la ampliación sin nueva compilación:

- Se reutilizan las capturas exteriores ya obtenidas para lago rectangular, lago irregular, río/canal horizontal y
  vertical, curva, ramificación, canal estrecho y fondos de tierra y césped. Todas siguen siendo `PARCIAL`; no se
  promociona ninguna a `visual_verified`.
- `kPool`, `kMoat`, `kPrison`, `kSewer`, `kTemple`, `kLair` y `kRiver` quedan clasificados por código en la tabla
  anterior. Sólo `kRiver` tiene captura exterior controlada en esta ronda; los estilos de mazmorra no tienen aún una
  captura aislada y permanecen `IDENTIFICADO`, no verificados.
- `deep_water 0x08` sigue sin candidato visual ni jugable verificado. `shallow_water 0x09` sigue sin receta; no se
  deduce de un azul concreto. La IR 1.1 y el adaptador 1.6 conservan la diferencia y continúan bloqueando el plan.
- La ampliación no requiere cambios GML ni una nueva compilación pesada. Las 35 pruebas existentes más la nueva
  comprobación de la matriz de estilos pasan (36) sin modificarse las recetas de caminos, tierra o césped.

## Adaptador y límites

`doib_adapter.py` 1.6 y `terrain_catalog.py` 1.3 describen la familia como `PARCIAL`, con `visual_verified=false` y
`gameplay_verified=false`. Un plan con `0x08` queda bloqueado, conserva `water_access` en el ejemplo rechazado y
emite `native_maps={}`, `native_instances=[]` y `native_colliders=[]`. El bloqueo no se debe a que falte reconocer
el agua, sino a que todavía no existe una receta exterior visual y jugablemente equivalente.

La fase no se declara cerrada. Faltan una representación exterior azul sin vegetación heredada sobre la lámina,
reglas cerradas para todas las uniones y sustratos, precedencia con caminos y, en una fase posterior, la adaptación
de `swim_only`, del objeto o capacidad y de sus estados de progresión.
