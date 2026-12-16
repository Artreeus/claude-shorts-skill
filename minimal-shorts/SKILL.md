---
name: minimal-shorts
description: >
  Premium minimal vertical short-form video editing for talking-head and podcast
  clips. Takes raw footage, cuts pauses and filler words, plans scenes, builds
  word-synced pop captions, sidecar SRT/VTT subtitles, and full-screen text
  scenes, mixes procedural sound design, and renders a finished 9:16 MP4 with
  FFmpeg + Whisper. Use whenever the user wants to edit a video or clip into a
  short/vertical video, mentions TikTok / Reels / Shorts / captions / pause
  removal / jump cuts / retention editing / minimal style, gives you a
  talking-head or podcast file with words like "make this a short", "edit this
  video", "cut the silences", or says "edit this video in the minimal style" —
  even when they just attach a video file with no other instructions.
---

# Minimal Short-Form Editor

Turn a talking-head or podcast clip into a premium minimal vertical short:
tight cuts, word-synced pop captions, intentional full-screen text pivots, and
restrained sound design. The method is distilled from frame-by-frame breakdowns
of 25 reference shorts; the rules exist because they measurably hold viewer
retention, so follow them even when they feel strict.

## Non-negotiables (the quality bar)

1. **No dead air.** Any silence over ~0.40 s inside a sentence, or over ~0.60 s
   between sentences, gets tightened (with 30 ms word pre-roll so consonants
   never clip). Gaps > 1.5 s become hard cuts with a subtle seam whoosh.
2. **Hook first.** Segment 1 (`a-roll-hook`) is always first and delivers a
   payoff promise within 2 seconds — the strongest claim, question, or concrete
   number from the source. Never open with filler ("so, uh").
3. **Captions always on.** Word-synced pop captions, 1–3 words per card, theme
   colours with high-contrast background outline, positioned inside the
   universal platform-safe box (`references/platform-specs.md`).
4. **One idea per scene.** A-roll for the talk; B-roll pushed-in blurred keyword
   overlays for second-half momentum; full-screen scenes only at pivot lines
   (`stat`, `list`, `quote`, `statement`, `question`), max ~1 per 15 s.
