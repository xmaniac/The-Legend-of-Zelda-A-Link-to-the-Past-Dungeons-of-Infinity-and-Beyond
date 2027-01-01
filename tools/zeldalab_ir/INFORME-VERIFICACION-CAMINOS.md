# Verificación de las familias nativas de caminos

Este informe cierra la investigación de las familias `(35..39,76..80)` y `(88..92,76..80)` del 1 de enero de
2027. Todas las capturas se tomaron con el ejecutable real `beyond.exe`, sala nueva activada por
`ZELDA_LAB_CLEAN_ROOM`, `--hidden --fast --every-picture --strict`, semilla 6 y pantalla 1280 × 960. Cada
ejecución terminó con código 0. Las capturas están en `build/clean-lab-*` y no se versionan.

Los nombres de estado del adaptador significan: `VERIFICADA` = VERIFIED, `IDENTIFICADA` = IDENTIFIED,
`PARCIAL` = PARTIAL, `DESCONOCIDA` = UNKNOWN e `INCOMPATIBLE` = INCOMPATIBLE.

## Cómo leer las coordenadas y los GID

Las coordenadas de pieza son columnas y filas de la hoja nativa de DoIB. `GID = 156 × fila + columna`. Las
coordenadas de composición son celdas de 8 × 8 px relativas al origen de la sala limpia. La composición escribe
primero un sustrato en `TMID_Floor_Lower` y después, en cada celda del camino, una pieza en
`TMID_Water_Lower`. Ninguna prueba añade colliders: el camino es transitable y el sustrato conserva la colisión
nativa de suelo.

## Matrices comprobadas

| Identificador de captura | Coordenadas de composición | Piezas |
|---|---|---|
| `main-earth` | sala completa 512 × 512 | sólo tierra `(44,34)` en `Floor_Lower`; cero piezas de camino |
| `atlas35`, `atlas88` | 25 celdas aisladas con paso 40 px desde `(64,64)` | todos los GID de cada rectángulo 5 × 5; inspección, no receta |
| `edges35`, `edges88` | 12 celdas con paso `(64,48)` desde `(48,48)` | las doce aristas aisladas de cada familia; inspección de orientación |
| `corrected-path-l-earth35` | vertical `x=16..20, y=9..23`; horizontal `x=16..41, y=19..23` | familia 35 sobre tierra |
| `corrected-path-l88` | la misma L | familia 88 sobre césped |
| `final-path-cross-earth35` | horizontal `x=16..45, y=18..22`; vertical `x=26..30, y=10..30` | familia 35 sobre tierra |
| `final-path-cross88` | la misma cruz | familia 88 sobre césped |
| `lab-path-cap3-earth35` | columnas `25..27`, filas `10..25` | familia 35 sobre tierra |
| `lab-path-cap3-88` | las mismas 3 columnas | familia 88 sobre césped |
| `lab-path-cap2-earth35` | columnas `26..27`, filas `10..25` | familia 35 sobre tierra |
| `lab-path-cap2-88` | las mismas 2 columnas | familia 88 sobre césped |
| `lab-path-diag-earth35` | para `t=0..11`, filas `10+t`, columnas `20+t..22+t` | familia 35 sobre tierra |
| `lab-path-diag88` | la misma diagonal | familia 88 sobre césped |
| `lab-path-single-35` | columna 26, filas `10..25` | sólo rellenos interiores sobre césped |
| `lab-path-single-earth35` | la misma columna | sólo rellenos interiores sobre tierra |
| `corrected-path-l35`, `lab-path-cap3-35` | L o carril de la tabla anterior | familia 35 sobre césped: combinación cruzada |
| `corrected-path-l-earth88` | la misma L | familia 88 sobre tierra: combinación incompatible |

## Matriz de piezas

| Tipo | Familia 35 | Familia 88 | Vector hacia el camino |
|---|---|---|---|
| Recta superior / inferior | `(37,76)` / `(37,80)` | `(90,76)` / `(90,80)` | S / N |
| Recta izquierda / derecha | `(35,78)` / `(39,78)` | `(88,78)` / `(92,78)` | E / O |
| Esquina `Edge1` NO / NE / SO / SE | `(36,77)` `(38,77)` `(36,79)` `(38,79)` | `(89,77)` `(91,77)` `(89,79)` `(91,79)` | NO, NE, SE, SO |
| Hombro `Edge2` superior izquierdo / derecho | `(36,76)` / `(38,76)` | `(89,76)` / `(91,76)` | SSE / SSO |
| Hombro `Edge2` inferior izquierdo / derecho | `(36,80)` / `(38,80)` | `(89,80)` / `(91,80)` | NNE / NNO |
| Rellenos interiores | `(37,78)` `(37,77)` `(36,78)` `(38,78)` `(37,79)` `(35,76)` `(39,76)` `(35,77)` `(39,77)` | los mismos | centro del camino |

