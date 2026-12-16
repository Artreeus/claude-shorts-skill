from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "minimal-shorts" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from common import read_json  # noqa: E402
from plan_edit import apply_notes, auto_plan, dedupe_words, tighten_ranges  # noqa: E402


class TestPlanEdit(unittest.TestCase):
    def setUp(self) -> None:
        self.sample_transcript = read_json(
            ROOT_DIR / "examples" / "sample-cold-email" / "sample_transcript.json"
        )

    def test_hook_always_placed_first(self) -> None:
        # Craft a transcript where sentence 2 is a dramatically stronger hook than sentence 1
        words = [
            {"w": "Well", "s": 0.1, "e": 0.4},
            {"w": "hello", "s": 0.4, "e": 0.8},
            {"w": "friends.", "s": 0.8, "e": 1.3},
            {"w": "Nobody", "s": 2.0, "e": 2.4},
            {"w": "talks", "s": 2.4, "e": 2.8},
            {"w": "about", "s": 2.8, "e": 3.1},
            {"w": "the", "s": 3.1, "e": 3.3},
            {"w": "$10,000", "s": 3.3, "e": 3.9},
            {"w": "mistake.", "s": 3.9, "e": 4.4},
            {"w": "Here", "s": 5.2, "e": 5.5},
            {"w": "is", "s": 5.5, "e": 5.7},
            {"w": "how", "s": 5.7, "e": 6.0},
            {"w": "to", "s": 6.0, "e": 6.2},
            {"w": "fix", "s": 6.2, "e": 6.5},
            {"w": "it.", "s": 6.5, "e": 6.9},
        ]
        sentences = [
            {"start": 0.1, "end": 1.3, "text": "Well hello friends.", "word_idx": 0},
            {"start": 2.0, "end": 4.4, "text": "Nobody talks about the $10,000 mistake.", "word_idx": 3},
            {"start": 5.2, "end": 6.9, "text": "Here is how to fix it.", "word_idx": 9},
        ]
        plan = auto_plan({"words": words, "sentences": sentences, "meta": {"source_duration": 8.0}}, 30.0, None)
        self.assertEqual(plan["segments"][0]["type"], "a-roll-hook")
        self.assertIn("$10,000", plan["segments"][0]["text"])
        hooks = [s for s in plan["segments"] if s["type"] == "a-roll-hook"]
        self.assertEqual(len(hooks), 1)

    def test_preroll_padding_and_pause_tightening(self) -> None:
        words = [
            {"w": "First", "s": 1.00, "e": 1.40},
            {"w": "word.", "s": 1.42, "e": 1.80},
            {"w": "After", "s": 3.80, "e": 4.10},  # 2.0s gap -> hard cut
        ]
        ranges, whoosh = tighten_ranges(words, source_duration=5.0)
        self.assertEqual(len(ranges), 2)
        self.assertAlmostEqual(ranges[0][0], 0.97, places=2)  # 30ms pre-roll
        self.assertEqual(whoosh, [False, True])

    def test_dedupe_words_collapses_stutter(self) -> None:
        words = [
            {"w": "the", "s": 1.0, "e": 1.2},
            {"w": "the", "s": 1.3, "e": 1.5},
            {"w": "point", "s": 1.55, "e": 1.9},
        ]
        deduped = dedupe_words(words)
        self.assertEqual(len(deduped), 2)
        self.assertEqual(deduped[0]["e"], 1.5)

    def test_apply_notes_is_idempotent_and_reanchors_dropped_segments(self) -> None:
        plan = auto_plan(self.sample_transcript, 32.0, "warm-paper")
        notes = read_json(ROOT_DIR / "examples" / "sample-cold-email" / "sample_notes.json")
        updated_once = apply_notes(copy.deepcopy(plan), notes)
        updated_twice = apply_notes(copy.deepcopy(updated_once), notes)

        self.assertEqual(len(updated_once["fullscreens"]), 1)
        self.assertEqual(len(updated_twice["fullscreens"]), 1)
        self.assertEqual(updated_twice["theme"]["palette"], "pure-dark")

        # Dropping S02 should re-anchor FS01 to S01 rather than leaving a broken 'after' reference
        drop_notes = {"drop": ["S02"]}
        after_drop = apply_notes(copy.deepcopy(updated_once), drop_notes)
        self.assertEqual(after_drop["fullscreens"][0]["after"], "S01")

    def test_zero_gap_sentences_never_duplicate_boundary_words(self) -> None:
        words = [
            {"w": "Cold", "s": 0.0, "e": 0.4},
            {"w": "email", "s": 0.4, "e": 0.8},
            {"w": "works.", "s": 0.8, "e": 1.2},
            {"w": "Last", "s": 1.2, "e": 1.5},
            {"w": "month", "s": 1.5, "e": 1.9},
            {"w": "proved", "s": 1.9, "e": 2.3},
            {"w": "it.", "s": 2.3, "e": 2.6},
        ]
        sentences = [
            {"start": 0.0, "end": 1.2, "text": "Cold email works.", "word_idx": 0},
            {"start": 1.2, "end": 2.6, "text": "Last month proved it.", "word_idx": 3},
        ]
        plan = auto_plan(
            {"words": words, "sentences": sentences, "meta": {"source_duration": 3.0}},
            30.0,
            None,
            keep_order=True,
        )
        combined = " ".join(s["text"] for s in plan["segments"])
        self.assertNotIn("Last Last", combined)


if __name__ == "__main__":
    unittest.main()
