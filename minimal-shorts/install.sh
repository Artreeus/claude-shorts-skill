#!/usr/bin/env bash
# ============================================================
#  minimal-shorts — one-command installer (macOS / Linux)
#  Installs the skill into ~/.claude/skills/minimal-shorts,
#  verifies Python + FFmpeg + libass, installs Python deps,
#  creates a non-destructive starter project, and runs doctor.
# ============================================================
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}/minimal-shorts"
PROJ="${XTROX_STARTER_DIR:-$HOME/Xtrox/first-project}"

echo ""
echo " ============================================"
echo "  minimal-shorts — Minimal Short-Form Editor"
echo " ============================================"
echo " Source: $SRC"

# ---- 1. Python 3.9+ ----
PY=""
for cand in python3 python; do
  if command -v "$cand" >/dev/null 2>&1; then
    if "$cand" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)" 2>/dev/null; then
      PY="$cand"
      break
    fi
  fi
done
if [[ -z "$PY" ]]; then
  echo " [X] Python 3.9+ not found. Install Python 3.9+ and re-run."
  exit 1
fi
PYVER="$("$PY" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")"
echo " [OK] Python $PYVER ($PY)"

# ---- 2. FFmpeg ----
if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
  echo " [!] FFmpeg/ffprobe not found on PATH."
  if command -v brew >/dev/null 2>&1; then
    echo "     Attempting: brew install ffmpeg"
    brew install ffmpeg
  else
    echo " [X] Install FFmpeg 6+ with libass (e.g. 'sudo apt install ffmpeg' or 'brew install ffmpeg') and re-run."
    exit 1
  fi
fi
echo " [OK] FFmpeg found"

# ---- 3. Python dependencies ----
echo " [..] Installing Python dependencies (faster-whisper, numpy, pillow)..."
"$PY" -m pip install --user --quiet faster-whisper numpy pillow "av<14" 2>/dev/null \
  || "$PY" -m pip install --quiet faster-whisper numpy pillow "av<14"
echo " [OK] Python deps installed"

# ---- 4. Copy skill into ~/.claude/skills/minimal-shorts ----
echo " [..] Installing skill to $DEST"
mkdir -p "$(dirname "$DEST")"
rm -rf "$DEST"
cp -R "$SRC" "$DEST"
find "$DEST" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
chmod +x "$DEST"/scripts/*.py "$DEST/install.sh" 2>/dev/null || true
echo " [OK] Skill installed: $DEST"

# ---- 5. Starter project (non-destructive) ----
mkdir -p "$PROJ/inbox" "$PROJ/work" "$PROJ/output"
if [[ ! -f "$PROJ/project.json" ]]; then
  cp "$DEST/assets/template/project.json" "$PROJ/project.json"
fi
echo " [OK] Starter project ready: $PROJ"

# ---- 6. Doctor & asset integrity check ----
echo ""
"$PY" "$DEST/scripts/doctor.py"
"$PY" "$DEST/scripts/validate.py" --assets

echo ""
echo " ============================================"
echo "  Installed! Open Claude Code in any folder"
echo "  and say: \"edit this video in the minimal style\""
echo "  Review offline at: $DEST/xtrox/plan-review.html"
echo " ============================================"
