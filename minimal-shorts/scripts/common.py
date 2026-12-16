#!/usr/bin/env python3
"""Shared helpers for the minimal-shorts pipeline."""
from __future__ import annotations

import functools
import json
import os
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path
from typing import Any

SKILL_DIR = Path(__file__).resolve().parent.parent
ASSETS = SKILL_DIR / "assets"
SFX_DIR = ASSETS / "sfx"
REFERENCES_DIR = SKILL_DIR / "references"

FILLERS = {
    "um", "uh", "erm", "uhm", "hmm", "mmm", "like,", "you know",
    "sort of", "kind of", "i mean", "basically", "actually",
    "literally", "right?", "okay so", "so yeah",
}

FONT_STACKS: dict[str, list[str]] = {
    "mono": [
        "JetBrains Mono",
        "Consolas",
        "DejaVu Sans Mono",
        "Liberation Mono",
        "SF Mono",
        "Menlo",
        "Courier New",
        "monospace",
    ],
    "grotesk": [
        "Inter",
        "Helvetica Neue",
        "Arial",
        "Segoe UI",
        "DejaVu Sans",
        "Liberation Sans",
        "sans-serif",
    ],
}

VALID_CAPTION_STYLES = (
    "minimal-pop",
    "pill-highlight",
    "karaoke-glow",
    "editorial-clean",
    "kinetic-stack",
)

# Candidate font filenames (bold preferred) mapped to canonical family name
FONT_FILE_CANDIDATES: dict[str, list[tuple[str, list[str]]]] = {
    "mono": [
        ("JetBrains Mono", ["JetBrainsMono-Bold.ttf", "JetBrainsMono-Regular.ttf"]),
        ("Consolas", ["consolab.ttf", "consola.ttf"]),
        ("DejaVu Sans Mono", ["DejaVuSansMono-Bold.ttf", "DejaVuSansMono.ttf"]),
        ("Liberation Mono", ["LiberationMono-Bold.ttf", "LiberationMono-Regular.ttf"]),
        ("Menlo", ["Menlo.ttc"]),
        ("Courier New", ["courbd.ttf", "Courier New Bold.ttf", "cour.ttf"]),
    ],
    "grotesk": [
        ("Inter", ["Inter-Bold.ttf", "Inter-Regular.ttf"]),
        ("Helvetica Neue", ["HelveticaNeue.ttc"]),
        ("Arial", ["arialbd.ttf", "Arial Bold.ttf", "arial.ttf", "ariblk.ttf"]),
        ("Segoe UI", ["segoeuib.ttf", "segoeui.ttf"]),
        ("DejaVu Sans", ["DejaVuSans-Bold.ttf", "DejaVuSans.ttf"]),
        ("Liberation Sans", ["LiberationSans-Bold.ttf", "LiberationSans-Regular.ttf"]),
    ],
}


def read_json(path: Path | str) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: Path | str, data: Any, indent: int = 1) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=indent, ensure_ascii=False) + "\n", encoding="utf-8")


def load_theme(
    palette: str | None = None,
    font: str | None = None,
    caption_style: str | None = None,
    preset: str | None = None,
) -> dict[str, Any]:
    themes = read_json(ASSETS / "themes.json")
    presets = themes.get("style_presets", {})
    preset_cfg: dict[str, Any] = {}
    if preset:
        if preset not in presets:
            available_p = ", ".join(presets)
            raise SystemExit(f"unknown style preset '{preset}'. available: {available_p}")
        preset_cfg = dict(presets[preset])

    key = palette or preset_cfg.get("palette") or "warm-paper"
    if key not in themes["palettes"]:
        available = ", ".join(themes["palettes"])
        raise SystemExit(f"unknown palette '{key}'. available: {available}")
    t = dict(themes["palettes"][key])
    t["name"] = key
    t["font_family"] = font or preset_cfg.get("font") or t.get("font", "mono")
    cstyle = caption_style or preset_cfg.get("caption_style") or t.get("caption_style") or "minimal-pop"
    if cstyle not in VALID_CAPTION_STYLES:
        raise SystemExit(f"unknown caption_style '{cstyle}'. available: {', '.join(VALID_CAPTION_STYLES)}")
    t["caption_style"] = cstyle
    if "caption_size" in preset_cfg:
        t["default_caption_size"] = int(preset_cfg["caption_size"])
    return t


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6:
        raise ValueError(f"invalid hex color: {hex_color!r}")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def is_dark_color(hex_color: str) -> bool:
    r, g, b = hex_to_rgb(hex_color)
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    return lum < 0.45


def _system_font_dirs() -> list[Path]:
    dirs: list[Path] = []
    windir = os.environ.get("WINDIR", "C:/Windows")
    dirs.append(Path(windir) / "Fonts")
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        dirs.append(Path(local_app) / "Microsoft" / "Windows" / "Fonts")
    home = Path.home()
    dirs.extend([
        Path("/usr/share/fonts"),
        Path("/usr/local/share/fonts"),
        home / ".local" / "share" / "fonts",
        home / ".fonts",
        Path("/Library/Fonts"),
        Path("/System/Library/Fonts"),
        home / "Library" / "Fonts",
    ])
    return [d for d in dirs if d.exists()]


def _find_font_on_disk(filenames: list[str]) -> Path | None:
    lower_targets = {fn.lower(): fn for fn in filenames}
    font_dirs = _system_font_dirs()
    # Direct path check first (fast path)
    for d in font_dirs:
        for fn in filenames:
            direct = d / fn
            if direct.exists():
                return direct
    # Recursive scan for Linux subdirectories (/usr/share/fonts/truetype/...)
    for d in font_dirs:
        try:
            for p in d.rglob("*"):
                if p.is_file() and p.name.lower() in lower_targets:
                    return p
        except OSError:
            continue
    return None


