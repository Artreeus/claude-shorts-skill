from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "minimal-shorts" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from common import read_json  # noqa: E402
from doctor import run_diagnostics  # noqa: E402
from validate import validate_assets, validate_notes, validate_plan, validate_transcript  # noqa: E402


class TestValidateAndAssets(unittest.TestCase):
    def test_bundled_assets_pass_strict_validation(self) -> None:
        errors, warnings = validate_assets()
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_sample_artifacts_pass_validation(self) -> None:
        ex_dir = ROOT_DIR / "examples" / "sample-cold-email"
        e_t, _ = validate_transcript(read_json(ex_dir / "sample_transcript.json"))
        e_p, _ = validate_plan(read_json(ex_dir / "sample_plan.json"))
        e_n, _ = validate_notes(read_json(ex_dir / "sample_notes.json"))
        self.assertEqual(e_t, [])
        self.assertEqual(e_p, [])
        self.assertEqual(e_n, [])

    def test_validator_catches_misplaced_hook_and_orphan_fullscreen(self) -> None:
        bad_plan = {
            "theme": {"palette": "warm-paper"},
            "segments": [
                {"id": "S01", "type": "a-roll", "src_start": 0.0, "src_end": 2.0, "words": []},
                {"id": "S02", "type": "a-roll-hook", "src_start": 2.0, "src_end": 4.0, "words": []},
            ],
            "fullscreens": [
                {"id": "FS01", "kind": "stat", "after": "S99", "hold": 2.0, "text": "99%"},
            ],
        }
        errors, _ = validate_plan(bad_plan)
        self.assertTrue(any("first segment" in e for e in errors))
        self.assertTrue(any("non-existent 'after'" in e for e in errors))

    def test_doctor_diagnostics_report_structure(self) -> None:
        rep = run_diagnostics()
        self.assertIn("ok", rep)
        self.assertIn("checks", rep)
        self.assertTrue(rep["ok"], f"Required checks failed: {rep['checks']}")


if __name__ == "__main__":
    unittest.main()
