from __future__ import annotations

import json
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "minimal-shorts" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import make_sfx  # noqa: E402


class TestProceduralSfx(unittest.TestCase):
    def test_sfx_regeneration_produces_24_valid_wavs(self) -> None:
        with tempfile.TemporaryDirectory(prefix="mshorts_sfx_test_") as tmp:
            out_dir = Path(tmp)
            meta = []
            for name, family, gen, level in make_sfx.SOUND_SPECS:
                y = gen()
                dur = make_sfx.write_wav(out_dir / f"{name}.wav", y)
                meta.append({
                    "name": name,
                    "family": family,
                    "file": f"{name}.wav",
                    "duration": round(dur, 3),
                    "default_level_db": level,
                })
            (out_dir / "sfx.json").write_text(json.dumps({"sounds": meta}), encoding="utf-8")

            wavs = list(out_dir.glob("*.wav"))
            self.assertEqual(len(wavs), 24)
            self.assertEqual(len(meta), 24)

            for wav_path in wavs:
                with wave.open(str(wav_path), "rb") as w:
                    self.assertEqual(w.getnchannels(), 1)
                    self.assertEqual(w.getsampwidth(), 2)
                    self.assertEqual(w.getframerate(), 48000)
                    frames = w.readframes(w.getnframes())
                    samples = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32767.0
                    peak = float(np.max(np.abs(samples)))
                    # Normalised to -6 dBFS (0.50 linear amplitude)
                    self.assertAlmostEqual(peak, 0.5, delta=0.02)


if __name__ == "__main__":
    unittest.main()
