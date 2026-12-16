# Platform Delivery & Safe-Zone Specifications

Every short exported by `build_video.py` renders to a master **1080×1920, 30 fps, H.264 High Profile (`yuv420p`), AAC 48 kHz, -14 LUFS (`-1.5 dBTP`), `+faststart`** MP4 plus a sidecar `.srt` closed-caption file and `-cover.jpg` poster frame.

---

## 1. Universal 1080×1920 UI Safe Zone

Platform overlays (creator handle, caption description, music ticker, like/comment/share rail, search bar, progress scrubber) occlude the outer edges of vertical video. Keep all burned typography inside the universal safe box:

| Boundary | Pixel Coordinate (1080×1920) | Margin | Reason |
|---|---|---|---|
| Top ceiling | `y ≥ 260` | 260 px from top | Status bar, "Following / For You" tabs, Reels camera icon, Shorts search |
| Bottom floor | `y ≤ 1560` | 360 px from bottom | Handle, 2-line post caption, audio marquee, Shop / Remix pills, scrubber |
| Left margin | `x ≥ 90` | 90 px from left | Edge crop on tall 20:9 OLED phones (`scale-to-fill` display crop) |
| Right margin | `x ≤ 940` | 140 px from right | Like / Comment / Bookmark / Share action column on TikTok, Reels & Shorts |

Default `captions.py` anchors:
- **Standard body / hook captions (`middle`)**: `(540, 1220)` (~63.5% height) — sits comfortably below chin level and 340 px above bottom UI chrome.
- **Long hook captions (`lower`)**: `(540, 1360)` (~70.8% height) — still 200 px above the universal floor.
- **Low-seated subject override (`top`)**: `(540, 420)` (~21.9% height) — below top tabs when the speaker's face occupies the lower third.
- **B-roll keyword hero**: `(540, 960)` (exact optical center).
- **List counter badge**: `(990, 180)` (`\an9` right-aligned, sits above the right action rail).

---

## 2. Platform-by-Platform Matrix

| Platform | Max Duration | Sweet-Spot Retention Window | Loudness Target | Closed Captions Sidecar | Cover / Thumbnail |
|---|---|---|---|---|---|
| **TikTok** | 10 min | **24 – 38 s** | -14 LUFS | Optional `.srt` (burned pop captions primary) | Select hook frame (`-cover.jpg`) |
| **Instagram Reels** | 90 s (feed) / 3 min | **22 – 35 s** | -14 LUFS | Auto-CC or `.srt` in Meta Business Suite | Upload `-cover.jpg` (check 4:5 grid crop: `y ∈ [285, 1635]`) |
| **YouTube Shorts** | 3 min | **28 – 52 s** | -14 LUFS | Upload `<name>.srt` in YouTube Studio for multilingual indexing | Custom frame selection on mobile |
| **LinkedIn Vertical** | 10 min | **35 – 55 s** | -14 to -16 LUFS | **Upload `<name>.srt`** (high muted autoplay feed share) | Upload `-cover.jpg` |

> **Instagram 1:1 / 4:5 Profile Grid Note:** When a Reel appears on an Instagram profile grid, it crops centrally to **4:5 (1080×1350, `y = 285..1635`)**. All `render_scene_png` layouts and `hook_peak` cover frames keep headlines within `y = 680..1260` so profile thumbnails never decapitate text.

---

## 3. Reframing Horizontal (16:9) & Two-Shot Podcast Sources

`plan.json` exposes normalized crop anchors in `reframe`:

```json
"reframe": {
  "offset_x": 0.5,
  "offset_y": 0.5
}
```

- `offset_x = 0.5` (default): dead-center 9:16 crop (`x = (iw - 1080) * 0.5`).
- `offset_x = 0.22`: left speaker in a wide 16:9 two-person podcast shot.
- `offset_x = 0.78`: right speaker in a wide 16:9 two-person podcast shot.
- `offset_y = 0.35`: bias upward when a vertical source has excessive headroom.
