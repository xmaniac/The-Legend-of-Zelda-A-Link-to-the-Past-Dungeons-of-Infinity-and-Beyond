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

from terrain_catalog import CATALOG, validate_catalog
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
         "NW": (38, 80), "NE": (36, 80), "SW": (38, 76), "SE": (36, 76)},
    88: {"N": (90, 76), "E": (92, 78), "S": (90, 80), "W": (88, 78),
         "NW": (91, 80), "NE": (89, 80), "SW": (91, 76), "SE": (89, 76)},
}
PATH_MATERIALS = ("path_on_grass", "path_on_earth", "path_start_on_grass")
PATH_RECIPES = {
    "path_on_grass": {
        "name": "village.path.water-lower.35-76-on-grass", "family": 35, "substrate": "grass", "substrate_layer": _GRASS,
        "collision": "walkable earth surface; the overlay creates no oWall",
        "evidence": "clean laboratory: core, rounded rectangle, L and cross; beyond.exe captures with grass substrate",
    },
    "path_on_earth": {
        "name": "village.path.water-lower.35-76-on-earth", "family": 35, "substrate": "earth", "substrate_layer": _EARTH,
        "collision": "walkable earth surface; the overlay creates no oWall",
        "evidence": "clean laboratory: L over native garden earth; beyond.exe capture",
    },
    "path_start_on_grass": {
        "name": "start.path.water-lower.88-76-on-grass", "family": 88, "substrate": "grass", "substrate_layer": _GRASS,
        "collision": "walkable earth surface; the overlay creates no oWall",
        "evidence": "clean laboratory: L over native meadow; beyond.exe capture. Not enabled over earth: green sawtooth fringe was observed there.",
    },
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
            return _PATH_EDGES[family][adjacent[pair]], None, None
    return None, "PARCIAL", "opposite, isolated or one-cell-thin path cases were not verified; they are not replaced by generic fill"


def _add_write(maps, layer, local, tile):
    maps.setdefault(layer["map"], {"tmid": layer["tmid"], "writes": []})["writes"].append(
        {"local": {"x": local["x"], "y": local["y"]}, "gid": tile})


def plan(document):
    cells = validate(document)
    cells_by_position = {(item["local"]["x"], item["local"]["y"]): item for item in cells}
    maps = collections.OrderedDict()
    for recipe in RECIPES.values():
        for layer in recipe["layers"]:
            maps.setdefault(layer["map"], {"tmid": layer["tmid"], "writes": []})
    mapped = 0
    rejected_items = {}
    for item in cells:
        semantic = item["semantic"]
        material = item.get("visual_material")
        recipe = RECIPES.get((semantic, material))
        if recipe is None:
            label = semantic + (" / " + material if material else " / no visual evidence")
            if semantic == "floor.ordinary" and material in PATH_RECIPES:
                coordinates, status, why = _path_selection(item, material, cells_by_position)
                if coordinates is not None:
                    mapped += 1
                    substrate = PATH_RECIPES[material]["substrate_layer"]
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
    result = {
        "adapter_contract": "zlab-ir-to-doib/1.4",
        "terrain_catalog": "zlab-terrain-catalog/1.1",
        "ir_digest": digest(document),
        "status": "ready" if not rejected_items else "blocked",
        "cells": len(cells),
        "mapped_cells": mapped,
        "native_room": {"origin": [256, 512], "size": [512, 512], "local_to_native": "native = room.origin + ir.local"},
        # A blocked plan is diagnostic only. Emitting a partial native map would tempt its caller to draw a
        # scene in which unknown cells silently became whatever happened to be underneath.
        "native_maps": maps if not rejected_items else {},
        "native_instances": [],
        "native_colliders": [],
        "recipes": dict(
            [(recipe["name"], {"layers": recipe["layers"], "collision": recipe["collision"], "evidence": recipe["evidence"]})
             for recipe in RECIPES.values()] +
            [(recipe["name"], {"layer": {"map": "Water_Lower", "tmid": "TMID_Water_Lower"}, "family": recipe["family"],
              "substrate": recipe["substrate"], "collision": recipe["collision"], "evidence": recipe["evidence"]})
             for recipe in PATH_RECIPES.values()]
        ),
        "rejected": [rejected_items[name] for name in sorted(rejected_items)],
    }
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ir", help="Zelda IR JSON")
    parser.add_argument("--plan", help="write the dry-run plan here; without it the decision is only printed")
    args = parser.parse_args(argv)
    with open(args.ir, encoding="utf-8") as stream:
        document = json.load(stream)
    result = plan(document)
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
