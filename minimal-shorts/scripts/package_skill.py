#!/usr/bin/env python3
"""package_skill.py — build a deterministic .skill archive for minimal-shorts."""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import SKILL_DIR  # noqa: E402
from validate import validate_assets  # noqa: E402

EXCLUDE_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".git"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".DS_Store"}


def package_skill(out_path: Path) -> int:
    errors, _ = validate_assets()
    if errors:
        raise SystemExit("Refusing to package skill with invalid assets:\n  " + "\n  ".join(errors))

    files: list[Path] = []
    for p in sorted(SKILL_DIR.rglob("*")):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(SKILL_DIR).parts
        if any(part in EXCLUDE_DIRS for part in rel_parts):
            continue
        if p.name in EXCLUDE_SUFFIXES or p.suffix in EXCLUDE_SUFFIXES:
            continue
        if p.name == ".gitkeep":
            continue
        files.append(p)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in files:
            arcname = f"{SKILL_DIR.name}/{p.relative_to(SKILL_DIR).as_posix()}"
            info = zipfile.ZipInfo(arcname, date_time=(2026, 12, 17, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o755 << 16 if p.suffix in (".py", ".sh", ".bat") else 0o644 << 16
            zf.writestr(info, p.read_bytes())
    return len(files)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--out",
        default=str(SKILL_DIR.parent / f"{SKILL_DIR.name}.skill"),
        help="destination .skill archive path",
    )
    args = ap.parse_args()
    out = Path(args.out).resolve()
    count = package_skill(out)
    size_kb = out.stat().st_size / 1024
    print(f"packaged {count} files -> {out} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
