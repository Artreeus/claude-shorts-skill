# claude-shorts-skill (`minimal-shorts` v2.0)

[![CI](https://github.com/Artreeus/claude-shorts-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/Artreeus/claude-shorts-skill/actions/workflows/ci.yml)
[![Version](https://img.shields.io/badge/Release-v2.0.0-A3E635.svg)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-black.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](pyproject.toml)
[![FFmpeg 6+](https://img.shields.io/badge/FFmpeg-6%2B%20Local%20Engine-007808.svg)](minimal-shorts/references/platform-specs.md)
[![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Studio%20Skill-E03616.svg)](minimal-shorts/SKILL.md)

**Turn raw talking-head, founder, and podcast clips into viral, studio-grade `9:16` shorts (`1080×1920`, `30 fps`, `-14 LUFS`) right inside Claude Code — 100% local, zero watermarks, zero monthly SaaS fees.**

Drop a raw video into Claude Code and say *"make this a viral short"*. **`minimal-shorts` v2.0** transcribes word-by-word, cuts dead air and filler words, auto-centers off-axis `16:9` speakers into `9:16`, adds 2-camera emphasis punch-ins, burns your choice of **5 modern creator caption engines** across **10 curated palettes**, renders textured full-screen motion-design cards, mixes subtle procedural sound effects + sidechain-ducked ambient music, scores your edit `0–100` on retention telemetry, and writes ready-to-paste copy for **TikTok, Instagram Reels, YouTube Shorts, and LinkedIn**.

---

## Why Creators & Developers Love It

| Feature | Cloud Clipping SaaS ($29–$49/mo) | `claude-shorts-skill` (v2.0) |
|---|---|---|
| **Cost & Watermarks** | Monthly paywall, credit caps, watermarks | **$0 forever · MIT open-source · zero watermarks** |
| **Privacy** | Uploads raw footage to third-party servers | **100% local** (FFmpeg + faster-whisper + offline UI) |
| **Caption Craft** | Generic templates | **5 ASS v4+ engines** (`pill-highlight`, `karaoke-glow`, `minimal-pop`, `editorial-clean`, `kinetic-stack`) |
| **16:9 → 9:16 Reframing** | Often crops half a face in podcasts | **Smart speaker saliency & face auto-reframe** + **2-cam emphasis punch-ins** |
| **Sound Design & Music** | Loud stock loops or copyright strikes | **24 `-6 dBFS` procedural WAVs** + **royalty-free sidechain-ducked ambient pad** |
| **Visual Review Loop** | Locked web editor | **Xtrox Studio v2** (offline dark-mode app, live 9:16 phone preview, safe zones, frame drawing) |
| **Publish Packaging** | Video file only | **MP4 + Cover JPG + `.srt`/`.vtt` + `0–100` Retention Scorecard + multi-platform copy** |

---

## 6 One-Click Creator Style Presets (`--preset`)

Switch the entire aesthetic — palette, font stack, caption engine, and sizing — in a single flag or prompt:

| Preset | Palette | Caption Style | Aesthetic Vibe |
|---|---|---|---|
| `creator-viral` | `obsidian-neon` (`#09090B` + Electric Lime `#A3E635`) | `pill-highlight` | Rounded active-word neon capsule badges — built for maximum scroll-stop on TikTok & Reels |
| `minimal-classic` | `warm-paper` (`#FAF9F6` + Vermilion `#E03616`) | `minimal-pop` | Signature editorial warm paper + crisp JetBrains Mono spring-pop typography |
| `ai-tech` | `linear-violet` (`#0B0C10` + Violet `#8B5CF6`) | `karaoke-glow` | Linear/Raycast dark aesthetic with dual-layer Gaussian neon keyword halo |
| `podcast-editorial` | `sand-editorial` (`#F6F1E7` + Warm Amber `#B45309`) | `editorial-clean` | Calm 3–4 word founder/podcast phrases with underlined accents — high trust on LinkedIn & X |
| `documentary-vox` | `monochrome-ink` (`#050505` + Cinema Yellow `#FACC15`) | `kinetic-stack` | 1–2 word uppercase documentary beats with upward kinetic micro-slide |
| `cupertino-clean` | `apple-keynote` (`#F5F5F7` + Keynote Blue `#0071E3`) | `editorial-clean` | Bright, high-clarity keynote look for product launches and dev demos |

Plus 4 additional mix-and-match palettes in [`assets/themes.json`](minimal-shorts/assets/themes.json): `sunset-studio` (coral rose), `pure-dark` (electric blue), `mint-clinic` (emerald), and `ink-highcontrast` (punchy orange).

---

## Prompt Cheat Sheet (Inside Claude Code)

Once installed, just talk naturally to Claude Code in any folder:

```text
"Edit raw-podcast.mp4 into a viral short with pill highlights and an ambient bed"
"Turn demo.mov into a 30s AI-tech short with glowing violet captions"
"Edit founder-talk.mp4 in the podcast editorial style for LinkedIn and give me the social copy"
"Cut all silences from take3.mp4 in the Vox documentary yellow style, target 28 seconds"
"Apply notes.json from Xtrox and render v2"
```

---

## 60-Second Quickstart

### 1. Install (One Command)

**Windows:**
```powershell
.\minimal-shorts\install.bat
```

**macOS / Linux:**
```bash
bash minimal-shorts/install.sh
```

### 2. Run the Full Studio Pipeline from CLI

```bash
python minimal-shorts/scripts/run_pipeline.py inbox/clip.mp4 \
  --project ./my-short \
  --preset creator-viral \
  --ambient-bed \
  --target 32
```

Every build outputs a complete **Publish Bundle** in `output/`:
- `clip-short.mp4` — Master `1080×1920` H.264/AAC @ `30 fps`, loudness-normalised to `-14 LUFS`
- `clip-short-cover.jpg` — Hook-peak thumbnail framed inside Instagram's `4:5` profile grid safe area
- `clip-short.srt` — Frame-accurate closed captions (run `export_subtitles.py --vtt` for WebVTT)
- `clip-short-social.md` & `.json` — **`0–100` Retention Scorecard**, 3 A/B title hooks, cover overlay copy, and platform captions for YouTube Shorts, Reels, TikTok, and LinkedIn

---

## Xtrox Studio v2 & Live 194-Frame Reference Board

- **Xtrox Studio v2 ([`minimal-shorts/xtrox/plan-review.html`](minimal-shorts/xtrox/plan-review.html))** — Double-click in any browser (100% offline). Features Dark/Light Studio mode, one-click vibe presets, a **Live 9:16 Phone Simulator** with toggleable TikTok/Reels UI safe-zone overlays, live Retention Score calculation, integrated MP4 playback, per-frame freehand drawing annotations (`Ctrl+Z` undo/redo, `←/→` frame stepping), and `notes.json` export.
- **Interactive Reference Gallery ([`minimal-shorts/assets/gallery.html`](minimal-shorts/assets/gallery.html))** — Browse all **194 executable reference frames** (distilled from 25 viral reference shorts), preview the entire board live across all **10 color palettes**, and click any frame ID (`AH-001`, `FS-029`, `BR-014`) to copy it to your clipboard.

---

## Pipeline Architecture

```mermaid
flowchart LR
    IN["Raw Clip (16:9 / 9:16)"] --> T["transcribe.py\nWhisper ASR / Silencedetect"]
    IN --> AR["auto_reframe.py\nSpeaker Saliency & Face Crop"]
    T --> P["plan_edit.py\nHook Pull-Forward + 2-Cam Punch-Ins"]
    AR --> P
    P --> V["validate.py\nSchema & Safe-Zone Guard"]
    V --> B["build_video.py\n5-Style ASS + Motion Cards + Ducked BGM"]
    B --> OUT["MP4 + Cover JPG + SRT"]
    P --> SP["social_pack.py\n0-100 Retention Score + Social Copy"]
    OUT --> R["review.py"] --> X["Xtrox Studio v2\nLive 9:16 Preview & Frame Notes"]
    X -->|notes.json| P
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/AUDIT_REPORT.md](docs/AUDIT_REPORT.md) for full engineering details.

---

## Verification & Testing

```bash
python minimal-shorts/scripts/doctor.py
python minimal-shorts/scripts/validate.py --assets --strict
python -m unittest discover -s tests -v
```

---

## License

Released under the [MIT License](LICENSE). Star the repo if `claude-shorts-skill` saves your editing workflow!
