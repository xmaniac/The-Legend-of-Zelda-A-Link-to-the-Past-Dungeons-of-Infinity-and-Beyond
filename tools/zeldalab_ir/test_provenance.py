"""The public converter folder contains source and aggregate documentation only."""
from __future__ import annotations

from pathlib import Path
import unittest


class ProvenanceTests(unittest.TestCase):
    def test_converter_folder_tracks_no_rom_asset_or_generated_output(self):
        folder = Path(__file__).resolve().parent
        files = [path for path in folder.rglob("*") if path.is_file() and "__pycache__" not in path.parts]
        self.assertTrue(files)
        self.assertEqual({path.suffix for path in files}, {".py", ".md"})
        forbidden = {".sfc", ".smc", ".rom", ".zip", ".dat", ".sav", ".srm", ".state", ".dmp", ".bin",
                     ".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".ogg", ".wav", ".json"}
        self.assertFalse([path.name for path in files if path.suffix.lower() in forbidden])

    def test_policy_is_explicit_about_runtime_data_and_metadata(self):
        text = (Path(__file__).resolve().parent / "POLITICA-DATOS.md").read_text(encoding="utf-8")
        for promise in ("El usuario final aporta su propia ROM legal", "Metadatos agregados de investigación",
                        "Nunca puede estar versionado", "directorio de datos del usuario", "No existe una excepción implícita"):
            self.assertIn(promise.lower(), text.lower())


if __name__ == "__main__":
    unittest.main()
