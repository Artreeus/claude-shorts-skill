from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "minimal-shorts" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from auto_reframe import detect_subject_offset  # noqa: E402
from build_video import render_scene_png, synthesize_ambient_bed  # noqa: E402
from common import ffmpeg_ok, load_theme, read_json  # noqa: E402
from social_pack import generate_social_pack, render_social_markdown  # noqa: E402


class TestModernStudioFeatures(unittest.TestCase):
    def test_six_presets_and_ten_palettes_load(self) -> None:
        for preset in (
            "creator-viral",
            "minimal-classic",
            "ai-tech",
            "podcast-editorial",
            "documentary-vox",
            "cupertino-clean",
        ):
            t = load_theme(preset=preset)
            self.assertIn("caption_style", t)
            self.assertIn("bg", t)

        for pal in (
            "warm-paper",
            "obsidian-neon",
            "linear-violet",
            "apple-keynote",
            "monochrome-ink",
            "sunset-studio",
            "pure-dark",
            "mint-clinic",
            "sand-editorial",
            "ink-highcontrast",
        ):
            t = load_theme(palette=pal)
            self.assertEqual(t["name"], pal)

    def test_retention_scorecard_and_social_pack(self) -> None:
        plan = read_json(ROOT_DIR / "examples" / "sample-cold-email" / "sample_plan.json")
        pack = generate_social_pack(plan)
        sc = pack["retention_scorecard"]
        self.assertGreaterEqual(sc["score"], 75)
        self.assertEqual(len(sc["breakdown"]), 6)
        self.assertEqual(len(pack["ab_titles"]), 3)
        for platform in ("youtube_shorts", "tiktok", "instagram_reels", "linkedin"):
            self.assertIn(platform, pack["platforms"])
        md = render_social_markdown(pack)
        self.assertIn("Retention Scorecard", md)

    def test_studio_scene_png_and_ambient_bed_synthesis(self) -> None:
        with tempfile.TemporaryDirectory(prefix="mshorts_modern_") as tmp:
            work = Path(tmp)
            theme = load_theme(preset="creator-viral")
            png = work / "stat_card.png"
            render_scene_png(
                {"kind": "stat", "text": "94%", "sub": "viewer completion rate", "keyword": "94%"},
                theme,
                theme["font_family"],
                png,
            )
            self.assertTrue(png.exists() and png.stat().st_size > 10_000)

            quote_png = work / "quote_card.png"
            render_scene_png(
                {"kind": "quote", "text": "Relevance beats volume every time.", "sub": "— Founder", "keyword": "Relevance"},
                theme,
                theme["font_family"],
                quote_png,
            )
            self.assertTrue(quote_png.exists())

            bed_wav = synthesize_ambient_bed(4.0, work / "bed.wav")
            self.assertTrue(bed_wav.exists() and bed_wav.stat().st_size > 100_000)

    @unittest.skipUnless(ffmpeg_ok(), "FFmpeg required for auto_reframe test")
    def test_auto_reframe_detects_left_biased_subject(self) -> None:
        with tempfile.TemporaryDirectory(prefix="mshorts_rf_") as tmp:
            clip = Path(tmp) / "left_speaker.mp4"
            # Solid dark background with warm moving subject box on the left side (x=140..360 of 1280)
            subprocess.run(
                [
                    "ffmpeg", "-nostdin", "-v", "error", "-y",
                    "-f", "lavfi",
                    "-i",
                    "color=c=0x101014:s=1280x720:r=15:d=2,"
                    "drawbox=x='160+20*sin(4*t)':y=140:w=220:h=340:color=0xE2A88C@1:t=fill,"
                    "drawbox=x='210+20*sin(4*t)':y=200:w=120:h=40:color=0x111111@1:t=fill",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    str(clip),
                ],
                check=True,
            )
            res = detect_subject_offset(clip, samples=5)
            self.assertLess(res["offset_x"], 0.35, f"Expected left-biased offset_x < 0.35, got {res}")


if __name__ == "__main__":
    unittest.main()
