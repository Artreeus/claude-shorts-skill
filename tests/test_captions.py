from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "minimal-shorts" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from captions import ass_time, render_ass, split_cards  # noqa: E402
from common import compute_timeline, load_theme, read_json  # noqa: E402
from export_subtitles import render_srt, render_vtt  # noqa: E402


class TestCaptionsAndSubtitles(unittest.TestCase):
    def test_split_cards_respects_max_words_and_punctuation(self) -> None:
        words = [
            {"w": "Stop.", "s": 0.0, "e": 0.4},
            {"w": "Never", "s": 0.45, "e": 0.8},
            {"w": "pitch", "s": 0.8, "e": 1.1},
            {"w": "early", "s": 1.1, "e": 1.4},
            {"w": "again.", "s": 1.4, "e": 1.8},
        ]
        cards = split_cards(words)
        self.assertEqual([w["w"] for w in cards[0]], ["Stop."])
        self.assertLessEqual(max(len(c) for c in cards), 3)

    def test_ass_output_has_no_double_backslashes_and_valid_progress_bar(self) -> None:
        plan = read_json(ROOT_DIR / "examples" / "sample-cold-email" / "sample_plan.json")
        # Add a progress b-roll overlay on S03 to exercise ASS vector drawing
        plan["segments"][2]["type"] = "b-roll"
        plan["segments"][2]["broll"] = {"kind": "progress", "param": "60%"}

        theme = load_theme("warm-paper", "mono")
        offsets, _, _ = compute_timeline(plan)
        ass_text, card_times = render_ass(plan, theme, offsets, "Consolas")

        self.assertIn("Style: Cap,Consolas,62,", ass_text)
        self.assertIn("Style: Bar,Consolas,", ass_text)
        self.assertNotIn("\\\\fad", ass_text)
        self.assertNotIn("\\p(1)", ass_text)
        self.assertIn("\\p1", ass_text)
        self.assertIn("\\fs148", ass_text)  # B-roll hero keyword size
        self.assertIn("EVERYONE", ass_text)  # Hook upper-case applied
        self.assertGreater(len(card_times), 3)
        # First hook word at t ~ 0.0 must not be in card_times (rules.md § 8)
        self.assertGreater(min(card_times), 0.3)

    def test_all_five_modern_caption_styles_render_cleanly(self) -> None:
        base_plan = read_json(ROOT_DIR / "examples" / "sample-cold-email" / "sample_plan.json")
        offsets, _, _ = compute_timeline(base_plan)

        for style, marker in [
            ("minimal-pop", "\\fscx103"),
            ("pill-highlight", "\\bord10"),
            ("karaoke-glow", "Glow,,"),
            ("editorial-clean", "\\u1"),
            ("kinetic-stack", "\\move(540,"),
        ]:
            plan = read_json(ROOT_DIR / "examples" / "sample-cold-email" / "sample_plan.json")
            plan["theme"]["caption_style"] = style
            theme = load_theme("obsidian-neon", caption_style=style)
            ass_text, _ = render_ass(plan, theme, offsets, "Arial")
            self.assertIn(marker, ass_text, f"Expected {marker} in {style} ASS output")
            self.assertNotIn("\\\\fad", ass_text)

    def test_ass_time_rollover(self) -> None:
        self.assertEqual(ass_time(59.999), "0:01:00.00")
        self.assertEqual(ass_time(12.34), "0:00:12.34")

    def test_srt_and_vtt_sidecars(self) -> None:
        plan = read_json(ROOT_DIR / "examples" / "sample-cold-email" / "sample_plan.json")
        srt = render_srt(plan)
        vtt = render_vtt(plan)
        self.assertIn("00:00:", srt)
        self.assertIn("-->", srt)
        self.assertTrue(vtt.startswith("WEBVTT\n"))


if __name__ == "__main__":
    unittest.main()
