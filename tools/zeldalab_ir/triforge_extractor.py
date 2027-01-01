"""Read the local Triforge attribute probe and write Zelda IR without importing anything from DoIB."""
from __future__ import annotations

import argparse
import json
import sys

from zeldalab_ir import CELL_PIXELS, ContractError, annotate_visual, canonical_bytes, digest, make_document


def extract(probe, x=384, y=272, width=96, height=96):
    areas = probe.get("areas", {})
    if "area_2C" not in areas:
        raise ContractError("the probe has no area_2C")
    area = areas["area_2C"]
    matrix, origin = area.get("Attributes8"), area.get("GlobalOriginX")
    origin_y = area.get("GlobalOriginY")
    if not isinstance(matrix, list) or len(matrix) != 64 or any(not isinstance(row, list) or len(row) != 64 for row in matrix):
        raise ContractError("area_2C must provide the original 64 x 64 attribute matrix")
    if not isinstance(origin, int) or not isinstance(origin_y, int):
        raise ContractError("area_2C has no integer global origin")
    first_column, first_row = x // CELL_PIXELS, y // CELL_PIXELS
    columns, rows = width // CELL_PIXELS, height // CELL_PIXELS
    if x % CELL_PIXELS or y % CELL_PIXELS or first_column < 0 or first_row < 0 or first_column + columns > 64 or first_row + rows > 64:
        raise ContractError("window is not aligned with and inside the 64 x 64 source matrix")
    source_rows = [matrix[row][first_column:first_column + columns] for row in range(first_row, first_row + rows)]
    return make_document("Triforge area probe", (origin, origin_y), {"x": x, "y": y, "width": width, "height": height}, source_rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("probe", help="Triforge area probe JSON")
    parser.add_argument("output", help="Zelda IR JSON to write")
    parser.add_argument("--at", nargs=2, type=int, default=[384, 272], metavar=("X", "Y"))
    parser.add_argument("--size", nargs=2, type=int, default=[96, 96], metavar=("WIDTH", "HEIGHT"))
    parser.add_argument("--visual-map", help="JSON object mapping local 'x,y' floor cells to earth or grass")
    args = parser.parse_args(argv)
    with open(args.probe, encoding="utf-8") as stream:
        probe = json.load(stream)
    document = extract(probe, args.at[0], args.at[1], args.size[0], args.size[1])
    if args.visual_map:
        with open(args.visual_map, encoding="utf-8") as stream:
            document = annotate_visual(document, json.load(stream))
    with open(args.output, "wb") as stream:
        stream.write(canonical_bytes(document) + b"\n")
    print("{} cells, {} x {} px, sha256 {}".format(len(document["cells"]), document["window"]["width"], document["window"]["height"], digest(document)))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ContractError as error:
        print("Zelda IR error: " + str(error), file=sys.stderr)
        sys.exit(2)