def resolve_font(family: str) -> str:
    """Pick the first installed font of the stack via fontconfig or OS font directories."""
    key = family if family in FONT_STACKS else "mono"
    stack = FONT_STACKS[key]

    # Check disk candidates first when fc-list is unavailable, or after fc-list
    if shutil.which("fc-list"):
        out = subprocess.run(
            ["fc-list", "--format=%{family[0]}\n"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        ).stdout
        have = {line.strip().lower() for line in out.splitlines() if line.strip()}
        for name in stack:
            if name.lower() in have:
                return name
        for name in stack:
            for h in have:
                if name.lower() in h:
                    return name

    for fam_name, files in FONT_FILE_CANDIDATES.get(key, []):
        if _find_font_on_disk(files) is not None:
            return fam_name

    return stack[0]


def resolve_font_file(family: str) -> str | None:
    """Return an absolute path to a matching TrueType/OpenType font file on disk."""
    key = family if family in FONT_FILE_CANDIDATES else "mono"
    for _, files in FONT_FILE_CANDIDATES[key]:
        found = _find_font_on_disk(files)
        if found is not None:
            return str(found)
    return None


def hex_to_ass(hex_color: str, alpha: float = 1.0) -> str:
    """'#RRGGBB' (or '#RGB') -> ASS '&HAABBGGRR' (libass uses BGR + inverted alpha)."""
    h = hex_color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6 or any(c not in "0123456789abcdefABCDEF" for c in h):
        raise ValueError(f"invalid hex color: {hex_color!r}")
    r, g, b = h[0:2], h[2:4], h[4:6]
    clamped = min(1.0, max(0.0, float(alpha)))
    aa = int(round((1.0 - clamped) * 255))
    return f"&H{aa:02X}{b}{g}{r}".upper()


def _parse_fps(rate_str: str | None) -> float:
    if not rate_str:
        return 30.0
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        try:
            d = float(den)
            return round(float(num) / d, 3) if d else 30.0
        except ValueError:
            return 30.0
    try:
        return round(float(rate_str), 3)
    except ValueError:
        return 30.0


def probe(path: Path | str) -> dict[str, Any]:
    out = subprocess.run(
        [
            "ffprobe", "-v", "error", "-print_format", "json",
            "-show_entries",
            "format=duration,size:stream=codec_type,width,height,r_frame_rate,codec_name,sample_rate",
            str(path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    data = json.loads(out.stdout or "{}")
    streams = data.get("streams", [])
    fmt = data.get("format", {})
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    a = next((s for s in streams if s.get("codec_type") == "audio"), {})
    width, height = v.get("width"), v.get("height")
    stream_dur = max(
        (float(s.get("duration", 0) or 0) for s in streams),
        default=0.0,
    )
    duration = float(fmt.get("duration", 0) or 0) or stream_dur
    return {
        "duration": duration,
        "size": int(fmt.get("size", 0) or 0),
        "streams": streams,
        "has_video": bool(v),
        "has_audio": bool(a),
        "video_codec": v.get("codec_name"),
        "audio_codec": a.get("codec_name"),
        "sample_rate": int(a.get("sample_rate", 0) or 0),
        "width": width,
        "height": height,
        "fps": _parse_fps(v.get("r_frame_rate")),
        "is_vertical": bool(width and height and height > width),
    }


def compute_timeline(plan: dict[str, Any]) -> tuple[dict[str, float], list[dict[str, Any]], float]:
    """Compute final-timeline segment offsets, scheduled full-screen scenes, and total duration."""
    offsets: dict[str, float] = {}
    scenes: list[dict[str, Any]] = []
    t = 0.0

    fs_by_after: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for f in plan.get("fullscreens", []) or []:
        fs_by_after[f.get("after", "")].append(f)

    for seg in plan.get("segments", []):
        offsets[seg["id"]] = round(t, 3)
        t += max(0.0, float(seg["src_end"]) - float(seg["src_start"]))
        for fs in fs_by_after.get(seg["id"], []):
            hold = float(fs.get("hold", 2.0))
            scenes.append({
                "id": fs["id"],
                "after": seg["id"],
                "kind": fs["kind"],
                "text": fs["text"],
                "sub": fs.get("sub", ""),
                "hold": hold,
                "keyword": fs.get("keyword"),
                "frames": fs.get("frames", []),
                "start": round(t, 3),
                "end": round(t + hold, 3),
            })
            t += hold
    return offsets, scenes, round(t, 3)


def sfx_meta() -> dict[str, Any]:
    return read_json(SFX_DIR / "sfx.json")


def ffmpeg_ok() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


@functools.lru_cache(maxsize=1)
def _ffmpeg_filters() -> set[str]:
    if not shutil.which("ffmpeg"):
        return set()
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-filters"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    found: set[str] = set()
    for line in p.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].startswith((".", "T", "S", "C")):
            found.add(parts[1])
    return found


def ffmpeg_has_filter(name: str) -> bool:
    return name in _ffmpeg_filters()


def check_env() -> None:
    if not ffmpeg_ok():
        raise SystemExit(
            "ffmpeg/ffprobe not found on PATH. Run install.bat (Windows), "
            "install.sh (macOS/Linux), or install FFmpeg first."
        )
