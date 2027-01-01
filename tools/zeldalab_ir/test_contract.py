"""Standard-library tests of the Zelda IR contract. No game file and no native GID table are needed."""
from __future__ import annotations

import copy
import json
import unittest

from doib_adapter import RECIPES, plan
from triforge_extractor import extract
from zeldalab_ir import ATTRIBUTES, CELL_PIXELS, ContractError, annotate_visual, canonical_bytes, describe_attribute, digest, make_document, validate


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
    def grass_earth_ir(self):
        document = make_document("synthetic 4 x 4 probe", ORIGIN, {"x": 384, "y": 336, "width": 32, "height": 32}, [
            [0x00, 0x48, 0x48, 0x48], [0x00, 0x00, 0x48, 0x48], [0x00, 0x00, 0x00, 0x48], [0x00, 0x00, 0x00, 0x00],
        ])
        materials = {}
        for item in document["cells"]:
            materials["{},{}".format(item["local"]["x"], item["local"]["y"])] = "grass" if item["source_attribute"] == "0x48" else "earth"
        return annotate_visual(document, materials)

    def test_only_verified_native_floor_recipes_are_registered(self):
        self.assertEqual(set(RECIPES), {("floor.ordinary", "earth"), ("floor.ordinary", "grass")})
        self.assertEqual(RECIPES[("floor.ordinary", "earth")]["layers"][0]["pattern"], [[5348, 5349], [5504, 5505]])
        self.assertEqual(RECIPES[("floor.ordinary", "grass")]["layers"][0]["pattern"], [[13510, 13511], [13666, 13667]])

    def test_grass_and_earth_plan_writes_exact_native_tiles(self):
        result = plan(self.grass_earth_ir())
        self.assertEqual(result["status"], "ready")
        self.assertEqual((result["cells"], result["mapped_cells"]), (16, 16))
        lower = result["native_maps"]["Floor_Lower"]
        self.assertEqual((lower["tmid"], len(lower["writes"])), ("TMID_Floor_Lower", 16))
        self.assertEqual(set(result["native_maps"]), {"Floor_Lower"})
        expected = {
            (384, 336): 5348, (392, 336): 13511, (400, 336): 13510, (408, 336): 13511,
            (384, 344): 5504, (392, 344): 5505, (400, 344): 13666, (408, 344): 13667,
            (384, 352): 5348, (392, 352): 5349, (400, 352): 5348, (408, 352): 13511,
            (384, 360): 5504, (392, 360): 5505, (400, 360): 5504, (408, 360): 5505,
        }
        got = {(item["local"]["x"], item["local"]["y"]): item["gid"] for item in lower["writes"]}
        self.assertEqual(got, expected)
        self.assertNotIn(5346, got.values())  # provisional upper-layer candidate, not a grass recipe
        self.assertEqual(result["native_instances"], [])
        self.assertEqual(result["native_colliders"], [])

    def test_floor_without_visual_evidence_is_not_converted(self):
        document = make_document("unannotated", ORIGIN, {"x": 384, "y": 336, "width": 16, "height": 8}, [[0x00, 0x48]])
        result = plan(document)
        self.assertEqual((result["status"], result["mapped_cells"], result["native_maps"]), ("blocked", 0, {}))
        self.assertEqual(result["rejected"][0]["semantic"], "floor.ordinary / no visual evidence")

    def test_annotations_must_cover_exact_floor_and_keep_collision(self):
        base = make_document("annotation", ORIGIN, {"x": 384, "y": 336, "width": 16, "height": 8}, [[0x00, 0x48]])
        annotated = annotate_visual(base, {"384,336": "earth", "392,336": "grass"})
        self.assertEqual([c["collision"] for c in annotated["cells"]], ["walkable", "walkable"])
        self.assertNotEqual(digest(base), digest(annotated))
        with self.assertRaisesRegex(ContractError, "do not cover"):
            annotate_visual(base, {"384,336": "earth"})
        with self.assertRaisesRegex(ContractError, "unsupported first-pass"):
            annotate_visual(base, {"384,336": "earth", "392,336": "magic"})

    def test_adapter_refuses_to_turn_unknown_correspondences_into_floor(self):
        document = make_document("synthetic contract fixture", ORIGIN, WINDOW, synthetic_rows())
        result = plan(document)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["cells"], 144)
        self.assertEqual(result["mapped_cells"], 0)
        self.assertEqual(sum(item["cells"] for item in result["rejected"]), 144)
        self.assertIn("floor.ordinary / no visual evidence", {item["semantic"] for item in result["rejected"]})
        self.assertIn("water.deep / water", {item["semantic"] for item in result["rejected"]})
        self.assertTrue(all(item["reason"] for item in result["rejected"]))

    def test_blocked_plan_emits_no_maps_instances_or_colliders(self):
        result = plan(make_document("synthetic contract fixture", ORIGIN, WINDOW, synthetic_rows()))
        self.assertEqual(result["native_maps"], {})
        self.assertEqual(result["native_instances"], [])
        self.assertEqual(result["native_colliders"], [])
        self.assertNotIn('"gid"', json.dumps(result))


if __name__ == "__main__":
    unittest.main()
