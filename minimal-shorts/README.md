# minimal-shorts (`v2.0`) — Modern Short-Form Studio for Claude Code

Turn raw talking-head, founder, and podcast clips into viral, studio-grade `9:16` shorts (`1080×1920`, `30 fps`, `-14 LUFS`) locally — zero watermarks, zero SaaS subscriptions.

## What's New in `v2.0`

- **6 One-Click Creator Vibes (`--preset`)**: `creator-viral`, `minimal-classic`, `ai-tech`, `podcast-editorial`, `documentary-vox`, `cupertino-clean`
- **5 Modern ASS Caption Engines (`--caption-style`)**: `pill-highlight` (active-word rounded capsule), `karaoke-glow` (dual-layer neon halo), `minimal-pop` (spring pop), `editorial-clean` (calm underlined phrases), `kinetic-stack` (1–2 word upward snap)
- **10 Curated Palettes**: Added `obsidian-neon`, `linear-violet`, `apple-keynote`, `monochrome-ink`, and `sunset-studio`
- **Smart Speaker Auto-Reframing (`auto_reframe.py`)** + **2-Cam Emphasis Punch-Ins**
- **Studio Motion Cards**: Radial ambient aura + anti-banding film grain + eyebrow category pills
- **Sidechain-Ducked BGM (`--bgm`) & Royalty-Free Procedural Ambient Bed (`--ambient-bed`)**
- **Retention Scorecard (`0–100`) & Multi-Platform Social Copy Pack (`social_pack.py`)**
- **Xtrox Studio v2 (`xtrox/plan-review.html`)**: Dark mode, live 9:16 phone simulator with TikTok/Reels safe-zone overlays, MP4 video player, and frame drawing annotations

## Quick Install

- **Windows**: Double-click `install.bat` (or `.\install.bat`)
- **macOS / Linux**: `bash install.sh`

## One-Command Studio Run

```bash
python scripts/run_pipeline.py inbox/clip.mp4 \
  --project . \
  --preset creator-viral \
  --ambient-bed \
  --target 32
```
