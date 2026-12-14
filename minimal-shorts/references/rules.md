# The Rule Book

Distilled from frame-by-frame breakdowns of 25 reference shorts. Numbers here
are defaults encoded in the scripts; when you deviate, deviate on purpose and
say so in the plan.

Contents:
1. Retention physics
2. The hook
3. Pacing and pause cutting
4. Caption rules
5. Full-screen scenes
6. B-roll frames
7. Colour and type (themes)
8. Sound design
9. Platform and export specs
10. Fallbacks (no Whisper, no libass)

---

## 1. Retention physics

A short is a promise-delivery machine. Viewers decide to leave within ~3 s and
re-decide every ~8 s. Everything below serves two instincts:

- **Momentum**: the video must always be mid-motion — a cut, a pop, a reveal.
- **Clarity**: one idea on screen at a time; the eye should never hunt.

Practical consequences: cut every non-word sound the speaker makes ("um", lip
smacks, breaths longer than 0.4 s); never let a caption card outlive its word
by more than 250 ms; place the next visual event before the viewer's attention
decays (roughly every 1.5–3 s something moves).

## 2. The hook

The hook is the first 1–3 s, and it is a scene of its own (`a-roll-hook`).

- Source it from the strongest claim, number, question or contradiction in the
  material — not necessarily the chronological opening line.
- Keep it under 12 words. If the best line is longer, split: keyword full-screen
  first, then the line.
- Never open with filler ("so", "yeah", "um", "okay so"). Transcription gives
  you filler words; drop them from the plan.
- Preferred hook shapes (see frames.json `a-roll-hook`): the claim ("X is dead"),
  the question ("why does nobody talk about X?"), the number ("3 things..."),
  the contradiction ("everyone does X. it's wrong."), the proof ("this made $Y").
- The hook must be understandable with sound OFF: it gets a caption card with a
  highlighted keyword, not plain text.

## 3. Pacing and pause cutting

Pause map thresholds (transcribe.py emits these):

| Gap | Action |
|---|---|
| < 0.40 s inside sentence | keep (natural speech) |
| 0.40–0.60 s inside sentence | tighten to 0.18 s |
| > 0.60 s between sentences | tighten to 0.28 s (0.40 s before a full-screen) |
| Any gap > 1.5 s | cut entirely, whoosh over the seam |

Cut mechanics: cuts happen at word boundaries with 30 ms of pre-roll padding so
words never clip. Consecutive kept ranges are hard cuts (no crossfades — they
read as slideshow, not edit).

Line selection: score each sentence 1–3 for (a) advance-the-point, (b) contains
a concrete (number/name/object), (c) emotional charge. Drop 2-scorers first.
Target 25–55 s; the weakest third of lines goes before any good line does.

## 4. Caption rules

- 1–3 words per card, word-timed from Whisper (never hand-timed).
- Position: centre, ~62–70% down the frame (inside TikTok/Reels safe area,
  below the face, above UI). X-offset 0 unless a face sits low; then \an8 top
  third.
- Style: mono font (theme `font`), all-caps for hooks and full-screens,
  sentence-case for body lines. Bold, slight letter-spacing.
- Active word pops: scale 0.9 → 1.0 over 120 ms; active word in accent colour,
  inactive words in text colour at 85%.
- Max 2 lines per card; if 3 words don't fit, the card wraps to 2 lines
  (\q2 smart wrapping).
- Never caption a word that is bleeped/cut; captions must match audio exactly.
- Numbers, %, and $ always get the accent colour even when not the active word.

## 5. Full-screen scenes

Full-screen = theme background fills the frame, type does the talking, source
video is absent for the beat (1.5–3.5 s). Use at pivots only:

| Kind | Use when | Layout |
|---|---|---|
| `statement` | the thesis or flip | 2–5 word line, centre, keyword accent |
| `question` | hand-off to the answer | line + "?" , slight zoom-in |
| `list` | enumerations ("3 things") | number huge in accent, items stacked |
| `stat` | a number is the point | number 220–280 px, qualifier small below |
| `quote` | someone said it | line + em-dash attribution |

