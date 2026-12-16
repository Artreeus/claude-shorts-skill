# Engineering Audit & Modernization Report (`v1.0.0`)

**Audited Repository:** `claude-shorts-skill` (`minimal-shorts`)
**Audit Date:** December 16–17, 2026
**Status:** All findings remediated and verified via automated unit + E2E integration tests.

---

## 1. Executive Summary

A full line-by-line audit was conducted across the skill specification (`SKILL.md`, `references/*.md`), all Python pipeline modules (`scripts/*.py`), creative assets (`assets/sfx/`, `assets/frames.json`, `assets/gallery.html`, `assets/themes.json`), installers, and the offline review web application (`xtrox/plan-review.html`).

While the underlying creative methodology (25-video retention rule book, 194 executable reference frames, and 24 procedural WAVs) was strong, the audit uncovered **18 concrete code defects and specification mismatches**, along with missing cross-platform tooling, diagnostics, schema validation, and CI coverage. All issues have been resolved to bring the repository to full industry-standard production quality.

---

## 2. Key Bugs Identified & Resolved

| ID | Component | Defect Found | Resolution Implemented |
|---|---|---|---|
| **AUD-01** | `plan_edit.py` | When a non-initial line scored highest as hook (`best_hook_i > 0`), it was tagged `a-roll-hook` in-place mid-video, violating `scenes.md` ("always first") and breaking cover-frame extraction. | Implemented cold-open hook pull-forward when score beats line 1 by `≥ 2`, guaranteeing `segments[0]` is always the sole `a-roll-hook`. |
| **AUD-02** | `plan_edit.py` | First and last words of tightened ranges had `0 ms` padding, clipping initial plosives despite `rules.md` § 3 specifying `30 ms` pre-roll. | Added `30 ms` pre-roll and `40 ms` tail-roll clamped safely to `[0, source_duration]`. |
| **AUD-03** | `plan_edit.py` + `xtrox` | Xtrox exported all existing `plan.fullscreens` in `notes.json`, and `apply_notes()` blindly appended them—duplicating every fullscreen card on each review round. | Made `apply_notes()` idempotent (`replace_fullscreens` / ID-keyed merge), added dropped-segment fullscreen re-anchoring, and exported global theme edits. |
| **AUD-04** | `captions.py` | `f"...\\{anim}"` where `anim = "\\fad(...)"` emitted invalid double-backslash `\\fad(60,45)` in ASS events. | Fixed ASS tag construction; zero double-backslash tags. |
| **AUD-05** | `captions.py` | Multi-word cards applied `\fad(60,45)` on every word sub-event, causing 3-word cards to flicker/fade out between words 1, 2, and 3. | Restricted fade-in + pop to `wi == 0` and fade-out to the final word of each card. |
| **AUD-06** | `captions.py` | Hook `size`, `caption_caps` (`upper`), and B-roll keyword `144 px` size were computed or specified in `rules.md` § 4/§ 7 but never emitted in ASS; `OutlineColour` was blank (`,,`). | Emitted `\fs` overrides, enforced `caption_caps`, sized B-roll hero keywords at `144 px`, and added high-contrast `theme["bg"]` outline color. |
| **AUD-07** | `captions.py` | Progress-bar B-roll referenced undefined ASS style `Bar`, used invalid `\p(1)`/`\p(0)` tags (causing raw vector paths to render as text!), and ignored `width`. | Added `Style: Bar`, valid `\p1`..`\p0` vector drawing, background track, and percentage-scaled `{width}`. |
| **AUD-08** | `build_video.py` | `kw` was computed in `render_scene_png()` and never used; `b-roll` keyword segments lacked the documented background push-in + blur; per-segment `sfx` overrides were ignored. | Added token-level accent rendering in Pillow scenes, `1.10×` crop + `boxblur=8:2` on B-roll keyword segments, per-segment `sfx` override support, and hook first-word + `3 s` impact guards. |
| **AUD-09** | `transcribe.py` & `build_video.py` | `SKILL.md` and `rules.md` § 10 promised FFmpeg `silencedetect` and `drawtext` fallbacks, but neither existed in code. | Implemented `transcribe_silencedetect()` (`--fallback-silence` / `--auto-fallback` + `--script` alignment) and `burn_captions_drawtext()`. |
| **AUD-10** | `common.py` & all scripts | `Path.read_text()` / `write_text()` lacked `encoding="utf-8"`, causing `cp1252` mojibake/crashes on Windows; `resolve_font()` returned uninstalled `"JetBrains Mono"` on stock Windows. | Enforced explicit UTF-8 JSON/text I/O everywhere and added OS font-directory resolution (`Consolas` / `Arial` fallback on Windows). |
| **AUD-11** | `review.py` | Full-screen thumbnails were appended after all A-roll thumbnails rather than sorted chronologically by timeline second. | Sorted all timeline shots chronologically before frame capture. |
| **AUD-12** | `xtrox/plan-review.html` | `status(status().split("|")[0]...)` threw `TypeError` on `review.json` load; frame drawings wiped on shot switch; inline fullscreen scenes invisible; `localStorage` draft never restored. | Rebuilt status state manager, persisted strokes per frame with undo/redo + filmstrip indicators, added inline fullscreen card editor, HTML escaping, runtime badge, and draft restore banner. |
| **AUD-13** | `install.bat` | Re-running `install.bat` ran `rmdir /s /q` on `%USERPROFILE%\Xtrox\first-project`, deleting user footage; no macOS/Linux installer existed. | Made starter project creation non-destructive and added POSIX `install.sh`. |

---

## 3. Industry-Standard Additions

1. **Diagnostics CLI (`scripts/doctor.py`)** — Verifies Python, FFmpeg version, required filter availability (`ass`, `drawtext`, `loudnorm`, `zoompan`, `silencedetect`), Python packages, OS font files, and asset integrity.
2. **Schema & Asset Validator (`scripts/validate.py`)** — Pre-render verification for `themes.json`, 24 WAVs (48 kHz mono 16-bit), 194 reference frames + `gallery.html` parity, `transcript.json`, `plan.json`, and `notes.json`.
3. **Closed-Caption Sidecars (`scripts/export_subtitles.py`)** — SubRip (`.srt`) and WebVTT (`.vtt`) generation synchronized to the cut + scene-interleaved final timeline.
4. **End-to-End Runner & Deterministic Packager (`scripts/run_pipeline.py`, `scripts/package_skill.py`)** — Single-command workflow execution and reproducible `.skill` zip bundling.
5. **Automated Test Suite & Cross-Platform CI (`tests/`, `.github/workflows/ci.yml`)** — Unit tests for every module plus an end-to-end FFmpeg synthetic video render & Xtrox review extraction test running on Linux and Windows.
