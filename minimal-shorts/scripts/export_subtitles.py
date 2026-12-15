#!/usr/bin/env python3
"""export_subtitles.py — generate SRT and WebVTT sidecar subtitles from plan.json.

Produces platform-ready closed-caption files mapped to final-timeline timestamps
(accounting for pause cuts and interleaved full-screen scenes).

  python export_subtitles.py work/plan.json --srt output/short.srt --vtt output/short.vtt
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from captions import build_caption_cards  # noqa: E402
from common import compute_timeline, read_json  # noqa: E402


def _fmt_srt_time(t: float) -> str:
    ms_total = int(round(max(0.0, float(t)) * 1000))
    h, rem = divmod(ms_total, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _fmt_vtt_time(t: float) -> str:
    return _fmt_srt_time(t).replace(",", ".")


def build_subtitle_cues(plan: dict[str, Any], include_scenes: bool = True) -> list[dict[str, Any]]:
    offsets, scenes, _ = compute_timeline(plan)
    cards = build_caption_cards(plan, offsets)
    cues: list[dict[str, Any]] = [
        {"start": c["start"], "end": c["end"], "text": c["text"]}
        for c in cards
        if c["text"].strip()
    ]
    if include_scenes:
        for sc in scenes:
            label = sc["text"].strip()
            if sc.get("sub"):
                label = f"{label} — {sc['sub'].strip()}"
            if label:
                cues.append({"start": sc["start"], "end": sc["end"], "text": label})
    cues.sort(key=lambda c: (c["start"], c["end"]))
    return cues


def render_srt(plan: dict[str, Any], include_scenes: bool = True) -> str:
    cues = build_subtitle_cues(plan, include_scenes=include_scenes)
    blocks = []
    for idx, cue in enumerate(cues, start=1):
        blocks.append(
            f"{idx}\n{_fmt_srt_time(cue['start'])} --> {_fmt_srt_time(cue['end'])}\n{cue['text']}"
        )
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def render_vtt(plan: dict[str, Any], include_scenes: bool = True) -> str:
    cues = build_subtitle_cues(plan, include_scenes=include_scenes)
    blocks = ["WEBVTT", ""]
    for idx, cue in enumerate(cues, start=1):
        blocks.append(
            f"{idx}\n{_fmt_vtt_time(cue['start'])} --> {_fmt_vtt_time(cue['end'])}\n{cue['text']}"
        )
        blocks.append("")
    return "\n".join(blocks).rstrip() + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("plan", help="path to work/plan.json")
    ap.add_argument("--srt", default=None, help="write SubRip (.srt) file")
    ap.add_argument("--vtt", default=None, help="write WebVTT (.vtt) file")
    ap.add_argument("--no-scenes", action="store_true", help="omit full-screen text cards from cues")
    args = ap.parse_args()

    plan = read_json(args.plan)
    include_scenes = not args.no_scenes

    if not args.srt and not args.vtt:
        base = Path(args.plan).with_suffix("")
        args.srt = str(base) + ".srt"
        args.vtt = str(base) + ".vtt"

    if args.srt:
        p = Path(args.srt)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(render_srt(plan, include_scenes=include_scenes), encoding="utf-8")
        print(f"wrote {p}")
    if args.vtt:
        p = Path(args.vtt)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(render_vtt(plan, include_scenes=include_scenes), encoding="utf-8")
        print(f"wrote {p}")


if __name__ == "__main__":
    main()
