"""Dry-run adapter from Zelda IR to native DoIB recipes.

The correspondence table contains only verified recipes. There are none for this first window yet. Returning a
blocked plan is intentional: emitting guessed GIDs would turn unknown original material into a generic native
floor silently, which the contract forbids.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys

from zeldalab_ir import ContractError, digest, validate


# No entry here is a promise about what DoIB's tiles mean. A future entry must name the native GID recipe, the
# material family it has been observed to enter, the native collision object/tile and the proof that establishes it.
RECIPES = {}

UNRESOLVED = {
    "floor.ordinary": "0x00 and 0x48 are walkable floor, but the attribute does not distinguish grass from painted earth; no verified native Grass/Dirt material recipe exists yet.",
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
    for item in cells:
        semantic = item["semantic"]
        recipe = RECIPES.get(semantic)
        if recipe is None:
            rejected[semantic] += 1
            examples.setdefault(semantic, [])
            if len(examples[semantic]) < 4:
                examples[semantic].append({"local": item["local"], "source_attribute": item["source_attribute"]})
    result = {
        "adapter_contract": "zlab-ir-to-doib-dry-run/1.0",
        "ir_digest": digest(document),
        "status": "ready" if not rejected else "blocked",
        "cells": len(cells),
        "mapped_cells": len(cells) - sum(rejected.values()),
        "native_maps": {},
        "native_instances": [],
        "native_colliders": [],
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
