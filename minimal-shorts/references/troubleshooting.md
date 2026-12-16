# Troubleshooting Playbook

Run `python <skill>/scripts/doctor.py` first whenever an environment or render error surfaces. Below are deterministic remedies for common field issues.

---

## 1. Environment & Toolchain

### `ffmpeg/ffprobe not found on PATH`
- **Windows**: Run `install.bat` or `winget install --id Gyan.FFmpeg -e`, then **open a new terminal** so `PATH` refreshes.
- **macOS**: `brew install ffmpeg` (Homebrew's default bottle includes `libass`, `libfreetype`, `libx264`, and `loudnorm`).
- **Ubuntu/Debian**: `sudo apt update && sudo apt install -y ffmpeg fonts-dejavu-core`.

### Captions missing or unstyled (`libass unavailable`)
- `doctor.py` checks `ffmpeg_filter:ass`. Some minimal FFmpeg builds ("essentials" builds without `libass`) omit the `ass` subtitle filter.
- `build_video.py` **automatically falls back to `drawtext`** so captions still burn into the MP4, and logs `captions: drawtext`.
- To get full word-by-word active pop animations and ASS vector progress bars on Windows, install the full Gyan build: `winget install --id Gyan.FFmpeg -e`.

---

## 2. Transcription & Timing

### `faster-whisper` missing or Hugging Face model download blocked
- Install with `pip install faster-whisper numpy pillow "av<14"`.
- If offline or behind a strict corporate proxy:
  1. Pass `--model tiny.en` if already cached locally, **or**
  2. Pass `--fallback-silence` (or `--auto-fallback` on `transcribe.py` / `run_pipeline.py`) to segment speech via FFmpeg `silencedetect`. If the user has a raw script text file, pass `--script notes.txt` to align real words proportionally across detected speech islands.

### Variable Frame Rate (VFR) smartphone `.mov` / `.mp4` audio drift
- iPhone and screen-recorded clips often record variable frame rate (24–60 fps fluctuations).
- `transcribe.py` pre-extracts a constant-rate 16 kHz PCM WAV before Whisper inference, and `build_video.py` Stage A enforces `setpts=PTS-STARTPTS` + `fps=30` + `aresample=48000` per trimmed range before concatenation so VFR drift cannot accumulate across jump cuts.

### Whisper duplicated stutter words ("the the")
- `plan_edit.py` runs `dedupe_words()` automatically, collapsing consecutive identical tokens separated by `< 0.8 s`.

---

## 3. Fonts, Encoding & Windows Quirks

### Garbled em-dashes (`â€”`) or `UnicodeDecodeError` on Windows
- All pipeline scripts read and write JSON/ASS/SRT explicitly as UTF-8 (`encoding="utf-8"`). If editing `plan.json` manually in PowerShell 5.1, save with `-Encoding utf8`.

### Monospace font renders as proportional sans-serif
- Check `python <skill>/scripts/doctor.py` under `font:mono`.
- `common.py` resolves installed fonts across `fc-list` and OS font directories (`JetBrains Mono` → `Consolas` → `DejaVu Sans Mono` → `Menlo` → `Courier New`). Installing **JetBrains Mono** gives the cleanest geometric numerals for `stat` scenes.

---

## 4. Plan Validation Failures

Before rendering a hand-edited `work/plan.json`, always run:

```bash
python <skill>/scripts/validate.py --plan work/plan.json
```

Common plan errors caught pre-render:
- **`'a-roll-hook' must be the first segment`**: Move the hook segment to index 0 (`S01`) or change mid-video hooks back to `a-roll`.
- **`fullscreen FS01 references non-existent 'after' segment`**: Update `after` to a surviving segment ID after dropping lines.
- **`segment S04 has non-positive duration`**: Ensure `src_end > src_start` in source-video seconds.
