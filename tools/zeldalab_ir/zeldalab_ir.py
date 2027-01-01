"""Zelda IR 1.0: the DoIB-independent description of a piece of a Triforge screen.

Only the Python standard library is used. The format and its guarantees are in README.md beside this file.
"""
from __future__ import annotations

import copy
import hashlib
import json


IR_VERSION = "zlab-ir/1.1"
CELL_PIXELS = 8
VISUAL_MATERIALS = {None, "water", "earth", "grass", "path_on_earth", "path_on_grass", "path_start_on_grass",
                    "path_start_on_earth", "path_ribbon_on_grass", "path_ribbon_on_earth"}
ANNOTATED_MATERIALS = {"earth", "grass", "path_on_earth", "path_on_grass", "path_start_on_grass",
                        "path_start_on_earth", "path_ribbon_on_grass", "path_ribbon_on_earth"}


class ContractError(ValueError):
    """The source or an IR document breaks the contract."""


# Raw Triforge overworld tile attributes and what the investigation established about them. This table knows
# nothing about DoIB: it preserves the original meaning, including that ordinary collision floor alone cannot
# tell grass from a painted dirt path.
ATTRIBUTES = {
    0x00: ("floor.ordinary", "walkable", None),
    0x48: ("floor.ordinary", "walkable", None),
    0x08: ("deep_water", "swim_only", None),
    0x09: ("shallow_water", "walkable", None),
    0x01: ("solid.architecture_or_rock", "blocked", None),
    0x02: ("solid.architecture_or_rock", "blocked", None),
    0x27: ("obstacle.woodland", "blocked", None),
    0x50: ("obstacle.interactive_foliage", "blocked_while_present", None),
    0x52: ("obstacle.round_stone", "blocked_while_present", None),
}
for code in range(0x10, 0x14):
    ATTRIBUTES[code] = ("grade.slope_directional", "directional_surface", code & 3)
for code in range(0x18, 0x1C):
    ATTRIBUTES[code] = ("grade.slope_directional", "directional_surface", code & 3)
for code in range(0x28, 0x30):
    ATTRIBUTES[code] = ("grade.ledge_directional", "directional_edge", code & 7)


def describe_attribute(value):
    """Return the original meaning, or raise instead of treating an unknown value as generic floor."""
    if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 0xFF:
        raise ContractError("attribute is not an unsigned byte: {!r}".format(value))
    if value not in ATTRIBUTES:
        raise ContractError("unsupported Triforge attribute 0x{:02X}".format(value))
    kind, collision, direction = ATTRIBUTES[value]
    return {"kind": kind, "collision": collision, "direction": direction}


def cell(x, y, world_x, world_y, value):
    meaning = describe_attribute(value)
    water_access = None
    if meaning["kind"] == "deep_water":
        water_access = {"requirement": "swimming_ability", "without": "blocked", "with": "swim_only", "progression_gated": True}
    elif meaning["kind"] == "shallow_water":
        water_access = {"requirement": "none", "without": "walkable", "with": "walkable", "progression_gated": False}
    water = meaning["kind"] in ("deep_water", "shallow_water")
    return {
        "local": {"x": x, "y": y},
        "world": {"x": world_x, "y": world_y},
        "size": {"width": CELL_PIXELS, "height": CELL_PIXELS},
        "source_attribute": "0x{:02X}".format(value),
        "semantic": meaning["kind"],
        "collision": meaning["collision"],
        "direction": meaning["direction"],
        # A collision attribute does not by itself say whether a floor tile is grass, earth or a painted road.
        "visual_material": "water" if water else None,
        # 0x08 alone does not name the item that grants access. It does establish the gameplay dependency,
        # which must survive when DoIB renders only a native visual surface for the same cell.
        "water_access": water_access,
        # Neither attribute says whether the source screen is indoors or outdoors. Keep that missing evidence
        # explicit; an engine style for DoIB must never be fed back into the original meaning.
        "water_context": "unknown" if water else None,
        "source_graphic": None,
    }


def make_document(source, origin, window, rows):
    """Make a canonical IR document from a rectangular matrix of raw attributes."""
    width, height = window["width"], window["height"]
    if width <= 0 or height <= 0 or width % CELL_PIXELS or height % CELL_PIXELS:
        raise ContractError("window must be a positive multiple of 8 pixels")
    columns, lines = width // CELL_PIXELS, height // CELL_PIXELS
    if len(rows) != lines or any(len(row) != columns for row in rows):
        raise ContractError("attribute matrix is {} x {}, expected {} x {}".format(
            len(rows[0]) if rows else 0, len(rows), columns, lines))
    if window["x"] < 0 or window["y"] < 0:
        raise ContractError("window starts outside the source screen")
    cells = []
    for line, row in enumerate(rows):
        for column, value in enumerate(row):
            local_x, local_y = window["x"] + column * CELL_PIXELS, window["y"] + line * CELL_PIXELS
            cells.append(cell(local_x, local_y, origin[0] + local_x, origin[1] + local_y, value))
    return {
        "ir_version": IR_VERSION,
        "coordinate_system": {
            "axis": "x right, y down",
            "cell_pixels": CELL_PIXELS,
            "origin": "local to the 0x2C screen; world adds source_screen.origin_world",
        },
        "source_screen": {
            "authority": "Triforge",
            "area": "LinksHouse",
            "area_id": "0x2C",
            "origin_world": list(origin),
            "size_pixels": {"width": 512, "height": 512},
        },
        "window": {"x": window["x"], "y": window["y"], "width": width, "height": height},
        "cells": cells,
        "features": [],
        "resources": [],
        "notes": [
            "Cells preserve collision semantics; grass and painted dirt path both remain visual_material=null.",
            "No identifier in this document is a GID or another structure of DoIB.",
        ],
    }