La tabla está codificada en `growth.cpp::kEdges`: cada pieza declara una línea de corte y `path_x/path_y`. Es la
fuente que demuestra que `Edge1` son esquinas y `Edge2` hombros casi verticales. Las primeras capturas que usaban
`Edge2` como esquina quedaron invalidadas y fueron sustituidas por las de `corrected-*`.

## Resultados

| Caso | Evidencia real | Resultado | Estado |
|---|---|---|---|
| Rectángulo, rectas, L y cruz, familia 35 / tierra | `corrected-path-l-earth35`, `final-path-cross-earth35` | Superficie continua, bordes y luces nativos, sin huecos en las uniones | **VERIFICADA** |
| Rectángulo, rectas, L y cruz, familia 88 / césped | `corrected-path-l88`, `final-path-cross88` | Superficie continua; festón nativo de césped en las aristas | **VERIFICADA** |
| Extremo ancho 3, familia 35 / tierra | `lab-path-cap3-earth35` | Cinta continua, extremos redondeados y piedras procedurales | **VERIFICADA** |
| Extremo ancho 3, familia 88 / césped | `lab-path-cap3-88` | Cinta continua con hombros `Edge2` y borde de hierba | **VERIFICADA** |
| Extremo ancho 2, familia 35 / tierra | `lab-path-cap2-earth35` | Cinta estrecha continua con ambos extremos redondeados | **VERIFICADA** |
| Extremo ancho 2, familia 88 / césped | `lab-path-cap2-88` | El centro queda verde entre manchas de tierra periódicas | **INCOMPATIBLE** con esa silueta |
| Diagonal ancha 3, familia 35 / tierra | `lab-path-diag-earth35` | Cinta diagonal continua y suave, con piedras y hierba nativas | **VERIFICADA** |
| Diagonal ancha 3, familia 88 / césped | `lab-path-diag88` | Escalones y dientes visibles; no es una curva suave | **INCOMPATIBLE** como curva suave |
| Cinta recta de una celda | `lab-path-single-35`, `lab-path-single-earth35` | Cinta recta continua; extremos cuadrados y sin borde orgánico | **VERIFICADA** como receta interior |
| Giro de cinta de una celda | No existe pieza interior que gire; el adaptador la rechaza | No verificada y no aproximada con una esquina de dos materiales | **PARCIAL** |
| Familia 35 / césped | `corrected-path-l35`, `lab-path-cap3-35` | Se dibuja, pero `growth_of` la clasifica como arista de suelo y el generador nativo la reserva para tierra | **PARCIAL**, no habilitada |
| Familia 88 / tierra | `corrected-path-l-earth88` | Franja verde dentada sobre la tierra, procedente del arte de césped de la propia pieza | **INCOMPATIBLE**; usar familia 35 |
| Mezcla de sustratos junto a una arista | No existe una captura controlada de todos los pares | El adaptador exige sustrato continuo y margen de una celda | **PARCIAL**, bloqueada |

## Integración automática

`doib_adapter.py` 1.5 acepta `path_on_earth` (35 sobre tierra) y `path_start_on_grass` (88 sobre césped). Elige
interior, rectas, `Edge1` o hombros `Edge2` según la vecindad. Reconoce los extremos terminales de ancho 2 y 3,
las esquinas de rectángulos, L, cruces y ramas, y la diagonal de ancho 3. `path_ribbon_on_grass` y
`path_ribbon_on_earth` usan sólo rellenos interiores y exigen un componente recto de al menos dos celdas.

`path_on_grass` se rechaza como `PARCIAL` y `path_start_on_earth` como `INCOMPATIBLE`. También se rechazan la
diagonal 88, el extremo 88 de ancho 2, una cinta interior doblada, una pieza aislada, los lados opuestos y toda
celda sin margen o sustrato completo. Cualquier rechazo deja `native_maps` vacío: no hay salida parcial.

Las 32 pruebas automáticas usan exclusivamente IR sintéticos. Cubren sustrato, interior, rectas, esquinas, L,
cruces, extremos de ancho 2 y 3, diagonal, cintas interiores, combinaciones incorrectas y rechazo íntegro.
