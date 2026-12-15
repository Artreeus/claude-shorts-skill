from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "minimal-shorts" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from common import compute_timeline, hex_to_ass, load_theme, resolve_font, resolve_font_file  # noqa: E402


class TestCommonHelpers(unittest.TestCase):
    def test_hex_to_ass_bgr_and_alpha(self) -> None:
        # #E03616 -> R=E0, G=36, B=16 -> BGR=1636E0, alpha=1.0 -> AA=00
        self.assertEqual(hex_to_ass("#E03616", 1.0), "&H001636E0")
        self.assertEqual(hex_to_ass("#FAF9F6", 0.0), "&HFFF6F9FA")
        self.assertEqual(hex_to_ass("#fff", 1.0), "&H00FFFFFF")
        with self.assertRaises(ValueError):
            hex_to_ass("#GGGGGG")

    def test_load_theme_defaults_and_overrides(self) -> None:
        t = load_theme()
        self.assertEqual(t["name"], "warm-paper")
        self.assertEqual(t["font_family"], "mono")
        dark = load_theme("pure-dark", "mono")
        self.assertEqual(dark["bg"], "#0A0A0A")
        self.assertEqual(dark["font_family"], "mono")

    def test_font_resolution_returns_string(self) -> None:
        for fam in ("mono", "grotesk"):
            resolved = resolve_font(fam)
            self.assertTrue(isinstance(resolved, str) and len(resolved) > 0)
            ffile = resolve_font_file(fam)
            if ffile is not None:
                self.assertTrue(Path(ffile).exists())

    def test_compute_timeline_handles_multiple_fullscreens(self) -> None:
        plan = {
            "segments": [
                {"id": "S01", "src_start": 0.0, "src_end": 2.5},
                {"id": "S02", "src_start": 3.0, "src_end": 7.0},
            ],
            "fullscreens": [
                {"id": "FS01", "after": "S01", "kind": "stat", "text": "92%", "hold": 2.0},
                {"id": "FS02", "after": "S01", "kind": "statement", "text": "KEY", "hold": 1.5},
            ],
        }
        offsets, scenes, total = compute_timeline(plan)
        self.assertEqual(offsets["S01"], 0.0)
        self.assertEqual(len(scenes), 2)
        self.assertEqual(scenes[0]["start"], 2.5)
        self.assertEqual(scenes[1]["start"], 4.5)
        self.assertEqual(offsets["S02"], 6.0)
        self.assertEqual(total, 10.0)


if __name__ == "__main__":
    unittest.main()
