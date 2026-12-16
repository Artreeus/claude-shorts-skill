---
name: minimal-shorts
description: >
  Modern studio-grade vertical short-form video editor for talking-head, founder,
  and podcast clips. Cuts dead air and filler words, auto-reframes off-center
  16:9 speakers into 9:16, adds 2-camera emphasis punch-ins, burns 5 modern
  word-synced caption styles (minimal-pop, pill-highlight, karaoke-glow,
  editorial-clean, kinetic-stack) across 10 curated palettes, renders textured
  full-screen motion cards, mixes procedural SFX + sidechain-ducked ambient/BGM
  beds to -14 LUFS, and outputs a Retention Scorecard + ready-to-post TikTok /
  Reels / Shorts / LinkedIn social copy pack. Trigger whenever the user wants to
  turn a clip into a short/vertical video, mentions TikTok / Reels / Shorts /
  viral captions / pill highlights / pause removal / jump cuts / retention
  editing / minimal style, or simply attaches a video file to edit.
---

# Modern Minimal Short-Form Studio (`v2.0`)

Turn raw talking-head, screen-talk, or podcast footage into a high-retention,
studio-grade `9:16` vertical short (`1080×1920`, `30 fps`, `-14 LUFS`) — 100%
locally with FFmpeg, Pillow, NumPy, and Whisper.

## Non-negotiables (the retention bar)

1. **Zero dead air.** Intra-sentence gaps `>0.40 s` tighten to `0.18 s`;
   inter-sentence gaps `>0.60 s` tighten to `0.28 s` (with `30 ms` word pre-roll
   so consonants never clip); gaps `>1.50 s` become hard cuts with a seam whoosh.
2. **Hook first.** Segment `S01` (`a-roll-hook`) is always first and lands a
   payoff promise within `2 s` — strongest claim, number, or contradiction
   pulled forward if chronological line 1 is weak.
3. **Smart 9:16 framing + 2-cam momentum.** Horizontal `16:9` clips run speaker
   saliency/face auto-reframing (`auto_reframe.py`) so off-center hosts stay
   centered, plus automatic `1.065×` emphasis punch-ins (`zoom_punch`) on strong
   beats (max 1 every `6 s`).
4. **Modern caption craft.** Match the caption engine to the creator's niche
   using the 6 one-click **Style Presets** or 5 **Caption Styles** below,
   anchored inside the universal UI safe box (`references/platform-specs.md`).