5. **Sound is a whisper, not a soundtrack.** SFX punctuate cuts and reveals at
   low level (-20 to -12 dB rel to voice, never over the hook's first word).
6. **Target 25–55 s.** Prefer ~30–35 s when the source allows. Cut the weakest
   third of lines rather than shipping bloated runtime.

Read `references/rules.md` before your first plan of a session, and whenever an
output "feels off" and you cannot immediately articulate why.

## Workflow

Work inside a project folder: `<project>/work/` for intermediates,
`<project>/output/` for renders. Starter shape lives in `assets/template/`
(`project.json`, `inbox/`, `work/`, `output/`).

### Phase 0 — Preflight (first run or unfamiliar machine)

```bash
python <skill>/scripts/doctor.py
```

Verifies Python 3.9+, FFmpeg + filters (`ass`, `drawtext`, `loudnorm`,
`zoompan`, `silencedetect`), Pillow/NumPy/faster-whisper, system fonts, all 24
WAVs, and all 194 reference frames.

### Phase 1 — Ingest

```bash
python <skill>/scripts/transcribe.py input.mp4 --out work/transcript.json
```

`transcript.json` gives word-level timestamps, sentence segmentation, filler
spans, and a pause map. Read or skim the sentences before planning — never
guess timestamps.

If `faster-whisper` is unavailable and cannot be installed, pass
`--fallback-silence` (and optionally `--script transcript.txt`) for FFmpeg
`silencedetect` speech-island timing (`references/rules.md` § 10).

### Phase 2 — Plan & Validate

Write `work/plan.json` (inspect schema via `python <skill>/scripts/plan_edit.py --schema`):

```bash
python <skill>/scripts/plan_edit.py work/transcript.json --auto --target 32 --palette warm-paper --out work/plan.json
python <skill>/scripts/validate.py --plan work/plan.json
```

Two collaboration modes:
- **Plan with the user**: present the numbered line list with durations,
  proposed scene types (`a-roll-hook`, `a-roll`, `b-roll`, plus `fullscreens`),
  the opening hook, and dropped lines. Confirm before rendering when >40% of
  source speech is cut or reordered.
- **Let Claude do it**: generate and refine `work/plan.json` against
  `references/scenes.md`, validate with `validate.py --plan`, summarize in 6
  lines (hook, segment count, full-screens, runtime, theme, dropped lines), and
  render immediately. (Or run `scripts/run_pipeline.py` for single-command
  execution.)

### Phase 3 — Build & Export

```bash
python <skill>/scripts/build_video.py input.mp4 work/plan.json --out output/short.mp4
python <skill>/scripts/review.py output/short.mp4 work/plan.json --out work/review
```

`build_video.py` executes the 5-stage render:
- Pause cuts + 9:16 Lanczos crop (`reframe.offset_x` / `offset_y`), subtle hook
  punch-in, and B-roll background push-in + blur
- Full-screen typography cards (`PIL`) with keyword accents and `1.00→1.06`
  smooth zoompan
- Burned ASS pop captions via `libass` (with automatic `drawtext` fallback)
- Recipe-driven SFX mix + `-14 LUFS` EBU R128 loudness normalization
- Exports `output/short.mp4`, `output/short-cover.jpg`, and `output/short.srt`
  (use `scripts/export_subtitles.py` if WebVTT `.vtt` is also needed)

### Phase 4 — Review Loop (Xtrox)

Open `xtrox/plan-review.html` (double-click; 100% offline). The user loads
`work/plan.json`, `work/review/review.json`, and thumbnails, tweaks palettes,
fonts, keywords, and inline full-screen scenes on the **Plan** tab, and draws
per-frame annotations + comments on the **Review** tab. When they send back
`notes.json`:

```bash
python <skill>/scripts/plan_edit.py work/plan.json --apply-notes notes.json --out work/plan.json
python <skill>/scripts/validate.py --plan work/plan.json
python <skill>/scripts/build_video.py input.mp4 work/plan.json --out output/short-v2.mp4
```

If the user prefers plain-text feedback ("drop line 7, add a stat card after
line 3"), apply the edits directly to `work/plan.json`, run `validate.py`, and
rebuild. Two review rounds is normal; do not over-polish indefinitely.

## Sound & Reference Library

- **SFX Pack (`assets/sfx/`)**: 24 deterministic procedural WAVs across 6
  families (`whoosh`, `glitch`, `riser`, `impact`, `ui`, `capture`), peak
  normalised to `-6 dBFS`. Event levels live in `references/sfx-recipe.md`.
  Regenerate anytime via `python <skill>/scripts/make_sfx.py`.
- **Reference Frames (`assets/frames.json`, `assets/gallery.html`)**: 194
  executable reference specs (40 hooks, 60 body, 50 b-roll, 44 full-screen).
  Consult `references/frames-guide.md` and cite frame IDs (`frames: ["FS-029"]`)
  instead of inventing off-style layouts.

## Failure Modes & Fixes

See `references/troubleshooting.md` for full diagnostics. Quick rules:
- **Missing FFmpeg** → point user to `install.bat` (Windows) or `install.sh`
  (macOS/Linux).
- **Whisper download fails** → retry once, try `--model tiny.en`, or use
  `--fallback-silence`; never fabricate timestamps.
- **No `libass` in FFmpeg** → `build_video.py` falls back to `drawtext`
  automatically; mention Gyan/Homebrew full FFmpeg for animated word pops.
- **Source > 10 min** → transcribe once, then plan and render one chapter clip
  (25–55 s) at a time.

## File Map

```text
SKILL.md                         skill entry point & workflow
references/rules.md              the full rule book (pacing, captions, colour, audio)
references/scenes.md             scene-type catalog + sequencing rules
references/sfx-recipe.md         event -> sound -> level mapping
references/frames-guide.md       how to query frames.json / gallery.html
references/platform-specs.md     TikTok / Reels / Shorts / LinkedIn safe zones
references/troubleshooting.md    field diagnostics for FFmpeg, VFR, fonts, Whisper
scripts/doctor.py                environment & toolchain health check
scripts/transcribe.py            faster-whisper ASR + silencedetect fallback
scripts/plan_edit.py             auto-planner, schema doc, and Xtrox notes merger
scripts/validate.py              asset & plan.json schema validator
scripts/captions.py              word-synced ASS pop caption engine
scripts/export_subtitles.py      SRT & WebVTT sidecar subtitle exporter
scripts/build_video.py           5-stage 9:16 FFmpeg assembler & loudnorm mixer
scripts/review.py                chronological timeline thumbnail extractor
scripts/run_pipeline.py          single-command end-to-end orchestrator
scripts/make_sfx.py              deterministic procedural 24-WAV synthesizer
scripts/package_skill.py         reproducible .skill bundle packager
assets/sfx/                      24 WAV sound effects + sfx.json
assets/frames.json               194 annotated reference frame specs
assets/gallery.html              offline browsable reference board
assets/themes.json               5 curated minimal palettes + font stacks
assets/template/                 starter project folder template
xtrox/plan-review.html           offline Plan + frame-annotation Review web app
install.bat / install.sh         one-command Windows & macOS/Linux installers
```
