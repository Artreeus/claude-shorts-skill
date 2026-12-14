#!/usr/bin/env python3
"""make_sfx.py - procedural SFX pack for the minimal-shorts skill.

Synthesizes 24 sound effects (mono WAV, 48 kHz, 16-bit, peak-normalised to
-6 dBFS) into assets/sfx/ and writes sfx.json metadata. Deterministic: fixed
seeds per sound, no downloads, numpy only.
"""
from __future__ import annotations

import argparse
import json
import math
import wave
from pathlib import Path

import numpy as np

SR = 48000
PEAK = 0.5  # -6 dBFS

# ---------------------------------------------------------------- helpers ---

def t_axis(dur: float) -> np.ndarray:
    return np.arange(int(dur * SR)) / SR


def env_adsr(n: int, a=0.005, d=0.05, s=0.6, r=0.15, dur=None) -> np.ndarray:
    """Attack/decay/sustain/release envelope scaled to n samples."""
    dur = dur if dur else n / SR
    t = t_axis(dur)
    e = np.ones_like(t) * s
    a_i = t < a
    e[a_i] = t[a_i] / max(a, 1e-6)
    d_i = (t >= a) & (t < a + d)
    e[d_i] = 1.0 - (1.0 - s) * (t[d_i] - a) / max(d, 1e-6)
    r_i = t >= (dur - r)
    e[r_i] = np.minimum(e[r_i], 1.0 - (t[r_i] - (dur - r)) / max(r, 1e-6))
    return np.clip(e, 0, 1.2)[:n]


def fft_band(x: np.ndarray, lo=None, hi=None, hard=False) -> np.ndarray:
    """Zero-phase band filter via FFT."""
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    H = np.ones_like(f)
    if lo:
        H *= 1 / (1 + (lo / np.maximum(f, 1e-9)) ** 4)
        if hard:
            H *= (f >= lo * 0.6)
    if hi:
        H *= 1 / (1 + (f / hi) ** 4)
        if hard:
            H *= (f <= hi * 1.4)
    y = np.fft.irfft(X * H, n=n)
    return y


