# Reference Frames Guide

`assets/frames.json` holds 190+ annotated reference frames distilled from 25
breakdown videos. `assets/gallery.html` renders them as a browsable board —
open it in any browser (no server needed). Filter by category or search by
caption text.

## Frame entry shape

```json
{
  "id": "FS-012",
  "category": "full-screen",       // a-roll-hook | a-roll-body | b-roll | full-screen
  "title": "Stat reveal, huge number",
  "says": "…and that's how much it cost.",
  "shows": "Pure paper background, '$1,204' in 240px mono, qualifier small below",
  "moves": "Riser in, 1.00→1.04 zoom across hold, impact on reveal, whoosh out",
  "layout": {                       // reproducible spec for captions.py / scene renders
    "type": "stat",
    "align": "center",
    "caption_size": 240,
    "keyword_accent": true,
    "position": "middle"
  },
  "audio": ["riser-short", "impact-deep"]
}
```

## When to consult

- **Before planning a scene type you'll use a lot** — skim 5–10 frames of that
  category to refresh the vocabulary (layouts vary more than beginners assume).
- **When the user references a look** — "make it like that one with the big
  number" → search frames.json for it, adopt its `layout` block.
- **When inventing new layouts** — don't. Find the nearest frame, adapt it,
  and cite the frame id in the plan (`frames: ["FS-012"]`). This keeps the edit
  inside the style instead of drifting.

## Categories at a glance

| Category | Count | Coverage |
|---|---|---|
| a-roll-hook | 40 | hook caption shapes, keyword highlights, question/stat/claim hooks |
| a-roll-body | 60 | caption positions, emphasis patterns, list counters, progress bars |
| b-roll | 50 | keyword inserts, badges, progress states, second-angle frames |
| full-screen | 44 | statement, question, list, stat, quote layouts and variants |

Counts sum to 194. Each frame's `moves` and `audio` fields are consistent with
`references/rules.md` § 8 — the frames are executable specs, not moodboard
dressing: `layout` feeds directly into caption/scene rendering parameters.
