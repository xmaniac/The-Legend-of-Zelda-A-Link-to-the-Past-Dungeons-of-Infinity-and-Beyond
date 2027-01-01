"""Catálogo de terrenos de Triforge y de sus posibles piezas nativas de DoIB.

Este módulo es la única autoridad del adaptador para decidir qué significados se conocen, qué
correspondencia tiene cada uno y cuáles se pueden convertir. No lee la ROM ni datos de una partida:
las cifras de contexto son el resumen auditado de AreaId.LinksHouse (0x2C).

Los estados describen la correspondencia, no la calidad del arte nativo:

* VERIFICADA: recipe with a controlled native capture in beyond.exe.
* IDENTIFICADA: native family, coordinates or GIDs located; no controlled visual capture yet.
* PARCIAL: only some of the original states or surface shapes are covered.
* DESCONOCIDA: no native mapping with enough evidence exists yet.
* INCOMPATIBLE: no native representation is known or expected to preserve the behavior.
"""
from __future__ import annotations


STATUSES = ("VERIFICADA", "IDENTIFICADA", "PARCIAL", "DESCONOCIDA", "INCOMPATIBLE")
SHEET_COLUMNS = 156


def gid(column, row):
    """Native DoIB tile number: GetTileID in __Tiles.gml."""
    return row * SHEET_COLUMNS + column


def rectangle_gids(left, top, width, height):
    return [gid(column, row) for row in range(top, top + height) for column in range(left, left + width)]


