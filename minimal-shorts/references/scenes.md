# Scene Type Catalog

Every line in the plan is one of four scene types. `plan_edit.py` proposes a
type per line using the rules below; you (or the user, in Xtrox) can override.

## a-roll-hook

The opening scene, 1–3 s. Talking head (or source footage) + hook caption card
with the keyword in accent. Motion: slow push-in from 1.00→1.03 across the hook.
SFX: none over the first word; a soft click when the first caption card pops.
Choose the strongest line per rules.md § 2. Exactly one per video, always first.

## a-roll

The default body scene: the speaker, cropped 9:16, pop captions under the face.
Motion is carried by the cuts themselves (seams every 2–6 s) plus caption pops.
No extra effects — resist the urge to zoom constantly; reference edits zoom on
emphasis words only, max 2 zooms per 10 s.

## b-roll

The talk continues, the visual changes. Sub-kinds (plan field `broll.kind`):

- `keyword` — one big word over a pushed-in, slightly blurred A-roll frame
- `badge` — "2/" style counter, top-right, during lists
- `progress` — thin accent bar creeping along the bottom (list/tip videos)
- `insert` — an object/graphic frame the source itself contains (podcast B-cam,
  screen capture); only when the source actually has usable footage

Pick b-roll at: the second half of the video (attention dip), every list item
change, and any line that references something visible ("this chart", "my
screen"). Never at the hook, never two b-rolls back-to-back.

## full-screen

Theme background replaces the footage for 1.5–3.5 s. Kinds: `statement`,
`question`, `list`, `stat`, `quote` (layouts in rules.md § 5). Enter = riser,
reveal = impact, exit = whoosh back to A-roll.

Selection rules in priority order:

1. A number that IS the point → `stat`.
2. A list intro ("3 things…") → `list` (with badge/progress b-roll on items).
3. A quote worth framing → `quote`.
4. The thesis-flip line ("…and that's the mistake") → `statement`.
5. A question the rest of the video answers → `question`.
6. Otherwise: a-roll.

Budget: max 1 full-screen per ~15 s, never consecutive, first full-screen
no earlier than the 6th second (the hook owns the start).

## Scene sequencing pattern (typical 35 s edit)

```
hook(a-roll-hook) → a-roll ×3 → stat(full-screen) → a-roll ×2
→ b-roll keyword → a-roll ×2 → statement(full-screen) → a-roll ×2 → out
```

That's ~11 visual events in 35 s — one event per ~3.2 s, matching the momentum
rule. If your plan has long unbroken a-roll stretches, insert b-roll or promote
a line to full-screen.
