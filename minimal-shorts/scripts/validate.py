#!/usr/bin/env python3
"""validate.py — validate bundled skill assets and project JSON artifacts.

Validates:
  --assets                 themes.json, sfx.json + 24 WAVs, frames.json (194) + gallery.html
  --transcript PATH        work/transcript.json schema & monotonic word timings
  --plan PATH              work/plan.json schema, hook rule, fullscreen anchors & retention window
  --notes PATH             notes.json override schema from Xtrox

  python validate.py --assets
  python validate.py --plan work/plan.json --strict
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import wave
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ASSETS, SFX_DIR, VALID_CAPTION_STYLES, compute_timeline, read_json  # noqa: E402

VALID_SEG_TYPES = {"a-roll-hook", "a-roll", "b-roll"}
VALID_BROLL_KINDS = {"keyword", "badge", "progress", "insert"}
VALID_FS_KINDS = {"statement", "question", "list", "stat", "quote"}
EXPECTED_FRAME_COUNTS = {
    "a-roll-hook": 40,
    "a-roll-body": 60,
    "b-roll": 50,
    "full-screen": 44,
}
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def validate_assets() -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    # 1. themes.json
    themes_path = ASSETS / "themes.json"
    if not themes_path.exists():
        errors.append("missing assets/themes.json")
        palettes = {}
    else:
        themes = read_json(themes_path)
        palettes = themes.get("palettes", {})
        if "warm-paper" not in palettes:
            errors.append("themes.json missing default 'warm-paper' palette")
        for name, pal in palettes.items():
            for key in ("bg", "ink", "accent", "muted", "panel"):
                val = pal.get(key, "")
                if not HEX_RE.match(str(val)):
                    errors.append(f"palette '{name}' has invalid hex for '{key}': {val!r}")
            if pal.get("font") not in ("mono", "grotesk"):
                errors.append(f"palette '{name}' has invalid font stack: {pal.get('font')!r}")
            cstyle = pal.get("caption_style")
            if cstyle is not None and cstyle not in VALID_CAPTION_STYLES:
                errors.append(f"palette '{name}' has invalid caption_style: {cstyle!r}")

    # 2. sfx.json + 24 WAV files
    sfx_json = SFX_DIR / "sfx.json"
    sfx_names: set[str] = set()
    if not sfx_json.exists():
        errors.append("missing assets/sfx/sfx.json")
    else:
        smeta = read_json(sfx_json)
        sounds = smeta.get("sounds", [])
        if len(sounds) != 24:
            errors.append(f"sfx.json expected 24 sounds, found {len(sounds)}")
        for s in sounds:
            for req in ("name", "family", "file", "duration", "default_level_db"):
                if req not in s:
                    errors.append(f"sfx.json entry missing '{req}': {s}")
            sfx_names.add(s.get("name", ""))
            wav_p = SFX_DIR / s.get("file", "")
            if not wav_p.exists():
                errors.append(f"missing WAV file referenced in sfx.json: {wav_p.name}")
            else:
                try:
                    with wave.open(str(wav_p), "rb") as w:
                        if w.getnchannels() != 1 or w.getsampwidth() != 2 or w.getframerate() != 48000:
                            errors.append(
                                f"{wav_p.name}: expected mono 16-bit 48kHz, got "
                                f"ch={w.getnchannels()} sw={w.getsampwidth()} sr={w.getframerate()}"
                            )
                        if w.getnframes() <= 0:
                            errors.append(f"{wav_p.name}: zero audio frames")
                except wave.Error as exc:
                    errors.append(f"{wav_p.name}: corrupt WAV ({exc})")

    wav_on_disk = list(SFX_DIR.glob("*.wav")) if SFX_DIR.exists() else []
    if len(wav_on_disk) != 24:
        errors.append(f"assets/sfx/ expected 24 .wav files on disk, found {len(wav_on_disk)}")

    # 3. frames.json (194 frames, 40/60/50/44) + gallery.html parity
    frames_path = ASSETS / "frames.json"
    if not frames_path.exists():
        errors.append("missing assets/frames.json")
    else:
        fdata = read_json(frames_path)
        frames = fdata.get("frames", [])
        if len(frames) != 194:
            errors.append(f"frames.json expected 194 frames, found {len(frames)}")
        counts = Counter(f.get("category") for f in frames)
        for cat, exp in EXPECTED_FRAME_COUNTS.items():
            if counts.get(cat, 0) != exp:
                errors.append(f"frames.json category '{cat}' expected {exp}, found {counts.get(cat, 0)}")
        seen_ids: set[str] = set()
        for f in frames:
            fid = f.get("id")
            if not fid or fid in seen_ids:
                errors.append(f"duplicate or missing frame id: {fid!r}")
            seen_ids.add(str(fid))
            for req in ("category", "title", "says", "shows", "moves", "layout", "audio"):
                if req not in f:
                    errors.append(f"frame {fid} missing field '{req}'")
            for aud in f.get("audio", []):
                if sfx_names and aud not in sfx_names:
                    errors.append(f"frame {fid} references unknown sfx '{aud}'")

        gallery_path = ASSETS / "gallery.html"
        if not gallery_path.exists():
            errors.append("missing assets/gallery.html")
        else:
            html = gallery_path.read_text(encoding="utf-8")
            cards = len(re.findall(r'<article\s+class="frame\b', html))
            if cards != len(frames):
                errors.append(f"gallery.html renders {cards} cards, expected {len(frames)}")

    return errors, warnings


def validate_transcript(data: dict[str, Any]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    for req in ("words", "sentences", "pauses", "meta"):
        if req not in data:
            errors.append(f"transcript missing top-level key '{req}'")
    words = data.get("words") or []
    if not words:
        errors.append("transcript contains 0 words")
    prev_s = -1.0
    for idx, w in enumerate(words):
        if not all(k in w for k in ("w", "s", "e")):
            errors.append(f"word[{idx}] missing w/s/e keys")
            continue
        if w["e"] < w["s"]:
            errors.append(f"word[{idx}] '{w['w']}' has end < start ({w['e']} < {w['s']})")
        if w["s"] < prev_s - 0.05:
            warnings.append(f"word[{idx}] '{w['w']}' non-monotonic start ({w['s']} < {prev_s})")
        prev_s = w["s"]
    if data.get("meta", {}).get("draft_only"):
        warnings.append("transcript was generated with silencedetect fallback (draft timing only)")
    return errors, warnings


def validate_plan(plan: dict[str, Any]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    themes = read_json(ASSETS / "themes.json").get("palettes", {})
    sfx_known = {s["name"] for s in read_json(SFX_DIR / "sfx.json").get("sounds", [])}
    frame_known = {f["id"] for f in read_json(ASSETS / "frames.json").get("frames", [])}

    theme_cfg = plan.get("theme") or {}
    pal = theme_cfg.get("palette", "warm-paper")
    if pal not in themes:
        errors.append(f"plan uses unknown theme palette '{pal}'")
    cstyle = theme_cfg.get("caption_style")
    if cstyle is not None and cstyle not in VALID_CAPTION_STYLES:
        errors.append(f"plan uses unknown theme caption_style '{cstyle}'")

    segments = plan.get("segments") or []
    if not segments:
        errors.append("plan has 0 segments")
        return errors, warnings

    seg_ids: set[str] = set()
    hooks = [s["id"] for s in segments if s.get("type") == "a-roll-hook"]
    if len(hooks) != 1:
        errors.append(f"plan must have exactly 1 'a-roll-hook' segment, found {len(hooks)} ({hooks})")
    elif segments[0].get("type") != "a-roll-hook":
        errors.append(f"'a-roll-hook' must be the first segment (found on {hooks[0]})")

    for i, seg in enumerate(segments):
        sid = seg.get("id", f"index-{i}")
        if sid in seg_ids:
            errors.append(f"duplicate segment id '{sid}'")
        seg_ids.add(sid)
        if seg.get("type") not in VALID_SEG_TYPES:
            errors.append(f"segment {sid} has invalid type {seg.get('type')!r}")
        s0, s1 = float(seg.get("src_start", 0)), float(seg.get("src_end", 0))
        if s1 <= s0:
            errors.append(f"segment {sid} has non-positive duration ({s0}..{s1})")
        if seg.get("type") == "b-roll":
            broll = seg.get("broll")
            if not isinstance(broll, dict) or broll.get("kind") not in VALID_BROLL_KINDS:
                errors.append(f"b-roll segment {sid} missing valid broll.kind ({VALID_BROLL_KINDS})")
        if i > 0 and seg.get("type") == "b-roll" and segments[i - 1].get("type") == "b-roll":
            warnings.append(f"back-to-back b-roll segments ({segments[i - 1]['id']}, {sid}) violate scenes.md")

        sfx_cfg = seg.get("sfx", "auto")
        if isinstance(sfx_cfg, dict):
            for k, v in sfx_cfg.items():
                if v is not None and v not in sfx_known:
                    errors.append(f"segment {sid} sfx.{k} references unknown sound '{v}'")
        elif sfx_cfg not in ("auto", "none", None, False):
            errors.append(f"segment {sid} has invalid sfx setting: {sfx_cfg!r}")

        for fid in seg.get("frames") or []:
            if fid not in frame_known:
                warnings.append(f"segment {sid} cites unknown reference frame id '{fid}'")

    fullscreens = plan.get("fullscreens") or []
    fs_ids: set[str] = set()
    for fs in fullscreens:
        fid = fs.get("id", "")
        if not fid or fid in fs_ids:
            errors.append(f"duplicate or empty fullscreen id {fid!r}")
        fs_ids.add(fid)
        if fs.get("kind") not in VALID_FS_KINDS:
            errors.append(f"fullscreen {fid} has invalid kind {fs.get('kind')!r}")
        if fs.get("after") not in seg_ids:
            errors.append(f"fullscreen {fid} references non-existent 'after' segment {fs.get('after')!r}")
        hold = float(fs.get("hold", 0))
        if hold < 1.2 or hold > 5.0:
            warnings.append(f"fullscreen {fid} hold={hold:.2f}s outside recommended 1.2-3.5s window")
        for ref_id in fs.get("frames") or []:
            if ref_id not in frame_known:
                warnings.append(f"fullscreen {fid} cites unknown reference frame id '{ref_id}'")

    _, scenes, final_dur = compute_timeline(plan)
    if final_dur < 15.0 or final_dur > 60.0:
        warnings.append(f"planned runtime {final_dur:.1f}s is outside the 25-55s retention target")
    if scenes and scenes[0]["start"] < 5.0:
        warnings.append(f"first full-screen starts at {scenes[0]['start']:.1f}s (rule recommends >= 6s)")

    return errors, warnings


def validate_notes(notes: dict[str, Any]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(notes, dict):
        return ["notes.json root must be an object"], []
    if "segments" in notes and not isinstance(notes["segments"], dict):
        errors.append("notes.segments must be an object keyed by segment ID")
    if "drop" in notes and not isinstance(notes["drop"], list):
        errors.append("notes.drop must be a list of segment IDs")
    if "fullscreens" in notes and not isinstance(notes["fullscreens"], list):
        errors.append("notes.fullscreens must be a list")
    return errors, warnings


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--assets", action="store_true", help="validate bundled skill assets")
    ap.add_argument("--transcript", default=None, help="validate a transcript.json file")
    ap.add_argument("--plan", default=None, help="validate a plan.json file")
    ap.add_argument("--notes", default=None, help="validate a notes.json file")
    ap.add_argument("--strict", action="store_true", help="treat warnings as non-zero exit failures")
    ap.add_argument("--json", action="store_true", help="emit JSON report")
    args = ap.parse_args()

    if not any([args.assets, args.transcript, args.plan, args.notes]):
        args.assets = True

    all_errors: list[str] = []
    all_warnings: list[str] = []

    if args.assets:
        e, w = validate_assets()
        all_errors.extend(f"[assets] {x}" for x in e)
        all_warnings.extend(f"[assets] {x}" for x in w)
    if args.transcript:
        e, w = validate_transcript(read_json(args.transcript))
        all_errors.extend(f"[transcript] {x}" for x in e)
        all_warnings.extend(f"[transcript] {x}" for x in w)
    if args.plan:
        e, w = validate_plan(read_json(args.plan))
        all_errors.extend(f"[plan] {x}" for x in e)
        all_warnings.extend(f"[plan] {x}" for x in w)
    if args.notes:
        e, w = validate_notes(read_json(args.notes))
        all_errors.extend(f"[notes] {x}" for x in e)
        all_warnings.extend(f"[notes] {x}" for x in w)

    ok = len(all_errors) == 0 and (not args.strict or len(all_warnings) == 0)
    if args.json:
        print(json.dumps({"ok": ok, "errors": all_errors, "warnings": all_warnings}, indent=2))
    else:
        for w in all_warnings:
            print(f"WARN: {w}")
        for e in all_errors:
            print(f"ERROR: {e}")
        if ok:
            print(f"VALID ({len(all_warnings)} warnings)")
        else:
            print(f"INVALID ({len(all_errors)} errors, {len(all_warnings)} warnings)")

    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
