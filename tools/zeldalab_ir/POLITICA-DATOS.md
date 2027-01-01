# Política de procedencia del conversor Zelda

Esta política es obligatoria para todo cambio en `tools/zeldalab_ir`, el laboratorio Zelda y cualquier
conversor que llegue a distribuirse. Un cambio que la incumpla no se publica aunque pase las pruebas.

## Regla de distribución

El proyecto no distribuye A Link to the Past, una copia transformada de sus datos ni un producto que pueda
sustituir la posesión de la ROM. El usuario final aporta su propia ROM legal y ejecuta las herramientas en su
equipo. El repositorio contiene el programa propio, no la entrada ni su contenido.

## Puede estar versionado

- Código original bajo la licencia del proyecto y documentación que explique su funcionamiento.
- Código de terceros sólo cuando su licencia permita redistribuirlo y se conserven sus avisos. La procedencia y
  la licencia se revisan antes de copiar una línea de Triforge, snesrev u otro proyecto afín. Se prefiere consumir
  su API o formato en tiempo de ejecución antes que duplicar lectura de ROM o extracción de recursos.
- Esquemas, contratos, pruebas con datos sintéticos y coordenadas o GID nativos de DoIB, que pertenecen al arte y
  al motor de este proyecto.
- Metadatos agregados de investigación: recuentos, intervalos de coordenadas, clasificación semántica y
  descripciones de contexto. No permiten reconstruir la ROM ni sustituyen sus recursos.

## Nunca puede estar versionado

- Una ROM o copia parcial de A Link to the Past, en cualquier formato o compresión.
- Volcados de memoria, registros de emulador, estados, parches que incorporen bytes originales o tablas extraídas.
- Mapas, Map16, matrices de atributos, tiles, sprites, paletas, música, sonidos, textos u otros assets originales,
  aunque estén recodificados, embellecidos o parcialmente modificados.
- La sonda de Triforge, un Zelda IR, un plan de adaptación, una sala convertida o una captura obtenidos al procesar
  datos reales de la ROM.
- Capturas del original o del render de Triforge que contengan pixeles del juego. Las capturas del laboratorio
  nativo de DoIB se guardan en `build/` o fuera del repositorio y tampoco se versionan como evidencia de receta.
- Claves, URLs firmadas o credenciales para conseguir recursos protegidos.

Los archivos bajo `build/` están ignorados por Git. Que algo esté ignorado no lo convierte en evidencia válida
para un commit: antes de publicar se mira el diff preparado.

## Flujo de ejecución previsto

1. El usuario indica la ruta local de su ROM.
2. Triforge, snesrev o el lector compatible acordado la interpreta en el equipo del usuario y mantiene cualquier
   recurso extraído en un directorio de datos del usuario fuera del checkout.
3. El extractor entrega el Zelda IR por memoria o por un archivo local externo al repositorio.
4. El adaptador transforma ese IR en un plan de piezas nativas de DoIB; también permanece local.
5. DoIB renderiza el resultado. El repositorio sólo recibe correcciones generales, recetas verificadas con
   materiales propios y pruebas sintéticas que reproduzcan el defecto.

`triforge_extractor.py` recibe una sonda como argumento y no contiene ni incluye una. Sus pruebas construyen
matrices sintéticas. Los GID del catálogo apuntan a la hoja nativa de DoIB y no se obtienen de la ROM de ALttP.

## Comprobación antes de cada commit

- `git diff --cached --name-only` no enumera ROM, volcados, imágenes de origen, sondas, IR ni planes reales.
- Ninguna prueba necesita una ROM para ejecutarse.
- Un ejemplo nuevo usa datos sintéticos o coordenadas de DoIB; nunca una pantalla convertida real.
- Si una herramienta externa necesita un recurso protegido, el repositorio guarda sólo el código de integración,
  nunca el recurso ni su salida.

Las dudas sobre licencia o procedencia se resuelven antes de fusionar. No existe una excepción implícita por
pasar pruebas o por ser útil para depurar.