Rules: enter with 0.8 s riser + impact on reveal; hold each card ≥ 1.2 s (read
speed ≈ 3 words/s + 0.5 s buffer); slow zoom-in 1.00→1.06 over the hold; return
to A-roll with a whoosh. Max ~1 full-screen per 15 s of runtime, and never two
in a row.

## 6. B-roll frames

B-roll = the talk continues under a different visual: a zoomed detail, a second
angle, an inserted object/graphic shot. In minimal edits B-roll is mostly
typographic inserts over the footage's own texture:

- Keyword insert: one word large over a blurred/pushed-in A-roll frame.
- Progress bar: thin accent line creeping along the bottom edge (list videos).
- Number badge: "2/" counter top-right during lists.
- B-roll frames last 1.5–4 s and always get a UI click or shutter on entry.
- If the source is a single static shot, B-roll is mandatory at least twice —
  static framing for 40 s reads as a podcast, not a short.

## 7. Colour and type (themes)

`assets/themes.json` ships 5 palettes. Default `warm-paper`:

- bg `#FAF9F6`, text `#111111`, accent `#E03616`, muted `#8A8A8A`, panel `#F0EEE9`
- font: mono stack (JetBrains Mono → Consolas → DejaVu Sans Mono → Courier New)

Others: `pure-dark` (black/white/blue — tech, AI, dev), `mint-clinic`
(white/green — health, productivity), `sand-editorial` (cream/brown serif feel —
storytelling), `ink-highcontrast` (white/black/orange — sports, hustle).

Selection: pick by topic (table above); when unsure, use warm-paper — it reads
premium in almost any niche. One palette per video; the accent may swap per
full-screen keyword, nothing else may change mid-video.

Type: mono for captions and stats, grotesk for statement scenes. Sizes
(1080x1920): caption 58–66 px, statement 96–120 px, stat number 220–280 px,
b-roll keyword 130–160 px.

## 8. Sound design

Voices normalised to -14 LUFS. SFX sit under the voice:

| Event | Sound | Level |
|---|---|---|
| Hard cut seam | whoosh (variant cycles) | -18 dB rel |
| Into full-screen | riser 0.8 s pre-roll | -16 dB rel |
| Full-screen reveal | impact (deep for stat, punchy otherwise) | -12 dB rel |
| Caption card pop | UI click | -20 dB rel, every 2nd card only |
| B-roll entry | shutter or click | -16 dB rel |
| List item change | UI tick | -20 dB rel |
| End of video | soft downer / reverse whoosh | -16 dB rel |

Never: SFX over the hook's first word, more than one impact per 3 s, or SFX
during continuous fast speech (unless it's the cut seam itself). The recipe
detail is `references/sfx-recipe.md`; the wiring is automatic in build_video.py.

## 9. Platform and export specs

- Canvas 1080x1920, 30 fps, H.264 high profile, yuv420p, AAC 48 kHz.
- Safe areas: keep captions above y≈1600, below y≈300 (UI overlap), and inside
  x 120–960 for anything the user must read.
- Loudness -14 LUFS, true peak -1.5 dB.
- File name: `<topic>-<hook-keyword>-v1.mp4` (version bumps on review rounds).
- Cover frame: export the hook caption card as `<name>-cover.jpg` (frame at
  hook peak) — the user needs a thumbnail.

## 10. Fallbacks

- **No faster-whisper**: `ffmpeg silencedetect` gives pause boundaries; captions
  then run on silence-gap timing (cards lose word-sync — acceptable for a draft,
  tell the user). Install faster-whisper for the real pass.
- **No libass in ffmpeg**: render captions with drawtext per card (slower,
  less styling) — build_video.py does this automatically when the subtitles
  filter test fails.
- **Vertical source**: skip crop, keep scale check; horizontal source: centre
  crop 9:16 (subject offset adjustable via plan `reframe.offset_x`).
