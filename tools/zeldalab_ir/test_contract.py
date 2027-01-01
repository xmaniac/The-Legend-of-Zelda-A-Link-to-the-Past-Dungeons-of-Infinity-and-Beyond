"""Standard-library tests of the Zelda IR contract. No game file and no native GID table are needed."""
from __future__ import annotations

import copy
import json
import unittest

from doib_adapter import RECIPES, plan
from triforge_extractor import extract
from zeldalab_ir import ATTRIBUTES, CELL_PIXELS, ContractError, canonical_bytes, describe_attribute, digest, make_document, validate


ORIGIN = (2048, 2560)
WINDOW = {"x": 384, "y": 272, "width": 96, "height": 96}


def synthetic_rows():
    codes = sorted(ATTRIBUTES)
    return [[codes[(row * 12 + column) % len(codes)] for column in range(12)] for row in range(12)]


class ZeldaIRTests(unittest.TestCase):
    def document(self):
        return make_document("synthetic contract fixture", ORIGIN, WINDOW, synthetic_rows())

    def test_coordinates_local_world_and_axis(self):
        document = self.document()
        cells = validate(document)
        first, last = cells[0], cells[-1]
        self.assertEqual(first["local"], {"x": 384, "y": 272})
        self.assertEqual(first["world"], {"x": 2432, "y": 2832})
        self.assertEqual(last["local"], {"x": 472, "y": 360})
        self.assertEqual(last["world"], {"x": 2520, "y": 2920})
        self.assertEqual(document["coordinate_system"]["cell_pixels"], 8)

    def test_dimensions_are_preserved_as_twelve_by_twelve_cells(self):
        document = self.document()
        self.assertEqual((document["window"]["width"], document["window"]["height"]), (96, 96))
        self.assertEqual(len(document["cells"]), 12 * 12)
        self.assertTrue(all(c["size"] == {"width": 8, "height": 8} for c in document["cells"]))

    def test_every_supported_attribute_has_its_original_meaning(self):
        expected = {
            0x00: ("floor.ordinary", "walkable"), 0x48: ("floor.ordinary", "walkable"),
            0x08: ("water.deep", "swim_only"), 0x01: ("solid.architecture_or_rock", "blocked"),
            0x02: ("solid.architecture_or_rock", "blocked"), 0x27: ("obstacle.woodland", "blocked"),
            0x50: ("obstacle.interactive_foliage", "blocked_while_present"),
            0x52: ("obstacle.round_stone", "blocked_while_present"),
        }
        for code, meaning in expected.items():
            got = describe_attribute(code)
            self.assertEqual((got["kind"], got["collision"]), meaning, hex(code))
        for code in list(range(0x10, 0x14)) + list(range(0x18, 0x1C)):
            self.assertEqual(describe_attribute(code)["kind"], "grade.slope_directional")
        for code in range(0x28, 0x30):
            got = describe_attribute(code)
            self.assertEqual((got["kind"], got["direction"]), ("grade.ledge_directional", code & 7))

    def test_collision_and_direction_are_preserved_not_flattened_to_floor(self):
        cells = validate(self.document())
        by_code = {}
        for item in cells:
            by_code.setdefault(item["source_attribute"], set()).add((item["semantic"], item["collision"], item["direction"]))
        self.assertEqual(by_code["0x00"], {("floor.ordinary", "walkable", None)})
        self.assertEqual(by_code["0x08"], {("water.deep", "swim_only", None)})
        self.assertEqual(by_code["0x2B"], {("grade.ledge_directional", "directional_edge", 3)})
        self.assertEqual(len([v for v in by_code.values() if "walkable" in str(v)]), 2)

    def test_unknown_attribute_is_rejected(self):
        rows = synthetic_rows()
        rows[3][5] = 0xFF
        with self.assertRaisesRegex(ContractError, "unsupported Triforge attribute 0xFF"):
            make_document("fixture", ORIGIN, WINDOW, rows)
        with self.assertRaises(ContractError):
            describe_attribute(0x04)  # a real original code that this first contract has not classified yet

    def test_tampered_document_cannot_relabel_an_attribute(self):
        document = self.document()
        document["cells"][2]["semantic"] = "floor.ordinary"  # attribute 0x02 was solid
        with self.assertRaisesRegex(ContractError, "changes the meaning"):
            validate(document)
        broken = self.document()
        broken["cells"][0]["world"]["x"] += 1
        with self.assertRaisesRegex(ContractError, "world coordinate"):
            validate(broken)

    def test_ir_never_carries_native_gids(self):
        document = self.document()
        encoded = canonical_bytes(document).decode("ascii")
        self.assertNotIn('"gid"', encoded)
        damaged = self.document()
        damaged["cells"][0]["gid"] = 93
        with self.assertRaisesRegex(ContractError, "must not contain a native GID"):
            validate(damaged)

    def test_extraction_is_reproducible(self):
        rows = synthetic_rows()
        matrix = [[0] * 64 for _ in range(64)]
        for line, row in enumerate(rows):
            matrix[34 + line][48:60] = row
        probe = {"areas": {"area_2C": {"GlobalOriginX": ORIGIN[0], "GlobalOriginY": ORIGIN[1], "Attributes8": matrix}}}
        first, second = extract(probe), extract(probe)
        self.assertEqual(canonical_bytes(first), canonical_bytes(second))
        self.assertEqual(digest(first), digest(second))
        self.assertEqual(first, self.document())

    def test_wrong_window_and_non_alignment_are_rejected(self):
        rows = synthetic_rows()
        with self.assertRaisesRegex(ContractError, "expected 12 x 12"):
            make_document("fixture", ORIGIN, WINDOW, rows[:11])
        probe = {"areas": {"area_2C": {"GlobalOriginX": ORIGIN[0], "GlobalOriginY": ORIGIN[1], "Attributes8": [[0] * 64 for _ in range(64)]}}}
        with self.assertRaisesRegex(ContractError, "not aligned"):
            extract(probe, 385, 272, 96, 96)
        with self.assertRaisesRegex(ContractError, "inside"):
            extract(probe, 472, 272, 96, 96)


class AdapterTests(unittest.TestCase):
    def test_no_unverified_native_recipe_exists(self):
        self.assertEqual(RECIPES, {})

    def test_adapter_refuses_to_turn_unknown_correspondences_into_floor(self):
        document = make_document("synthetic contract fixture", ORIGIN, WINDOW, synthetic_rows())
        result = plan(document)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["cells"], 144)
        self.assertEqual(result["mapped_cells"], 0)
        self.assertEqual(sum(item["cells"] for item in result["rejected"]), 144)
        unresolved_names = {
            "floor.ordinary", "water.deep", "solid.architecture_or_rock", "obstacle.woodland",
            "obstacle.interactive_foliage", "obstacle.round_stone", "grade.slope_directional", "grade.ledge_directional"
        }
        self.assertEqual({item["semantic"] for item in result["rejected"]}, unresolved_names)
        self.assertTrue(all(item["reason"] for item in result["rejected"]))

    def test_blocked_plan_emits_no_maps_instances_or_colliders(self):
        result = plan(make_document("synthetic contract fixture", ORIGIN, WINDOW, synthetic_rows()))
        self.assertEqual(result["native_maps"], {})
        self.assertEqual(result["native_instances"], [])
        self.assertEqual(result["native_colliders"], [])
        self.assertNotIn('"gid"', json.dumps(result))


if __name__ == "__main__":
    unittest.main()