def _floor(code, count, contexts):
    return {
        "source_attribute": "0x{:02X}".format(code),
        "meaning": "casilla de piso normal de superficie",
        "class": "floor",
        "walkable": "si",
        "triforge_behavior": (
            "Kind.Floor; normal_tiles" + (
                " y destruction_aftermath. Tambien registra un estado de destruccion, pero el atributo sigue siendo piso transitable."
                if code == 0x48 else ". No distingue por si solo cesped, tierra, camino pintado ni flores."
            )
        ),
        "collision": "walkable",
        "direction": None,
        "contexts_0x2C": contexts,
        "cells_0x2C": count,
        "status": "PARCIAL",
        "summary": (
            "Dos materiales nativos tienen receta verificada cuando una anotacion visual explicita dice tierra o cesped. "
            "Los caminos de tierra sobre cesped y las fronteras curvas dentro de una celda de 8 x 8 aun no tienen receta cerrada."
        ),
        "native_candidates": [
            {
                "id": "village.floor.lower.earth-44-34", "status": "VERIFICADA", "role": "superficie de tierra",
                "layer": "TMID_Floor_Lower", "sheet_origin": [44, 34], "size_tiles": [2, 2],
                "gids": [[5348, 5349], [5504, 5505]], "kind": "earth/Garden", "phase": "paridad de la celda IR",
                "evidence": ["game/scripts/__Dungeon_Draw_Floors.gml", "engine/view/ground_reader.cpp", "engine/view/ground_styles.cpp", "captura controlada de beyond.exe"],
            },
            {
                "id": "forest.floor.lower.grass-94-86", "status": "VERIFICADA", "role": "superficie de cesped con crecimiento procedural",
                "layer": "TMID_Floor_Lower", "sheet_origin": [94, 86], "size_tiles": [2, 2],
                "gids": [[13510, 13511], [13666, 13667]], "kind": "Matter::kGrass", "phase": "paridad de la celda IR",
                "evidence": ["game/scripts/__Dungeon_Draw_Floors.gml", "engine/view/sheet.cpp", "engine/view/meadow_builder.cpp", "captura controlada de beyond.exe"],
            },
            {
                "id": "village.path.water-lower.35-76", "status": "VERIFICADA", "role": "soil-edge family: shared interior fills, straights, Edge1 corners, Edge2 rounded shoulders and smooth diagonal",
                "layer": "TMID_Water_Lower over native garden earth; interior-only ribbons also over grass", "sheet_origin": [35, 76], "size_tiles": [5, 5],
                "gids": rectangle_gids(35, 76, 5, 5), "kind": "Style::kTrodden / Matter::kEarth",
                "interior_cells": [gid(37, 78), gid(37, 77), gid(36, 78), gid(38, 78), gid(37, 79), gid(35, 76), gid(39, 76), gid(35, 77), gid(39, 77)],
                "straight_cells": {"N": gid(37, 76), "E": gid(39, 78), "S": gid(37, 80), "W": gid(35, 78)},
                "convex_corner_cells": {"NW": gid(36, 77), "NE": gid(38, 77), "SW": gid(36, 79), "SE": gid(38, 79)},
                "rounded_shoulder_cells": {"top_left": gid(36, 76), "top_right": gid(38, 76), "bottom_left": gid(36, 80), "bottom_right": gid(38, 80)},
                "verified_geometries": ["solid rectangle and straight sides", "L bend", "cross", "three-cell rounded cap", "two-cell rounded cap", "three-cell diagonal shifted one tile per row"],
                "evidence": ["engine/view/ground_reader.cpp: kKnown and read_pixels", "engine/view/growth.cpp: kGrowsSoilEdge and kEdges lines", "engine/view/sheet.cpp: kPatches", "__Dungeon_Draw_FloorObjs.gml: TemplateObjGID.Dirt y Dirt_Edge1-3", "build/clean-lab-corrected-path-l-earth35, final-path-cross-earth35, lab-path-cap3-earth35, lab-path-cap2-earth35, lab-path-diag-earth35 y lab-path-single-earth35: capturas reales de beyond.exe"],
                "missing": "Edge1/Edge2 over other substrates, one-cell boundary art and mixed substrates around an edge are not enabled. Straight one-cell ribbons use only interior tiles and have square ends.",
            },
            {
                "id": "start.path.water-lower.88-76", "status": "VERIFICADA", "role": "grass-edge family: straights, Edge1 corners and Edge2 rounded shoulders over the shared interior",
                "layer": "TMID_Water_Lower over native grass only", "sheet_origin": [88, 76], "size_tiles": [5, 5],
                "gids": rectangle_gids(88, 76, 5, 5), "kind": "Matter::kEarth",
                "straight_cells": {"N": gid(90, 76), "E": gid(92, 78), "S": gid(90, 80), "W": gid(88, 78)},
                "convex_corner_cells": {"NW": gid(89, 77), "NE": gid(91, 77), "SW": gid(89, 79), "SE": gid(91, 79)},
                "rounded_shoulder_cells": {"top_left": gid(89, 76), "top_right": gid(91, 76), "bottom_left": gid(89, 80), "bottom_right": gid(91, 80)},
                "verified_geometries": ["rectangle and straight sides", "L bend", "three-cell rounded cap"],
                "evidence": ["engine/view/growth.cpp: kGrowsEdge", "engine/view/sheet.cpp: kPatches", "build/clean-lab-corrected-path-l88, final-path-cross88, lab-path-cap3-88 y lab-path-diag88: capturas reales de beyond.exe"],
                "incompatible": ["over native earth: baked green sawtooth fringe", "two-cell cap over grass: repeated gaps", "diagonal over grass: stair-stepped zigzag rather than smooth diagonal"],
                "missing": "The wrong-family pairings and thin/diagonal grass cases are rejected. Mixed substrates around an edge remain disabled.",
            },
        ],
        "evidence": ["Triforge/src/Triforge.Game/ZeldaGame/TileDetect.cs: casos 0x00, 0x48", "Triforge/src/Triforge.Game/ZeldaGame/Extensions/LinkMoving.cs: Kind.Floor"],
    }


