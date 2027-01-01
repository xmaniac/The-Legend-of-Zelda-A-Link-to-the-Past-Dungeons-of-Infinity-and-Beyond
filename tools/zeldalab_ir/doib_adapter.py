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

UNRESOLVED = {
    "floor.ordinary": "0x00 and 0x48 are both walkable floor; the original attribute alone does not distinguish grass from earth, so an explicit reference annotation is required.",
    "water.deep": "DoIB has native Water and TMID_Water_* layers, but the complete GID pattern, depths and bank pieces for this geometry have not been established or tested.",
    "solid.architecture_or_rock": "code 0x01/0x02 is a solid but can belong to different native wall, slope or prop material families.",
    "obstacle.woodland": "the original woodland collision has no verified native tree/hedge form and collision pair.",
    "obstacle.interactive_foliage": "the original interactive foliage needs a native prop, its art identity and interaction; a wall alone is insufficient.",
    "obstacle.round_stone": "the original round stones need a native prop and round collision; a rectangular oWall would not preserve the footprint.",
    "grade.slope_directional": "DoIB's native relief reads heights and slopes from specific native tile patterns; no tested pattern reproduces these directional Triforge codes.",
    "grade.ledge_directional": "the direction belongs to the original cliff edge; a native ledge recipe and its collision/one-way movement have not been established.",
}


def plan(document):
    cells = validate(document)
    rejected = collections.Counter()
    examples = {}
    maps = collections.OrderedDict()
    for recipe in RECIPES.values():
        for layer in recipe["layers"]:
            maps.setdefault(layer["map"], {"tmid": layer["tmid"], "writes": []})
    mapped = 0
    for item in cells:
        semantic = item["semantic"]
        material = item.get("visual_material")
        recipe = RECIPES.get((semantic, material))
        if recipe is None:
            label = semantic + (" / " + material if material else " / no visual evidence")
            rejected[label] += 1
            examples.setdefault(label, [])
            if len(examples[label]) < 4:
                examples[label].append({"local": item["local"], "source_attribute": item["source_attribute"]})
            continue
        mapped += 1
        local = item["local"]
        phase_x, phase_y = (local["x"] // 8) & 1, (local["y"] // 8) & 1
        for layer in recipe["layers"]:
            maps[layer["map"]]["writes"].append({"local": local, "gid": layer["pattern"][phase_y][phase_x]})
    maps = collections.OrderedDict((name, value) for name, value in maps.items() if value["writes"])
    result = {
        "adapter_contract": "zlab-ir-to-doib/1.2",
        "ir_digest": digest(document),
        "status": "ready" if not rejected else "blocked",
        "cells": len(cells),
        "mapped_cells": mapped,
        "native_room": {"origin": [256, 512], "size": [512, 512], "local_to_native": "native = room.origin + ir.local"},
        "native_maps": maps,
        "native_instances": [],
        "native_colliders": [],
        "recipes": {recipe["name"]: {"layers": recipe["layers"], "collision": recipe["collision"], "evidence": recipe["evidence"]}
                    for recipe in RECIPES.values()},
        "rejected": [
            {"semantic": name, "cells": count, "reason": UNRESOLVED.get(name, "no verified native correspondence"), "examples": examples[name]}
            for name, count in sorted(rejected.items())
        ],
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
