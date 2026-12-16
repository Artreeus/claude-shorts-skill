<div align="center">

# claude-shorts-skill (`minimal-shorts` v2.0)

### Turn any raw talking-head or podcast video into a viral, studio-grade vertical short — 100% free, offline, and watermark-free.

[![CI](https://github.com/Artreeus/claude-shorts-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/Artreeus/claude-shorts-skill/actions/workflows/ci.yml)
[![Version](https://img.shields.io/badge/Release-v2.0.0-A3E635.svg)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-black.svg)](LICENSE)
[![Works On](https://img.shields.io/badge/Works%20On-Windows%20%7C%20macOS%20%7C%20Linux-3776AB.svg)](#step-1--install-once-takes-2-minutes)
[![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Ready-E03616.svg)](minimal-shorts/SKILL.md)

**[3-Minute Beginner Guide](#-make-your-first-short-in-3-minutes-no-coding-needed)** · **[Style Gallery](#-pick-your-vibe-6-one-click-styles)** · **[Copy-Paste Prompts](#-copy-paste-prompts-for-claude-code)** · **[Visual Editor (Xtrox)](#-visual-editing--frame-review-xtrox-studio-v2)** · **[FAQ & Fixes](#-common-questions--10-second-fixes)**

</div>

---

## What Does This Do? (In Plain English)

Have a messy 1–5 minute recording of yourself talking, a Zoom interview, or a podcast clip?

Drop it in, and **`claude-shorts-skill`** automatically turns it into a **finished `9:16` vertical video** ready for **TikTok, Instagram Reels, YouTube Shorts, and LinkedIn**:

1. **Cuts awkward pauses & "ums/uhs"** so there is zero dead air.
2. **Finds your strongest hook** and puts it in the first 2 seconds.
3. **Keeps your face centered** when converting wide (`16:9`) videos into vertical (`9:16`), plus adds subtle 2-camera zoom punch-ins.
4. **Burns modern animated captions** (choose from 5 styles: glowing neon, viral pill badges, clean podcast subtitles, bold documentary stacks, or minimal pop).
5. **Inserts full-screen title/stat cards** when you mention big numbers, lists, or quotes.
6. **Mixes subtle sound effects & background ambience** (automatically lowered whenever you speak) at broadcast volume (`-14 LUFS`).
7. **Writes your social media titles, hashtags, and captions** + gives your video a **`0–100` Retention Score**.

> **Best part:** It runs **100% on your own computer**. Your videos are **never** uploaded to any cloud server, there are **zero watermarks**, and there is **no $39/month subscription**.
>
> **No Claude Code? No problem!** You can use this inside **Claude Code** (by just chatting in plain English) **OR** run it directly from your computer's terminal with **zero AI API keys**.

---

## 🚀 Make Your First Short in 3 Minutes (No Coding Needed)

### Before You Start (One-Time Check)
You only need **Python (3.9 or newer)** on your computer:
- **Windows**: Download Python from [python.org/downloads](https://www.python.org/downloads/). **Important:** During installation, check the box at the bottom that says **`☑ Add python.exe to PATH`**. *(Our installer can install FFmpeg for you automatically!)*
- **Mac**: Open **Terminal** and paste:
  ```bash
  brew install python ffmpeg
  ```
  *(Don't have Homebrew yet? Get it at [brew.sh](https://brew.sh), or download Python from [python.org](https://www.python.org/downloads/).)*
- **Ubuntu / Linux**:
  ```bash
  sudo apt update && sudo apt install -y python3 python3-pip ffmpeg fonts-dejavu-core
  ```

---

### Step 1 — Download & Install (Takes 2 Minutes)

#### Option A: Download ZIP (Easiest — No Git Needed)
1. Scroll to the top of this GitHub page, click the green **`<> Code`** button, and click **`Download ZIP`**.
2. Unzip the downloaded `claude-shorts-skill-main.zip` folder anywhere on your computer.
3. Run the one-click installer inside the `minimal-shorts` folder:
   - **On Windows**: Open the `minimal-shorts` folder and **double-click `install.bat`**. Wait until it says `Status: READY`.
   - **On Mac / Linux**: Open Terminal inside the unzipped folder and run:
     ```bash
     bash minimal-shorts/install.sh
     ```

#### Option B: Clone with Git
```bash
git clone https://github.com/Artreeus/claude-shorts-skill.git
cd claude-shorts-skill
```
Then run `.\minimal-shorts\install.bat` (Windows) or `bash minimal-shorts/install.sh` (Mac/Linux).

**What the installer just set up for you:**
- Installed the `minimal-shorts` skill directly into Claude Code (`~/.claude/skills/minimal-shorts`).
- Created a ready-to-use workspace folder on your computer at:
  - **Windows**: `C:\Users\<YourName>\Xtrox\first-project`
  - **Mac / Linux**: `~/Xtrox/first-project`

---

### Step 2 — Drop Your Video In

Put any raw video file (`.mp4`, `.mov`, or `.mkv`) into your project's **`inbox`** folder — for example:
`Xtrox/first-project/inbox/my-clip.mp4`

*(Any video works: horizontal 16:9 YouTube/podcast footage, webcam recordings, or vertical 9:16 phone clips!)*

---

### Step 3 — Edit Your Video! (Choose Way 1 or Way 2)

#### Way 1: Using Claude Code (Just Talk Normally)
Open **Claude Code** inside your `Xtrox/first-project` folder (or any folder with a video) and type:

```text
Edit inbox/my-clip.mp4 into a viral short
```

That's literally it! Claude will transcribe your clip, cut the silences, design the scenes, render the vertical MP4, and show you a summary.

#### Way 2: Without Claude Code (1 Copy-Paste Command — Free & Offline)
Don't use Claude Code? Open **PowerShell / Command Prompt** (Windows) or **Terminal** (Mac/Linux) in the `claude-shorts-skill` folder and paste:

```bash
python minimal-shorts/scripts/run_pipeline.py "path/to/my-clip.mp4" --project ./my-first-short --preset creator-viral --ambient-bed
```

*(First-time note: On your very first run, Whisper automatically downloads a free offline speech recognition model — ~140 MB — and caches it forever so future edits start instantly.)*

---

### Step 4 — Grab Your Finished Files!

Open the **`output/`** folder inside your project. You will find **4 ready-to-publish files**:

| File Created | What It Is | Where to Use It |
|---|---|---|
| 🎬 **`my-clip-short.mp4`** | Your finished `1080×1920` HD vertical short with cuts, captions, cards & sound design | Upload straight to TikTok, Reels, Shorts, LinkedIn, or X |
| 🖼️ **`my-clip-short-cover.jpg`** | High-impact thumbnail frame captured at the peak of your opening hook | Upload as your Reel / Short / TikTok cover image |
| 💬 **`my-clip-short.srt`** | Synced closed-caption subtitle file | Upload to YouTube Studio or LinkedIn for extra SEO & muted-feed reach |
| 📈 **`my-clip-short-social.md`** | Your **`0–100` Retention Scorecard**, 3 A/B title hooks, hashtags, and ready-to-paste post descriptions | Copy & paste straight into your upload screen |

---

## 🎨 Pick Your Vibe: 6 One-Click Styles

You don't need to pick hex codes or fonts manually. Just name any of these **6 styles** when talking to Claude (or pass `--preset <name>` in the terminal):

| Style Name | How Captions Look | Colors | Best For |
|---|---|---|---|
| **`creator-viral`** | `Everyone thinks` **`[COLD]`** `email` *(rounded neon pill badge on active word)* | Dark Obsidian + Electric Lime | TikTok, Reels & YouTube Shorts maximum scroll-stop |
| **`minimal-classic`** | `Everyone` **`thinks`** `cold` *(clean spring pop in red accent)* | Warm Editorial Paper + Vermilion Red | Essays, design, business, universal clean look *(Default)* |
| **`ai-tech`** | `Everyone` **`✨thinks✨`** `cold` *(soft neon violet halo glow)* | Deep Space Black + Linear Violet | AI demos, coding, SaaS, dark-mode tech explainers |
| **`podcast-editorial`** | `Everyone thinks` <ins>**`cold email`**</ins> `is dead` *(calm 4-word phrases, underlined accent)* | Warm Sand + Editorial Amber | Podcasts, founders, B2B, LinkedIn & X videos |
| **`documentary-vox`** | **`COLD EMAIL`** *(bold 1–2 word uppercase beats sliding up)* | Pure Ink Black + Cinema Yellow | Storytelling, journalism, street interviews, Vox vibe |
| **`cupertino-clean`** | `Here is the` <ins>**`one rule`**</ins> `that matters` *(crisp keynote typography)* | Apple Light Gray + Keynote Blue | Product launches, tutorials, app walkthroughs |

Want even more color choices? Mix and match **10 built-in palettes** (`warm-paper`, `obsidian-neon`, `linear-violet`, `apple-keynote`, `monochrome-ink`, `sunset-studio`, `pure-dark`, `mint-clinic`, `sand-editorial`, `ink-highcontrast`) and **5 caption engines** (`pill-highlight`, `karaoke-glow`, `minimal-pop`, `editorial-clean`, `kinetic-stack`).

> 💡 **Want to see all 194 scene designs visually?**
> Open `minimal-shorts/assets/gallery.html` by **double-clicking it** in any web browser. Use the palette dropdown at the top to preview all 194 layouts in every color theme!

---

## 💬 Copy-Paste Prompts for Claude Code

Not sure what to say to Claude? Copy and paste any of these:

**🔥 Viral TikTok / Reels Style**
```text
Edit inbox/video.mp4 using the creator-viral style with pill highlights and a subtle ambient background bed. Target around 30 seconds.
```

**🎙️ Two-Person Podcast / Founder LinkedIn Clip**
```text
Turn inbox/podcast.mp4 into a 40-second short in the podcast-editorial style. Give me the LinkedIn post and YouTube Shorts title when done.
```

**🤖 Dark-Mode AI / Coding Demo**
```text
Edit inbox/demo.mov in the ai-tech style with glowing violet captions. Cut all pauses tightly.
```

**🎵 Use Your Own Background Music**
```text
Edit inbox/talk.mp4 in the minimal-classic style and mix inbox/lofi-beat.mp3 softly underneath my voice.
```

**🌍 Non-English Videos (Spanish, Hindi, Arabic, French, German, etc.)**
```text
Transcribe and edit inbox/clip-es.mp4 in Spanish using the documentary-vox style.
```

**🤝 Plan Together Before Rendering**
```text
Transcribe inbox/long-talk.mp4 first and show me your proposed hook and scene plan before building the video.
```

---

## 🖥️ Visual Editing & Frame Review (Xtrox Studio v2)

Want to change colors visually, edit a headline card, drop a sentence, or circle something on a video frame **without touching code**?

1. Go to `minimal-shorts/xtrox/` and **double-click `plan-review.html`** (opens in Chrome, Edge, Safari, or Firefox — 100% offline).
2. Click the top buttons in order:
   - **`1 · plan.json`** → select `work/plan.json` from your project folder
   - **`2 · review.json`** → select `work/review/review.json`
   - **`3 · thumbnails`** → select all `thumb_*.jpg` images inside `work/review/`
   - **`4 · short.mp4`** *(optional)* → select `output/my-clip-short.mp4` to watch & scrub the video right inside the studio
3. **On the `Plan & Style` tab**:
   - Click any **Quick Vibe** pill (`Creator Viral`, `AI / Tech Glow`, `Podcast Editorial`, etc.) and watch the **Live 9:16 Phone Preview** update instantly!
   - Toggle **Safe Zones** on/off to verify TikTok & Reels buttons never cover your text.
   - Drop unwanted lines, change accent keywords, or click **`+ card after`** to insert a full-screen stat/quote card.
4. **On the `Frame Review` tab**:
   - Click any frame on the filmstrip (or press `←` / `→` arrow keys), draw directly on the video frame with colored pens (`Ctrl+Z` to undo), and type feedback notes.
5. Click **`export notes.json`** at the bottom, then tell Claude:
   ```text
   Apply notes.json and render v2
   ```
   *(Or in terminal: `python minimal-shorts/scripts/run_pipeline.py inbox/my-clip.mp4 --project . --apply-notes notes.json`)*

---

## 🆚 How This Compares to Paid Clipping Apps

| What Matters | Paid Web Clipping Apps (\$29–\$49/mo) | `claude-shorts-skill` (`v2.0`) |
|---|---|---|
| **Price & Watermarks** | Monthly subscription, credit limits, watermarks on free tier | **$0 forever · Unlimited videos · Zero watermarks** |
| **Privacy** | Uploads raw client/personal footage to cloud servers | **100% private & local on your machine** |
| **Speaker Cropping** | Blind center-crop often cuts off speakers in `16:9` clips | **Smart face/speaker auto-reframe + 2-cam emphasis punch-ins** |
| **Audio Quality** | Uneven volume or copyright-flagged background tracks | **`-14 LUFS` broadcast mastering + 24 procedural SFX + royalty-free ducked pad** |
| **Visual Control** | Locked web templates | **Xtrox Studio v2 offline editor + 194 reference layouts** |
| **Extras Included** | Usually MP4 download only | **MP4 + Cover JPG + `.srt`/`.vtt` + `0–100` Retention Score + social copy** |

---

## 🛠️ Common Questions & 10-Second Fixes

### 1. "How do I check if everything is installed properly?"
Run our built-in health checker in your terminal:
```bash
python minimal-shorts/scripts/doctor.py
```
It checks Python, FFmpeg, caption burners, fonts, and sound effects, and tells you the exact fix if anything is missing.

### 2. "`ffmpeg` or `python` is not recognized" (Windows)
- Close your terminal/PowerShell window and **open a fresh one** after running `install.bat` so Windows refreshes its `PATH`.
- Still missing FFmpeg? Run: `winget install --id Gyan.FFmpeg -e` and reopen your terminal.

### 3. "My speaker sits on the left or right side of a wide 16:9 video — will they be cut off?"
No! `auto_reframe.py` automatically scans your video to detect where the speaker sits horizontally and centers the `9:16` crop on them. If you ever want to manually nudge the crop left (`0.2`) or right (`0.8`), just tell Claude *"move the crop left to focus on the speaker on the left"*.

### 4. "Transcription is slightly off or my audio is noisy"
Use a larger Whisper model for higher accuracy by telling Claude *"use the medium Whisper model"*, or pass `--model small.en` / `--model medium` in the terminal.

### 5. "Does it work completely offline without internet?"
Yes! Once Python packages and your first Whisper model are cached locally, transcription, video editing, sound design, `gallery.html`, and `xtrox/plan-review.html` all run **100% offline** with zero internet connection. (Even if Whisper isn't installed, `--auto-fallback` can still cut pauses offline using FFmpeg `silencedetect`!)

---

<details>
<summary><b>⚙️ Advanced CLI Reference (For Developers & Power Users — Click to Expand)</b></summary>

<br>

You can run the full pipeline in one command or invoke any stage individually:

```bash
# 0. Toolchain & environment diagnostics
python minimal-shorts/scripts/doctor.py

# 1. End-to-end single-command runner
python minimal-shorts/scripts/run_pipeline.py inbox/clip.mp4 \
  --project ./my-short \
  --preset creator-viral \
  --caption-style pill-highlight \
  --palette obsidian-neon \
  --ambient-bed \
  --model small.en \
  --target 32

# 2. Individual pipeline modules
python minimal-shorts/scripts/transcribe.py inbox/clip.mp4 --out work/transcript.json --model small.en
python minimal-shorts/scripts/auto_reframe.py inbox/clip.mp4 --json
python minimal-shorts/scripts/plan_edit.py work/transcript.json --auto --preset ai-tech --source inbox/clip.mp4 --out work/plan.json
python minimal-shorts/scripts/validate.py --plan work/plan.json
python minimal-shorts/scripts/build_video.py inbox/clip.mp4 work/plan.json --bgm music.mp3 --out output/short.mp4
python minimal-shorts/scripts/export_subtitles.py work/plan.json --srt output/short.srt --vtt output/short.vtt
python minimal-shorts/scripts/review.py output/short.mp4 work/plan.json --out work/review
python minimal-shorts/scripts/social_pack.py work/plan.json --out-dir output --stem short

# 3. Rebuild procedural 24-WAV SFX pack or distributable .skill archive
python minimal-shorts/scripts/make_sfx.py --out minimal-shorts/assets/sfx
python minimal-shorts/scripts/package_skill.py

# 4. Run automated unit + E2E FFmpeg test suite
python -m unittest discover -s tests -v
```

### Architecture & Engineering Docs
- [System Architecture (`docs/ARCHITECTURE.md`)](docs/ARCHITECTURE.md)
- [Engineering Audit Report (`docs/AUDIT_REPORT.md`)](docs/AUDIT_REPORT.md)
- [Platform UI Safe Zones (`minimal-shorts/references/platform-specs.md`)](minimal-shorts/references/platform-specs.md)
- [Troubleshooting Playbook (`minimal-shorts/references/troubleshooting.md`)](minimal-shorts/references/troubleshooting.md)
- [Contributing Guide (`CONTRIBUTING.md`)](CONTRIBUTING.md)

</details>

---

## 📄 License

Released under the [MIT License](LICENSE) — free for personal, creator, agency, and commercial use.
If this saves you hours of video editing, drop a ⭐ on the repo!
