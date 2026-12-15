#!/usr/bin/env python3
"""review.py — extract review material for the Xtrox Plan/Review app.

Writes to --out (default work/review):
  review.json      timeline map: segments, scenes, thumbnails, theme, offsets
  thumb_*.jpg      chronological frame thumbnails keyed by final-timeline second

  python review.py output/short.mp4 work/plan.json --out work/review
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import check_env, compute_timeline, load_theme, probe, read_json, write_json  # noqa: E402


def grab(video: Path, t: float, out: Path) -> str | None:
    p = subprocess.run(
        [
            "ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{max(0.0, t):.2f}",
            "-i", str(video), "-frames:v", "1", "-vf", "scale=270:-2", "-q:v", "4", str(out),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return out.name if p.returncode == 0 and out.exists() else None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video")
    ap.add_argument("plan")
    ap.add_argument("--out", default="work/review")
    args = ap.parse_args()

    check_env()
    video, out = Path(args.video), Path(args.out)
    if not video.exists():
        raise SystemExit(f"video not found: {video}")
    out.mkdir(parents=True, exist_ok=True)
    plan = read_json(args.plan)
    theme = load_theme(plan.get("theme", {}).get("palette"), plan.get("theme", {}).get("font"))
    info = probe(video)
    actual_dur = info["duration"]

    offsets, scenes, planned_dur = compute_timeline(plan)
    final_dur = actual_dur if actual_dur > 0 else planned_dur

    # Collect candidate frame captures in true chronological timeline order
    candidates: list[dict[str, Any]] = []
    for seg in plan.get("segments", []):
        seg_dur = seg["src_end"] - seg["src_start"]
        t = offsets[seg["id"]] + min(seg_dur * 0.5, 1.2)
        if t < final_dur - 0.08:
            candidates.append({
                "grab_t": t,
                "t": round(t, 2),
                "kind": seg["type"],
                "seg": seg["id"],
                "text": seg.get("text", "")[:80],
            })
    for sc in scenes:
        grab_t = sc["start"] + min(sc["hold"] * 0.5, max(0.1, sc["hold"] - 0.1))
        if grab_t < final_dur - 0.05:
            candidates.append({
                "grab_t": grab_t,
                "t": round(sc["start"], 2),
                "kind": sc["kind"],
                "seg": sc["id"],
                "text": sc.get("text", "")[:80],
            })
    end_t = max(0.0, final_dur - 0.25)
    candidates.append({
        "grab_t": end_t,
        "t": round(end_t, 2),
        "kind": "end",
        "seg": "",
        "text": "final frame",
    })

    candidates.sort(key=lambda c: c["grab_t"])

    shots: list[dict[str, Any]] = []
    for n, cand in enumerate(candidates):
        name = grab(video, cand["grab_t"], out / f"thumb_{n:02d}.jpg")
        if name:
            shots.append({
                "t": cand["t"],
                "thumb": name,
                "kind": cand["kind"],
                "seg": cand["seg"],
                "text": cand["text"],
            })

    report = {
        "version": 1,
        "final": str(video),
        "duration": round(final_dur, 2),
        "planned_duration": round(planned_dur, 2),
        "source_duration": plan.get("meta", {}).get("source_duration"),
        "theme": theme,
        "segments": plan.get("segments", []),
        "fullscreens": plan.get("fullscreens", []),
        "scenes": scenes,
        "offsets": offsets,
        "shots": shots,
    }
    write_json(out / "review.json", report, indent=1)
    print(f"{len(shots)} thumbnails + review.json -> {out}")
    print("open xtrox/plan-review.html and load this folder alongside the plan")


if __name__ == "__main__":
    main()