def _solid(code, count, contexts):
    detail = (
        "R14. No existe una diferencia semantica de colision entre 0x01 y 0x02 en este punto del motor; el codigo no identifica material."
        if code in (0x01, 0x02) else
        "R14 y tiledetect_misc_tiles. Es solido por si solo; 0x27 no pertenece al grupo levantable ni al grupo dashable."
    )
    return {
        "source_attribute": "0x{:02X}".format(code), "meaning": (
            "muro solido de arquitectura, roca u otra masa constructiva" if code in (0x01, 0x02) else "masa solida de arbolado, troncos o setos no interactivos"
        ), "class": "solid_or_obstacle", "walkable": "no", "triforge_behavior": detail + " LinkMoving.Kind.Wall.",
        "collision": "blocked", "direction": None, "contexts_0x2C": contexts, "cells_0x2C": count,
        "status": "IDENTIFICADA", "summary": (
            "DoIB construye muros, casas y acantilados con familias de tilemap y modelos de relieve; el codigo Triforge no basta para elegir una pieza "
            "ni para separar arquitectura de roca. La correspondencia exige clasificacion visual y de vecindad."
        ) if code in (0x01, 0x02) else (
            "DoIB tiene familias nativas de arbol y follaje en Sheet::kBlocks, pero falta cerrar la seleccion por celula, la huella de colision y las variantes enlazadas."
        ),
        "native_candidates": ([
            {"id": "native.architecture.wall-families", "status": "IDENTIFICADA", "role": "muros nativos y huecos de pared",
             "layer": "TMID_Walls_Upper / TMID_Walls_Lower y mapas superiores de la sala", "sheet_region": {"left": 101, "top": 76, "width": 17, "height": 18}, "gids": rectangle_gids(101, 76, 17, 18),
             "kind": "familias kHouseWalls; seleccion mediante Sheet::wall_kind", "evidence": ["engine/view/sheet.cpp: is_wall, wall_kind, kHouseWalls", "engine/view/room_cells.cpp: kCellWall", "engine/view/relief_builder.cpp", "engine/view/slopes.cpp"],
             "missing": "The rectangular sheet region is an art family, not a tile-for-tile recipe. Size, elevation, openings and wall material must come from the reference."},
            {"id": "native.architecture.wall-relief", "status": "IDENTIFICADA", "role": "volumen y caras de muro o acantilado",
             "layer": "generado por RoomBuilder; no se escribe como GID", "kind": "kCellWall -> ReliefBuilder/Slopes/Walls", "evidence": ["engine/view/room_builder.cpp", "engine/view/relief_builder.cpp", "engine/view/slopes.cpp", "engine/view/walls.cpp"],
             "missing": "No hay una relacion documentada entre 0x01/0x02 y una altura o perfil concretos."},
        ] if code in (0x01, 0x02) else [
            {"id": "village.trees.sheet-block", "status": "IDENTIFICADA", "role": "familias de arboles del pueblo",
             "layer": "construidas por RoomCells/PropBuilder desde mapas nativos", "sheet_origin": [93, 76], "size_tiles": [8, 10], "gids": rectangle_gids(93, 76, 8, 10), "kind": "Prop::kStand / Matter::kLeaves",
             "evidence": ["engine/view/sheet.cpp: kBlocks, comentario Trees and bushes, y kPatches"], "missing": "Ocho por diez es el bloque de arte que contiene varias formas; no identifica cual usar en cada huella 0x27 ni reproduce su colision."},
        ]),
        "evidence": ["Triforge/src/Triforge.Game/ZeldaGame/TileDetect.cs: casos 0x01, 0x02, 0x27", "Triforge/src/Triforge.Game/ZeldaGame/Extensions/LinkMoving.cs: Kind.Wall"],
    }


