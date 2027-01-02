"""Catalog invariants and the boundary between identified and enabled native data."""
from __future__ import annotations

import unittest
from pathlib import Path

from doib_adapter import RECIPES, plan
from terrain_catalog import CATALOG, SHEET_COLUMNS, STATUSES, gid, status_counts, validate_catalog
from zeldalab_ir import make_document
from test_contract import ORIGIN, WINDOW, synthetic_rows


class TerrainCatalogTests(unittest.TestCase):
    def test_catalog_has_the_twenty_four_attributes_of_the_screen(self):
        self.assertEqual(validate_catalog(), CATALOG)
        self.assertEqual(len(CATALOG), 24)
        self.assertEqual(sum(entry["cells_0x2C"] for entry in CATALOG.values()), 4096)
        self.assertEqual(set(STATUSES), {"VERIFICADA", "IDENTIFICADA", "PARCIAL", "DESCONOCIDA", "INCOMPATIBLE"})
        self.assertEqual(status_counts(), {"VERIFICADA": 0, "IDENTIFICADA": 3, "PARCIAL": 4, "DESCONOCIDA": 17, "INCOMPATIBLE": 0})

    def test_each_attribute_keeps_engine_direction_and_original_context(self):
        for code in list(range(0x10, 0x14)) + list(range(0x18, 0x1C)):
            direction = CATALOG[code]["direction"]
            self.assertEqual(direction["selector"], code & 3)
            self.assertEqual(direction["diag_state"], [4, 0, 6, 2][code & 3])
            self.assertEqual(direction["diagonal_tile"], code >= 0x18)
        for code in range(0x28, 0x30):
            entry = CATALOG[code]
            self.assertEqual(entry["direction"]["selector"], code & 7)
            self.assertTrue(entry["direction"]["detector_mask"])
        self.assertEqual(CATALOG[0x50]["collision"], "blocked_while_present")
        self.assertEqual(CATALOG[0x52]["collision"], "blocked_while_present")
        self.assertIn("temporalmente", CATALOG[0x50]["meaning"])

    def test_native_gid_formula_and_verified_surface_candidates_agree_with_adapter(self):
        self.assertEqual(SHEET_COLUMNS, 156)
        self.assertEqual(gid(94, 86), 13510)
        earth = CATALOG[0x00]["native_candidates"][0]
        grass = CATALOG[0x00]["native_candidates"][1]
        self.assertEqual(earth["status"], "VERIFICADA")
        self.assertEqual(grass["status"], "VERIFICADA")
        self.assertEqual(earth["gids"], RECIPES[("floor.ordinary", "earth")]["layers"][0]["pattern"])
        self.assertEqual(grass["gids"], RECIPES[("floor.ordinary", "grass")]["layers"][0]["pattern"])
        self.assertEqual((earth["layer"], grass["layer"]), ("TMID_Floor_Lower", "TMID_Floor_Lower"))

    def test_water_stays_partial_while_both_path_families_are_verified_in_the_catalog(self):
        water = CATALOG[0x08]["native_candidates"][0]
        self.assertEqual((water["status"], water["sheet_origin"], water["size_tiles"]), ("PARCIAL", [86, 0], [2, 2]))
        self.assertEqual((water["visual_verified"], water["gameplay_verified"]), (False, False))
        self.assertEqual(water["gids"], [[86, 87], [242, 243]])
        self.assertEqual(water["border_gids_by_case"], {
            "TL": 398, "T": 400, "TR": 399, "L": 556, "R": 401, "BL": 554, "B": 557, "BR": 555,
            "inner_TL": 402, "inner_TR": 403, "inner_BL": 558, "inner_BR": 559,
        })
        paths = CATALOG[0x00]["native_candidates"][2]
        self.assertEqual((paths["status"], paths["sheet_origin"], paths["size_tiles"]), ("VERIFICADA", [35, 76], [5, 5]))
        self.assertEqual((paths["gids"][0], paths["gids"][-1]), (gid(35, 76), gid(39, 80)))
        self.assertEqual(paths["straight_cells"], {"N": gid(37, 76), "E": gid(39, 78), "S": gid(37, 80), "W": gid(35, 78)})
        start = CATALOG[0x00]["native_candidates"][3]
        self.assertEqual((start["status"], start["layer"]), ("VERIFICADA", "TMID_Water_Lower over native grass only"))
        self.assertEqual(start["straight_cells"], {"N": gid(90, 76), "E": gid(92, 78), "S": gid(90, 80), "W": gid(88, 78)})
        self.assertEqual(CATALOG[0x27]["native_candidates"][0]["gids"][0], gid(93, 76))
        self.assertEqual(CATALOG[0x50]["native_candidates"][0]["gids"][0], gid(40, 76))
        self.assertEqual(RECIPES.keys(), {("floor.ordinary", "earth"), ("floor.ordinary", "grass")})

    def test_rejected_semantics_expose_the_catalog_status(self):
        result = plan(make_document("catalog statuses", ORIGIN, WINDOW, synthetic_rows()))
        statuses = {entry["semantic"]: entry["status"] for entry in result["rejected"]}
        self.assertEqual(statuses["floor.ordinary / no visual evidence"], "PARCIAL")
        self.assertEqual(statuses["deep_water / water"], "PARCIAL")
        self.assertEqual(statuses["solid.architecture_or_rock / no visual evidence"], "IDENTIFICADA")
        self.assertEqual(statuses["obstacle.woodland / no visual evidence"], "IDENTIFICADA")
        self.assertEqual(statuses["obstacle.interactive_foliage / no visual evidence"], "PARCIAL")
        self.assertEqual(statuses["obstacle.round_stone / no visual evidence"], "DESCONOCIDA")
        self.assertEqual(statuses["grade.slope_directional / no visual evidence"], "DESCONOCIDA")
        self.assertEqual(statuses["grade.ledge_directional / no visual evidence"], "DESCONOCIDA")
        self.assertEqual(result["terrain_catalog"], "zlab-terrain-catalog/1.3")
        self.assertEqual(result["adapter_contract"], "zlab-ir-to-doib/1.7")

    def test_water_annotation_never_leaks_an_unverified_gid_into_a_plan(self):
        document = make_document("water only", ORIGIN, {"x": 424, "y": 0, "width": 8, "height": 8}, [[0x08]])
        result = plan(document)
        self.assertEqual((result["status"], result["mapped_cells"], result["native_maps"]), ("blocked", 0, {}))
        self.assertEqual(result["rejected"][0]["status"], "INCOMPATIBLE")
        self.assertEqual(result["rejected"][0]["verification"], {"visual_verified": False, "gameplay_verified": False})
        self.assertIn("swim_only", result["rejected"][0]["reason"])
        self.assertEqual(result["rejected"][0]["examples"][0]["water_access"]["without"], "blocked")
        self.assertNotIn("native.water.blue-86", result["equivalence"]["visual_verified"])
        self.assertNotIn("native.water.blue-86", result["equivalence"]["gameplay_verified"])

    def test_shallow_water_is_not_folded_into_deep_water_or_walkable_ground(self):
        document = make_document("shallow water", ORIGIN, {"x": 0, "y": 0, "width": 8, "height": 8}, [[0x09]])
        result = plan(document)
        self.assertEqual((result["status"], result["mapped_cells"], result["native_maps"]), ("blocked", 0, {}))
        entry = result["rejected"][0]
        self.assertEqual((entry["semantic"], entry["status"]), ("shallow_water / water", "PARCIAL"))
        self.assertEqual(entry["verification"], {"visual_verified": False, "gameplay_verified": False})
        self.assertEqual(entry["examples"][0]["water_access"], {"requirement": "none", "without": "walkable", "with": "walkable", "progression_gated": False})
        self.assertEqual([row["origin"] for row in result["equivalence"]["water_matrix"]], ["0x08", "0x09"])

    def test_all_native_blue_styles_remain_unverified_after_controlled_captures(self):
        document = make_document("style catalogue", ORIGIN, {"x": 0, "y": 0, "width": 8, "height": 8}, [[0x08]])
        styles = plan(document)["equivalence"]["water_styles"]
        self.assertEqual(set(styles), {"kRiver", "kPool", "kMoat", "kPrison", "kSewer", "kTemple", "kLair"})
        self.assertTrue(all(style["liquid"] == "kBlue" for style in styles.values()))
        self.assertTrue(all(not style["visual_verified"] and not style["gameplay_verified"] for style in styles.values()))
        self.assertEqual([name for name, style in styles.items() if style["own_bed"]], ["kRiver", "kPool", "kMoat"])
        self.assertEqual(styles["kRiver"]["status"], "PARCIAL")
        expected_floors = {"kPool": 1, "kTemple": 9, "kSewer": 5, "kPrison": 3, "kMoat": 0, "kLair": 11}
        self.assertEqual({name: styles[name]["lab_floor"] for name in expected_floors}, expected_floors)
        self.assertFalse(styles["kRiver"]["rendered"])
        self.assertTrue(all(style["rendered"] for name, style in styles.items() if name != "kRiver"))
        self.assertTrue(all(style["status"] == "IDENTIFICADO" for name, style in styles.items() if name != "kRiver"))

    def test_lab_water_fill_uses_the_native_interior_rows_only(self):
        source = (Path(__file__).resolve().parents[2] / "game/scripts/NovaZeldaLabCleanRoom.gml").read_text(encoding="utf-8")
        self.assertIn("GetTileID(86 + (_x mod 2), (((_room.y div 8) + _y) mod 2))", source)
        self.assertNotIn("GetTileID(86 + (_x mod 2), 86 +", source)
        self.assertEqual([row * 156 + column for row in (0, 1) for column in (86, 87)], [86, 87, 242, 243])

    def test_geometry_campaign_keeps_broken_cases_out_of_the_continuous_set(self):
        document = make_document("geometry catalogue", ORIGIN, {"x": 0, "y": 0, "width": 8, "height": 8}, [[0x08]])
        geometries = plan(document)["equivalence"]["water_geometries"]
        self.assertEqual(len(geometries), 20)
        self.assertEqual({name for name, case in geometries.items() if not case["continuous"]}, {"linked", "canal-narrow"})
        self.assertEqual(sum(case["continuous"] for case in geometries.values()), 18)
        self.assertTrue(all(not case["visual_verified"] and not case["gameplay_verified"] for case in geometries.values()))


if __name__ == "__main__":
    unittest.main()
