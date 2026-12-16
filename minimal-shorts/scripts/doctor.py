#!/usr/bin/env python3
"""doctor.py — environment, FFmpeg filter, Python dependency, and asset health check.

  python doctor.py
  python doctor.py --json
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    ASSETS,
    SFX_DIR,
    SKILL_DIR,
    ffmpeg_has_filter,
    ffmpeg_ok,
    read_json,
    resolve_font,
    resolve_font_file,
)


def _mod_version(mod_name: str, import_name: str | None = None) -> tuple[bool, str]:
    target = import_name or mod_name
    spec = importlib.util.find_spec(target)
    if spec is None:
        return False, "missing"
    try:
        mod = __import__(target)
        ver = getattr(mod, "__version__", "installed")
        return True, str(ver)
    except Exception as exc:
        return False, f"error: {exc}"


def _ffmpeg_version() -> str:
    if not shutil.which("ffmpeg"):
        return "missing"
    p = subprocess.run(
        ["ffmpeg", "-version"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    first = (p.stdout or "").splitlines()
    return first[0].strip() if first else "unknown"


def run_diagnostics() -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def add(name: str, ok: bool, detail: str, required: bool = True, hint: str = "") -> None:
        checks.append({
            "name": name,
            "ok": ok,
            "required": required,
            "detail": detail,
            "hint": hint if not ok else "",
        })

    # 1. Python version
    py_ok = sys.version_info >= (3, 9)
    add(
        "python",
        py_ok,
        f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        required=True,
        hint="Install Python 3.9+ from https://python.org",
    )

    # 2. FFmpeg & FFprobe
    has_ff = ffmpeg_ok()
    add(
        "ffmpeg_ffprobe",
        has_ff,
        _ffmpeg_version(),
        required=True,
        hint="Install FFmpeg 6+ (Windows: `winget install Gyan.FFmpeg`; macOS: `brew install ffmpeg`; Linux: `apt install ffmpeg`).",
    )

    # 3. FFmpeg filters
    for flt, req, note in [
        ("ass", False, "Recommended for styled pop captions (falls back to drawtext if missing)"),
        ("drawtext", False, "Fallback caption renderer when libass is unavailable"),
        ("loudnorm", True, "Required for -14 LUFS broadcast loudness normalization"),
        ("zoompan", True, "Required for full-screen scene 1.00->1.06 push-in motion"),
        ("silencedetect", True, "Required for offline transcription fallback"),
    ]:
        ok = has_ff and ffmpeg_has_filter(flt)
        add(f"ffmpeg_filter:{flt}", ok, "available" if ok else "unavailable", required=req, hint=note)

    if has_ff:
        any_cap = ffmpeg_has_filter("ass") or ffmpeg_has_filter("drawtext")
        add(
            "caption_burn_capability",
            any_cap,
            "libass" if ffmpeg_has_filter("ass") else ("drawtext" if ffmpeg_has_filter("drawtext") else "none"),
            required=True,
            hint="Reinstall FFmpeg full build with libass or libfreetype enabled.",
        )

    # 4. Python packages
    for pkg, imp, req, hint in [
        ("numpy", "numpy", True, "pip install numpy"),
        ("Pillow", "PIL", True, "pip install pillow"),
        ("faster-whisper", "faster_whisper", False, "pip install faster-whisper (optional if using --fallback-silence)"),
    ]:
        ok, ver = _mod_version(pkg, imp)
        add(f"pkg:{pkg}", ok, ver, required=req, hint=hint)

    # 5. Fonts
    for fam in ("mono", "grotesk"):
        resolved = resolve_font(fam)
        ffile = resolve_font_file(fam)
        add(
            f"font:{fam}",
            ffile is not None,
            f"{resolved} ({ffile or 'fallback default'})",
            required=False,
            hint=f"Install JetBrains Mono / Inter or system {fam} fonts for sharpest scene cards.",
        )

    # 6. Skill bundled assets
    wavs = list(SFX_DIR.glob("*.wav")) if SFX_DIR.exists() else []
    add(
        "assets:sfx_pack",
        len(wavs) == 24 and (SFX_DIR / "sfx.json").exists(),
        f"{len(wavs)}/24 WAV files",
        required=True,
        hint="Run `python scripts/make_sfx.py` to regenerate the 24 procedural sounds.",
    )

    frames_path = ASSETS / "frames.json"
    frames_count = len(read_json(frames_path).get("frames", [])) if frames_path.exists() else 0
    add(
        "assets:reference_frames",
        frames_count == 194,
        f"{frames_count}/194 reference frames",
        required=True,
        hint="Verify assets/frames.json is intact.",
    )

    xtrox_ok = (SKILL_DIR / "xtrox" / "plan-review.html").exists()
    add("assets:xtrox_ui", xtrox_ok, "present" if xtrox_ok else "missing", required=True)

    hard_failures = [c for c in checks if c["required"] and not c["ok"]]
    warnings = [c for c in checks if not c["required"] and not c["ok"]]
    return {
        "ok": len(hard_failures) == 0,
        "platform": platform.platform(),
        "skill_dir": str(SKILL_DIR),
        "required_failed": len(hard_failures),
        "warnings": len(warnings),
        "checks": checks,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = ap.parse_args()

    report = run_diagnostics()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"minimal-shorts doctor  ({report['platform']})")
        print("-" * 64)
        for c in report["checks"]:
            tag = "OK  " if c["ok"] else ("FAIL" if c["required"] else "WARN")
            print(f"[{tag}] {c['name']:28s} {c['detail']}")
            if c["hint"]:
                print(f"       -> {c['hint']}")
        print("-" * 64)
        status_txt = "READY" if report["ok"] else f"NOT READY ({report['required_failed']} required checks failed)"
        print(f"Status: {status_txt}  (warnings: {report['warnings']})")

    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