def sweep_band_noise(dur, f0, f1, q=5.0, seed=0, harmonic=0.0) -> np.ndarray:
    """Noise through a sweeping gaussian band-pass (chunked, overlap-add)."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    x = rng.standard_normal(n)
    chunk = int(0.032 * SR)
    hop = chunk // 2
    win = np.hanning(chunk)
    out = np.zeros(n + chunk)
    freqs = np.fft.rfftfreq(chunk, 1 / SR)
    n_chunks = max(1, (n - chunk) // hop + 1)
    for i in range(n_chunks):
        s = i * hop
        seg = x[s:s + chunk]
        tc = (s + chunk / 2) / max(n, 1)
        fc = f0 * (f1 / f0) ** tc  # exponential sweep
        H = np.exp(-0.5 * ((freqs - fc) / (fc / q)) ** 2)
        if harmonic > 0:
            H = H + harmonic * np.exp(-0.5 * ((freqs - fc * 2.4) / (fc / q)) ** 2)
        y = np.fft.irfft(np.fft.rfft(seg * win) * H, n=chunk)
        out[s:s + chunk] += y * win
    out = out[:n]
    m = np.max(np.abs(out))
    return out / m if m > 1e-9 else out


def sine_sweep(dur, f0, f1, curve="exp") -> tuple[np.ndarray, np.ndarray]:
    """Sine with frequency sweep; returns (audio, freq)."""
    t = t_axis(dur)
    if curve == "exp":
        f = f0 * (f1 / f0) ** (t / dur)
    else:
        f = f0 + (f1 - f0) * (t / dur)
    phase = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(phase), f


def bitcrush(x: np.ndarray, bits=6) -> np.ndarray:
    q = 2 ** (bits - 1)
    return np.round(x * q) / q


def norm(x: np.ndarray, peak=1.0) -> np.ndarray:
    m = np.max(np.abs(x))
    return x / m * peak if m > 1e-9 else x


def mix(*layers) -> np.ndarray:
    n = max(len(l) for l in layers)
    out = np.zeros(n)
    for l in layers:
        out[:len(l)] += l
    return norm(out)


def place(full: np.ndarray, snd: np.ndarray, at: float) -> np.ndarray:
    i = int(at * SR)
    end = min(len(full), i + len(snd))
    if i < len(full):
        full[i:end] += snd[:end - i]
    return full


def write_wav(path: Path, x: np.ndarray) -> float:
    y = norm(x, PEAK)
    pcm = (np.clip(y, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return len(y) / SR

# ------------------------------------------------------------- generators ---

def whoosh(variant: str) -> np.ndarray:
    durs = {"short": 0.34, "mid": 0.52, "long": 0.85, "reverse": 0.6}
    dur = durs[variant]
    if variant == "reverse":
        noise = sweep_band_noise(dur, 2200, 500, q=6, seed=7)
        e = (t_axis(dur) / dur) ** 2.2  # rises, then hard stop
        body = noise * e
        tail = fft_band(np.random.default_rng(3).standard_normal(int(0.05 * SR)), hi=4000)
        out = place(np.zeros(int(0.72 * SR)), body, 0)
        return place(out, tail * 0.5, dur - 0.03)
    lo, hi = {"short": (700, 2600), "mid": (500, 2200), "long": (350, 1700)}[variant]
    noise = sweep_band_noise(dur, lo, hi, q=5, seed=11, harmonic=0.25)
    t = t_axis(dur)
    e = np.sin(np.pi * (t / dur) ** 1.15)  # swell then fall
    e[: int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))
    return noise * e


def glitch(kind: str) -> np.ndarray:
    rng = np.random.default_rng(21)
    if kind == "stutter":
        out = np.zeros(int(0.5 * SR))
        at, gaps = 0.0, [0.05, 0.04, 0.03, 0.02]
        for g in gaps:
            seg_n = int(0.045 * SR)
            tt = t_axis(seg_n / SR)
            burst = np.sign(np.sin(2 * np.pi * 170 * tt)) * np.exp(-tt * 40)
            burst = bitcrush(burst + 0.4 * rng.standard_normal(seg_n), 6)
            out = place(out, burst, at)
            at += seg_n / SR + g
        return out
    if kind == "zap":
        dur = 0.09
        y, _ = sine_sweep(dur, 1900, 180)
        sq = np.sign(y) * np.exp(-t_axis(dur) * 55)
        return bitcrush(sq + 0.2 * fft_band(rng.standard_normal(len(sq)), lo=1500), 5)
    if kind == "static":
        dur = 0.42
        n = int(dur * SR)
        mask = (rng.random(n) < 0.45).astype(float)
        mask = fft_band(mask, hi=900)  # smooth the gate
        noise = fft_band(rng.standard_normal(n), lo=800, hi=3400)
        return noise * (mask > 0.15)
    # error
    out = np.zeros(int(0.34 * SR))
    for k, f in enumerate((660, 554)):
        seg_n = int(0.09 * SR)
        tt = t_axis(seg_n / SR)
        blip = np.sign(np.sin(2 * np.pi * f * tt)) * np.exp(-tt * 30) * 0.8
        out = place(out, bitcrush(blip, 7), k * 0.13)
    return out


def riser(kind: str) -> np.ndarray:
    dur = 0.9 if kind == "short" else 1.7
    tone, f = sine_sweep(dur, 110, 1500)
    vib = 0.06 * np.sin(2 * np.pi * 7 * t_axis(dur)) * (t_axis(dur) / dur) ** 3
    tone = np.sin(2 * np.pi * np.cumsum(f * (1 + vib)) / SR)
    noise = sweep_band_noise(dur, 300, 2400, q=4, seed=31)
    e = (t_axis(dur) / dur) ** 1.6
    return tone * 0.8 * e + noise * 0.7 * e


def downer() -> np.ndarray:
    dur = 1.1
    tone, _ = sine_sweep(dur, 700, 90)
    noise = fft_band(np.random.default_rng(41).standard_normal(len(tone)), hi=500)
    e = np.exp(-t_axis(dur) * 3.2)
    return tone * e + noise * 0.35 * e


def impact(kind: str) -> np.ndarray:
    rng = np.random.default_rng(51)
    if kind == "deep":
        dur = 0.9
        t = t_axis(dur)
        f = 58 * np.exp(-t * 4.5) + 30
        body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5)
        thump = fft_band(rng.standard_normal(int(0.06 * SR)), hi=300) * 0.7
        return place(body * 0.9, thump, 0)
    if kind == "punchy":
        dur = 0.5
        t = t_axis(dur)
        f = 130 * np.exp(-t * 9) + 55
        body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12)
        click = fft_band(rng.standard_normal(int(0.012 * SR)), lo=1200) * 0.9
        return place(body, click, 0)
    if kind == "sub":
        dur = 1.1
        t = t_axis(dur)
        body = np.sin(2 * np.pi * 42 * t) * np.exp(-t * 3.4)
        return place(body, fft_band(rng.standard_normal(int(0.04 * SR)), hi=200) * 0.5, 0)
    # cine: layered boom + tail
    dur = 1.4
    t = t_axis(dur)
    sub = np.sin(2 * np.pi * np.cumsum(52 * np.exp(-t * 3) + 28) / SR) * np.exp(-t * 4)
    mid = np.sin(2 * np.pi * 196 * t) * np.exp(-t * 6) * 0.4
    tail_n = int(0.9 * SR)
    tail = fft_band(rng.standard_normal(tail_n), lo=200, hi=1800) * np.exp(-t_axis(tail_n / SR) * 5) * 0.3
    out = sub + mid
    return place(out, tail, 0.05)


def ui(kind: str) -> np.ndarray:
    rng = np.random.default_rng(61)
    def click(hp=1600, ping=1050, decay=45, amp=1.0):
        n_trans = int(0.004 * SR)
        trans = fft_band(rng.standard_normal(n_trans), lo=hp) * amp
        n_ping = int(0.05 * SR)
        tt = t_axis(n_ping / SR)
        body = np.sin(2 * np.pi * ping * tt) * np.exp(-tt * decay) * 0.5 * amp
        out = np.zeros(int(0.12 * SR))
        return place(place(out, trans, 0), body, 0)
    if kind == "click":
        return click()
    if kind == "double":
        out = np.zeros(int(0.2 * SR))
        c = click()
        return place(place(out, c, 0), c * 0.8, 0.07)
    if kind == "tick":
        n = int(0.03 * SR)
        tt = t_axis(n / SR)
        return np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt * 160)
    # pop: upward chirp
    dur = 0.09
    y, _ = sine_sweep(dur, 320, 950, curve="linear")
    return y * np.exp(-t_axis(dur) * 26)


def capture(kind: str) -> np.ndarray:
    rng = np.random.default_rng(71)
    if kind == "shutter-dslr":
        out = np.zeros(int(0.3 * SR))
        c1 = fft_band(rng.standard_normal(int(0.008 * SR)), lo=900)
        th_n = int(0.05 * SR)
        tt = t_axis(th_n / SR)
        thock = np.sin(2 * np.pi * 210 * tt) * np.exp(-tt * 70) + fft_band(rng.standard_normal(th_n), hi=800) * np.exp(-tt * 60) * 0.6
        out = place(out, c1, 0)
        return place(out, thock * 0.8, 0.034)
    if kind == "shutter-soft":
        out = np.zeros(int(0.2 * SR))
        c = fft_band(rng.standard_normal(int(0.01 * SR)), lo=500, hi=2500)
        return place(out, c * 0.8, 0)
    if kind == "swipe":
        noise = sweep_band_noise(0.16, 2300, 480, q=7, seed=17)
        e = env_adsr(len(noise), a=0.004, d=0.02, s=0.5, r=0.08, dur=0.16)
        return noise * e
    if kind == "shimmer":
        dur = 0.8
        t = t_axis(dur)
        out = np.zeros(len(t))
        for f, a in ((2820, 0.5), (4230, 0.35), (6340, 0.22)):
            det = 1 + 0.004 * np.sin(2 * np.pi * 1.7 * t + f)
            out += a * np.sin(2 * np.pi * f * t * det) * np.sin(np.pi * t / dur) ** 1.5
        return fft_band(out, hi=9000)
    # transition-blast
    dur = 1.2
    t = t_axis(dur)
    burst = fft_band(rng.standard_normal(int(0.3 * SR)), hi=8000) * np.exp(-t_axis(0.3) * 14)
    sub = np.sin(2 * np.pi * 52 * t) * np.exp(-t * 5)
    pre_n = int(0.14 * SR)
    pre = fft_band(rng.standard_normal(pre_n), hi=6000) * (t_axis(pre_n / SR) / 0.14) ** 2 * 0.6
    out = place(np.zeros(len(t)), pre, 0)
    out = place(out, burst * 0.9, 0.14)
    return place(out, sub * 0.8, 0.14)

# ---------------------------------------------------------------- registry --

SOUND_SPECS = [
    # (filename, family, generator, default level dB rel to voice)
    ("whoosh-short", "whoosh", lambda: whoosh("short"), -18),
    ("whoosh-mid", "whoosh", lambda: whoosh("mid"), -18),
    ("whoosh-long", "whoosh", lambda: whoosh("long"), -18),
    ("whoosh-reverse", "whoosh", lambda: whoosh("reverse"), -18),
    ("glitch-stutter", "glitch", lambda: glitch("stutter"), -16),
    ("glitch-zap", "glitch", lambda: glitch("zap"), -16),
    ("glitch-static", "glitch", lambda: glitch("static"), -16),
    ("glitch-error", "glitch", lambda: glitch("error"), -16),
    ("riser-short", "riser", lambda: riser("short"), -16),
    ("riser-long", "riser", lambda: riser("long"), -16),
    ("downer", "riser", lambda: downer(), -16),
    ("impact-deep", "impact", lambda: impact("deep"), -12),
    ("impact-punchy", "impact", lambda: impact("punchy"), -12),
    ("impact-sub", "impact", lambda: impact("sub"), -12),
    ("impact-cine", "impact", lambda: impact("cine"), -12),
    ("ui-click", "ui", lambda: ui("click"), -20),
    ("ui-double", "ui", lambda: ui("double"), -20),
    ("ui-tick", "ui", lambda: ui("tick"), -20),
    ("ui-pop", "ui", lambda: ui("pop"), -20),
    ("shutter-dslr", "capture", lambda: capture("shutter-dslr"), -16),
    ("shutter-soft", "capture", lambda: capture("shutter-soft"), -16),
    ("swipe", "capture", lambda: capture("swipe"), -16),
    ("shimmer", "capture", lambda: capture("shimmer"), -16),
    ("transition-blast", "capture", lambda: capture("transition-blast"), -12),
]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "assets" / "sfx"))
    args = ap.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = []
    for name, family, gen, level in SOUND_SPECS:
        y = gen()
        dur = write_wav(out_dir / f"{name}.wav", y)
        meta.append({"name": name, "family": family, "file": f"{name}.wav",
                     "duration": round(dur, 3), "default_level_db": level})
        print(f"  {name}.wav  {dur:.2f}s  ({family})")
    (out_dir / "sfx.json").write_text(
        json.dumps(
            {
                "note": "peak-normalised to -6 dBFS; levels are dB relative to voice",
                "sounds": meta,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"wrote {len(meta)} sounds + sfx.json -> {out_dir}")


if __name__ == "__main__":
    main()
