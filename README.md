# claude-shorts-skill (`minimal-shorts`)

[![CI](https://github.com/Artreeus/claude-shorts-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/Artreeus/claude-shorts-skill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-black.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](pyproject.toml)
[![FFmpeg 6+](https://img.shields.io/badge/FFmpeg-6%2B%20%28libass%20%2B%20loudnorm%29-007808.svg)](minimal-shorts/references/platform-specs.md)
[![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Agent%20Skill-E03616.svg)](minimal-shorts/SKILL.md)

**Turn raw talking-head and podcast clips into studio-grade minimal vertical shorts (`1080×1920`, `30 fps`, `-14 LUFS`) directly inside Claude Code.**

`claude-shorts-skill` packages the **`minimal-shorts`** skill: an opinionated, deterministic short-form video editing engine distilled from frame-by-frame retention breakdowns of 25 reference shorts. Give Claude a raw clip and it cuts dead air and filler words, selects or pulls forward the strongest opening hook, burns word-synced pop captions (with `.srt`/`.vtt` closed-caption sidecars), inserts full-screen typographic pivots, mixes subtle `-6 dBFS` procedural sound effects, and generates an offline **Xtrox** timeline for visual frame annotation and iterative review.

---

## Highlights

- **Zero Dead Air & Smart Hook Placement** — Tightens intra-sentence silences (`>0.40 s → 0.18 s`), inter-sentence pauses (`>0.60 s → 0.28 s`), and long pauses (`>1.50 s → hard cut + whoosh`) with `30 ms` word pre-roll so consonants never clip. Automatically promotes the highest-scoring hook to `S01`.
- **Word-Synced Pop Captions + Sidecars** — `1–3` word ASS v4+ cards with `120 ms` `90% → 100%` pop, active-word accent highlighting, `85%` inactive-word contrast, high-legibility background outlines, `\p1` vector list progress bars, automatic `drawtext` fallback when `libass` is absent, and `.srt`/`.vtt` sidecar export.
- **Full-Screen Typographic Pivots & Blurred B-Roll** — Pillow-rendered `statement`, `question`, `list`, `stat`, and `quote` cards with token-level accent highlights and smooth `1.00 → 1.06` Lanczos `zoompan`, paired with pushed-in blurred B-roll keyword overlays.
- **24 Procedural Sound Effects (`assets/sfx/`)** — Deterministic `48 kHz` 16-bit WAV synthesis across 6 families (`whoosh`, `glitch`, `riser`, `impact`, `ui`, `capture`), mixed `-20` to `-12 dB` beneath the voice and loudness-normalised to `-14 LUFS` (`-1.5 dBTP`).
- **194 Executable Reference Frames (`assets/frames.json` + `gallery.html`)** — Searchable offline board of 40 hooks, 60 body layouts, 50 B-roll patterns, and 44 full-screen cards.
- **Offline Xtrox Plan & Review App (`xtrox/plan-review.html`)** — Zero-server single-file web UI to switch palettes/fonts, edit inline full-screen scenes, draw directly on timeline frames (with undo/redo), and export `notes.json` back to Claude.

---

## Architecture

```text
inbox/clip.mp4
   │
   ├─► 1. transcribe.py      ──► work/transcript.json   (faster-whisper word timings + silencedetect fallback)
   ├─► 2. plan_edit.py       ──► work/plan.json         (hook scoring, pause cuts, fullscreen & B-roll promotion)
   ├─► 3. validate.py        ──► pre-render check       (schema, hook position, frame/SFX references, runtime budget)
   ├─► 4. build_video.py     ──► output/short.mp4       (9:16 crop, scenes, ASS/drawtext captions, SFX, -14 LUFS)
   │                             output/short-cover.jpg (hook-peak poster thumbnail)
   │                             output/short.srt       (closed-caption sidecar)
   └─► 5. review.py          ──► work/review/           (chronological thumbnails + review.json for Xtrox UI)
                                      │
                             xtrox/plan-review.html ──► notes.json ──► plan_edit.py --apply-notes ──► v2 render
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/AUDIT_REPORT.md](docs/AUDIT_REPORT.md) for deep technical details.

---

## Installation

### Option A — One-Command Installer

**Windows:**
```powershell
.\minimal-shorts\install.bat
```

**macOS / Linux:**
```bash
bash minimal-shorts/install.sh
```

Both installers verify **Python 3.9+** and **FFmpeg 6+**, install Python dependencies (`faster-whisper`, `numpy`, `Pillow`, `av<14`), install the skill to `~/.claude/skills/minimal-shorts`, create a non-destructive starter workspace at `~/Xtrox/first-project`, and run `doctor.py` + `validate.py --assets`.

### Option B — `.skill` Bundle or Manual Copy

Copy `minimal-shorts/` into `~/.claude/skills/minimal-shorts` (or import `minimal-shorts.skill`), then verify your environment:

```bash
python -m pip install -r requirements.txt
python minimal-shorts/scripts/doctor.py
```

---

## Quickstart

### 1. Inside Claude Code (Natural Language)

Open Claude Code in any folder with a video clip and prompt:

> `"edit this video in the minimal style (inbox/take-1.mp4)"`

Claude runs transcription, plans the cut (either collaboratively with you or autonomously), validates `work/plan.json`, renders the 9:16 master MP4 + cover JPG + SRT, and prepares the Xtrox review package.

### 2. Direct CLI Pipeline

```bash
# Single-command end-to-end execution
python minimal-shorts/scripts/run_pipeline.py inbox/take-1.mp4 \
  --project ./my-short \
  --palette warm-paper \
  --target 32

# Or step-by-step control:
python minimal-shorts/scripts/transcribe.py inbox/take-1.mp4 --out work/transcript.json --model small.en
python minimal-shorts/scripts/plan_edit.py work/transcript.json --auto --target 32 --out work/plan.json
python minimal-shorts/scripts/validate.py --plan work/plan.json
python minimal-shorts/scripts/build_video.py inbox/take-1.mp4 work/plan.json --out output/short-v1.mp4
python minimal-shorts/scripts/review.py output/short-v1.mp4 work/plan.json --out work/review
```

### 3. Iterative Xtrox Review Loop

1. Open `minimal-shorts/xtrox/plan-review.html` in any browser (offline, zero uploads).
2. Load `work/plan.json`, `work/review/review.json`, and `work/review/thumb_*.jpg`.
3. Adjust palettes, keywords, or inline full-screen scenes, draw annotations on frames, and click **export notes.json**.
4. Apply overrides and render `v2`:
   ```bash
   python minimal-shorts/scripts/plan_edit.py work/plan.json --apply-notes notes.json --out work/plan.json
   python minimal-shorts/scripts/build_video.py inbox/take-1.mp4 work/plan.json --out output/short-v2.mp4
   ```

---

## Built-In Minimal Themes (`assets/themes.json`)

| Palette | Background | Ink | Accent | Typography | Best Fit |
|---|---|---|---|---|---|
| `warm-paper` *(default)* | `#FAF9F6` | `#111111` | `#E03616` | `mono` | Essays, business, design, universal premium look |
| `pure-dark` | `#0A0A0A` | `#FFFFFF` | `#3B82F6` | `grotesk` | AI, software engineering, developer tools |
| `mint-clinic` | `#F7FAF7` | `#0F172A` | `#0E9F6E` | `grotesk` | Health, science, finance, productivity |
| `sand-editorial` | `#F6F1E7` | `#1C1917` | `#B45309` | `mono` | Founders, storytelling, podcasts |
| `ink-highcontrast` | `#FFFFFF` | `#0A0A0A` | `#EA580C` | `grotesk` | High-tempo commentary, sports, punchy lists |

---

## Repository Layout

```text
claude-shorts-skill/
├── minimal-shorts/                  # Installable Claude Code skill root
│   ├── SKILL.md                     # Agent skill instructions & trigger spec
│   ├── README.md                    # Skill quick reference
│   ├── install.bat                  # One-click Windows installer
│   ├── install.sh                   # One-command macOS / Linux installer
│   ├── references/                  # Progressive-disclosure domain guides
│   │   ├── rules.md                 # Retention, pacing, captions, themes, audio rules
│   │   ├── scenes.md                # Scene catalog (hook, a-roll, b-roll, full-screen)
│   │   ├── sfx-recipe.md            # Event -> WAV -> dB mixing table
│   │   ├── frames-guide.md          # Executable reference frame guide
│   │   ├── platform-specs.md        # TikTok / Reels / Shorts / LinkedIn safe zones
│   │   └── troubleshooting.md       # FFmpeg, VFR, font, and offline fallback playbook
│   ├── scripts/                     # Deterministic Python 3.9+ CLI modules
│   │   ├── common.py                # Theme loader, OS font resolver, ffprobe, timeline
│   │   ├── doctor.py                # Environment & FFmpeg filter health check
│   │   ├── transcribe.py            # faster-whisper + silencedetect fallback
│   │   ├── plan_edit.py             # Auto-planner, schema doc, idempotent notes merger
│   │   ├── validate.py              # Asset & JSON schema validator
│   │   ├── captions.py              # ASS v4+ word-synced pop caption compiler
│   │   ├── export_subtitles.py      # SubRip (.srt) & WebVTT (.vtt) sidecar exporter
│   │   ├── build_video.py           # 5-stage 9:16 FFmpeg assembler & loudnorm mixer
│   │   ├── review.py                # Chronological timeline thumbnail extractor
│   │   ├── run_pipeline.py          # Single-command end-to-end runner
│   │   ├── make_sfx.py              # Procedural 24-WAV synthesizer (NumPy)
│   │   └── package_skill.py         # Reproducible .skill archive packager
│   ├── assets/
│   │   ├── themes.json              # 5 minimal colour palettes & font stacks
│   │   ├── frames.json              # 194 annotated reference frame specs
│   │   ├── gallery.html             # Offline filterable reference frame board
│   │   ├── sfx/                     # 24 procedural WAV files + sfx.json
│   │   └── template/                # Starter project folder shape
│   ├── xtrox/
│   │   └── plan-review.html         # Offline Plan & frame-drawing Review web app
│   └── evals/
│       └── evals.json               # Skill evaluation assertions
├── minimal-shorts.skill             # Distributable packaged skill bundle
├── examples/sample-cold-email/      # Ready-to-run transcript, plan, and review notes
├── tests/                           # Unit & end-to-end FFmpeg integration tests
├── docs/                            # Architecture & engineering audit documentation
├── .github/workflows/ci.yml         # Cross-platform Ubuntu & Windows CI
├── pyproject.toml                   # Python packaging & tool configuration
└── CHANGELOG.md                     # Release history
```

---

## Testing & Verification

```bash
# 1. Toolchain & asset diagnostics
python minimal-shorts/scripts/doctor.py
python minimal-shorts/scripts/validate.py --assets --strict

# 2. Full unit + E2E FFmpeg render test suite
python -m unittest discover -s tests -v
```

---

## License

Released under the [MIT License](LICENSE).