def _attribute(code, count, contexts):
    if code in (0x00, 0x48):
        return _floor(code, count, contexts)
    if code in (0x01, 0x02, 0x27):
        return _solid(code, count, contexts)
    if code == 0x08:
        return {
            "source_attribute": "0x08", "meaning": "agua profunda", "class": "water", "walkable": "no a pie; nadable con el equipo correspondiente",
            "triforge_behavior": "Kind.Water; tiledetect_deepwater. Entrar sin equipo de nado inicia el estado de agua profunda; con aletas Link nada.", "collision": "swim_only", "direction": None,
            "contexts_0x2C": contexts, "cells_0x2C": count, "status": "PARCIAL",
            "summary": "La familia nativa se pinta en beyond.exe sobre tierra y cesped, pero el laboratorio muestra solo una laminacion oscura con vegetacion del lecho, no el agua azul esperada, y no crea oWall. La parte visual sigue parcial y la jugable no es equivalente: 0x08 exige swim_only con progresion.",
            "native_candidates": [{
                "id": "native.water.blue-86", "status": "PARCIAL", "visual_verified": False, "gameplay_verified": False,
                "role": "familia de liquido azul y mascara de doce bordes nativos; representacion exterior aun no equivalente", "layer": "TMID_Water_Lower o TMID_Water_Upper, segun el piso nativo",
                "sheet_origin": [86, 0], "size_tiles": [2, 2], "gids": [[86, 87], [242, 243]], "kind": "Liquid::kBlue",
                "border_gids_by_case": {"TL": 398, "T": 400, "TR": 399, "L": 556, "R": 401, "BL": 554, "B": 557, "BR": 555, "inner_TL": 402, "inner_TR": 403, "inner_BL": 558, "inner_BR": 559},
                "evidence": ["game/scripts/__Header.gml: WaterTileS", "game/scripts/__Dungeon_Draw_Water.gml", "engine/view/sheet.cpp: liquid, is_film", "engine/view/room_cells.cpp: kCellWater", "INFORME-VERIFICACION-AGUA.md: capturas reales de beyond.exe"],
                "missing": "La lamina exterior se ve marron o verde oscura y conserva flores y hierba en el lecho; faltan recetas visuales por forma y sustrato. Link atraviesa el agua porque no hay oWall ni estado swim_only en DoIB.",
            }],
            "evidence": ["Triforge/src/Triforge.Game/ZeldaGame/TileDetect.cs: caso 0x08", "Triforge/src/Triforge.Game/ZeldaGame/Extensions/LinkMoving.cs: Kind.Water"],
        }
    if 0x10 <= code <= 0x13 or 0x18 <= code <= 0x1B:
        states = [4, 0, 6, 2]
        second = code >= 0x18
        return {
            "source_attribute": "0x{:02X}".format(code), "meaning": "talud o transicion inclinada direccional", "class": "grade", "walkable": "condicional: la colision corrige el desplazamiento segun direccion y perfil",
            "triforge_behavior": "Kind.Slope; R12. {}tiledetect_diag_state = {} (selector de perfil {}).".format("tiledetect_diagonal_tile y " if second else "", states[code & 3], code & 3) + (" La marca diagonal adicional interviene en la correccion de ambos ejes." if second else " No lleva la marca tiledetect_diagonal_tile."),
            "collision": "directional_surface", "direction": {"selector": code & 3, "diag_state": states[code & 3], "diagonal_tile": second}, "contexts_0x2C": contexts, "cells_0x2C": count,
            "status": "DESCONOCIDA", "summary": "DoIB genera relieves y taludes procedurales a partir de celdas de muro, pero no existe una receta que traduzca este selector de Triforge a alturas, caras y colision equivalentes.",
            "native_candidates": [{"id": "native.relief.procedural-slopes", "status": "IDENTIFICADA", "role": "sistema de relieve disponible; correspondencia no resuelta", "layer": "RoomBuilder -> ReliefBuilder -> Slopes", "kind": "alturas y caras generadas, sin GID unico", "evidence": ["engine/view/relief_builder.cpp", "engine/view/slopes.cpp", "engine/view/cells.h"], "missing": "No hay pieza nativa ni regla de movimiento de DoIB asignada a este codigo."}],
            "evidence": ["Triforge/src/Triforge.Game/ZeldaGame/TileDetect.cs: casos 0x10-0x13 y 0x18-0x1B", "Triforge/src/Triforge.Game/ZeldaGame/Player.cs: FlagMovingIntoSlopes_X/Y"],
        }
    if 0x28 <= code <= 0x2F:
        fields = {0x28: "tiledetect_vertical_ledge, bits bajos", 0x29: "tiledetect_vertical_ledge, bits altos", 0x2A: "horiz_up_horiz, bits bajos", 0x2B: "horiz_up_horiz, bits bajos", 0x2C: "horiz_up_horiz, bits altos", 0x2D: "ledges_down_leftright, bits bajos", 0x2E: "horiz_up_horiz, bits altos", 0x2F: "ledges_down_leftright, bits bajos"}
        return {
            "source_attribute": "0x{:02X}".format(code), "meaning": "borde de salto direccional", "class": "ledge", "walkable": "solo cruzable por salto o caida en el sentido permitido; impide el paso desde el lado bajo",
            "triforge_behavior": "Kind.Ledge; {} con la mascara de cuadrantes detectados. El selector codificado es {}; no es un muro solido uniforme.".format(fields[code], code & 7),
            "collision": "directional_edge", "direction": {"selector": code & 7, "detector_mask": fields[code]}, "contexts_0x2C": contexts, "cells_0x2C": count,
            "status": "DESCONOCIDA", "summary": "La silueta de acantilado puede construirse con relieve nativo, pero DoIB no tiene una correspondencia probada para el salto unidireccional de Triforge ni para sus ocho casos.",
            "native_candidates": [{"id": "native.relief.cliff-and-slopes", "status": "IDENTIFICADA", "role": "sistema visual de acantilados; comportamiento de borde no resuelto", "layer": "RoomBuilder; caras de acantilado y vegetacion de coronacion", "kind": "ReliefBuilder, Walls, MeadowBuilder::grow_cliff", "evidence": ["engine/view/relief_builder.cpp", "engine/view/sheet.cpp", "engine/view/meadow_builder.cpp"], "missing": "Falta un perfil nativo y una regla de movimiento uno-a-uno; un muro o collider rectangular no preservaria el salto."}],
            "evidence": ["Triforge/src/Triforge.Game/ZeldaGame/TileDetect.cs: casos 0x28-0x2F", "Triforge/src/Triforge.Game/ZeldaGame/Player.cs: comprobaciones de ledge en X e Y"],
        }
    if code == 0x50:
        return {
            "source_attribute": "0x50", "meaning": "vegetacion u obstaculo interactivo, temporalmente solido", "class": "stateful_obstacle", "walkable": "no mientras esta presente; puede cambiar al retirarlo",
            "triforge_behavior": "R14, misc, tiledetect_read_something, ranura levantable 4 y bitmask dashable. Es solido mientras esta presente; el motor lo clasifica como levantable y dashable.", "collision": "blocked_while_present", "direction": None,
            "contexts_0x2C": contexts, "cells_0x2C": count, "status": "PARCIAL",
            "summary": "Hay arte nativo de setos y follaje, pero una imagen o un muro nativo no representa por si solo los dos estados, las interacciones de levantalo o dashearlo ni su retirada.",
            "native_candidates": [{"id": "village.hedge.sheet-block", "status": "IDENTIFICADA", "role": "arte de setos del pueblo", "layer": "RoomCells/PropBuilder a partir de mapas nativos", "sheet_origin": [40, 76], "size_tiles": [5, 6], "gids": rectangle_gids(40, 76, 5, 6), "kind": "vista superior 5x5 y frente 5x1; Matter::kLeaves", "evidence": ["engine/view/sheet.cpp: kBlocks, Village hedges, y kPatches"], "missing": "Falta el objeto o cuerpo fisico, su huella y las transiciones destruida o levantada. No se puede usar como muro permanente."}],
            "evidence": ["Triforge/src/Triforge.Game/ZeldaGame/TileDetect.cs: casos 0x50-0x56", "Triforge/src/Triforge.Game/ZeldaGame/Player.cs: bitmask_for_dashable_tiles y lectura levantable"],
        }
    if code == 0x52:
        return {
            "source_attribute": "0x52", "meaning": "piedra redonda u obstaculo levantable, temporalmente solido", "class": "stateful_obstacle", "walkable": "no mientras esta presente; puede cambiar al retirarlo",
            "triforge_behavior": "R14, misc, tiledetect_read_something y ranura levantable 2. No tiene el bit dashable de 0x50. Es solido mientras esta presente.", "collision": "blocked_while_present", "direction": None,
            "contexts_0x2C": contexts, "cells_0x2C": count, "status": "DESCONOCIDA",
            "summary": "No hay una receta nativa probada para una piedra redonda levantable con esta huella y estos dos estados. Los decorados de piedra de DoIB no constituyen por si solos una equivalencia.",
            "native_candidates": [{"id": "native.prop-stones.reviewed", "status": "DESCONOCIDA", "role": "familias de props rocosos para revisar, sin equivalencia establecida", "layer": "Sheet::kBlocks / modelos de utileria", "kind": "familias nativas de estatuas, rocas y calderos; no son piedras redondas levantables verificadas", "evidence": ["engine/view/sheet.cpp: kBlocks"], "missing": "Forma, huella, ranura de interaccion y eliminacion sin receta."}],
            "evidence": ["Triforge/src/Triforge.Game/ZeldaGame/TileDetect.cs: casos 0x50-0x56", "Triforge/src/Triforge.Game/ZeldaGame/Player.cs: lectura levantable"],
        }
    raise ValueError("unsupported attribute 0x{:02X}".format(code))


