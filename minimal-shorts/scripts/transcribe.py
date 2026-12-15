#!/usr/bin/env python3
"""transcribe.py — word-level transcription + pause map via faster-whisper.

Includes an FFmpeg silencedetect fallback (rules.md § 10) for offline/draft runs
when faster-whisper is unavailable or --fallback-silence is passed.

Output transcript.json:
  words:     [{w, s, e}]                       word, start, end (source seconds)
  sentences: [{start, end, text, word_idx}]    sentence segmentation
  pauses:    [{start, end, dur, inside}]       gaps between words
  fillers:   [{start, end}]                    filler words (um/uh/...)
  meta:      model, backend, language, source_duration
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import check_env, probe, write_json  # noqa: E402

SENT_END = re.compile(r"[.!?][\"'\u201d]?$")
FILLER_WORDS = {"um", "uh", "erm", "uhm", "hmm", "mmm"}
FILLER_PHRASES = {"you know", "sort of", "kind of", "i mean", "okay so", "so yeah"}
SILENCE_START_RE = re.compile(r"silence_start:\s*([0-9.]+)")
SILENCE_END_RE = re.compile(r"silence_end:\s*([0-9.]+)")


def extract_audio(video: Path, wav: Path) -> None:
    p = subprocess.run(
        [
            "ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(video),
            "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p.returncode != 0:
        raise SystemExit(f"failed to extract audio from {video}: {p.stderr.strip()}")


def _resolve_device(device: str, compute_type: str) -> tuple[str, str]:
    if device != "auto":
        ct = compute_type if compute_type != "auto" else ("float16" if device == "cuda" else "int8")
        return device, ct
    try:
        import ctranslate2  # type: ignore
        if ctranslate2.get_cuda_device_count() > 0:
            return "cuda", (compute_type if compute_type != "auto" else "float16")
    except Exception:
        pass
    return "cpu", (compute_type if compute_type != "auto" else "int8")


def transcribe_whisper(
    video: Path,
    model_name: str,
    language: str | None,
    device: str = "auto",
    compute_type: str = "auto",
) -> dict[str, Any]:
    from faster_whisper import WhisperModel  # type: ignore

    dev, ct = _resolve_device(device, compute_type)
    try:
        model = WhisperModel(model_name, device=dev, compute_type=ct)
    except Exception:
        if dev != "cpu":
            model = WhisperModel(model_name, device="cpu", compute_type="int8")
        else:
            raise

    kwargs: dict[str, Any] = dict(
        word_timestamps=True,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 250},
    )
    if language:
        kwargs["language"] = language

    with tempfile.TemporaryDirectory(prefix="mshorts_asr_") as tmp:
        wav_path = Path(tmp) / "audio_16k.wav"
        extract_audio(video, wav_path)
        segments, info = model.transcribe(str(wav_path), **kwargs)

        words: list[dict[str, Any]] = []
        sentences: list[dict[str, Any]] = []
        cur: list[dict[str, Any]] = []
        for seg in segments:
            for w in (seg.words or []):
                word = w.word.strip()
                if not word:
                    continue
                entry = {"w": word, "s": round(max(0.0, float(w.start)), 3), "e": round(float(w.end), 3)}
                words.append(entry)
                cur.append(entry)
                if SENT_END.search(word):
                    sentences.append(_sentence(cur))
                    cur = []
        if cur:
            sentences.append(_sentence(cur))

    return {
        "words": words,
        "sentences": sentences,
        "meta": {
            "backend": "faster-whisper",
            "model": model_name,
            "language": getattr(info, "language", language or "en"),
            "duration": round(float(getattr(info, "duration", 0) or 0), 3),
            "draft_only": False,
        },
    }


def detect_speech_islands(
    video: Path,
    duration: float,
    noise_db: float = -32.0,
    min_silence: float = 0.25,
) -> list[tuple[float, float]]:
    """Use FFmpeg silencedetect to find active speech intervals [start, end]."""
    p = subprocess.run(
        [
            "ffmpeg", "-nostdin", "-hide_banner", "-i", str(video),
            "-af", f"silencedetect=noise={noise_db}dB:d={min_silence}",
            "-f", "null", "-",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    silences: list[tuple[float, float]] = []
    cur_start: float | None = None
    for line in p.stderr.splitlines():
        ms = SILENCE_START_RE.search(line)
        if ms:
            cur_start = float(ms.group(1))
        me = SILENCE_END_RE.search(line)
        if me and cur_start is not None:
            silences.append((cur_start, float(me.group(1))))
            cur_start = None
    if cur_start is not None and duration > cur_start:
        silences.append((cur_start, duration))

    islands: list[tuple[float, float]] = []
    cursor = 0.0
    for s0, s1 in silences:
        if s0 - cursor >= 0.12:
            islands.append((round(cursor, 3), round(s0, 3)))
        cursor = max(cursor, s1)
    if duration - cursor >= 0.12:
        islands.append((round(cursor, 3), round(duration, 3)))
    return islands


def transcribe_silencedetect(
    video: Path,
    duration: float,
    script_text: str | None = None,
    noise_db: float = -32.0,
) -> dict[str, Any]:
    """Draft fallback using FFmpeg silencedetect (rules.md § 10)."""
    islands = detect_speech_islands(video, duration, noise_db=noise_db)
    if not islands:
        raise SystemExit("silencedetect found no active speech intervals in source.")

    total_active = sum(e - s for s, e in islands)
    tokens: list[str] = []
    if script_text and script_text.strip():
        tokens = [t for t in script_text.strip().split() if t]

    words: list[dict[str, Any]] = []
    sentences: list[dict[str, Any]] = []

    if tokens:
        # Proportionally distribute provided script words across detected speech islands
        n_total = len(tokens)
        tok_cursor = 0
        for idx, (s0, s1) in enumerate(islands):
            span = s1 - s0
            if idx == len(islands) - 1:
                chunk_tokens = tokens[tok_cursor:]
            else:
                share = max(1, round(n_total * (span / max(total_active, 1e-3))))
                chunk_tokens = tokens[tok_cursor: min(n_total, tok_cursor + share)]
            tok_cursor += len(chunk_tokens)
            if not chunk_tokens:
                continue
            step = span / len(chunk_tokens)
            cur_sent: list[dict[str, Any]] = []
            for wi, tok in enumerate(chunk_tokens):
                ws = round(s0 + wi * step, 3)
                we = round(s0 + (wi + 1) * step, 3)
                entry = {"w": tok, "s": ws, "e": we}
                words.append(entry)
                cur_sent.append(entry)
                if SENT_END.search(tok):
                    sentences.append(_sentence(cur_sent))
                    cur_sent = []
            if cur_sent:
                sentences.append(_sentence(cur_sent))
    else:
        # Pure silence-gap timing draft cards
        for idx, (s0, s1) in enumerate(islands, start=1):
            span = s1 - s0
            n_slots = max(1, round(span / 0.38))
            step = span / n_slots
            cur_sent = []
            for wi in range(n_slots):
                ws = round(s0 + wi * step, 3)
                we = round(s0 + (wi + 1) * step, 3)
                label = f"[segment-{idx}.{wi + 1}]" if wi < n_slots - 1 else f"[segment-{idx}.{wi + 1}]."
                entry = {"w": label, "s": ws, "e": we}
                words.append(entry)
                cur_sent.append(entry)
            sentences.append(_sentence(cur_sent))

    return {
        "words": words,
        "sentences": sentences,
        "meta": {
            "backend": "ffmpeg-silencedetect",
            "model": "silencedetect",
            "language": "unknown",
            "duration": round(duration, 3),
            "draft_only": True,
        },
    }


def _sentence(words: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "start": words[0]["s"],
        "end": words[-1]["e"],
        "text": " ".join(w["w"] for w in words),
        "word_idx": None,
    }


def build_pauses(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    pauses: list[dict[str, Any]] = []
    for a, b in zip(words, words[1:]):
        gap = round(b["s"] - a["e"], 3)
        if gap > 0.12:
            pauses.append({"start": a["e"], "end": b["s"], "dur": gap, "inside": None})
    return pauses


def mark_fillers(words: list[dict[str, Any]]) -> list[dict[str, float]]:
    fillers: list[dict[str, float]] = []
    norm = [w["w"].lower().strip(".,!?\"'\u201c\u201d") for w in words]
    for i, w in enumerate(norm):
        if w in FILLER_WORDS:
            fillers.append({"start": words[i]["s"], "end": words[i]["e"]})
    for phrase in FILLER_PHRASES:
        pw = phrase.split()
        for i in range(len(norm) - len(pw) + 1):
            if norm[i:i + len(pw)] == pw:
                fillers.append({"start": words[i]["s"], "end": words[i + len(pw) - 1]["e"]})
    fillers.sort(key=lambda f: f["start"])
    return fillers


def backfill_indices_and_pauses(
    words: list[dict[str, Any]],
    sentences: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    idx = 0
    for s in sentences:
        while idx < len(words) and words[idx]["s"] < s["start"] - 0.01:
            idx += 1
        s["word_idx"] = min(idx, max(0, len(words) - 1))
        idx += 1

    pauses = build_pauses(words)
    bounds = {round(s["end"], 2) for s in sentences}
    for p in pauses:
        p["inside"] = round(p["start"], 2) not in bounds
    return pauses


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video", help="source video or audio file")
    ap.add_argument("--out", default="work/transcript.json")
    ap.add_argument(
        "--model",
        default="base.en",
        help="faster-whisper model: tiny.en / base.en / small.en / medium ...",
    )
    ap.add_argument("--language", default=None, help="force ISO language code (else auto)")
    ap.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"])
    ap.add_argument("--compute-type", default="auto", choices=["auto", "int8", "float16", "float32"])
    ap.add_argument(
        "--fallback-silence",
        action="store_true",
        help="use FFmpeg silencedetect fallback instead of faster-whisper (draft mode)",
    )
    ap.add_argument(
        "--auto-fallback",
        action="store_true",
        help="automatically fall back to FFmpeg silencedetect if faster-whisper is missing",
    )
    ap.add_argument(
        "--script",
        default=None,
        help="optional plain-text script file to align with silencedetect speech intervals",
    )
    ap.add_argument("--noise-db", type=float, default=-32.0, help="silencedetect threshold dB")
    args = ap.parse_args()

    check_env()
    video = Path(args.video)
    if not video.exists():
        raise SystemExit(f"no such file: {video}")
    out_path = Path(args.out)

    info = probe(video)
    if not info["has_audio"]:
        raise SystemExit(f"source has no audio stream: {video}")
    print(f"source: {video.name}  {info['width']}x{info['height']}  {info['duration']:.1f}s")

    script_text = Path(args.script).read_text(encoding="utf-8") if args.script else None

    if args.fallback_silence:
        print("running FFmpeg silencedetect fallback (draft timing mode)...")
        result = transcribe_silencedetect(video, info["duration"], script_text, args.noise_db)
    else:
        try:
            result = transcribe_whisper(
                video, args.model, args.language, device=args.device, compute_type=args.compute_type
            )
        except ImportError:
            if args.auto_fallback:
                print(
                    "warning: faster-whisper not installed; falling back to FFmpeg silencedetect "
                    "(draft timing — install faster-whisper for word-synced captions).",
                    file=sys.stderr,
                )
                result = transcribe_silencedetect(video, info["duration"], script_text, args.noise_db)
            else:
                raise SystemExit(
                    "faster-whisper is not installed. Run `pip install faster-whisper` "
                    "or pass `--fallback-silence` for draft silence-gap timing."
                )

    words, sentences = result["words"], result["sentences"]
    if not words:
        raise SystemExit("transcription produced no words — is there speech in this file?")

    pauses = backfill_indices_and_pauses(words, sentences)
    data = {
        "version": 1,
        "source": str(video),
        "words": words,
        "sentences": sentences,
        "pauses": pauses,
        "fillers": mark_fillers(words),
        "meta": {**result["meta"], "source_duration": info["duration"]},
    }
    write_json(out_path, data, indent=1)

    total_speech = sum(w["e"] - w["s"] for w in words)
    big = [p for p in pauses if p["dur"] > 0.6]
    print(f"backend: {data['meta']['backend']}  words: {len(words)}  sentences: {len(sentences)}  speech: {total_speech:.1f}s")
    print(f"pauses>0.6s: {len(big)}  fillers: {len(data['fillers'])}")
    print(f"wrote {out_path}")
    preview = " ".join(w["w"] for w in words[:28])
    print(f"preview: {preview}...")


if __name__ == "__main__":
    main()
