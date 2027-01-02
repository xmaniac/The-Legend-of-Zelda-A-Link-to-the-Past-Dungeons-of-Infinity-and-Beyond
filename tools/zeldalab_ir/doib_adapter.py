"""Adapter from Zelda IR to the first native floor recipes verified in DoIB.

Earth and grass are both lower-floor tiles of the native renderer. Every other semantic and any floor without
explicit visual evidence is rejected. The plan contains tile writes only; it never contains a native mesh,
shader or private depth target.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys

from terrain_catalog import CATALOG, gid, validate_catalog
from zeldalab_ir import ContractError, digest, validate


# The proven outdoor earth is the lower 2 x 2 block at sheet (44,34), as drawn by Dungeon_Draw_Floors and read by
# GroundReader as the Garden soil style under the sky. The tile row advances by the native sheet width, 156.
_EARTH = {"map": "Floor_Lower", "tmid": "TMID_Floor_Lower", "pattern": [[5348, 5349], [5504, 5505]],
          "sheet_origin": [44, 34], "size_tiles": [2, 2]}
# The proven meadow is the lower 2 x 2 block at sheet (94,86), the tile selected by Dungeon_Draw_Floors for
# DungeonLevel.Start. Sheet::matter marks this region Matter::kGrass, so RoomCells/MeadowBuilder grow its native
# blades and GroundReader leaves its green drawing in place. It is a complete surface, with no earth underneath.
_GRASS = {"map": "Floor_Lower", "tmid": "TMID_Floor_Lower", "pattern": [[13510, 13511], [13666, 13667]],
          "sheet_origin": [94, 86], "size_tiles": [2, 2]}

RECIPES = {
    ("floor.ordinary", "earth"): {
        "name": "village.floor.lower.earth-44-34",
        "layers": [_EARTH],
        "collision": "walkable; no oWall is created",
        "evidence": "Dungeon_Draw_Floors normal lower floor; GroundReader Garden soil outdoors; controlled beyond.exe capture",
    },
    ("floor.ordinary", "grass"): {
        "name": "forest.floor.lower.grass-94-86",
        "layers": [_GRASS],
        "collision": "walkable; no oWall is created",
        "evidence": "Dungeon_Draw_Floors DungeonLevel.Start lower floor; Sheet Matter::kGrass; MeadowBuilder; controlled beyond.exe capture",
    },
}

# A path is an overlay on TMID_Water_Lower over one of the verified surfaces. These recipes were measured in
# the clean native laboratory, not inferred from the existence of the tile sheet. The interior is shared.
_PATH_COLUMNS = [37, 37, 36, 38, 37, 35, 39, 35, 39]
_PATH_ROWS = [78, 77, 78, 78, 79, 76, 76, 77, 77]
_PATH_EDGES = {
    35: {"N": (37, 76), "E": (39, 78), "S": (37, 80), "W": (35, 78),
         "NW": (36, 77), "NE": (38, 77), "SW": (36, 79), "SE": (38, 79)},
    88: {"N": (90, 76), "E": (92, 78), "S": (90, 80), "W": (88, 78),
         "NW": (89, 77), "NE": (91, 77), "SW": (89, 79), "SE": (91, 79)},
}
PATH_MATERIALS = ("path_on_earth", "path_start_on_grass")
RIBBON_MATERIALS = ("path_ribbon_on_grass", "path_ribbon_on_earth")
PATH_RECIPES = {
    "path_on_earth": {
        "name": "village.path.water-lower.35-76-on-earth", "family": 35, "substrate": "earth", "substrate_layer": _EARTH,
        "collision": "walkable earth surface; the overlay creates no oWall",
        "evidence": "clean laboratory over garden earth: rectangle, L, cross, three-cell capped ribbon, two-cell capped ribbon and smooth diagonal; beyond.exe captures",
    },
    "path_start_on_grass": {
        "name": "start.path.water-lower.88-76-on-grass", "family": 88, "substrate": "grass", "substrate_layer": _GRASS,
        "collision": "walkable earth surface; the overlay creates no oWall",
        "evidence": "clean laboratory over native meadow: rectangle, L, three-cell capped ribbon; beyond.exe captures. Two-cell ribbon leaves gaps and a diagonal is zigzag, so both are rejected.",
    },
}
RIBBON_RECIPES = {
    "path_ribbon_on_grass": {"name": "interior.path.water-lower.35-76.on-grass", "substrate": "grass", "substrate_layer": _GRASS,
                                "evidence": "one-cell straight ribbon over native meadow using only full interior variants; beyond.exe capture"},
    "path_ribbon_on_earth": {"name": "interior.path.water-lower.35-76.on-earth", "substrate": "earth", "substrate_layer": _EARTH,
                               "evidence": "one-cell straight ribbon over native garden earth using only full interior variants; beyond.exe capture"},
}
WATER_GAP = {
    "visual_verified": False,
    "gameplay_verified": False,
}
WATER_REASONS = {
    "deep_water": ("La familia nativa puede pintar una mascara procedural, pero las capturas exteriores de beyond.exe "
                   "muestran tierra o cesped oscurecidos, artefactos y vegetacion del lecho, no una lamina azul equivalente. "
                   "Ademas TMID_Water_Lower no crea oWall: Link atraviesa el agua. DoIB no reproduce swim_only ni su "
                   "requisito de progresion; la IR conserva ambos datos para una fase posterior."),
    "shallow_water": ("0x09 es agua somera caminable, no agua profunda ni una imagen decorativa. Todavia no hay una "
                      "captura controlada de esta semantica ni una receta que conserve material, contexto y sonido de "
                      "vadeo. Que Link pueda cruzar los tiles de DoIB no verifica por si solo esta correspondencia."),
}
WATER_CANDIDATES = {"deep_water": "none (swim_only absent)", "shallow_water": "wading surface candidate; not verified"}
WATER_STYLE_CANDIDATES = {
    "kRiver": {"liquid": "kBlue", "floors": "6 outdoors", "own_bed": True, "rendered": False, "status": "PARCIAL", "evidence": "candidate retained; prior exterior captures used grass IDs in the interior and are invalid for the surface, awaiting corrected capture"},
    "kPool": {"liquid": "kBlue", "floors": "6 indoors and unhandled floors", "lab_floor": 1, "native_tile": [44, 4], "own_bed": True, "rendered": True, "status": "IDENTIFICADO", "evidence": "water-3.4-pool control/water with --kinds; full opaque-looking periwinkle blue surface with soft depth and dark rounded rim; no plant samples"},
    "kMoat": {"liquid": "kBlue", "floors": "0", "lab_floor": 0, "native_tile": [94, 86], "own_bed": True, "rendered": True, "status": "IDENTIFICADO", "evidence": "water-3.4-moat control/water with --kinds; deep saturated blue opaque-looking surface hides the meadow inside; plants remain only outside"},
    "kPrison": {"liquid": "kBlue", "floors": "3", "lab_floor": 3, "native_tile": [44, 16], "own_bed": False, "rendered": True, "status": "IDENTIFICADO", "evidence": "water-3.4-prison control/water with --kinds; translucent blue over warm cobbles, textured floor legible; no plant samples"},
    "kSewer": {"liquid": "kBlue", "floors": "5", "lab_floor": 5, "native_tile": [44, 28], "own_bed": False, "rendered": True, "status": "IDENTIFICADO", "evidence": "water-3.4-sewer control/water with --kinds; translucent blue-violet over wavy slate with irregular shoreline; plants only outside"},
    "kTemple": {"liquid": "kBlue", "floors": "9", "lab_floor": 9, "native_tile": [44, 52], "own_bed": False, "rendered": True, "status": "IDENTIFICADO", "evidence": "water-3.4-temple control/water with --kinds; clear blue-violet surface over visible blue diamond floor with softly irregular edge; no plant samples"},
    "kLair": {"liquid": "kBlue", "floors": "11", "lab_floor": 11, "native_tile": [44, 64], "own_bed": False, "rendered": True, "status": "IDENTIFICADO", "evidence": "water-3.4-lair control/water with --kinds; translucent deep blue-violet over purple cobbles, warm light visible below; no plant samples"},
}
WATER_GEOMETRY_CASES = {
    "rect": {"kind": "lake", "continuous": True, "style": "temple", "note": "rectangular mask with softly rounded native banks"},
    "square": {"kind": "lake", "continuous": True, "style": "temple", "note": "square basin; continuous interior"},
    "irregular": {"kind": "lake", "continuous": True, "style": "temple", "note": "union of rounded lobes; organic shoreline"},
    "tips": {"kind": "lake", "continuous": True, "style": "temple", "note": "four attached peninsulas; continuous with coarser shoulders"},
    "inlets": {"kind": "lake", "continuous": True, "style": "temple", "note": "four dry coves cut into the basin; continuous"},
    "islands": {"kind": "lake", "continuous": True, "style": "temple", "note": "two dry islands remain outside the liquid mask"},
    "corners": {"kind": "lake", "continuous": True, "style": "temple", "note": "overlapping offset rectangles produce a stepped multi-corner lake"},
    "puddles": {"kind": "lake", "continuous": True, "style": "temple", "note": "four separate puddles classified liquid; 1-2 cell sizes are barely legible"},
    "separate": {"kind": "lake", "continuous": True, "style": "temple", "note": "two independent basins with no liquid between them"},
    "linked": {"kind": "lake", "continuous": False, "style": "temple", "note": "two-cell connector fragments into droplets between the basins"},
    "river-h": {"kind": "river", "continuous": True, "style": "temple", "note": "horizontal four-cell river"},
    "river-v": {"kind": "river", "continuous": True, "style": "temple", "note": "vertical four-cell river"},
    "river-diag": {"kind": "river", "continuous": True, "style": "temple", "note": "continuous diagonal band; scalloped varying edge, not a smooth constant ribbon"},
    "canal-narrow": {"kind": "canal", "continuous": False, "style": "temple", "note": "one-cell canal fragments into liquid dashes"},
    "canal-wide": {"kind": "canal", "continuous": True, "style": "temple", "note": "six-cell canal with continuous wavy banks"},
    "curve": {"kind": "river", "continuous": True, "style": "temple", "note": "four-cell right-angle bend joins cleanly"},
    "fork": {"kind": "river", "continuous": True, "style": "temple", "note": "four-cell T junction joins continuously"},
    "confluence": {"kind": "river", "continuous": True, "style": "temple", "note": "two three-cell arms merge into a trunk and outlet"},
    "terminations": {"kind": "river", "continuous": True, "style": "temple", "note": "five-cell capsule with rounded ends"},
    "width-change": {"kind": "river", "continuous": True, "style": "temple", "note": "wide basin narrows to a three-cell outlet; continuous abrupt shoulders"},
}
WATER_RECIPE_CONTRACT = "zlab-water-recipes/1.0"
_NATIVE_ROOM_ORIGIN = (256, 512)
_NATIVE_ROOM_SIZE = (512, 512)
_TEMPLE_SUBSTRATE = {
    "map": "Floor_Lower", "tmid": "TMID_Floor_Lower", "role": "substrate",
    "pattern": [[gid(44, 52), gid(45, 52)], [gid(44, 53), gid(45, 53)]],
    "sheet_origin": [44, 52], "size_tiles": [2, 2],
}
_TEMPLE_WATER_LAYER = {"map": "Water_Lower", "tmid": "TMID_Water_Lower", "role": "surface"}
_BLUE_WATER_BORDERS = {
    "TL": gid(86, 2), "T": gid(88, 2), "TR": gid(87, 2), "L": gid(88, 3), "R": gid(89, 2), "BL": gid(86, 3),
    "B": gid(89, 3), "BR": gid(87, 3), "inner_TL": gid(90, 2), "inner_TR": gid(91, 2),
    "inner_BL": gid(90, 3), "inner_BR": gid(91, 3),
}
_BLUE_WATER_BORDER_CASES = {
    1: "TL", 2: "T", 3: "TR", 4: "L", 5: "R", 6: "BL", 7: "B", 8: "BR",
    9: "inner_TL", 10: "inner_TR", 11: "inner_BL", 12: "inner_BR",
}
_RECTANGULAR_WATER_RECIPE = {
    "name": "temple.water-lower.blue-rectangular-basin.v1",
    "recipe_contract": WATER_RECIPE_CONTRACT,
    "style": "kTemple", "liquid": "kBlue",
    "selection": {"level_floor": 9, "room_context": "interior", "outdoors": False,
                  "condition": "the caller must provide a non-Village interior room on level floor 9; tile writes alone do not select the liquid look"},
    "layers": [_TEMPLE_SUBSTRATE, _TEMPLE_WATER_LAYER], "minimum_cells": [3, 3],
    "geometry": "water-only filled axis-aligned rectangle or square",
    "isolation": "the window is the complete basin; Water_Lower outside it must be dry when native border detection runs",
    "border_gids_by_case": dict(_BLUE_WATER_BORDERS),
    "interior_gids": [[gid(86, 0), gid(87, 0)], [gid(86, 1), gid(87, 1)]],
    "visual_verified": True, "gameplay_verified": False,
    "collision": "visual layers only; IR keeps deep_water swim_only and no oWall is emitted",
    "vegetation": "none inside the water: only the native temple floor block and Liquid::kBlue tiles are emitted",
    "evidence": "water-3.4-temple and water-3.5 temple rectangular, square, wide river/canal and 3x3 puddle; complete liquid, no interior plants, controls and --kinds",
}
UNSUPPORTED_PATH_MATERIALS = {
    "path_on_grass": ("PARCIAL", "family 35 is the soil-edge set (kGrowsSoilEdge); it renders over grass but is not the native grass pairing. Use path_start_on_grass."),
    "path_start_on_earth": ("INCOMPATIBLE", "family 88 carries the green grass-edge art (kGrowsEdge); over earth it produces a green sawtooth fringe. Use path_on_earth."),
}

validate_catalog()


def _unresolved(item):
    """Return the catalog status and reason for a cell that has no enabled recipe."""
    entry = CATALOG[int(item["source_attribute"], 16)]
    reason = entry["summary"]
    if item["semantic"] == "floor.ordinary":
        reason = ("0x00 y 0x48 son piso transitable; el atributo no distingue cesped, tierra o camino. "
                  "Se necesita una anotacion visual explicita y, para caminos o bordes dentro de una celda, una receta que todavia no existe.")
    return entry["status"], reason


def _path_selection(item, material, cells_by_position):
    """Choose the measured native tile for one path cell, or explain why it is not covered."""
    recipe = PATH_RECIPES[material]
    family, substrate = recipe["family"], recipe["substrate"]
    local = item["local"]
    column, row = local["x"] // 8, local["y"] // 8

    def at(c, r):
        return cells_by_position.get((c * 8, r * 8))

    def is_path(c, r):
        cell = at(c, r)
        return cell is not None and cell.get("visual_material") in PATH_MATERIALS

    neighbours = {"N": at(column, row - 1), "E": at(column + 1, row), "S": at(column, row + 1), "W": at(column - 1, row)}
    if any(neighbour is None for neighbour in neighbours.values()):
        return None, "PARCIAL", "a path cell on the window boundary has no complete four-neighbour context; include a one-cell margin in the IR"

    # The verified boundary art assumes one continuous substrate around the path. Mixed or unknown ground
    # around an edge has not been tested and must not be guessed.
    for dc in (-1, 0, 1):
        for dr in (-1, 0, 1):
            if dc == 0 and dr == 0:
                continue
            neighbour = at(column + dc, row + dr)
            if neighbour is None:
                return None, "PARCIAL", "the eight-neighbour substrate around this path edge is incomplete in the window"
            if neighbour.get("visual_material") not in PATH_MATERIALS and neighbour.get("visual_material") != substrate:
                return None, "PARCIAL", "this boundary was verified only over a continuous {} substrate".format(substrate)

    missing = [side for side, neighbour in neighbours.items() if neighbour.get("visual_material") not in PATH_MATERIALS]
    if not missing:
        variant = (column + row * 2) % 9
        return (_PATH_COLUMNS[variant], _PATH_ROWS[variant]), None, None
    if len(missing) == 1:
        return _PATH_EDGES[family][missing[0]], None, None
    if len(missing) == 2:
        pair = "".join(side for side in ("N", "E", "S", "W") if side in missing)
        adjacent = {"NW": "NW", "NE": "NE", "ES": "SE", "SW": "SW"}
        if pair in adjacent:
            # At the free end of a vertical two- or three-cell ribbon, Edge2 is the near-vertical rounded
            # shoulder. It is selected only when the next row has the same terminal run, so ordinary
            # rectangle corners continue to use Edge1.
            if pair in ("NW", "NE", "ES", "SW"):
                start = column
                while is_path(start - 1, row):
                    start -= 1
                end = column
                while is_path(end + 1, row):
                    end += 1
                width = end - start + 1
                top = "N" in missing
                bottom = "S" in missing
                shoulder = (pair in ("NW", "SW") and column == start) or (pair in ("NE", "ES") and column == end)
                inward = row + 1 if top else row - 1
                terminal = shoulder and width in (2, 3) and all(is_path(c, inward) for c in range(start, end + 1))
                if terminal:
                    if width == 2 and family == 88:
                        return None, "INCOMPATIBLE", "the two-cell grass cap leaves repeated gaps; the verified grass ribbons are at least three cells wide"
                    left = pair in ("NW", "SW")
                    if family == 35:
                        coordinates = (36 if left else 38, 76 if top else 80)
                    else:
                        coordinates = (89 if left else 91, 76 if top else 80)
                    return coordinates, None, None
            return _PATH_EDGES[family][adjacent[pair]], None, None
    if len(missing) == 3:
        # The measured smooth diagonal is a three-cell ribbon shifted one cell per row. At either
        # closed end one straight Edge3 side points into the ribbon; every other cell uses interior,
        # straight or Edge1 pieces through the rules above.
        only = [side for side in ("N", "E", "S", "W") if side not in missing]
        diagonal = ((only == ["E"] and all(is_path(column + step, row + 1) for step in (1, 2, 3))) or
                    (only == ["W"] and all(is_path(column - step, row - 1) for step in (1, 2, 3))))
        if diagonal and family == 35:
            return _PATH_EDGES[family]["W" if only == ["E"] else "E"], None, None
        if diagonal:
            return None, "INCOMPATIBLE", "the family-88 diagonal renders as a stair-stepped zigzag, not the verified smooth diagonal; use earth family 35 for that geometry"
    return None, "PARCIAL", "opposite, isolated or one-cell-thin path cases were not verified; they are not replaced by generic fill"


def _ribbon_selection(item, material, cells_by_position):
    """Interior-only straight ribbon. Its full tiles have square ends and no organic boundary."""
    recipe = RIBBON_RECIPES[material]
    local = item["local"]
    column, row = local["x"] // 8, local["y"] // 8

    def at(c, r):
        return cells_by_position.get((c * 8, r * 8))

    # Find the connected ribbon inside the window. A missing context at its edge is not guessed.
    todo, component = [(column, row)], set()
    while todo:
        c, r = todo.pop()
        if (c, r) in component:
            continue
        cell = at(c, r)
        if cell is None:
            return None, "PARCIAL", "a one-cell ribbon reaches the window boundary; include its complete component and a one-cell margin"
        if cell.get("visual_material") != material:
            continue
        component.add((c, r))
        todo.extend(((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)))
    if len(component) < 2:
        return None, "PARCIAL", "an isolated interior tile is not a verified path ribbon"
    if len({c for c, _ in component}) != 1 and len({r for _, r in component}) != 1:
        return None, "PARCIAL", "one-cell ribbons are verified only while straight; bends need a boundary recipe that the native interior tiles do not provide"

    substrate = recipe["substrate"]
    for c, r in component:
        for dc in (-1, 0, 1):
            for dr in (-1, 0, 1):
                if dc == 0 and dr == 0:
                    continue
                neighbour = at(c + dc, r + dr)
                if neighbour is None:
                    return None, "PARCIAL", "the substrate around a one-cell ribbon is incomplete in the window"
                if neighbour.get("visual_material") != material and neighbour.get("visual_material") != substrate:
                    return None, "PARCIAL", "one-cell ribbons were verified only over one continuous {} substrate".format(substrate)
    variant = (column + row * 2) % 9
    return (_PATH_COLUMNS[variant], _PATH_ROWS[variant]), None, None


def _add_write(maps, layer, local, tile):
    maps.setdefault(layer["map"], {"tmid": layer["tmid"], "writes": []})["writes"].append(
        {"local": {"x": local["x"], "y": local["y"]}, "gid": tile})


def _rectangular_water_layout(document, cells, water_style):
    """Recognise the complete, water-only rectangular window enabled by the first water recipe."""
    if not isinstance(water_style, str) or water_style not in WATER_STYLE_CANDIDATES:
        return None, "INCOMPATIBLE", ("Estilo de agua desconocido: {!r}. Los candidatos registrados son {}."
                                      .format(water_style, ", ".join(sorted(WATER_STYLE_CANDIDATES))))
    if water_style != "kTemple":
        style = WATER_STYLE_CANDIDATES[water_style]
        return None, style["status"], ("water-recipes/1.0 solo tiene una receta verificada para kTemple, piso 9 interior. "
                                       "{} sigue siendo candidato y no se aproxima con otro liquido.".format(water_style))
    if not cells or any(item["semantic"] != "deep_water" or item["visual_material"] != "water" for item in cells):
        return None, "PARCIAL", ("water-recipes/1.0 solo convierte una ventana completa de agua profunda. "
                                  "Las ventanas mixtas necesitan evidencia del sustrato y una receta de transicion.")
    columns, rows = document["window"]["width"] // 8, document["window"]["height"] // 8
    if columns < 3 or rows < 3:
        return None, "INCOMPATIBLE", ("water-recipes/1.0 exige al menos 3 x 3 celdas. El agua de una o dos celdas "
                                        "en cualquier dimension no forma una lamina continua; esta ventana mide {} x {} celdas."
                                        " No se emite un mapa parcial y la IR conserva swim_only con su requisito de progresion."
                                        .format(columns, rows))
    by_position = {(item["local"]["x"], item["local"]["y"]): item for item in cells}
    origin_x, origin_y = document["window"]["x"], document["window"]["y"]
    tiles = {}
    for row in range(rows):
        for column in range(columns):
            local = {"x": origin_x + column * 8, "y": origin_y + row * 8}
            item = by_position[(local["x"], local["y"])]
            native_y = _NATIVE_ROOM_ORIGIN[1] + item["local"]["y"]
            tiles[(local["x"], local["y"])] = _rectangular_water_tile(column, row, columns, rows, native_y)
    geometry = "square" if columns == rows else "rectangular_basin"
    return {"recipe": _RECTANGULAR_WATER_RECIPE, "geometry": geometry, "columns": columns, "rows": rows, "tiles": tiles}, None, None


def _blue_water_border_case(top, left, right, bottom, top_left, top_right, bottom_left, bottom_right):
    """Return the last matching case of Dungeon_Draw_Water_Borders, or zero for an interior cell."""
    case = 0
    if not left and not top:
        case = 1
    if not top and left and right:
        case = 2
    if not top and not right:
        case = 3
    if not left and top and bottom:
        case = 4
    if not right and top and bottom:
        case = 5
    if not left and not bottom:
        case = 6
    if not bottom and left and right:
        case = 7
    if not right and not bottom:
        case = 8
    if not top_left and top and left:
        case = 9
    if not top_right and top and right:
        case = 10
    if not bottom_left and bottom and left:
        case = 11
    if not bottom_right and bottom and right:
        case = 12
    return case


def _rectangular_water_tile(column, row, columns, rows, native_y):
    """Choose the native border tile, or the 2x2 interior tile by rectangle column and native room row."""
    def water(c, r):
        return 0 <= c < columns and 0 <= r < rows

    top, left, right, bottom = water(column, row - 1), water(column - 1, row), water(column + 1, row), water(column, row + 1)
    top_left, top_right = water(column - 1, row - 1), water(column + 1, row - 1)
    bottom_left, bottom_right = water(column - 1, row + 1), water(column + 1, row + 1)
    case = _blue_water_border_case(top, left, right, bottom, top_left, top_right, bottom_left, bottom_right)
    if case:
        return _BLUE_WATER_BORDERS[_BLUE_WATER_BORDER_CASES[case]]
    # Dungeon_Draw_Water fills the interior with WaterTileS + (x mod 2) and (TileY / 8) mod 2. The column is
    # relative to the basin and the row is the absolute native tile row. The planned native room begins at y=512,
    # so its row phase is even at local row zero; an unrelated source-screen world origin must not change it.
    return gid(86 + column % 2, (native_y // 8) % 2)


def plan(document, water_style="kTemple"):
    cells = validate(document)
    cells_by_position = {(item["local"]["x"], item["local"]["y"]): item for item in cells}
    requested_water = any(item["semantic"] == "deep_water" for item in cells)
    water_layout, water_status, water_reason = (_rectangular_water_layout(document, cells, water_style)
                                                if requested_water else (None, None, None))
    maps = collections.OrderedDict()
    for recipe in RECIPES.values():
        for layer in recipe["layers"]:
            maps.setdefault(layer["map"], {"tmid": layer["tmid"], "writes": []})
    mapped = 0
    mapped_water = 0
    rejected_items = {}
    for item in cells:
        semantic = item["semantic"]
        material = item.get("visual_material")
        recipe = RECIPES.get((semantic, material))
        if recipe is None:
            label = semantic + (" / " + material if material else " / no visual evidence")
            if semantic == "deep_water":
                if water_layout is not None:
                    mapped += 1
                    mapped_water += 1
                    local = item["local"]
                    phase_x, phase_y = (local["x"] // 8) & 1, (local["y"] // 8) & 1
                    _add_write(maps, _TEMPLE_SUBSTRATE, local, _TEMPLE_SUBSTRATE["pattern"][phase_y][phase_x])
                    _add_write(maps, _TEMPLE_WATER_LAYER, local, water_layout["tiles"][(local["x"], local["y"])])
                    continue
                rejected_items.setdefault(label, {"semantic": label, "cells": 0, "status": water_status, "reason": water_reason,
                                                  "verification": {"visual_verified": False, "gameplay_verified": False},
                                                  "water_style": water_style, "examples": []})
                rejected_items[label]["cells"] += 1
                if len(rejected_items[label]["examples"]) < 4:
                    rejected_items[label]["examples"].append({"local": item["local"], "source_attribute": item["source_attribute"],
                                                              "water_access": item["water_access"], "water_context": item["water_context"],
                                                              "source_graphic": item["source_graphic"]})
                continue
            if semantic in WATER_REASONS:
                rejected_items.setdefault(label, {"semantic": label, "cells": 0, "status": "PARCIAL",
                                                  "reason": WATER_REASONS[semantic], "verification": dict(WATER_GAP),
                                                  "doib_style_candidate": WATER_CANDIDATES[semantic], "examples": []})
                rejected_items[label]["cells"] += 1
                if len(rejected_items[label]["examples"]) < 4:
                    rejected_items[label]["examples"].append({"local": item["local"], "source_attribute": item["source_attribute"],
                                                              "water_access": item["water_access"], "water_context": item["water_context"],
                                                              "source_graphic": item["source_graphic"]})
                continue
            if semantic == "floor.ordinary" and (material in PATH_RECIPES or material in RIBBON_MATERIALS or material in UNSUPPORTED_PATH_MATERIALS):
                if material in UNSUPPORTED_PATH_MATERIALS:
                    status, why = UNSUPPORTED_PATH_MATERIALS[material]
                    coordinates = None
                elif material in RIBBON_MATERIALS:
                    coordinates, status, why = _ribbon_selection(item, material, cells_by_position)
                else:
                    coordinates, status, why = _path_selection(item, material, cells_by_position)
                if coordinates is not None:
                    mapped += 1
                    substrate = (RIBBON_RECIPES[material] if material in RIBBON_MATERIALS else PATH_RECIPES[material])["substrate_layer"]
                    phase_x, phase_y = (item["local"]["x"] // 8) & 1, (item["local"]["y"] // 8) & 1
                    _add_write(maps, substrate, item["local"], substrate["pattern"][phase_y][phase_x])
                    path_layer = {"map": "Water_Lower", "tmid": "TMID_Water_Lower"}
                    _add_write(maps, path_layer, item["local"], coordinates[1] * 156 + coordinates[0])
                    continue
                rejected_items.setdefault(label, {"semantic": label, "cells": 0, "status": status, "reason": why, "examples": []})
                rejected_items[label]["cells"] += 1
                if len(rejected_items[label]["examples"]) < 4:
                    rejected_items[label]["examples"].append({"local": item["local"], "source_attribute": item["source_attribute"]})
                continue
            status, reason = _unresolved(item)
            rejected_items.setdefault(label, {"semantic": label, "cells": 0, "status": status, "reason": reason, "examples": []})
            rejected_items[label]["cells"] += 1
            if len(rejected_items[label]["examples"]) < 4:
                rejected_items[label]["examples"].append({"local": item["local"], "source_attribute": item["source_attribute"]})
            continue
        mapped += 1
        local = item["local"]
        phase_x, phase_y = (local["x"] // 8) & 1, (local["y"] // 8) & 1
        for layer in recipe["layers"]:
            _add_write(maps, layer, local, layer["pattern"][phase_y][phase_x])
    maps = collections.OrderedDict((name, value) for name, value in maps.items() if value["writes"])
    water_name = _RECTANGULAR_WATER_RECIPE["name"]
    ordinary_visual = ([recipe["name"] for recipe in RECIPES.values()] +
                       [recipe["name"] for recipe in PATH_RECIPES.values()] +
                       [recipe["name"] for recipe in RIBBON_RECIPES.values()])
    water_styles = {name: dict(style, visual_verified=False, gameplay_verified=False)
                    for name, style in WATER_STYLE_CANDIDATES.items()}
    water_styles["kTemple"]["verified_visual_recipes"] = [water_name]
    recipes = {}
    for recipe in RECIPES.values():
        recipes[recipe["name"]] = {"layers": recipe["layers"], "collision": recipe["collision"],
                                    "evidence": recipe["evidence"]}
    for recipe in PATH_RECIPES.values():
        recipes[recipe["name"]] = {"layer": {"map": "Water_Lower", "tmid": "TMID_Water_Lower"},
                                    "family": recipe["family"], "substrate": recipe["substrate"],
                                    "collision": recipe["collision"], "evidence": recipe["evidence"]}
    for recipe in RIBBON_RECIPES.values():
        recipes[recipe["name"]] = {"layer": {"map": "Water_Lower", "tmid": "TMID_Water_Lower"}, "family": 35,
                                    "substrate": recipe["substrate"], "geometry": "straight interior-only ribbon",
                                    "evidence": recipe["evidence"]}
    recipes[water_name] = {
        "recipe_contract": WATER_RECIPE_CONTRACT, "style": _RECTANGULAR_WATER_RECIPE["style"],
        "liquid": _RECTANGULAR_WATER_RECIPE["liquid"], "selection": _RECTANGULAR_WATER_RECIPE["selection"],
        "layers": _RECTANGULAR_WATER_RECIPE["layers"], "minimum_cells": _RECTANGULAR_WATER_RECIPE["minimum_cells"],
        "geometry": _RECTANGULAR_WATER_RECIPE["geometry"],
        "isolation": _RECTANGULAR_WATER_RECIPE["isolation"],
        "border_gids_by_case": _RECTANGULAR_WATER_RECIPE["border_gids_by_case"],
        "interior_gids": _RECTANGULAR_WATER_RECIPE["interior_gids"],
        "collision": _RECTANGULAR_WATER_RECIPE["collision"], "vegetation": _RECTANGULAR_WATER_RECIPE["vegetation"],
        "visual_verified": True, "gameplay_verified": False, "evidence": _RECTANGULAR_WATER_RECIPE["evidence"],
    }
    water_translation = None
    if requested_water:
        applied = water_layout is not None
        water_translation = {
            "contract": WATER_RECIPE_CONTRACT, "style": water_style,
            "status": "applied" if applied else water_status, "recipe": water_name if applied else None,
            "geometry": water_layout["geometry"] if applied else None,
            "columns": water_layout["columns"] if applied else None,
            "rows": water_layout["rows"] if applied else None,
            "water_cells": mapped_water, "visual_verified": applied, "gameplay_verified": False,
        }
    result = {
        "adapter_contract": "zlab-ir-to-doib/1.7",
        "terrain_catalog": "zlab-terrain-catalog/1.3",
        "ir_digest": digest(document),
        "status": "ready" if not rejected_items else "blocked",
        "cells": len(cells),
        "mapped_cells": mapped,
        "mapped_water_cells": mapped_water,
        "native_room": {"origin": list(_NATIVE_ROOM_ORIGIN), "size": list(_NATIVE_ROOM_SIZE), "local_to_native": "native = room.origin + ir.local"},
        # A blocked plan is diagnostic only. Emitting a partial native map would tempt its caller to draw a
        # scene in which unknown cells silently became whatever happened to be underneath.
        "native_maps": maps if not rejected_items else {},
        "native_instances": [],
        "native_colliders": [],
        "water_translation": water_translation,
        "equivalence": {
            "visual_verified": ordinary_visual + [water_name],
            "gameplay_verified": ordinary_visual,
            "visual_pending": ["native.water.blue-86"],
            "gameplay_pending": ["native.water.blue-86"],
            "water_matrix": [
                {"semantic": "deep_water", "origin": "0x08",
                 "doib_style_candidate": "kTemple on interior floor 9 for water-only rectangles and squares of at least 3 x 3; exterior kRiver and other shapes remain unverified",
                 "visual_verified": False, "verified_visual_recipes": [water_name], "gameplay_verified": False,
                 "collision": "swim_only", "progression_gated": True},
                {"semantic": "shallow_water", "origin": "0x09", "doib_style_candidate": "none verified; possibly kTemple or kPool after controlled dungeon captures",
                 "visual_verified": False, "gameplay_verified": False, "collision": "walkable", "progression_gated": False},
            ],
            "water_styles": water_styles,
            "water_geometries": {name: dict(case, visual_verified=False, gameplay_verified=False) for name, case in WATER_GEOMETRY_CASES.items()},
        },
        "recipes": recipes,
        "rejected": [rejected_items[name] for name in sorted(rejected_items)],
    }
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ir", help="Zelda IR JSON")
    parser.add_argument("--water-style", choices=sorted(WATER_STYLE_CANDIDATES), default="kTemple",
                        help="target DoIB liquid style; only the verified kTemple recipe can currently be applied")
    parser.add_argument("--plan", help="write the dry-run plan here; without it the decision is only printed")
    args = parser.parse_args(argv)
    with open(args.ir, encoding="utf-8") as stream:
        document = json.load(stream)
    result = plan(document, water_style=args.water_style)
    encoded = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.plan:
        with open(args.plan, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(encoded)
    sys.stdout.write(encoded)
    return 0 if result["status"] == "ready" else 3


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ContractError as error:
        print("Zelda IR error: " + str(error), file=sys.stderr)
        sys.exit(2)