5. **Restrained sound + optional ducked bed.** 24 procedural SFX sit `-20` to
   `-12 dB` under the voice (never on the hook's opening word). Optional BGM or
   royalty-free `--ambient-bed` auto-ducks via `sidechaincompress`.
6. **Target 25–55 s (sweet spot 28–42 s).** Cut the weakest third of lines
   rather than shipping bloated runtime.

## One-Click Creator Style Presets (`--preset`)

Pick the preset that fits the user's request or niche (defined in `assets/themes.json`):

| Preset (`--preset`) | Palette | Caption Engine | Best For / User Vibe |
|---|---|---|---|
| `creator-viral` | `obsidian-neon` (Lime `#A3E635` on `#09090B`) | `pill-highlight` | High-energy creator shorts, Submagic/Hormozi rounded active-word pill capsules |
| `minimal-classic` *(default)* | `warm-paper` (Red `#E03616` on `#FAF9F6`) | `minimal-pop` | Signature editorial warm paper + JetBrains Mono spring-pop captions |
| `ai-tech` | `linear-violet` (Violet `#8B5CF6` on `#0B0C10`) | `karaoke-glow` | AI, SaaS, developer & dark-mode videos with dual-layer neon keyword halo |
| `podcast-editorial` | `sand-editorial` (Amber `#B45309` on `#F6F1E7`) | `editorial-clean` | Calm 3–4 word founder/podcast phrases with underlined accents (LinkedIn/X favorite) |
| `documentary-vox` | `monochrome-ink` (Yellow `#FACC15` on `#050505`) | `kinetic-stack` | 1–2 word punchy uppercase documentary beats with upward kinetic micro-slide |
| `cupertino-clean` | `apple-keynote` (Blue `#0071E3` on `#F5F5F7`) | `editorial-clean` | Clean product demos, Apple/Linear keynote explainers |

All **10 palettes** (`warm-paper`, `obsidian-neon`, `linear-violet`, `apple-keynote`,
`monochrome-ink`, `sunset-studio`, `pure-dark`, `mint-clinic`, `sand-editorial`,
`ink-highcontrast`) and **5 caption styles** (`minimal-pop`, `pill-highlight`,
`karaoke-glow`, `editorial-clean`, `kinetic-stack`) can also be mixed freely via
`--palette` and `--caption-style`.

## Workflow

Work inside `<project>/work/` for intermediates and `<project>/output/` for deliverables.

### Fastest Path — Single-Command Studio Pipeline

When the user says *"edit this video"* or *"make this a viral short"*:

```bash
python <skill>/scripts/run_pipeline.py input.mp4 \
  --project . \
  --preset creator-viral \
  --ambient-bed \
  --target 32
```

This runs all 5 phases automatically and delivers:
- `output/<name>-short.mp4` (`1080×1920`, `30 fps`, `-14 LUFS`, `+faststart`)
- `output/<name>-short-cover.jpg` (hook-peak poster thumbnail)
- `output/<name>-short.srt` (platform closed-caption sidecar)
- `output/<name>-short-social.md` + `.json` (**0–100 Retention Scorecard**, 3 A/B hook titles, cover text, and ready-to-post TikTok / Reels / Shorts / LinkedIn copy)
- `work/review/review.json` + chronological thumbnails for **Xtrox Studio v2**

### Step-by-Step Control (Collaborative Mode)

1. **Preflight**: `python <skill>/scripts/doctor.py`
2. **Transcribe**: `python <skill>/scripts/transcribe.py input.mp4 --out work/transcript.json` (pass `--fallback-silence` if `faster-whisper` is unavailable)
3. **Auto-Reframe & Plan**:
   ```bash
   python <skill>/scripts/plan_edit.py work/transcript.json --auto --preset minimal-classic --source input.mp4 --out work/plan.json
   python <skill>/scripts/validate.py --plan work/plan.json
   ```
4. **Build Video & Social Pack**:
   ```bash
   python <skill>/scripts/build_video.py input.mp4 work/plan.json --out output/short.mp4
   python <skill>/scripts/review.py output/short.mp4 work/plan.json --out work/review
   python <skill>/scripts/social_pack.py work/plan.json --out-dir output --stem short
   ```
5. **Xtrox Studio v2 Review Loop**:
   Open `xtrox/plan-review.html` (offline, dark/light mode). The user previews all
   10 palettes & 5 caption styles in the live `9:16` phone simulator (with safe
   zones), scrubs `short.mp4`, draws frame notes, and exports `notes.json`:
   ```bash
   python <skill>/scripts/plan_edit.py work/plan.json --apply-notes notes.json --out work/plan.json
   python <skill>/scripts/build_video.py input.mp4 work/plan.json --out output/short-v2.mp4
   ```

## File Map

```text
SKILL.md                         agent skill entry point & preset guide
references/rules.md              retention, pause-cutting, caption, and audio rule book
references/scenes.md             scene catalog (hook, a-roll, b-roll, full-screen)
references/sfx-recipe.md         24-sound event -> WAV -> dB mixing recipe
references/frames-guide.md       executable reference frame guide (194 frames)
references/platform-specs.md     TikTok / Reels / Shorts / LinkedIn UI safe zones
references/troubleshooting.md    FFmpeg, VFR, font, and offline fallback playbook
scripts/doctor.py                environment & FFmpeg filter health check
scripts/transcribe.py            faster-whisper ASR + silencedetect fallback
scripts/auto_reframe.py          smart speaker saliency & face 9:16 crop solver
scripts/plan_edit.py             auto-planner, 2-cam punch-ins, presets & notes merger
scripts/validate.py              strict asset & plan.json schema validator
scripts/captions.py              5-style ASS v4+ word-synced caption engine
scripts/export_subtitles.py      SubRip (.srt) & WebVTT (.vtt) sidecar exporter
scripts/build_video.py           5-stage FFmpeg assembler, motion cards & BGM ducker
scripts/review.py                chronological timeline thumbnail extractor
scripts/social_pack.py           0-100 Retention Scorecard & multi-platform copy pack
scripts/run_pipeline.py          single-command end-to-end studio orchestrator
scripts/make_sfx.py              deterministic procedural 24-WAV synthesizer
scripts/package_skill.py         reproducible .skill archive packager
assets/themes.json               6 one-click presets + 10 modern creator palettes
assets/frames.json               194 annotated reference frame specs
assets/gallery.html              offline 10-palette live reference frame browser
assets/sfx/                      24 procedural WAVs + sfx.json
xtrox/plan-review.html           Xtrox Studio v2 (dark mode, 9:16 live preview, MP4 player)
install.bat / install.sh         one-command Windows & macOS/Linux installers
```
