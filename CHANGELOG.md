# Changelog

All notable changes to `claude-shorts-skill` (`minimal-shorts`) are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.0] - 2026-12-17

### Added
- **6 One-Click Creator Style Presets (`--preset`)**: `creator-viral`, `minimal-classic`, `ai-tech`, `podcast-editorial`, `documentary-vox`, and `cupertino-clean`.
- **5 Modern ASS v4+ Caption Engines (`captions.py`)**: Added `pill-highlight` (rounded active-word capsule badges), `karaoke-glow` (dual-layer Gaussian neon halo), `editorial-clean` (calm 3–4 word phrases with underlined accents), and `kinetic-stack` (1–2 word uppercase upward micro-slide) alongside upgraded spring-pop `minimal-pop`.
- **10 Curated Creator Palettes (`assets/themes.json`)**: Added `obsidian-neon`, `linear-violet`, `apple-keynote`, `monochrome-ink`, and `sunset-studio`.
- **Smart Speaker Auto-Reframing (`scripts/auto_reframe.py`)**: Locates off-center `16:9` speakers via OpenCV face detection or zero-dependency FFmpeg + NumPy portrait-motion & skin/edge saliency.
- **2-Camera Emphasis Punch-Ins (`zoom_punch`)**: Automatic `1.065×` tight B-angle framing on high-scoring A-roll lines (`>= 6.0 s` spacing).
- **Studio Motion-Design Full-Screen Cards (`build_video.py`)**: Radial ambient accent aura, anti-banding film grain, rounded eyebrow category pills, and elevated quote panels.
- **Sidechain-Ducked BGM & Royalty-Free Ambient Pad (`--bgm`, `--ambient-bed`)**: Built-in procedural suspended-fifth analog pad synthesizer plus FFmpeg `sidechaincompress` voice ducking.
- **Retention Scorecard & Multi-Platform Social Pack (`scripts/social_pack.py`)**: Scores edits `0–100` across 6 retention metrics and exports ready-to-paste copy for TikTok, Instagram Reels, YouTube Shorts, and LinkedIn.
- **Xtrox Studio v2 (`xtrox/plan-review.html`) & Live Palette Gallery (`assets/gallery.html`)**: Added Dark/Light Studio mode, live `9:16` phone simulator with toggleable UI safe-zone overlays, live Retention Score pill, integrated MP4 video playback, keyboard shortcuts, and live 10-palette re-theming across all 194 reference frames.

## [1.0.0] - 2026-12-17

### Added
- **Environment Diagnostics (`scripts/doctor.py`)**: Cross-platform health check for Python 3.9+, FFmpeg filters (`ass`, `drawtext`, `loudnorm`, `zoompan`, `silencedetect`), Pillow, NumPy, `faster-whisper`, system fonts, 24 SFX WAVs, and 194 reference frames.
- **Schema & Asset Validator (`scripts/validate.py`)**: Strict validation for `themes.json`, `sfx.json` + WAV PCM headers, `frames.json` + `gallery.html` parity, `transcript.json`, `plan.json`, and `notes.json`.
- **Closed-Caption Sidecars (`scripts/export_subtitles.py`)**: Automatic `.srt` and `.vtt` export mapped to final pause-cut and scene-interleaved timestamps.
- **Single-Command Orchestrator (`scripts/run_pipeline.py`)**: End-to-end CLI runner for transcription, planning, validation, rendering, and Xtrox review extraction.
- **Deterministic Skill Packager (`scripts/package_skill.py`)**: Reproducible `minimal-shorts.skill` archive generator with pre-packaging asset validation.
- **Offline Fallbacks (`rules.md` § 10)**: Implemented FFmpeg `silencedetect` draft transcription fallback (`--fallback-silence` / `--auto-fallback` + `--script`) in `transcribe.py` and automatic FFmpeg `drawtext` caption fallback in `build_video.py`.
- **POSIX Installer (`install.sh`)**: One-command macOS and Linux installer complementing Windows `install.bat`.
- **Reference Documentation**: Added `references/platform-specs.md`, `references/troubleshooting.md`, `docs/ARCHITECTURE.md`, and `docs/AUDIT_REPORT.md`.
- **Test Suite & CI**: Added comprehensive unit tests, synthetic FFmpeg E2E render test, sample fixtures (`examples/sample-cold-email/`), and Ubuntu + Windows GitHub Actions CI.

### Fixed
- Guaranteed `a-roll-hook` is always placed at `segments[0]` with cold-open hook pull-forward and `30 ms` word pre-roll padding.
- Fixed ASS caption rendering: eliminated double-backslash `\\fad` tags, removed multi-word card fade flicker, applied hook font scaling and `caption_caps`, sized B-roll hero keywords to `144 px`, added high-contrast background outlines, and fixed ASS `\p1`..`\p0` vector progress bars.
- Added token-level keyword/numeral accent coloring in Pillow full-screen scene PNGs and `1.10×` crop + `boxblur` on B-roll keyword backgrounds.
- Fixed per-segment `sfx` overrides, hook opening-word SFX guard, and `3.0 s` impact spacing guard.
- Enforced UTF-8 file I/O across all modules and added Windows/macOS/Linux disk font resolution.
- Fixed Xtrox (`xtrox/plan-review.html`) status crash, per-frame drawing persistence (with undo/redo), inline full-screen card editing, global theme export, idempotent `apply_notes()`, and non-destructive starter project setup.

## [0.2.0] - 2026-12-15

### Added
- Core 5-stage FFmpeg 9:16 video assembly pipeline (`transcribe.py`, `plan_edit.py`, `captions.py`, `build_video.py`, `review.py`).
- 194 annotated reference frame specs (`assets/frames.json`) and offline visual board (`assets/gallery.html`).
- Offline Xtrox Plan & Review single-file web interface (`xtrox/plan-review.html`).

## [0.1.0] - 2026-12-14

### Added
- Initial repository scaffold, MIT license, retention editing rule book, 5 minimal color themes, and 24-sound deterministic procedural WAV synthesizer (`make_sfx.py`).
