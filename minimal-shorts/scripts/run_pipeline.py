#!/usr/bin/env python3
"""run_pipeline.py — single-command end-to-end minimal short-form video editor.

Runs Phase 1 (transcribe) -> Phase 2 (auto-plan + validate) -> Phase 3 (build)
-> Phase 4 (Xtrox review timeline + Retention Scorecard & social copy pack).

  python run_pipeline.py input.mp4 --project ./my-short --preset creator-viral --target 32
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
from common import VALID_CAPTION_STYLES  # noqa: E402


def _run_step(label: str, args: list[str]) -> None:
    print(f"\n==> {label}")
    cmd = [sys.executable] + args
    p = subprocess.run(cmd)
    if p.returncode != 0:
        raise SystemExit(f"pipeline halted at '{label}' (exit code {p.returncode})")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video", help="source talking-head or podcast clip")
    ap.add_argument("--project", default=".", help="project folder (writes work/ and output/)")
    ap.add_argument("--out-name", default=None, help="output filename stem (default: <video-stem>-short)")
    ap.add_argument("--model", default="base.en", help="faster-whisper model name")
    ap.add_argument("--language", default=None, help="force ISO language code")
    ap.add_argument("--preset", default=None, help="one-click style preset (creator-viral, ai-tech, podcast-editorial, ...)")
    ap.add_argument("--palette", default=None, help="theme palette from assets/themes.json")
    ap.add_argument("--caption-style", default=None, choices=list(VALID_CAPTION_STYLES), help="caption engine style")
    ap.add_argument("--ambient-bed", action="store_true", help="add subtle royalty-free ducked ambient background pad")
    ap.add_argument("--bgm", default=None, help="optional background music file (auto-ducked under voice)")
    ap.add_argument("--target", type=float, default=32.0, help="target runtime in seconds")
    ap.add_argument("--auto-fallback", action="store_true", help="fall back to silencedetect if faster-whisper missing")
    ap.add_argument("--skip-transcribe", action="store_true", help="reuse existing work/transcript.json")
    ap.add_argument("--apply-notes", default=None, help="apply Xtrox notes.json to existing work/plan.json and rebuild")
    args = ap.parse_args()

    video = Path(args.video).resolve()
    if not video.exists():
        raise SystemExit(f"source video not found: {video}")

    proj = Path(args.project).resolve()
    work_dir = proj / "work"
    out_dir = proj / "output"
    work_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    transcript_path = work_dir / "transcript.json"
    plan_path = work_dir / "plan.json"
    stem = args.out_name or f"{video.stem}-short"
    out_mp4 = out_dir / f"{stem}.mp4"
    review_dir = work_dir / "review"

    if args.apply_notes:
        if not plan_path.exists():
            raise SystemExit(f"cannot apply notes: {plan_path} does not exist")
        _run_step(
            "Apply Xtrox review notes",
            [
                str(SCRIPTS_DIR / "plan_edit.py"),
                str(plan_path),
                "--apply-notes",
                str(Path(args.apply_notes).resolve()),
                "--out",
                str(plan_path),
            ],
        )
    else:
        if not args.skip_transcribe or not transcript_path.exists():
            t_args = [
                str(SCRIPTS_DIR / "transcribe.py"),
                str(video),
                "--out",
                str(transcript_path),
                "--model",
                args.model,
            ]
            if args.language:
                t_args += ["--language", args.language]
            if args.auto_fallback:
                t_args.append("--auto-fallback")
            _run_step("Phase 1: Transcribe & pause map", t_args)

        p_args = [
            str(SCRIPTS_DIR / "plan_edit.py"),
            str(transcript_path),
            "--auto",
            "--target",
            str(args.target),
            "--source",
            str(video),
            "--out",
            str(plan_path),
        ]
        if args.preset:
            p_args += ["--preset", args.preset]
        if args.palette:
            p_args += ["--palette", args.palette]
        if args.caption_style:
            p_args += ["--caption-style", args.caption_style]
        if args.ambient_bed:
            p_args.append("--ambient-bed")
        if args.bgm:
            p_args += ["--bgm", args.bgm]
        _run_step("Phase 2: Auto-plan edit", p_args)

    _run_step(
        "Validate edit plan",
        [str(SCRIPTS_DIR / "validate.py"), "--plan", str(plan_path)],
    )

    b_args = [
        str(SCRIPTS_DIR / "build_video.py"),
        str(video),
        str(plan_path),
        "--out",
        str(out_mp4),
    ]
    if args.ambient_bed:
        b_args.append("--ambient-bed")
    if args.bgm:
        b_args += ["--bgm", args.bgm]
    _run_step("Phase 3: Render 9:16 short + captions + SFX", b_args)

    _run_step(
        "Phase 4: Extract Xtrox review timeline",
        [
            str(SCRIPTS_DIR / "review.py"),
            str(out_mp4),
            str(plan_path),
            "--out",
            str(review_dir),
        ],
    )

    _run_step(
        "Phase 5: Generate Retention Scorecard & Social Copy Pack",
        [
            str(SCRIPTS_DIR / "social_pack.py"),
            str(plan_path),
            "--out-dir",
            str(out_dir),
            "--stem",
            stem,
        ],
    )

    print("\nPipeline complete:")
    print(f"  Video  : {out_mp4}")
    print(f"  Cover  : {out_dir / (stem + '-cover.jpg')}")
    print(f"  SRT    : {out_dir / (stem + '.srt')}")
    print(f"  Social : {out_dir / (stem + '-social.md')}")
    print(f"  Plan   : {plan_path}")
    print(f"  Review : {review_dir / 'review.json'}")


if __name__ == "__main__":
    main()
