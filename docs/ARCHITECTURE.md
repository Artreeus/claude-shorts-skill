# System Architecture — `claude-shorts-skill` (`minimal-shorts`)

`minimal-shorts` is a deterministic, local-first vertical video editing pipeline packaged as a Claude Code Agent Skill. Rather than delegating frame-accurate timing or FFmpeg filter graphs to ad-hoc LLM shell commands, Claude acts as the **creative director** (evaluating transcript hooks, choosing scene pivots, and interpreting user review notes), while deterministic Python modules handle speech alignment, ASS typography, procedural audio synthesis, and EBU R128 broadcast mastering.

```mermaid
flowchart LR
    IN["Raw Clip (16:9 / 9:16)"] --> T["transcribe.py\nWhisper ASR / Silencedetect"]
    T --> TR["work/transcript.json"]
    TR --> P["plan_edit.py\nRule-Book Auto-Planner"]
    P --> PL["work/plan.json"]
    PL --> V["validate.py\nSchema & Rule Guard"]
    V --> B["build_video.py\n5-Stage FFmpeg Engine"]
    B --> OUT["output/short.mp4\n+ cover.jpg + .srt"]
    OUT --> R["review.py\nTimeline Extractor"]
    R --> X["xtrox/plan-review.html\nOffline Plan & Frame Review"]
    X -->|notes.json| P
```

---

## 5-Stage Video Assembly (`scripts/build_video.py`)

Intermediates are isolated under `<output_dir>/build/` so every stage is inspectable and debuggable:

1. **Stage A — A-Roll Block Trimming & 9:16 Lanczos Reframe (`aroll_N.mp4`)**
   - Splits segments into blocks at full-screen boundaries.
   - Applies word-boundary cuts (`30 ms` pre-roll, tightened intra-sentence `0.18 s` and inter-sentence `0.28 s` gaps).
   - Normalizes variable-frame-rate (VFR) mobile clips to constant `30 fps`, `yuv420p`, `48 kHz` stereo AAC.
   - Applies per-scene visual treatments: `1.03×` punch-in on `a-roll-hook`, and `1.10×` crop + `boxblur=8:2` on `b-roll` keyword segments.
2. **Stage B — Full-Screen Scene Cards (`scene_FSXX.mp4`)**
   - Renders `1080×1920` high-DPI Pillow PNG cards (`statement`, `question`, `list`, `stat`, `quote`) using the active palette from `assets/themes.json` with token-level keyword and numeral accent coloring.
   - Animates each card into an H.264 segment with a smooth `1.00 → 1.06` Lanczos `zoompan` push-in paired with silent 48 kHz stereo audio so stream parameters match Stage A identically.
3. **Stage C — Lossless Interleaved Concatenation (`assembled.mp4`)**
   - Concatenates A-roll blocks and full-screen scene MP4s via the FFmpeg `concat` demuxer (`-c copy`, with automatic re-encode fallback if container timebases diverge).
4. **Stage D — Pop Caption Burn-In & Sidecars (`captioned.mp4` + `.srt`/`.vtt`)**
   - `captions.py` compiles final-timeline word timestamps into a `1080×1920` ASS v4+ stylesheet featuring `1–3` word cards, `120 ms` `90% → 100%` arrival pop, active-word accent highlighting, `85%` inactive-word opacity, high-contrast background outlines, and `\p1` vector list progress bars.
   - If the host FFmpeg binary lacks `libass`, `build_video.py` automatically falls back to a multi-card `drawtext` filter script.
   - `export_subtitles.py` writes platform-ready `.srt` (and optional `.vtt`) closed-caption sidecars.
5. **Stage E — Procedural SFX Mixing & Broadcast Loudness (`output/short.mp4`)**
   - Schedules cut whooshes, pre-reveal risers, reveal impacts (`≥ 3.0 s` spacing guard), B-roll shutters/swipes, alternating caption UI clicks (never over the hook's opening word), and an outro downer.
   - Delays and attenuates each `-6 dBFS` procedural WAV (`-20` to `-12 dB` relative), sums via non-normalizing `amix`, and masters through `loudnorm=I=-14:TP=-1.5:LRA=11` into a `+faststart` MP4 + hook-peak `-cover.jpg`.
