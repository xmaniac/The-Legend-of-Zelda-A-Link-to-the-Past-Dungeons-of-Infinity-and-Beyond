"""Contract tests for the first verified Zelda IR -> DoIB water recipe."""
from __future__ import annotations

import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest

from doib_adapter import (
    _BLUE_WATER_BORDER_CASES, _BLUE_WATER_BORDERS, _RECTANGULAR_WATER_RECIPE,
    _blue_water_border_case, main, plan,
)
from terrain_catalog import CATALOG, gid, validate_catalog
from zeldalab_ir import validate, make_document


ORIGIN = (2048, 2560)
RECIPE = _RECTANGULAR_WATER_RECIPE["name"]
WATER_GIDS = {86, 87, 242, 243}


def basin(columns, rows, world_origin=ORIGIN, window_x=0, window_y=0):
    return make_document(
        "synthetic water fixture", world_origin,
        {"x": window_x, "y": window_y, "width": columns * 8, "height": rows * 8},
        [[0x08] * columns for _ in range(rows)],
    )


def writes_by_position(result, layer):
    return {(item["local"]["x"], item["local"]["y"]): item["gid"]
            for item in result["native_maps"][layer]["writes"]}


class WaterAdapterTests(unittest.TestCase):
    def assert_blocked_without_maps(self, result):
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["mapped_water_cells"], 0)
        self.assertEqual(result["native_maps"], {})
        self.assertEqual(result["native_instances"], [])
        self.assertEqual(result["native_colliders"], [])
        self.assertIsNone(result["water_translation"]["recipe"])
        self.assertFalse(result["water_translation"]["visual_verified"])
        self.assertFalse(result["water_translation"]["gameplay_verified"])

    def test_rectangle_and_square_apply_one_explicit_versioned_recipe(self):
        rectangular = plan(basin(4, 3))
        for result, geometry, columns, rows in ((rectangular, "rectangular_basin", 4, 3),
                                                (plan(basin(3, 3)), "square", 3, 3)):
            self.assertEqual((result["status"], result["cells"], result["mapped_cells"]),
                             ("ready", columns * rows, columns * rows))
            self.assertEqual(result["adapter_contract"], "zlab-ir-to-doib/1.7")
            self.assertEqual(result["terrain_catalog"], "zlab-terrain-catalog/1.3")
            self.assertEqual(result["water_translation"], {
                "contract": "zlab-water-recipes/1.0", "style": "kTemple", "status": "applied", "recipe": RECIPE,
                "geometry": geometry, "columns": columns, "rows": rows, "water_cells": columns * rows,
                "visual_verified": True, "gameplay_verified": False,
            })
            self.assertEqual((result["mapped_water_cells"], result["native_instances"], result["native_colliders"]),
                             (columns * rows, [], []))
            recipe = result["recipes"][RECIPE]
            self.assertEqual((recipe["recipe_contract"], recipe["style"], recipe["liquid"]),
                             ("zlab-water-recipes/1.0", "kTemple", "kBlue"))
            self.assertEqual((recipe["visual_verified"], recipe["gameplay_verified"]), (True, False))
            self.assertEqual(recipe["minimum_cells"], [3, 3])
            self.assertIn("outside it must be dry", recipe["isolation"])
            self.assertEqual(recipe["selection"]["level_floor"], 9)
            self.assertEqual(recipe["selection"]["room_context"], "interior")
            self.assertFalse(recipe["selection"]["outdoors"])
            self.assertEqual([layer["map"] for layer in recipe["layers"]], ["Floor_Lower", "Water_Lower"])
            self.assertEqual(recipe["layers"][1]["tmid"], "TMID_Water_Lower")
            self.assertIn(RECIPE, result["equivalence"]["visual_verified"])
            self.assertNotIn(RECIPE, result["equivalence"]["gameplay_verified"])
            self.assertTrue(result["equivalence"]["water_styles"]["kTemple"]["verified_visual_recipes"] == [RECIPE])
            self.assertFalse(result["equivalence"]["water_styles"]["kTemple"]["visual_verified"])
        self.assertEqual(rectangular["water_translation"]["geometry"], "rectangular_basin")

    def test_four_by_three_writes_the_native_bed_and_all_eight_convex_border_tiles(self):
        result = plan(basin(4, 3))
        self.assertEqual(set(result["native_maps"]), {"Floor_Lower", "Water_Lower"})
        self.assertEqual((result["native_maps"]["Floor_Lower"]["tmid"], len(result["native_maps"]["Floor_Lower"]["writes"])),
                         ("TMID_Floor_Lower", 12))
        self.assertEqual((result["native_maps"]["Water_Lower"]["tmid"], len(result["native_maps"]["Water_Lower"]["writes"])),
                         ("TMID_Water_Lower", 12))
        bed = writes_by_position(result, "Floor_Lower")
        expected_bed = [[8156, 8157, 8156, 8157], [8312, 8313, 8312, 8313], [8156, 8157, 8156, 8157]]
        self.assertEqual([[bed[(column * 8, row * 8)] for column in range(4)] for row in range(3)], expected_bed)
        water = writes_by_position(result, "Water_Lower")
        self.assertEqual([water[(column * 8, row * 8)] for row in range(3) for column in range(4)], [
            398, 400, 400, 399,
            556, 243, 242, 401,
            554, 557, 557, 555,
        ])
        self.assertEqual(set(water), {(column * 8, row * 8) for row in range(3) for column in range(4)})

    def test_three_by_three_square_has_one_interior_cell_and_eight_outer_corners_or_sides(self):
        water = writes_by_position(plan(basin(3, 3)), "Water_Lower")
        self.assertEqual([water[(column * 8, row * 8)] for row in range(3) for column in range(3)], [
            398, 400, 399,
            556, 243, 401,
            554, 557, 555,
        ])

    def test_all_twelve_native_border_predicates_map_to_the_documented_blue_water_gids(self):
        # One dry/water neighbourhood for each final case. Bit order matches _blue_water_border_case:
        # top, left, right, bottom, top-left, top-right, bottom-left, bottom-right.
        examples = {
            1: 140, 2: 206, 3: 8, 4: 173, 5: 9, 6: 4,
            7: 6, 8: 0, 9: 3, 10: 5, 11: 10, 12: 12,
        }
        expected = {"TL": 398, "T": 400, "TR": 399, "L": 556, "R": 401, "BL": 554, "B": 557, "BR": 555,
                    "inner_TL": 402, "inner_TR": 403, "inner_BL": 558, "inner_BR": 559}
        self.assertEqual(validate_catalog(), CATALOG)
        documented = CATALOG[0x08]["native_candidates"][0]["border_gids_by_case"]
        self.assertEqual(documented, expected)
        self.assertEqual({name: _BLUE_WATER_BORDERS[name] for name in expected}, expected)
        for case, mask in examples.items():
            neighbours = [bool(mask & (1 << bit)) for bit in range(8)]
            self.assertEqual(_blue_water_border_case(*neighbours), case)
            name = _BLUE_WATER_BORDER_CASES[case]
            self.assertEqual(_BLUE_WATER_BORDERS[name], expected[name])
            self.assertEqual(gid(*({"TL": (86, 2), "T": (88, 2), "TR": (87, 2), "L": (88, 3), "R": (89, 2),
                                    "BL": (86, 3), "B": (89, 3), "BR": (87, 3), "inner_TL": (90, 2),
                                    "inner_TR": (91, 2), "inner_BL": (90, 3), "inner_BR": (91, 3)}[name])), expected[name])

    def test_interior_phase_uses_rectangle_column_and_native_room_row_not_source_world(self):
        # Odd world row plus odd rectangle-relative column distinguish both inputs from the native target phase.
        result = plan(basin(4, 4, world_origin=(2048, 2568), window_x=8, window_y=0))
        water = writes_by_position(result, "Water_Lower")
        self.assertEqual([water[(8 + column * 8, 8)] for column in (1, 2)], [243, 242])
        self.assertEqual([water[(8 + column * 8, 16)] for column in (1, 2)], [87, 86])
        bed = writes_by_position(result, "Floor_Lower")
        # Floor parity follows the local IR tile coordinate (cell 2 even, row 1 odd), independently of basin column 1.
        self.assertEqual(bed[(16, 8)], 8312)

    def test_every_other_style_is_rejected_without_substitution_or_partial_maps(self):
        for style, expected_status in (("kRiver", "PARCIAL"), ("kPool", "IDENTIFICADO"),
                                       ("kSewer", "IDENTIFICADO"), ("kPrison", "IDENTIFICADO"),
                                       ("kMoat", "IDENTIFICADO"), ("kLair", "IDENTIFICADO")):
            result = plan(basin(4, 3), water_style=style)
            self.assert_blocked_without_maps(result)
            self.assertEqual(result["water_translation"]["status"], expected_status)
            self.assertEqual(result["water_translation"]["style"], style)
            self.assertEqual(result["rejected"][0]["status"], expected_status)
            self.assertEqual(result["rejected"][0]["water_style"], style)
            self.assertIn("no se aproxima", result["rejected"][0]["reason"])
        unknown = plan(basin(4, 3), water_style="kLava")
        self.assert_blocked_without_maps(unknown)
        self.assertEqual(unknown["water_translation"]["status"], "INCOMPATIBLE")
        self.assertIn("desconocido", unknown["rejected"][0]["reason"])

    def test_mixed_or_non_rectangular_window_is_not_turned_into_a_partial_basin(self):
        document = basin(4, 4)
        for row, column in ((1, 1), (1, 2), (2, 1)):
            document["cells"][row * 4 + column]["source_attribute"] = "0x00"
            document["cells"][row * 4 + column].update({"semantic": "floor.ordinary", "collision": "walkable",
                                                          "visual_material": None, "water_access": None,
                                                          "water_context": None})
        validate(document)
        result = plan(document)
        self.assert_blocked_without_maps(result)
        self.assertEqual(result["water_translation"]["status"], "PARCIAL")
        self.assertEqual(result["rejected"][0]["semantic"], "deep_water / water")
        self.assertIn("ventana completa", result["rejected"][0]["reason"])

    def test_one_and_two_cell_widths_are_incompatible_in_either_axis(self):
        for columns, rows in ((1, 3), (2, 3), (3, 1), (3, 2), (2, 2)):
            result = plan(basin(columns, rows))
            self.assert_blocked_without_maps(result)
            self.assertEqual(result["water_translation"]["status"], "INCOMPATIBLE")
            entry = result["rejected"][0]
            self.assertEqual((entry["semantic"], entry["status"]), ("deep_water / water", "INCOMPATIBLE"))
            self.assertIn("3 x 3", entry["reason"])
            self.assertIn("swim_only", entry["reason"])

    def test_shallow_water_stays_outside_the_deep_water_recipe(self):
        document = make_document("shallow crop", ORIGIN, {"x": 0, "y": 0, "width": 32, "height": 24},
                                 [[0x09] * 4 for _ in range(3)])
        result = plan(document)
        self.assertEqual((result["status"], result["native_maps"], result["mapped_water_cells"]), ("blocked", {}, 0))
        self.assertIsNone(result["water_translation"])
        self.assertEqual(result["rejected"][0]["semantic"], "shallow_water / water")
        self.assertFalse(result["rejected"][0]["verification"]["visual_verified"])
        self.assertFalse(result["rejected"][0]["verification"]["gameplay_verified"])

    def test_plan_keeps_swim_only_access_and_emits_liquid_tiles_without_vegetation_or_colliders(self):
        document = basin(4, 3)
        before = copy.deepcopy(document)
        result = plan(document)
        self.assertEqual(document, before)
        water_cells = [item for item in validate(document) if item["semantic"] == "deep_water"]
        self.assertEqual(len(water_cells), 12)
        self.assertTrue(all(item["collision"] == "swim_only" for item in water_cells))
        self.assertTrue(all(item["water_access"] == {
            "requirement": "swimming_ability", "without": "blocked", "with": "swim_only", "progression_gated": True,
        } for item in water_cells))
        emitted_water = {item["gid"] for item in result["native_maps"]["Water_Lower"]["writes"]}
        self.assertTrue(emitted_water <= WATER_GIDS | set(_BLUE_WATER_BORDERS.values()))
        self.assertEqual(result["recipes"][RECIPE]["liquid"], "kBlue")
        self.assertIn("none inside", result["recipes"][RECIPE]["vegetation"])
        self.assertEqual((result["native_instances"], result["native_colliders"]), ([], []))
        self.assertFalse(result["water_translation"]["gameplay_verified"])

    def test_emitted_water_positions_are_blue_liquid_and_the_bed_avoids_the_native_grass_patch(self):
        source = (Path(__file__).resolve().parents[2] / "engine/view/sheet.cpp").read_text(encoding="utf-8")
        self.assertIn("constexpr int kFirst = 86, kWide = 6, kMoat = 93;", source)
        self.assertIn("if (at.row < 4 && at.column >= kFirst && at.column < kFirst + 3 * kWide)", source)
        self.assertIn("{84, 86, 17, 8, Matter::kGrass}", source)
        result = plan(basin(4, 4))
        water = writes_by_position(result, "Water_Lower")
        for number in set(water.values()):
            tile_row, tile_column = divmod(number, 156)
            self.assertLess(tile_row, 4)
            self.assertTrue(86 <= tile_column < 86 + 6, "water must fall in Sheet::liquid's kBlue column group")
        bed = writes_by_position(result, "Floor_Lower")
        for number in set(bed.values()):
            tile_row, tile_column = divmod(number, 156)
            self.assertFalse(84 <= tile_column < 84 + 17 and 86 <= tile_row < 86 + 8,
                             "MeadowBuilder grows grass only where Sheet::matter is Matter::kGrass")
        self.assertEqual(result["native_instances"], [])

    def test_plan_is_byte_reproducible_and_cli_exposes_the_style_selector(self):
        first, second = plan(basin(4, 3)), plan(basin(4, 3))
        encode = lambda value: json.dumps(value, indent=2, sort_keys=True) + "\n"
        self.assertEqual(encode(first), encode(second))
        self.assertEqual(first["ir_digest"], second["ir_digest"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "synthetic-water.ir.json"
            path.write_text(json.dumps(basin(4, 3)), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main([str(path), "--water-style", "kPool"]), 3)
            rejected = json.loads(output.getvalue())
            self.assertEqual((rejected["status"], rejected["water_translation"]["style"]), ("blocked", "kPool"))


if __name__ == "__main__":
    unittest.main()