def canonical_bytes(document):
    validate(document)
    return json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def annotate_visual(document, materials):
    """Add material evidence from the reference picture without changing any collision attribute.

    `materials` maps "x,y" local positions to a surface such as 'earth', 'grass', 'path_on_grass' or
    'path_on_earth'. The attributes alone cannot establish those names; they are an explicit annotation. Every
    annotated cell must be ordinary floor and every ordinary floor
    in the document must receive an annotation, so an adapter can never see an unexplained floor as a material.
    """
    validate(document)
    result = copy.deepcopy(document)
    required = {}
    for item in result["cells"]:
        if item["semantic"] == "floor.ordinary":
            required["{},{}".format(item["local"]["x"], item["local"]["y"])] = item
    if set(materials) != set(required):
        missing = sorted(set(required) - set(materials))
        extra = sorted(set(materials) - set(required))
        raise ContractError("visual annotations do not cover ordinary floor exactly; missing={} extra={}".format(missing, extra))
    for key, material in materials.items():
        if material not in ANNOTATED_MATERIALS:
            raise ContractError("unsupported first-pass visual material {!r} at {}".format(material, key))
        required[key]["visual_material"] = material
    result["visual_evidence"] = "Reference render annotation; raw collision attributes alone do not establish grass or earth."
    validate(result)
    return result


def digest(document):
    return hashlib.sha256(canonical_bytes(document)).hexdigest()


def validate(document):
    """Check invariants without knowing any engine. Returns the cells in row-major order."""
    if document.get("ir_version") != IR_VERSION:
        raise ContractError("unsupported IR version {!r}".format(document.get("ir_version")))
    source, window = document.get("source_screen", {}), document.get("window", {})
    origin = source.get("origin_world")
    if not isinstance(origin, list) or len(origin) != 2 or not all(isinstance(v, int) for v in origin):
        raise ContractError("source_screen.origin_world must have two integers")
    width, height = window.get("width", 0), window.get("height", 0)
    if width <= 0 or height <= 0 or width % CELL_PIXELS or height % CELL_PIXELS:
        raise ContractError("window dimensions are not whole positive cells")
    cells = document.get("cells")
    expected = width // CELL_PIXELS * (height // CELL_PIXELS)
    if not isinstance(cells, list) or len(cells) != expected:
        raise ContractError("document has {} cells, expected {}".format(len(cells) if isinstance(cells, list) else -1, expected))
    seen = set()
    for index, entry in enumerate(cells):
        lx, ly = entry.get("local", {}).get("x"), entry.get("local", {}).get("y")
        if not isinstance(lx, int) or not isinstance(ly, int):
            raise ContractError("cell {} has no integer local position".format(index))
        if (lx, ly) in seen:
            raise ContractError("duplicate cell at {}, {}".format(lx, ly))
        seen.add((lx, ly))
        if not (window["x"] <= lx < window["x"] + width and window["y"] <= ly < window["y"] + height):
            raise ContractError("cell {}, {} lies outside the window".format(lx, ly))
        if lx % CELL_PIXELS or ly % CELL_PIXELS:
            raise ContractError("cell {}, {} is not aligned to 8 pixels".format(lx, ly))
        world = entry.get("world", {})
        if world.get("x") != origin[0] + lx or world.get("y") != origin[1] + ly:
            raise ContractError("world coordinate of cell {}, {} is inconsistent".format(lx, ly))
        if entry.get("size") != {"width": CELL_PIXELS, "height": CELL_PIXELS}:
            raise ContractError("cell {}, {} does not have the IR cell size".format(lx, ly))
        value = int(entry["source_attribute"], 16)
        meaning = describe_attribute(value)
        if entry.get("semantic") != meaning["kind"] or entry.get("collision") != meaning["collision"] or entry.get("direction") != meaning["direction"]:
            raise ContractError("cell {}, {} changes the meaning of attribute {}".format(lx, ly, entry["source_attribute"]))
        if entry.get("visual_material") not in VISUAL_MATERIALS:
            raise ContractError("cell {}, {} has an unknown visual material".format(lx, ly))
        if entry.get("semantic") in ("deep_water", "shallow_water"):
            expected_access = ({"requirement": "swimming_ability", "without": "blocked", "with": "swim_only", "progression_gated": True}
                               if entry["semantic"] == "deep_water" else
                               {"requirement": "none", "without": "walkable", "with": "walkable", "progression_gated": False})
            if entry.get("visual_material") != "water":
                raise ContractError("{} lost its water material".format(entry["semantic"]))
            if entry.get("water_access") != expected_access:
                raise ContractError("{} lost its progression-gated water access".format(entry["semantic"]))
            if entry.get("water_context") != "unknown" or entry.get("source_graphic") is not None:
                raise ContractError("water evidence changed without an explicit annotation")
        elif entry.get("water_access") is not None or entry.get("water_context") is not None or entry.get("source_graphic") is not None:
            raise ContractError("only water may carry water access or evidence")
        if entry.get("semantic") != "floor.ordinary" and entry.get("visual_material") in ANNOTATED_MATERIALS:
            raise ContractError("only ordinary floor may carry an annotated surface material")
        if "gid" in entry:
            raise ContractError("Zelda IR must not contain a native GID")
    return cells
