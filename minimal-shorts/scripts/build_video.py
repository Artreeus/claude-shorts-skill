#!/usr/bin/env python3
"""build_video.py — execute the plan: cut, smart-reframe, caption, scenes, SFX/BGM, export.

Pipeline (staged for debuggability, intermediates kept in <out_dir>/build/):
  A  aroll_N.mp4       trim+concat kept ranges, 9:16 smart reframe, 2-cam emphasis punch-ins, b-roll blur
  B  scene_FSXX.mp4    studio motion-design full-screen cards (ambient glow + grain + zoompan 1.00->1.06)
  C  assembled.mp4     interleaved concat (stream copy, fallback re-encode)
  D  captioned.mp4     burn 5-style ASS pop captions (with automatic drawtext fallback if libass missing)
  E  final             SFX mix + optional sidechain-ducked BGM/ambient bed + loudnorm -14 LUFS + SRT

  python build_video.py input.mp4 work/plan.json --out output/short.mp4
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import wave
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from captions import build_caption_cards, render_ass, write_ass  # noqa: E402
from common import (  # noqa: E402
    SFX_DIR,
    VALID_CAPTION_STYLES,
    check_env,
    compute_timeline,
    ffmpeg_has_filter,
    hex_to_rgb,
    is_dark_color,
    load_theme,
    probe,
    read_json,
    resolve_font,
    resolve_font_file,
    write_json,
)
from export_subtitles import render_srt  # noqa: E402

W, H, FPS = 1080, 1920, 30

EYEBROW_LABELS = {
    "stat": "BY THE NUMBERS",
    "quote": "QUOTATION",
    "list": "KEY BREAKDOWN",
    "question": "THE QUESTION",
    "statement": "KEY TAKEAWAY",
}


def run(cmd: list[str], tag: str, cwd: Path | None = None) -> None:
    p = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p.returncode != 0:
        sys.stderr.write(p.stderr[-3000:] if p.stderr else f"{tag} failed\n")
        raise SystemExit(f"[{tag}] ffmpeg failed (code {p.returncode}). See stderr above.")


# ---------------------------------------------------------------- timeline --

def compute_offsets(plan: dict[str, Any]) -> tuple[dict[str, float], list[dict[str, Any]], float]:
    return compute_timeline(plan)


# ------------------------------------------------------------ scene render --

def wrap_text(draw: Any, text: str, font: Any, max_w: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _build_studio_backdrop(theme: dict[str, Any]) -> Any:
    """Render a subtle radial ambient accent aura + anti-banding tactile grain."""
    from PIL import Image

    bg_rgb = np.array(hex_to_rgb(theme["bg"]), dtype=np.float32)
    acc_rgb = np.array(hex_to_rgb(theme["accent"]), dtype=np.float32)
    dark = is_dark_color(theme["bg"])

    # Compute low-res radial gradient and upsample for instant (<15ms) smooth aura
    gh, gw = 240, 135
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
    nx = (xx - gw * 0.5) / (gw * 0.55)
    ny = (yy - gh * 0.46) / (gh * 0.42)
    dist2 = nx * nx + ny * ny
    strength = 0.13 if dark else 0.065
    aura = np.exp(-dist2 * 1.45)[..., None] * strength

    low = bg_rgb * (1.0 - aura) + acc_rgb * aura
    low_img = Image.fromarray(np.clip(low, 0, 255).astype(np.uint8)).resize(
        (W, H), resample=Image.Resampling.BILINEAR
    )
    arr = np.asarray(low_img, dtype=np.float32)

    # Deterministic fine editorial film/paper grain (±2.2 luma) eliminates H.264 8-bit banding
    rng = np.random.default_rng(42)
    grain = rng.normal(0.0, 2.1, size=(H, W, 1)).astype(np.float32)
    arr = np.clip(arr + grain, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def _draw_centered_highlighted_line(
    draw: Any,
    line: str,
    cx: int,
    y_top: float,
    font: Any,
    ink_hex: str,
    accent_hex: str,
    kw_lower: str,
    highlight_numbers: bool = False,
) -> None:
    tokens = line.split()
    if not tokens:
        return
    space_w = draw.textlength(" ", font=font)
    widths = [draw.textlength(tok, font=font) for tok in tokens]
    total_w = sum(widths) + space_w * max(0, len(tokens) - 1)
    x = cx - total_w / 2.0
    bb = draw.textbbox((0, 0), line, font=font)
    draw_y = y_top - bb[1]

    for idx, (tok, w_px) in enumerate(zip(tokens, widths)):
        bare = tok.strip('.,!?";:\u201c\u201d()[]').lower()
        is_num = highlight_numbers and any(ch.isdigit() for ch in bare)
        is_match = bool(kw_lower and bare == kw_lower) or is_num
        color = accent_hex if is_match else ink_hex
        draw.text((x, draw_y), tok, font=font, fill=color)
        x += w_px + (space_w if idx + 1 < len(tokens) else 0)


def render_scene_png(fs: dict[str, Any], theme: dict[str, Any], font_family: str, path: Path) -> None:
    from PIL import ImageDraw, ImageFont

    img = _build_studio_backdrop(theme)
    d = ImageDraw.Draw(img)
    font_file = resolve_font_file(font_family)
    accent_hex = theme["accent"]
    ink_hex = theme["ink"]
    muted_hex = theme["muted"]
    panel_hex = theme.get("panel", theme["bg"])

    def load(size: int) -> Any:
        if font_file and Path(font_file).exists():
            return ImageFont.truetype(font_file, size)
        try:
            return ImageFont.load_default(size=size)
        except TypeError:
            return ImageFont.load_default()

    text = str(fs.get("text", "")).strip()
    kind = fs.get("kind", "statement")
    kw = str(fs.get("keyword") or "").strip('.,!?";:\u201c\u201d').lower()
    cx = W // 2

    # Architectural corner framing micro-marks + eyebrow pill badge
    tick_c = muted_hex
    for tx, ty, dx, dy in [(76, 220, 22, 22), (W - 76, 220, -22, 22), (76, H - 260, 22, -22), (W - 76, H - 260, -22, -22)]:
        d.line([(tx, ty), (tx + dx, ty)], fill=tick_c, width=2)
        d.line([(tx, ty), (tx, ty + dy)], fill=tick_c, width=2)

    eyebrow = EYEBROW_LABELS.get(kind, "KEY POINT")
    eb_font = load(26)
    eb_bb = d.textbbox((0, 0), eyebrow, font=eb_font)
    eb_w = eb_bb[2] - eb_bb[0]
    pill_y = 540
    d.rounded_rectangle(
        [cx - eb_w / 2 - 26, pill_y, cx + eb_w / 2 + 26, pill_y + 48],
        radius=24,
        fill=panel_hex,
        outline=accent_hex,
        width=2,
    )
    d.text((cx - eb_w / 2, pill_y + 11 - eb_bb[1]), eyebrow, font=eb_font, fill=accent_hex)

    if kind == "stat":
        big = load(236)
        lines = wrap_text(d, text, big, 920)
        if len(lines) > 1:
            big = load(176)
            lines = wrap_text(d, text, big, 920)
        y = 770 - (len(lines) - 1) * 90
        for ln in lines:
            bb = d.textbbox((0, 0), ln, font=big)
            d.text((cx - (bb[2] - bb[0]) / 2, y - bb[1]), ln, font=big, fill=accent_hex)
            y += 196
        qualifier = str(fs.get("sub", "")).strip()
        if qualifier:
            small = load(44)
            q_lines = wrap_text(d, qualifier, small, 860)
            qy = max(1080, y - 30)
            for qln in q_lines:
                bb2 = d.textbbox((0, 0), qln, font=small)
                d.text((cx - (bb2[2] - bb2[0]) / 2, qy), qln, font=small, fill=ink_hex)
                qy += 58
            bar_y = qy + 56
        else:
            bar_y = 1220
        d.rounded_rectangle([cx - 80, bar_y, cx + 80, bar_y + 8], radius=4, fill=accent_hex)

    elif kind == "quote":
        big = load(78)
        quoted = text if text.startswith(('"', "\u201c")) else f"\u201c{text}\u201d"
        lines = wrap_text(d, quoted, big, 820)
        card_h = len(lines) * 106 + (110 if fs.get("sub") else 40) + 84
        top_y = 930 - card_h // 2
        d.rounded_rectangle(
            [86, top_y, W - 86, top_y + card_h],
            radius=28,
            fill=panel_hex,
            outline=muted_hex,
            width=1,
        )
        d.rounded_rectangle([86, top_y + 36, 94, top_y + card_h - 36], radius=4, fill=accent_hex)
        y = top_y + 56
        for ln in lines:
            _draw_centered_highlighted_line(d, ln, cx, y, big, ink_hex, accent_hex, kw)
            y += 106
        if fs.get("sub"):
            small = load(36)
            bb2 = d.textbbox((0, 0), fs["sub"], font=small)
            d.text((cx - (bb2[2] - bb2[0]) / 2, y + 24), fs["sub"], font=small, fill=muted_hex)

    else:  # statement / question / list
        clean_text = text.rstrip("?").strip() if kind == "question" else text
        big = load(100)
        lines = wrap_text(d, clean_text, big, 890)
        y = 835 - (len(lines) - 1) * 64
        for ln in lines:
            _draw_centered_highlighted_line(
                d,
                ln,
                cx,
                y,
                big,
                ink_hex,
                accent_hex,
                kw,
                highlight_numbers=(kind == "list"),
            )
            y += 126
        if kind == "question":
            q_font = load(88)
            bbq = d.textbbox((0, 0), "?", font=q_font)
            d.text((cx - (bbq[2] - bbq[0]) / 2, y + 18), "?", font=q_font, fill=accent_hex)
        elif kind == "list" and fs.get("sub"):
            small = load(42)
            bb2 = d.textbbox((0, 0), fs["sub"], font=small)
            d.text((cx - (bb2[2] - bb2[0]) / 2, y + 48), fs["sub"], font=small, fill=muted_hex)
        else:
            d.rounded_rectangle([cx - 54, y + 36, cx + 54, y + 44], radius=4, fill=accent_hex)

    # Signature accent corner bar
    d.rectangle([W - 76, 120, W - 44, 126], fill=accent_hex)
    img.save(path)


def render_scene_video(png: Path, hold: float, out: Path, work: Path) -> None:
    frames = max(int(round(hold * FPS)), 12)
    zrate = 0.06 / frames
    vf = (
        f"scale=1200:2133:flags=lanczos,"
        f"zoompan=z='min(1+{zrate:.6f}*on,1.062)'"
        f":x='iw/2-(iw/zoom)/2':y='ih/2-(ih/zoom)/2'"
        f":d={frames}:s={W}x{H}:fps={FPS},format=yuv420p,setsar=1"
    )
    run(
        [
            "ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(png),
            "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
            "-vf", vf, "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "18", "-pix_fmt", "yuv420p",
            "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-t", f"{hold:.3f}", "-shortest", str(out),
        ],
        "scene",
        cwd=work,
    )


# ------------------------------------------------------ drawtext fallback ---

def _escape_drawtext(s: str) -> str:
    return (
        s.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\u2019")
        .replace("%", "\\%")
        .replace(",", "\\,")
    )


def burn_captions_drawtext(
    assembled: Path,
    captioned: Path,
    plan: dict[str, Any],
    theme: dict[str, Any],
    offsets: dict[str, float],
    build_dir: Path,
) -> bool:
    """Fallback caption burner using FFmpeg drawtext when libass is missing (rules.md § 10)."""
    cards = build_caption_cards(plan, offsets)
    if not cards:
        return False
    font_file = resolve_font_file(theme.get("font_family", "mono"))
    font_opt = ""
    if font_file:
        escaped_ff = Path(font_file).as_posix().replace(":", "\\:")
        font_opt = f"fontfile='{escaped_ff}':"

    base_size = int(plan.get("theme", {}).get("caption_size", 62) or 62)
    ink = "0x" + theme["ink"].lstrip("#")
    accent = "0x" + theme["accent"].lstrip("#")
    border = "0x" + theme["bg"].lstrip("#")

    clauses = []
    for c in cards:
        txt = _escape_drawtext(c["text"])
        fsize = 136 if c.get("is_broll_keyword") else (round(base_size * 1.12) if c.get("is_hook") else base_size)
        color = accent if (c.get("is_broll_keyword") or c.get("is_hook")) else ink
        y_expr = "(h-text_h)/2" if c.get("is_broll_keyword") else "h*0.64-text_h/2"
        clauses.append(
            f"drawtext={font_opt}text='{txt}':fontsize={fsize}:fontcolor={color}:"
            f"borderw=3:bordercolor={border}:x=(w-text_w)/2:y={y_expr}:"
            f"enable='between(t,{c['start']:.3f},{c['end']:.3f})'"
        )

    script_file = build_dir / "drawtext_filters.txt"
    script_file.write_text(",".join(clauses), encoding="utf-8")
    p = subprocess.run(
        [
            "ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(assembled),
            "-filter_script:v", str(script_file), "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "18", "-c:a", "copy", str(captioned),
        ],
        cwd=str(build_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return p.returncode == 0


# --------------------------------------------------- procedural ambient bed --

def synthesize_ambient_bed(duration: float, out_wav: Path) -> Path:
    """Generate a 100% royalty-free, warm low-passed analog ambient drone pad."""
    sr = 48000
    dur = max(2.0, float(duration) + 0.5)
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float32) / sr

    # Warm suspended fifth chord (A2=110Hz, E3=164.81Hz, A3=220Hz, B3=246.94Hz) with gentle chorus detune
    pad = (
        0.46 * np.sin(2 * np.pi * 110.0 * t)
        + 0.30 * np.sin(2 * np.pi * (164.81 + 0.15 * np.sin(2 * np.pi * 0.18 * t)) * t)
        + 0.18 * np.sin(2 * np.pi * (220.0 - 0.20 * np.cos(2 * np.pi * 0.13 * t)) * t)
        + 0.08 * np.sin(2 * np.pi * 246.94 * t)
    )
    # Slow breathing movement
    lfo = 0.82 + 0.18 * np.sin(2 * np.pi * 0.11 * t)
    y = pad * lfo

    # Smooth fade-in (0.7s) and fade-out (1.3s)
    fi = min(n // 3, int(0.7 * sr))
    fo = min(n // 2, int(1.3 * sr))
    if fi > 0:
        y[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    if fo > 0:
        y[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)

    m = float(np.max(np.abs(y))) or 1.0
    pcm = np.clip((y / m) * 0.45 * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return out_wav


# -------------------------------------------------------------- sfx mixing --

def build_sfx_events(
    plan: dict[str, Any],
    offsets: dict[str, float],
    scenes: list[dict[str, Any]],
    final_dur: float,
    card_times: list[float],
) -> list[dict[str, Any]]:
    meta = {m["name"]: m for m in read_json(SFX_DIR / "sfx.json")["sounds"]}
    events: list[dict[str, Any]] = []
    whoosh_cycle = ["whoosh-short", "whoosh-mid"]
    wi = 0
    prev_end: float | None = None

    hook_guard = 0.35
    if plan.get("segments") and plan["segments"][0].get("words"):
        first_seg = plan["segments"][0]
        first_w = first_seg["words"][0]
        hook_guard = max(0.25, (first_w["e"] - first_seg["src_start"]) + 0.04)

    def level_for(name: str) -> float:
        return meta.get(name, {}).get("default_level_db", -18)

    for seg in plan["segments"]:
        t0 = offsets[seg["id"]]
        sfx_cfg = seg.get("sfx", "auto")
        sfx_disabled = sfx_cfg in (None, False, "none")
        sfx_dict = sfx_cfg if isinstance(sfx_cfg, dict) else None

        if prev_end is not None and seg["type"] != "a-roll-hook" and not sfx_disabled:
            boundary = t0
            hard = bool(seg.get("hard_cut_in"))
            after_fs = any(abs(sc["end"] - t0) < 0.05 for sc in scenes)
            if not after_fs:
                if sfx_dict is not None and "cut" in sfx_dict:
                    cut_name = sfx_dict["cut"]
                else:
                    cut_name = "whoosh-long" if hard else whoosh_cycle[wi % len(whoosh_cycle)]
                    wi += 1
                if cut_name and cut_name in meta:
                    at_t = max(hook_guard, boundary - (0.15 if cut_name == "whoosh-long" else 0.12))
                    events.append({
                        "sfx": cut_name,
                        "at": round(at_t, 3),
                        "level": level_for(cut_name),
                        "kind": "cut",
                    })
        prev_end = t0 + (seg["src_end"] - seg["src_start"])

        if seg["type"] == "a-roll-hook" or sfx_disabled:
            continue

        broll = seg.get("broll") or {}
        if seg["type"] == "b-roll":
            if sfx_dict is not None and "entry" in sfx_dict:
                entry_name = sfx_dict["entry"]
            else:
                entry_name = {
                    "keyword": "shutter-soft",
                    "badge": "ui-pop",
                    "progress": "swipe",
                    "insert": "ui-pop",
                }.get(broll.get("kind"), "ui-pop")
            if entry_name and entry_name in meta:
                events.append({
                    "sfx": entry_name,
                    "at": round(max(hook_guard, t0 + 0.02), 3),
                    "level": level_for(entry_name),
                    "kind": "broll",
                })
        elif sfx_dict and sfx_dict.get("entry") in meta:
            ename = sfx_dict["entry"]
            events.append({
                "sfx": ename,
                "at": round(max(hook_guard, t0 + 0.02), 3),
                "level": level_for(ename),
                "kind": "entry",
            })

    last_impact_at = -99.0
    for sc in scenes:
        name_r = "riser-long" if (sc["end"] - sc["start"]) > 2.5 else "riser-short"
        events.append({
            "sfx": name_r,
            "at": round(max(hook_guard, sc["start"] - 0.8), 3),
            "level": level_for(name_r),
            "kind": "riser",
        })
        if sc["start"] - last_impact_at >= 3.0:
            name_i = "impact-deep" if sc["kind"] == "stat" else "impact-punchy"
            events.append({
                "sfx": name_i,
                "at": round(sc["start"] + 0.04, 3),
                "level": level_for(name_i),
                "kind": "impact",
            })
            last_impact_at = sc["start"]
        else:
            events.append({
                "sfx": "shimmer",
                "at": round(sc["start"] + 0.04, 3),
                "level": level_for("shimmer"),
                "kind": "impact",
            })
        events.append({
            "sfx": "whoosh-reverse",
            "at": round(max(hook_guard, sc["end"] - 0.15), 3),
            "level": level_for("whoosh-reverse"),
            "kind": "exit",
        })

    for i, t in enumerate(card_times):
        if i % 2 == 1 and t >= hook_guard:
            events.append({
                "sfx": "ui-click",
                "at": round(t + 0.02, 3),
                "level": level_for("ui-click"),
                "kind": "card",
            })

    outro = plan.get("outro", "downer")
    if outro == "downer" and final_dur > 2.5:
        events.append({
            "sfx": "downer",
            "at": round(max(hook_guard, final_dur - 1.05), 3),
            "level": level_for("downer"),
            "kind": "outro",
        })
    elif outro == "stinger" and final_dur > 2.5:
        events.append({
            "sfx": "transition-blast",
            "at": round(max(hook_guard, final_dur - 1.15), 3),
            "level": level_for("transition-blast"),
            "kind": "outro",
        })

    events.sort(key=lambda e: e["at"])
    return events


def mix_audio(
    base_path: Path,
    events: list[dict[str, Any]],
    out_path: Path,
    work: Path,
    final_dur: float,
    bgm_cfg: dict[str, Any] | None = None,
) -> None:
    inputs = ["-i", str(base_path)]
    filters: list[str] = []
    mix_labels = ["[vmain]"]
    valid_idx = 0

    has_bgm = False
    bgm_idx = -1
    bgm_level = -24.0
    bgm_duck = True

    if bgm_cfg and bgm_cfg.get("path"):
        raw_p = str(bgm_cfg["path"])
        bgm_level = float(bgm_cfg.get("level_db", -24.0))
        bgm_duck = bool(bgm_cfg.get("duck", True))
        if raw_p == "procedural-ambient":
            bed_file = synthesize_ambient_bed(final_dur, work / "ambient_bed.wav")
            valid_idx += 1
            bgm_idx = valid_idx
            inputs += ["-i", str(bed_file)]
            has_bgm = True
        elif Path(raw_p).exists():
            valid_idx += 1
            bgm_idx = valid_idx
            inputs += ["-stream_loop", "-1", "-i", str(Path(raw_p).resolve())]
            has_bgm = True

    if has_bgm and bgm_duck and ffmpeg_has_filter("sidechaincompress"):
        filters.append("[0:a]asplit=2[vmain][vsc]")
        fade_out_st = max(0.0, final_dur - 1.3)
        filters.append(
            f"[{bgm_idx}:a]atrim=0:{final_dur:.3f},asetpts=PTS-STARTPTS,"
            f"aformat=sample_rates=48000:channel_layouts=stereo,"
            f"volume={bgm_level}dB,afade=t=out:st={fade_out_st:.2f}:d=1.2[bgm_raw]"
        )
        filters.append(
            "[bgm_raw][vsc]sidechaincompress=threshold=0.03:ratio=5:attack=25:release=320[bgm_ducked]"
        )
        mix_labels.append("[bgm_ducked]")
    elif has_bgm:
        filters.append("[0:a]acopy[vmain]")
        fade_out_st = max(0.0, final_dur - 1.3)
        filters.append(
            f"[{bgm_idx}:a]atrim=0:{final_dur:.3f},asetpts=PTS-STARTPTS,"
            f"aformat=sample_rates=48000:channel_layouts=stereo,"
            f"volume={bgm_level - 3.0}dB,afade=t=out:st={fade_out_st:.2f}:d=1.2[bgm_ducked]"
        )
        mix_labels.append("[bgm_ducked]")
    else:
        filters.append("[0:a]acopy[vmain]")

    for e in events:
        sfx_file = SFX_DIR / f"{e['sfx']}.wav"
        if not sfx_file.exists():
            continue
        valid_idx += 1
        inputs += ["-i", str(sfx_file)]
        ms = max(0, int(round(e["at"] * 1000)))
        filters.append(f"[{valid_idx}:a]volume={e['level']}dB,adelay={ms}:all=1[s{valid_idx}]")
        mix_labels.append(f"[s{valid_idx}]")

    n = len(mix_labels)
    if n > 1:
        filters.append("".join(mix_labels) + f"amix=inputs={n}:normalize=0:duration=first[premix]")
        src_label = "[premix]"
    else:
        src_label = "[vmain]"
    filters.append(
        f"{src_label}loudnorm=I=-14:TP=-1.5:LRA=11,"
        f"aformat=sample_rates=48000:channel_layouts=stereo[aout]"
    )
    cmd = (
        ["ffmpeg", "-nostdin", "-v", "error", "-y"]
        + inputs
        + ["-filter_complex", ";".join(filters), "-map", "[aout]", "-c:a", "pcm_s16le", str(out_path)]
    )
    run(cmd, "sfx-mix", cwd=work)


# ------------------------------------------------------------------- main --

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", help="source video file")
    ap.add_argument("plan", help="work/plan.json")
    ap.add_argument("--out", default="output/short.mp4")
    ap.add_argument("--preset", default=None, help="override theme with one-click style preset")
    ap.add_argument("--palette", default=None, help="override colour palette")
    ap.add_argument("--caption-style", default=None, choices=list(VALID_CAPTION_STYLES), help="override caption style")
    ap.add_argument("--bgm", default=None, help="optional background music file (auto-ducked under voice)")
    ap.add_argument("--ambient-bed", action="store_true", help="add subtle royalty-free ducked ambient pad")
    ap.add_argument("--no-srt", action="store_true", help="skip exporting .srt sidecar subtitle file")
    ap.add_argument("--clean-build", action="store_true", help="remove <out_dir>/build intermediates on success")
    args = ap.parse_args()

    check_env()
    video = Path(args.video).resolve()
    if not video.exists():
        raise SystemExit(f"source video not found: {video}")
    plan = read_json(args.plan)
    if not plan.get("segments"):
        raise SystemExit("plan has no segments to build")

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    build_dir = out_path.parent / "build"
    build_dir.mkdir(parents=True, exist_ok=True)

    plan_theme = plan.get("theme", {})
    theme = load_theme(
        palette=args.palette or plan_theme.get("palette"),
        font=plan_theme.get("font"),
        caption_style=args.caption_style or plan_theme.get("caption_style"),
        preset=args.preset,
    )
    plan.setdefault("theme", {})["palette"] = theme["name"]
    plan["theme"]["font"] = theme["font_family"]
    plan["theme"]["caption_style"] = theme["caption_style"]

    ass_font = resolve_font(theme["font_family"])
    info = probe(video)
    if not info["has_audio"]:
        raise SystemExit("source has no audio stream — a talking-head edit needs audio")
    if not info["has_video"]:
        raise SystemExit("source has no video stream")

    plan["source"] = str(video)
    offsets, scenes, final_dur = compute_offsets(plan)
    aroll_dur = sum(s["src_end"] - s["src_start"] for s in plan["segments"])

    # ---- Smart subject auto-reframe when horizontal ----
    reframe = dict(plan.get("reframe") or {})
    if reframe.get("mode", "auto") == "auto" and not info.get("is_vertical") and reframe.get("offset_x", 0.5) == 0.5:
        try:
            from auto_reframe import detect_subject_offset
            rf = detect_subject_offset(video)
            reframe["offset_x"] = rf["offset_x"]
            reframe["offset_y"] = rf["offset_y"]
            reframe["mode"] = rf["method"]
        except Exception:
            pass
    ox = min(1.0, max(0.0, float(reframe.get("offset_x", 0.5))))
    oy = min(1.0, max(0.0, float(reframe.get("offset_y", 0.5))))

    print(
        f"theme: {theme['name']}  style: {theme['caption_style']}  "
        f"font: {ass_font}  reframe_x: {ox:.2f}"
    )
    print(f"timeline: {aroll_dur:.1f}s a-roll + {final_dur - aroll_dur:.1f}s scenes = {final_dur:.1f}s")

    # ---- Stage A: a-roll base, split into blocks at full-screen boundaries ----
    scenes_by_after: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for sc in scenes:
        scenes_by_after[sc["after"]].append(sc)

    blocks: list[tuple[list[dict[str, Any]], list[dict[str, Any]]]] = []
    cur_block: list[dict[str, Any]] = []
    for seg in plan["segments"]:
        cur_block.append(seg)
        if seg["id"] in scenes_by_after:
            blocks.append((cur_block, scenes_by_after[seg["id"]]))
            cur_block = []
    if cur_block:
        blocks.append((cur_block, []))

    chunks: list[tuple[Path, list[dict[str, Any]]]] = []
    for bi, (block, trailing_scenes) in enumerate(blocks):
        trims, conc = [], []
        for i, seg in enumerate(block):
            is_broll_kw = seg["type"] == "b-roll" and (seg.get("broll") or {}).get("kind") == "keyword"
            is_hook = seg["type"] == "a-roll-hook"
            is_punch = bool(seg.get("zoom_punch"))
            if is_broll_kw:
                v_chain = (
                    f"scale={int(W * 1.10)}:{int(H * 1.10)}:force_original_aspect_ratio=increase:flags=lanczos,"
                    f"crop={W}:{H}:x='(iw-{W})*{ox}':y='(ih-{H})*{oy}',"
                    f"boxblur=8:2,fps={FPS},setsar=1,format=yuv420p"
                )
            elif is_punch:
                # 2-camera B-angle emphasis punch-in (1.065x tight crop)
                v_chain = (
                    f"scale={int(W * 1.065)}:{int(H * 1.065)}:force_original_aspect_ratio=increase:flags=lanczos,"
                    f"crop={W}:{H}:x='(iw-{W})*{ox}':y='(ih-{H})*{max(0.25, oy - 0.08)}',"
                    f"fps={FPS},setsar=1,format=yuv420p"
                )
            elif is_hook:
                v_chain = (
                    f"scale={int(W * 1.03)}:{int(H * 1.03)}:force_original_aspect_ratio=increase:flags=lanczos,"
                    f"crop={W}:{H}:x='(iw-{W})*{ox}':y='(ih-{H})*{oy}',"
                    f"fps={FPS},setsar=1,format=yuv420p"
                )
            else:
                v_chain = (
                    f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
                    f"crop={W}:{H}:x='(iw-{W})*{ox}':y='(ih-{H})*{oy}',"
                    f"fps={FPS},setsar=1,format=yuv420p"
                )
            trims.append(
                f"[0:v]trim=start={seg['src_start']:.3f}:end={seg['src_end']:.3f},"
                f"setpts=PTS-STARTPTS,{v_chain}[v{i}];"
                f"[0:a]atrim=start={seg['src_start']:.3f}:end={seg['src_end']:.3f},"
                f"asetpts=PTS-STARTPTS[a{i}]"
            )
            conc.append(f"[v{i}][a{i}]")
        n = len(block)
        aroll = build_dir / f"aroll_{bi}.mp4"
        fc = (
            ";".join(trims)
            + ";"
            + "".join(conc)
            + f"concat=n={n}:v=1:a=1[vout][cata];"
            + "[cata]aresample=48000,aformat=channel_layouts=stereo[aout]"
        )
        run(
            [
                "ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(video),
                "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(aroll),
            ],
            f"aroll-{bi}",
        )
        chunks.append((aroll, trailing_scenes))

    # ---- Stage B: full-screen scenes ----
    scene_mp4_by_id: dict[str, Path] = {}
    for sc in scenes:
        png = build_dir / f"scene_{sc['id']}.png"
        render_scene_png(sc, theme, theme["font_family"], png)
        mp4 = build_dir / f"scene_{sc['id']}.mp4"
        render_scene_video(png, sc["hold"], mp4, out_path.parent)
        scene_mp4_by_id[sc["id"]] = mp4
        print(f"  scene {sc['id']} ({sc['kind']}) {sc['hold']:.1f}s at {sc['start']:.1f}s")

    # ---- Stage C: interleave chunks and scenes ----
    def _concat_line(p: Path) -> str:
        safe = p.resolve().as_posix().replace("'", "'\\''")
        return f"file '{safe}'\n"

    concat_list = build_dir / "concat.txt"
    with concat_list.open("w", encoding="utf-8") as f:
        for chunk_path, trailing in chunks:
            f.write(_concat_line(chunk_path))
            for sc in trailing:
                f.write(_concat_line(scene_mp4_by_id[sc["id"]]))

    assembled = build_dir / "assembled.mp4"
    p = subprocess.run(
        [
            "ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0",
            "-i", str(concat_list), "-c", "copy", str(assembled),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p.returncode != 0:
        run(
            [
                "ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                "-i", str(concat_list), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                "-c:a", "aac", "-b:a", "192k", str(assembled),
            ],
            "concat-reencode",
        )

    # ---- Stage D: captions (libass primary, drawtext automatic fallback) ----
    ass_text, card_times = render_ass(plan, theme, offsets, ass_font)
    ass_path = build_dir / "captions.ass"
    write_ass(ass_path, ass_text)
    captioned = build_dir / "captioned.mp4"
    caption_renderer = "libass"
    p = subprocess.run(
        [
            "ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(assembled),
            "-vf", f"ass={ass_path.name}", "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "18", "-c:a", "copy", str(captioned),
        ],
        cwd=str(build_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p.returncode != 0:
        print("  libass unavailable — falling back to FFmpeg drawtext caption renderer...")
        if burn_captions_drawtext(assembled, captioned, plan, theme, offsets, build_dir):
            caption_renderer = "drawtext"
        else:
            print("  warning: drawtext unavailable — captions skipped (install an ffmpeg with libass)")
            captioned = assembled
            caption_renderer = "none"

    # ---- Stage E: SFX + optional BGM/ambient bed + loudness ----
    bgm_cfg = plan.get("bgm")
    if args.bgm:
        bgm_cfg = {"path": args.bgm, "level_db": -22, "duck": True}
    elif args.ambient_bed:
        bgm_cfg = {"path": "procedural-ambient", "level_db": -25, "duck": True}

    events = build_sfx_events(plan, offsets, scenes, final_dur, card_times)
    mixed = build_dir / "mixed.wav"
    mix_audio(captioned, events, mixed, build_dir, final_dur=final_dur, bgm_cfg=bgm_cfg)
    run(
        [
            "ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(captioned), "-i", str(mixed),
            "-map", "0:v", "-map", "1:a", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_path),
        ],
        "final",
    )

    # ---- sidecar SRT + cover + report ----
    srt_path: Path | None = None
    if not args.no_srt:
        srt_path = out_path.with_suffix(".srt")
        srt_path.write_text(render_srt(plan), encoding="utf-8")

    hook = next((s for s in plan["segments"] if s["type"] == "a-roll-hook"), plan["segments"][0])
    hook_peak = min(
        max(0.05, final_dur - 0.1),
        offsets[hook["id"]] + (hook["src_end"] - hook["src_start"]) * 0.7,
    )
    cover = out_path.parent / f"{out_path.stem}-cover.jpg"
    run(
        [
            "ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{hook_peak:.2f}",
            "-i", str(out_path), "-frames:v", "1", "-q:v", "3", str(cover),
        ],
        "cover",
    )

    report = {
        "final": str(out_path),
        "cover": str(cover),
        "srt": str(srt_path) if srt_path else None,
        "duration": final_dur,
        "caption_renderer": caption_renderer,
        "caption_style": theme["caption_style"],
        "reframe": reframe,
        "bgm": bgm_cfg,
        "theme": theme,
        "ass_font": ass_font,
        "offsets": offsets,
        "scenes": scenes,
        "events": events,
        "card_times": [round(t, 3) for t in card_times],
    }
    write_json(build_dir / "build_report.json", report, indent=1)

    if args.clean_build:
        shutil.rmtree(build_dir, ignore_errors=True)

    bgm_tag = f" + bgm({bgm_cfg['path']})" if bgm_cfg else ""
    print(f"captions: {caption_renderer} ({theme['caption_style']})  |  events: {len(events)} sfx{bgm_tag}  |  cover: {cover.name}")
    print(f"DONE -> {out_path}  ({final_dur:.1f}s)")


if __name__ == "__main__":
    main()