_ROWS = {
    0x00: (1459, ["red ordinaria de toda la pantalla; suelo abierto, jardines, claros y corredor sur"]),
    0x48: (1028, ["grandes zonas de piso exterior: pradera noroeste, jardines de la casa, riberas y corredores"]),
    0x01: (499, ["muros de la casa x144..240 y y184..256; franjas de fachadas, muros y bordes constructivos distribuidos por la pantalla"]),
    0x02: (157, ["frentes y remates de la casa x144..240 y y256..272; bordes occidentales de camino y taludes junto a muros"]),
    0x08: (283, ["un unico cuerpo de agua en el este: x424..512, y0..336"]),
    0x10: (12, ["ribera noreste x424..488 y48..112 y remate suroeste del camino x272..304 y352..376"]),
    0x11: (14, ["tramos diagonales de ribera este x384..496 y176..368"]),
    0x12: (24, ["celdas aisladas en esquinas y transiciones de taludes del norte, este, sur y suroeste"]),
    0x13: (24, ["celdas aisladas en perfiles del noroeste, este y borde sur"]),
    0x18: (20, ["faja diagonal de la ribera noreste y celdas sueltas al oeste y sur"]),
    0x19: (14, ["taludes de la ribera este x400..496 y176..368 y celda oeste x120 y360"]),
    0x1A: (35, ["becas y curvas del este x440..504 y288..352; grupos al suroeste x120..200 y432..480"]),
    0x1B: (27, ["perfiles de ribera noreste y suroeste; remates meridionales en x272..312 y440..456 y esquinas occidentales"]),
    0x27: (161, ["masa arborea y troncos del noroeste; hilera diagonal de tocones al suroeste de la casa x48..120 y176..272"]),
    0x28: (64, ["bordes horizontales largos en y448..456; remate norte de terraza y176..136; y240; bordes del acantilado sur"]),
    0x29: (24, ["bordes horizontales en y344..352, al oeste y delante de la casa"]),
    0x2A: (10, ["franjas verticales en x96..104 y160..208 y x288..296 y480..512"]),
    0x2B: (48, ["costuras verticales largas x280..288 y176..336, x392..400 y96..176 y x424..432 y208..288; bordes norte y sur"]),
    0x2C: (13, ["celdas aisladas en esquinas y remates del noroeste, centro y sur"]),
    0x2D: (1, ["una sola celda en x120..128, y344..352"]),
    0x2E: (48, ["grupos de esquinas y remates: x240..288 y128..176, x160..192 y448..480, x112..128 y432..456 y celdas aisladas del este"]),
    0x2F: (11, ["grupos diagonales del noreste x408..464 y32..80, x272..288 y336..352 y oeste x48 y344"]),
    0x50: (100, ["cuatro grupos de setos o matas: tres delante de la casa y uno al sureste; cuatro matas circulares aisladas del norte"]),
    0x52: (20, ["dos componentes frontales: piedras a la izquierda x128..160 y a la derecha x208..256, ambas y320..336"]),
}


