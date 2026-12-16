from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "minimal-shorts" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from common import ffmpeg_ok, probe, read_json, write_json  # noqa: E402


@unittest.skipUnless(ffmpeg_ok(), "FFmpeg/ffprobe required for E2E video render test")
class TestPipelineEndToEnd(unittest.TestCase):
    def test_silencedetect_build_and_review_e2e(self) -> None:
        with tempfile.TemporaryDirectory(prefix="mshorts_e2e_") as tmp:
            work = Path(tmp)
            src_mp4 = work / "synthetic_input.mp4"

            # Synthesize a 12-second 1280x720 clip with two speech-like tone bursts separated by a 2.0s pause
            subprocess.run(
                [
                    "ffmpeg", "-nostdin", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=12",
                    "-f", "lavfi", "-i",
                    "sine=frequency=220:sample_rate=48000:duration=12",
                    "-af",
                    "volume='if(between(t,0.3,4.2)+between(t,6.4,11.2),0.35,0.0)':eval=frame",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k",
                    str(src_mp4),
                ],
                check=True,
            )

            script_txt = work / "script.txt"
            script_txt.write_text(
                "Everyone thinks cold email is dead. "
                "Last month we booked 23 calls from 40 messages. "
                "Relevance always beats volume.",
                encoding="utf-8",
            )

            transcript_json = work / "transcript.json"
            subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "transcribe.py"),
                    str(src_mp4),
                    "--fallback-silence",
                    "--script",
                    str(script_txt),
                    "--out",
                    str(transcript_json),
                ],
                check=True,
            )
            self.assertTrue(transcript_json.exists())

            plan_json = work / "plan.json"
            subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "plan_edit.py"),
                    str(transcript_json),
                    "--auto",
                    "--target",
                    "14",
                    "--out",
                    str(plan_json),
                ],
                check=True,
            )
            # Ensure a mid-timeline full-screen stat card is present to exercise Stage B + C
            plan = read_json(plan_json)
            if not plan.get("fullscreens"):
                plan["fullscreens"] = [{
                    "id": "FS01",
                    "kind": "stat",
                    "after": plan["segments"][0]["id"],
                    "hold": 1.8,
                    "text": "23 CALLS",
                    "sub": "from 40 messages",
                    "keyword": "23",
                    "frames": ["FS-029"],
                }]
                write_json(plan_json, plan)

            out_mp4 = work / "output" / "short.mp4"
            subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "build_video.py"),
                    str(src_mp4),
                    str(plan_json),
                    "--out",
                    str(out_mp4),
                ],
                check=True,
            )

            self.assertTrue(out_mp4.exists())
            self.assertTrue((work / "output" / "short-cover.jpg").exists())
            self.assertTrue((work / "output" / "short.srt").exists())

            info = probe(out_mp4)
            self.assertEqual(info["width"], 1080)
            self.assertEqual(info["height"], 1920)
            self.assertEqual(info["video_codec"], "h264")
            self.assertEqual(info["audio_codec"], "aac")
            self.assertAlmostEqual(info["fps"], 30.0, delta=0.5)

            review_dir = work / "review"
            subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "review.py"),
                    str(out_mp4),
                    str(plan_json),
                    "--out",
                    str(review_dir),
                ],
                check=True,
            )
            rev = read_json(review_dir / "review.json")
            self.assertGreaterEqual(len(rev["shots"]), 3)
            # Verify chronological shot ordering
            times = [s["t"] for s in rev["shots"]]
            self.assertEqual(times, sorted(times))


if __name__ == "__main__":
    unittest.main()
