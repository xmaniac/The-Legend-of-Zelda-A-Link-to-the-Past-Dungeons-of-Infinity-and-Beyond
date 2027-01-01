"""Standard-library tests of the Zelda IR contract. No game file and no native GID table are needed."""
from __future__ import annotations

import copy
import json
import unittest

from doib_adapter import PATH_RECIPES, RIBBON_RECIPES, RECIPES, plan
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
            0x08: ("deep_water", "swim_only"), 0x09: ("shallow_water", "walkable"),
            0x01: ("solid.architecture_or_rock", "blocked"),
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
        self.assertEqual(by_code["0x08"], {("deep_water", "swim_only", None)})
        self.assertEqual(by_code["0x2B"], {("grade.ledge_directional", "directional_edge", 3)})
        self.assertEqual(len([v for v in by_code.values() if "walkable" in str(v)]), 3)

    def test_deep_water_keeps_its_progression_gated_access(self):
        values = validate(self.document())
        water = [item for item in values if item["semantic"] == "deep_water"]
        self.assertTrue(water)
        self.assertTrue(all(item["water_access"] == {
            "requirement": "swimming_ability", "without": "blocked", "with": "swim_only", "progression_gated": True,
        } for item in water))
        self.assertTrue(all(item["water_access"] is None for item in values if item["semantic"] not in ("deep_water", "shallow_water")))
        self.assertTrue(all(item["water_context"] == "unknown" and item["source_graphic"] is None for item in water))
        tampered = self.document()
        next(item for item in tampered["cells"] if item["semantic"] == "deep_water")["water_access"]["without"] = "walkable"
        with self.assertRaisesRegex(ContractError, "progression-gated water access"):
            validate(tampered)

    def test_shallow_water_is_walkable_and_independent_of_deep_water(self):
        document = make_document("dungeon water", ORIGIN, {"x": 0, "y": 0, "width": 16, "height": 8}, [[0x08, 0x09]])
        deep, shallow = validate(document)
        self.assertEqual((deep["semantic"], deep["collision"]), ("deep_water", "swim_only"))
        self.assertEqual((shallow["semantic"], shallow["collision"]), ("shallow_water", "walkable"))
        self.assertTrue(deep["water_access"]["progression_gated"])
        self.assertEqual(shallow["water_access"], {"requirement": "none", "without": "walkable", "with": "walkable", "progression_gated": False})
        self.assertTrue(all(item["water_context"] == "unknown" and item["source_graphic"] is None for item in (deep, shallow)))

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
        self.assertIn("deep_water / water", {item["semantic"] for item in result["rejected"]})
        self.assertTrue(all(item["reason"] for item in result["rejected"]))

    def test_blocked_plan_emits_no_maps_instances_or_colliders(self):
        result = plan(make_document("synthetic contract fixture", ORIGIN, WINDOW, synthetic_rows()))
        self.assertEqual(result["native_maps"], {})
        self.assertEqual(result["native_instances"], [])
        self.assertEqual(result["native_colliders"], [])
        self.assertNotIn('"gid"', json.dumps(result))

    def path_ir(self, material="path_start_on_grass", substrate="grass"):
        materials = {}
        rows = [[0x00] * 9 for _ in range(9)]
        for row in range(9):
            for column in range(9):
                occupied = (row >= 1 and row <= 6 and column >= 1 and column <= 3) or (row >= 4 and row <= 6 and column >= 1 and column <= 7)
                materials["{},{}".format(256 + column * 8, 256 + row * 8)] = material if occupied else substrate
        document = make_document("synthetic thick L path", ORIGIN, {"x": 256, "y": 256, "width": 72, "height": 72}, rows)
        return annotate_visual(document, materials)

    def test_verified_start_path_writes_base_and_water_lower_for_a_closed_l(self):
        result = plan(self.path_ir())
        self.assertEqual((result["status"], result["mapped_cells"]), ("ready", 81))
        self.assertEqual(set(result["native_maps"]), {"Floor_Lower", "Water_Lower"})
        self.assertEqual(len(result["native_maps"]["Floor_Lower"]["writes"]), 81)
        water = result["native_maps"]["Water_Lower"]
        self.assertEqual(water["tmid"], "TMID_Water_Lower")
        writes = {(item["local"]["x"], item["local"]["y"]): item["gid"] for item in water["writes"]}
        self.assertEqual(len(writes), 30)
        self.assertEqual(writes[(272, 264)], 11946)   # top straight, family 88
        self.assertEqual(writes[(264, 264)], 11945)   # Edge2 rounded cap shoulder
        self.assertEqual(writes[(272, 264)], 11946)   # top straight stays Edge3 between the shoulders
        self.assertEqual(writes[(272, 272)], 12206)   # interior variant 3
        self.assertEqual(result["native_instances"], [])
        self.assertEqual(result["native_colliders"], [])
        self.assertIn("start.path.water-lower.88-76-on-grass", result["recipes"])

    def test_path_over_earth_and_start_boundary_have_their_own_recipes(self):
        earth = plan(self.path_ir("path_on_earth", "earth"))
        self.assertEqual(earth["status"], "ready")
        lower = earth["native_maps"]["Floor_Lower"]["writes"]
        self.assertEqual(lower[0], {"local": {"x": 256, "y": 256}, "gid": 5348})
        self.assertEqual(len(earth["native_maps"]["Water_Lower"]["writes"]), 30)

        start = plan(self.path_ir("path_start_on_grass", "grass"))
        self.assertEqual(start["status"], "ready")
        water = {(item["local"]["x"], item["local"]["y"]): item["gid"] for item in start["native_maps"]["Water_Lower"]["writes"]}
        self.assertEqual(water[(272, 264)], 11946)   # Start north straight, family 88
        self.assertEqual(water[(264, 264)], 11945)   # Start Edge2 rounded cap shoulder
        self.assertEqual(water[(272, 272)], 12206)   # interior remains family 35
        self.assertEqual(set(PATH_RECIPES), {"path_on_earth", "path_start_on_grass"})
        self.assertEqual(set(RIBBON_RECIPES), {"path_ribbon_on_grass", "path_ribbon_on_earth"})

    def test_mixed_or_incomplete_path_context_is_blocked_without_partial_maps(self):
        document = self.path_ir()
        # Earth beneath one outer meadow boundary: the Start recipe and mixed-substrate boundaries are unverified.
        document["cells"][2]["visual_material"] = "earth"
        result = plan(document)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["native_maps"], {})
        self.assertTrue(any("continuous grass substrate" in item["reason"] for item in result["rejected"]))

        narrow = make_document("one-cell path", ORIGIN, {"x": 256, "y": 256, "width": 72, "height": 72}, [[0x00] * 9 for _ in range(9)])
        mats = {}
        for row in range(9):
            for column in range(9):
                mats["{},{}".format(256 + column * 8, 256 + row * 8)] = "path_start_on_grass" if row == 4 and 1 <= column <= 7 else "grass"
        result = plan(annotate_visual(narrow, mats))
        self.assertEqual((result["status"], result["native_maps"]), ("blocked", {}))
        self.assertTrue(any(item["status"] == "PARCIAL" and "opposite" in item["reason"] for item in result["rejected"]))

    def test_path_cell_without_its_neighbourhood_is_not_assumed_to_be_a_tip(self):
        document = make_document("path reaches window boundary", ORIGIN, {"x": 256, "y": 256, "width": 24, "height": 24}, [[0x48] * 3 for _ in range(3)])
        materials = {"{},{}".format(256 + c * 8, 256 + r * 8): "path_start_on_grass" for r in range(3) for c in range(3)}
        result = plan(annotate_visual(document, materials))
        self.assertEqual((result["status"], result["mapped_cells"], result["native_maps"]), ("blocked", 1, {}))
        self.assertEqual(result["rejected"][0]["status"], "PARCIAL")
        self.assertIn("window boundary", result["rejected"][0]["reason"])

    def shape_ir(self, material, substrate, size, occupied):
        rows = [[0x00] * size for _ in range(size)]
        materials = {}
        for row in range(size):
            for column in range(size):
                materials["{},{}".format(256 + column * 8, 256 + row * 8)] = material if (column, row) in occupied else substrate
        document = make_document("synthetic {} path geometry".format(material), ORIGIN, {"x": 256, "y": 256, "width": size * 8, "height": size * 8}, rows)
        return annotate_visual(document, materials)

    def test_cross_and_branch_intersections_use_real_neighbours_without_partial_maps(self):
        occupied = set()
        for row in range(1, 14):
            for column in range(1, 14):
                if (5 <= row <= 9) or (5 <= column <= 9):
                    occupied.add((column, row))
        result = plan(self.shape_ir("path_start_on_grass", "grass", 15, occupied))
        self.assertEqual((result["status"], result["mapped_cells"]), ("ready", 225))
        self.assertEqual(len(result["native_maps"]["Water_Lower"]["writes"]), len(occupied))
        self.assertEqual(len(result["native_maps"]["Floor_Lower"]["writes"]), 225)

    def test_two_cell_earth_ribbon_uses_edge2_caps_only_for_family_35(self):
        occupied = {(5, row) for row in range(2, 9)} | {(6, row) for row in range(2, 9)}
        earth = plan(self.shape_ir("path_on_earth", "earth", 12, occupied))
        self.assertEqual((earth["status"], len(earth["native_maps"]["Water_Lower"]["writes"])), ("ready", 14))
        writes = {(item["local"]["x"], item["local"]["y"]): item["gid"] for item in earth["native_maps"]["Water_Lower"]["writes"]}
        self.assertEqual(writes[(256 + 5 * 8, 256 + 2 * 8)], 11892)  # (36,76) SSE
        self.assertEqual(writes[(256 + 6 * 8, 256 + 2 * 8)], 11894)  # (38,76) SSW

        grass = plan(self.shape_ir("path_start_on_grass", "grass", 12, occupied))
        self.assertEqual((grass["status"], grass["native_maps"]), ("blocked", {}))
        self.assertTrue(any(item["status"] == "INCOMPATIBLE" and "two-cell grass cap" in item["reason"] for item in grass["rejected"]))

    def test_interior_only_one_cell_ribbon_is_available_but_must_remain_straight(self):
        for material, substrate in (("path_ribbon_on_grass", "grass"), ("path_ribbon_on_earth", "earth")):
            vertical = {(4, row) for row in range(2, 10)}
            result = plan(self.shape_ir(material, substrate, 12, vertical))
            self.assertEqual((result["status"], len(result["native_maps"]["Water_Lower"]["writes"])), ("ready", 8))
            allowed = {12205, 12049, 12204, 12206, 12361, 11891, 11895, 12047, 12051}
            self.assertTrue(all(item["gid"] in allowed for item in result["native_maps"]["Water_Lower"]["writes"]))

        bent = {(4, row) for row in range(2, 8)} | {(column, 7) for column in range(4, 9)}
        result = plan(self.shape_ir("path_ribbon_on_grass", "grass", 12, bent))
        self.assertEqual((result["status"], result["native_maps"]), ("blocked", {}))
        self.assertTrue(any("only while straight" in item["reason"] for item in result["rejected"]))

    def test_smooth_diagonal_is_enabled_only_for_family_35_over_earth(self):
        occupied = {(2 + step + column, 2 + step) for step in range(12) for column in range(3)}
        earth = plan(self.shape_ir("path_on_earth", "earth", 20, occupied))
        self.assertEqual((earth["status"], len(earth["native_maps"]["Water_Lower"]["writes"])), ("ready", 36))
        writes = {(item["local"]["x"], item["local"]["y"]): item["gid"] for item in earth["native_maps"]["Water_Lower"]["writes"]}
        self.assertEqual(writes[(256 + 2 * 8, 256 + 2 * 8)], 12203)  # closed tip uses west Edge3 side
        self.assertEqual(writes[(256 + 15 * 8, 256 + 13 * 8)], 12207)  # opposite tip uses east Edge3 side

        grass = plan(self.shape_ir("path_start_on_grass", "grass", 20, occupied))
        self.assertEqual((grass["status"], grass["native_maps"]), ("blocked", {}))
        self.assertTrue(any(item["status"] == "INCOMPATIBLE" and "stair-stepped zigzag" in item["reason"] for item in grass["rejected"]))

    def test_wrong_family_substrate_pairings_are_rejected_explicitly(self):
        soil_family_over_grass = plan(self.path_ir("path_on_grass", "grass"))
        self.assertEqual((soil_family_over_grass["status"], soil_family_over_grass["native_maps"]), ("blocked", {}))
        self.assertTrue(any(item["status"] == "PARCIAL" and "kGrowsSoilEdge" in item["reason"] for item in soil_family_over_grass["rejected"]))
        grass_family_over_earth = plan(self.path_ir("path_start_on_earth", "earth"))
        self.assertEqual((grass_family_over_earth["status"], grass_family_over_earth["native_maps"]), ("blocked", {}))
        self.assertTrue(any(item["status"] == "INCOMPATIBLE" and "green sawtooth fringe" in item["reason"] for item in grass_family_over_earth["rejected"]))


if __name__ == "__main__":
    unittest.main()
