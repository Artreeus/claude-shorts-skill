# minimal-shorts (`v2.0`) — Beginner-Friendly Quickstart

Turn any raw talking-head or podcast video into a finished `9:16` vertical short (`1080×1920`, `30 fps`, `-14 LUFS`) with animated captions, full-screen stat/title cards, subtle sound effects, and ready-to-post social media copy — **100% locally and watermark-free**.

---

## 1. One-Click Install

- **Windows**: Double-click **`install.bat`** in this folder.
- **Mac / Linux**: Open Terminal in this folder and run:
  ```bash
  bash install.sh
  ```

The installer checks Python & FFmpeg, installs the skill into Claude Code (`~/.claude/skills/minimal-shorts`), creates a starter project at `~/Xtrox/first-project`, and verifies everything with `doctor.py`.

---

## 2. Edit a Video (Two Easy Ways)

### Way A — Inside Claude Code (Plain English)
Open Claude Code in any folder with a video and type:
```text
Edit my-video.mp4 into a viral short
```
Or pick any of the **6 built-in styles**:
- `"Edit my-video.mp4 in the creator-viral style with pill highlights and an ambient bed"`
- `"Edit podcast.mp4 in the podcast-editorial style for LinkedIn"`
- `"Edit demo.mov in the ai-tech style with glowing violet captions"`
- `"Edit story.mp4 in the documentary-vox yellow style"`
- `"Edit keynote.mp4 in the cupertino-clean style"`
- `"Edit clip.mp4 in the minimal-classic warm paper style"`

### Way B — From Terminal (No Claude Subscription Needed)
```bash
python scripts/run_pipeline.py "path/to/my-video.mp4" --project ./my-short --preset creator-viral --ambient-bed
```

---

## 3. Where Are My Finished Files?

Look inside your project's **`output/`** folder:
- `*-short.mp4` — Finished vertical HD video ready to upload
- `*-short-cover.jpg` — Thumbnail image captured at your opening hook
- `*-short.srt` — Closed-caption subtitle file for YouTube / LinkedIn
- `*-short-social.md` — Your **`0–100` Retention Score** + titles, hashtags & post captions

---

## 4. Visual Tweaks Without Code (Xtrox Studio v2)

Double-click **`xtrox/plan-review.html`** to open the offline visual studio in your browser:
1. Load `work/plan.json`, `work/review/review.json`, and `work/review/thumb_*.jpg` (plus `output/*-short.mp4` if you want video playback).
2. Preview all **10 color palettes** and **5 caption styles** live on a virtual `9:16` phone screen with TikTok/Reels safe-zone guides, or draw notes directly on video frames.
3. Click **`export notes.json`** and tell Claude: `"Apply notes.json and render v2"`.
