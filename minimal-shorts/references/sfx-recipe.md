# SFX Recipe

24 sounds in `assets/sfx/`, six families. Files are mono WAV, 48 kHz, 16-bit,
pre-normalised to -6 dBFS; build_video.py applies the event levels below.

## Inventory

| Family | Files |
|---|---|
| whoosh | whoosh-short, whoosh-mid, whoosh-long, whoosh-reverse |
| glitch | glitch-stutter, glitch-zap, glitch-static, glitch-error |
| riser | riser-short, riser-long, downer |
| impact | impact-deep, impact-punchy, impact-sub, impact-cine |
| ui | ui-click, ui-double, ui-tick, ui-pop |
| capture | shutter-dslr, shutter-soft, swipe, shimmer, transition-blast |

## Event → sound → level

| Event | Default sound | Level (rel to voice) | Timing |
|---|---|---|---|
| cut seam (a-roll joins) | whoosh-short/mid cycling | -18 dB | starts 120 ms before the seam |
| cut seam after a big pause | whoosh-long | -18 dB | 150 ms pre-lap |
| enter full-screen | riser-short (riser-long if hold > 2.5 s) | -16 dB | starts 800 ms before reveal |
| full-screen reveal | impact-deep (stat) / impact-punchy (else) | -12 dB | hits on frame 0 of the scene |
| exit full-screen | whoosh-reverse | -18 dB | 120 ms pre-lap |
| caption card pop | ui-click (every 2nd card) | -20 dB | frame 0 of card |
| b-roll entry | shutter-soft (keyword) / ui-pop (badge) / swipe (progress) | -16 dB | frame 0 |
| list item change | ui-tick | -20 dB | on the badge flip |
| stat appears | shimmer (only if no impact used) | -16 dB | with reveal |
| video end | downer | -16 dB | last 900 ms, under final word |
| finale/stinger | transition-blast | -12 dB | only if user asks for a stinger |

## Rules of thumb

- Peak ceiling: any SFX peak must sit ≥ 6 dB below the voice at that moment.
- Density cap: max ~1 punctuating sound per 2 s of runtime, excluding caption
  clicks. Over-sounding is the #1 tell of a bad minimal edit.
- Family hygiene: don't follow a glitch with a glitch; don't reuse the same
  whoosh variant more than twice in a row (build cycles them for you).
- glitch-* exists for stylised horror/tech edits only — default edits use none.
- Mute check: after mixing, audition with the voice muted. If the sound design
  alone tells a story, it's too loud; pull 3 dB and re-check.

## Regenerating / extending

`python scripts/make_sfx.py --out assets/sfx` rebuilds all 24 WAVs
(procedural synthesis — deterministic, no downloads). Add a family by adding a
generator function and registering it in `SOUND_SPECS`; keep the -6 dBFS
normalisation so the recipe levels stay valid.
