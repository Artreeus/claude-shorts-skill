#!/usr/bin/env python3
"""auto_reframe.py — smart subject & speaker-aware horizontal 9:16 crop detector.

Analyzes sampled keyframes from a 16:9 / wide source clip to locate the active
speaker horizontally (offset_x in [0.0, 1.0]) so off-center podcast hosts or
two-shot speakers aren't cropped out by a naive dead-center crop.

Uses OpenCV face detection when cv2 is installed; otherwise uses a fast,
zero-dependency FFmpeg + NumPy portrait-motion + skin/detail saliency solver.

  python auto_reframe.py input.mp4
  python auto_reframe.py input.mp4 --json
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import check_env, probe  # noqa: E402


def _extract_sample_frames(video: Path, duration: float, count: int = 6) -> list[np.ndarray]:
    frames: list[np.ndarray] = []
    if duration <= 0.2:
        timestamps = [0.0]
    else:
        margin = min(0.5, duration * 0.08)
        timestamps = np.linspace(margin, max(margin, duration - margin), num=count).tolist()

    with tempfile.TemporaryDirectory(prefix="mshorts_reframe_") as tmp:
        for idx, t in enumerate(timestamps):
            out_png = Path(tmp) / f"f_{idx:02d}.png"
            p = subprocess.run(
                [
                    "ffmpeg", "-nostdin", "-v", "error", "-y",
                    "-ss", f"{t:.2f}", "-i", str(video),
                    "-frames:v", "1", "-vf", "scale=320:-2",
                    str(out_png),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if p.returncode == 0 and out_png.exists():
                with Image.open(out_png) as im:
                    frames.append(np.asarray(im.convert("RGB"), dtype=np.float32))
    return frames


def _try_opencv_faces(frames: list[np.ndarray]) -> float | None:
    try:
        import cv2  # type: ignore
    except ImportError:
        return None
    cascade_path = getattr(cv2.data, "haarcascades", "") + "haarcascade_frontalface_default.xml"
    if not Path(cascade_path).exists():
        return None
    detector = cv2.CascadeClassifier(cascade_path)
    centers_x: list[float] = []
    for rgb in frames:
        gray = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2GRAY)
        h, w = gray.shape
        faces = detector.detectMultiScale(gray, scaleFactor=1.12, minNeighbors=4, minSize=(24, 24))
        if len(faces) > 0:
            # Pick largest face in frame
            fx, fy, fw, fh = max(faces, key=lambda b: b[2] * b[3])
            centers_x.append((fx + fw * 0.5) / max(1.0, float(w)))
    if not centers_x:
        return None
    return float(np.median(centers_x))


def detect_subject_offset(video: Path | str, samples: int = 6) -> dict[str, Any]:
    path = Path(video)
    info = probe(path)
    w_src = int(info.get("width") or 0)
    h_src = int(info.get("height") or 0)
    dur = float(info.get("duration") or 0.0)

    if not w_src or not h_src or h_src >= w_src:
        return {
            "offset_x": 0.5,
            "offset_y": 0.5,
            "confidence": 1.0,
            "method": "vertical-native",
        }

    # Target 9:16 crop width inside scaled horizontal frame
    target_aspect = 9.0 / 16.0
    src_aspect = w_src / max(1.0, float(h_src))
    if src_aspect <= target_aspect * 1.04:
        return {"offset_x": 0.5, "offset_y": 0.5, "confidence": 1.0, "method": "near-vertical"}

    frames = _extract_sample_frames(path, dur, count=samples)
    if not frames:
        return {"offset_x": 0.5, "offset_y": 0.5, "confidence": 0.0, "method": "fallback-center"}

    fh, fw, _ = frames[0].shape
    crop_w = min(fw - 2, max(16, int(round(fh * target_aspect))))
    slack = max(1, fw - crop_w)

    # 1. Optional OpenCV face detector fast-path
    cv_center = _try_opencv_faces(frames)
    if cv_center is not None:
        desired_left = cv_center * fw - crop_w * 0.5
        ox = float(np.clip(desired_left / slack, 0.05, 0.95))
        return {
            "offset_x": round(ox, 3),
            "offset_y": 0.5,
            "confidence": 0.92,
            "method": "opencv-face",
        }

    # 2. Pure NumPy speaking-motion + portrait skin/detail saliency
    y0, y1 = int(fh * 0.10), int(fh * 0.72)
    col_energy = np.zeros(fw, dtype=np.float32)

    for idx, rgb in enumerate(frames):
        band = rgb[y0:y1, :, :]
        r, g, b = band[:, :, 0], band[:, :, 1], band[:, :, 2]

        # Horizontal edge detail (eyes, mouth, mic, glasses, silhouette)
        luma = 0.299 * r + 0.587 * g + 0.114 * b
        grad_x = np.abs(np.diff(luma, axis=1, prepend=luma[:, :1]))
        grad_y = np.abs(np.diff(luma, axis=0, prepend=luma[:1, :]))
        edge_score = (grad_x + grad_y).mean(axis=0)

        # YCbCr warm skin-chroma likelihood (helps pick speaker over static monitors/charts)
        cb = 128.0 - 0.168736 * r - 0.331264 * g + 0.5 * b
        cr = 128.0 + 0.5 * r - 0.418688 * g - 0.081312 * b
        skin_mask = ((cb >= 77) & (cb <= 127) & (cr >= 133) & (cr <= 173)).astype(np.float32)
        skin_score = skin_mask.mean(axis=0) * 35.0

        # Frame-to-frame motion in portrait band (talking head movement vs static room)
        if idx > 0 and frames[idx - 1].shape == rgb.shape:
            motion = np.abs(band - frames[idx - 1][y0:y1, :, :]).mean(axis=(0, 2)) * 2.2
        else:
            motion = np.zeros(fw, dtype=np.float32)

        col_energy += edge_score + skin_score + motion

    col_energy /= max(1, len(frames))

    # Slide crop_w window across columns to find peak saliency window
    csum = np.concatenate([[0.0], np.cumsum(col_energy)])
    win_scores = csum[crop_w:] - csum[:-crop_w]  # length = fw - crop_w + 1
    center_idx = len(win_scores) // 2
    best_idx = int(np.argmax(win_scores))
    center_score = float(win_scores[center_idx])
    best_score = float(win_scores[best_idx])

    # Only deviate from dead-center if off-center window meaningfully beats center (>12% gain)
    if best_score <= 1e-6 or best_score < center_score * 1.12:
        return {
            "offset_x": 0.5,
            "offset_y": 0.5,
            "confidence": 0.65,
            "method": "saliency-centered",
        }

    raw_ox = best_idx / max(1.0, float(len(win_scores) - 1))
    ox = float(np.clip(raw_ox, 0.08, 0.92))
    conf = min(0.90, round((best_score / max(center_score, 1e-3) - 1.0) * 1.5, 2))
    return {
        "offset_x": round(ox, 3),
        "offset_y": 0.5,
        "confidence": conf,
        "method": "saliency-motion",
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video", help="source video clip")
    ap.add_argument("--samples", type=int, default=6, help="number of keyframes to inspect")
    ap.add_argument("--json", action="store_true", help="output JSON")
    args = ap.parse_args()

    check_env()
    res = detect_subject_offset(Path(args.video), samples=args.samples)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(
            f"reframe: offset_x={res['offset_x']}  offset_y={res['offset_y']}  "
            f"method={res['method']}  confidence={res['confidence']}"
        )


if __name__ == "__main__":
    main()
