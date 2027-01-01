# Zelda IR y adaptador de entrada a DoIB

Esta carpeta contiene el contrato mínimo para pasar una región de Triforge a DoIB sin introducir un renderizador
paralelo. No depende de DoIB para leer o validar Zelda IR y no contiene datos de la ROM.

## Límites de esta primera implementación

El extractor y el IR están implementados y probados. El adaptador está implementado como **dry-run con rechazo
explícito**: todavía no existe ninguna receta nativa verificada para los atributos de la ventana real. Por eso no
escribe `TMID_*`, no crea instancias y no llega a `RoomBuilder`. Esto cumple la condición de parada: no convierte
un atributo desconocido en suelo genérico ni inventa GID.

## Ejecutar

Desde la raíz de `Dungeons-of-Infinity-ZeldaLab`:

```sh
python -B tools/zeldalab_ir/triforge_extractor.py PROBE.json salida.ir.json --at 384 272 --size 96 96
python -B tools/zeldalab_ir/doib_adapter.py salida.ir.json --plan plan.json
python -B -m unittest discover -s tools/zeldalab_ir -p "test_*.py"
```

El segundo comando devuelve código 3 mientras el plan esté bloqueado. `PROBE.json` es la extracción local de
Triforge descrita en `docs/research/DOIB-RENDERIZADOR-NATIVO-INFORME.md`; no se guarda en este repositorio.

## Formato `zlab-ir/1.0`

El documento es JSON canónico. `source_screen` identifica la autoridad y el origen; `window` sitúa el recorte en
coordenadas locales; `cells` enumera cada celda de 8 × 8 píxeles en orden de fila. Cada celda contiene posición
local y global, tamaño, atributo hexadecimal, semántica, colisión, dirección si procede y `visual_material`.

Una celda no contiene GID, nombre de mapa, instancia ni objeto de DoIB. `validate` rechaza versiones extrañas,
dimensiones incoherentes, celdas duplicadas o fuera de ventana, desalineación, coordenadas globales incorrectas,
cambios de semántica y cualquier campo `gid`.

El atributo original y la interpretación visual son datos distintos. `0x00` y `0x48` son piso transitable, pero
el atributo no dice si el dibujo es césped o camino de tierra; por eso su `visual_material` es `null`. El agua
profunda `0x08` sí conserva el material semántico `water`.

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

`doib_adapter.py` mantiene `RECIPES`, que en esta fase está vacío. Un plan bloqueado enumera cada semántica
rechazada, cuántas celdas afecta, ejemplos con atributo y posición y el motivo concreto. Tampoco emite mapas,
instancias ni colliders parciales.

Una receta solo podrá entrar cuando documente y pruebe: identificador estable de receta, GID/tiles nativos
exactos, familia de material que reconoce `RoomBuilder`, objeto o tile que produce la colisión nativa, orientación,
y una captura o prueba que demuestre la correspondencia. Hasta entonces, añadir una receta sería inventar una
correspondencia.

## Pruebas

`test_contract.py` usa únicamente la biblioteca estándar y datos sintéticos; no copia la rejilla original al repo.
Comprueba coordenadas, dimensiones, los veinticuatro códigos clasificados, bits direccionales, colisiones, rechazo de
atributos no soportados, imposibilidad de introducir GID, reproducibilidad y que el plan bloqueado no emita nada.
