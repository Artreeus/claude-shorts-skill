# minimal-shorts — Minimal Short-Form Video Editor Skill for Claude Code

Give Claude a raw talking-head or podcast clip and it edits it into a studio-grade minimal vertical short (`1080×1920`, `30 fps`, `-14 LUFS`): cuts silences and filler words, structures the hook and visual rhythm, burns word-synced pop captions (plus `.srt`/`.vtt` sidecars), renders full-screen typographic pivots, mixes subtle procedural sound effects, and extracts an interactive timeline for offline review in **Xtrox**.

Distilled from frame-by-frame retention breakdowns of 25 reference shorts.

## What's Inside

| Component | Location | Description |
|---|---|---|
| **Editing Skill & Rules** | `SKILL.md`, `references/` | Retention rule book, scene catalog, SFX mixing recipe, platform safe-zone specs, and troubleshooting playbook |
| **Deterministic Pipeline** | `scripts/` | `doctor`, `transcribe`, `plan_edit`, `validate`, `captions`, `export_subtitles`, `build_video`, `review`, `run_pipeline`, `make_sfx`, `package_skill` |
| **Procedural SFX Pack** | `assets/sfx/` | 24 deterministic 48 kHz WAVs across 6 families (`whoosh`, `glitch`, `riser`, `impact`, `ui`, `capture`) normalised to `-6 dBFS` |
| **Reference Frame Library** | `assets/frames.json`, `assets/gallery.html` | 194 executable frame layouts (40 hooks, 60 body, 50 B-roll, 44 full-screen) with offline visual browser |
| **Xtrox Plan & Review App** | `xtrox/plan-review.html` | Zero-dependency offline app to tweak palettes, keywords, and full-screen cards or draw directly on rendered timeline frames |
| **Cross-Platform Installers** | `install.bat`, `install.sh` | One-command setup for Windows, macOS, and Linux |

## Quick Install

### Windows
Double-click `install.bat` (or run `.\install.bat` in PowerShell/CMD). It checks Python 3.9+ and FFmpeg (offering `winget install Gyan.FFmpeg` if missing), installs Python dependencies, copies the skill to `%USERPROFILE%\.claude\skills\minimal-shorts`, initializes `%USERPROFILE%\Xtrox\first-project`, and runs `doctor.py`.

### macOS & Linux
```bash
bash install.sh
```
Installs dependencies, copies the skill into `~/.claude/skills/minimal-shorts`, sets up `~/Xtrox/first-project`, and verifies the environment with `doctor.py` and `validate.py --assets`.

## Usage in Claude Code

Open Claude Code in any folder containing a clip and say:

> `"edit this video in the minimal style (inbox/podcast-clip.mp4)"`

Or run the deterministic CLI pipeline directly:

```bash
# 1. Verify toolchain
python scripts/doctor.py

# 2. Single-command end-to-end build
python scripts/run_pipeline.py inbox/clip.mp4 --project . --palette warm-paper --target 32

# 3. Apply Xtrox review notes and render v2
python scripts/plan_edit.py work/plan.json --apply-notes notes.json --out work/plan.json
python scripts/build_video.py inbox/clip.mp4 work/plan.json --out output/clip-short-v2.mp4
```