CATALOG = {code: _attribute(code, count, contexts) for code, (count, contexts) in sorted(_ROWS.items())}


def validate_catalog():
    if len(CATALOG) != 24:
        raise ValueError("the LinksHouse catalog must contain exactly 24 attributes")
    if sum(entry["cells_0x2C"] for entry in CATALOG.values()) != 64 * 64:
        raise ValueError("attribute counts do not cover the 64 x 64 screen")
    for code, entry in CATALOG.items():
        if entry["source_attribute"] != "0x{:02X}".format(code):
            raise ValueError("attribute key and code disagree at 0x{:02X}".format(code))
        if entry["status"] not in STATUSES:
            raise ValueError("unknown status at 0x{:02X}".format(code))
        if entry["cells_0x2C"] <= 0 or not entry["contexts_0x2C"] or not entry["evidence"]:
            raise ValueError("incomplete catalog entry at 0x{:02X}".format(code))
        for candidate in entry["native_candidates"]:
            if candidate["status"] not in STATUSES:
                raise ValueError("unknown candidate status at 0x{:02X}".format(code))
            if candidate["status"] == "VERIFICADA":
                flat = [number for row in candidate["gids"] for number in row] if isinstance(candidate["gids"][0], list) else candidate["gids"]
                if not flat or any(number < 0 or number >= SHEET_COLUMNS * 100 for number in flat):
                    raise ValueError("invalid native GID at 0x{:02X}".format(code))
    return CATALOG


def correspondence(code):
    validate_catalog()
    return CATALOG[code]


def status_counts():
    result = {status: 0 for status in STATUSES}
    for entry in CATALOG.values():
        result[entry["status"]] += 1
    return result


validate_catalog()


if __name__ == "__main__":
    print("24 atributos; {} celdas 0x2C".format(sum(entry["cells_0x2C"] for entry in CATALOG.values())))
    print("Estados: " + ", ".join("{} {}".format(name, count) for name, count in status_counts().items()))
    for attribute, entry in CATALOG.items():
        print("0x{:02X}  {:>4}  {:<12} {}".format(attribute, entry["cells_0x2C"], entry["status"], entry["meaning"]))
