#!/usr/bin/env python3
"""captions.py — word-synced pop captions as ASS subtitles + structured cards.

Cards of 1-3 words; the active word renders in accent colour (or full ink) with a
120 ms scale pop while inactive words sit at 85% opacity; numbers/$/% always take
accent; badges and progress bars for list segments ride along as ASS vector events.
All times are FINAL-timeline seconds (build_video passes the segment offsets).
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from common import hex_to_ass

NUMISH = re.compile(r"(\$|\d|%)")


def split_cards(words: list[dict[str, Any]], max_words: int = 3, max_chars: int = 18) -> list[list[dict[str, Any]]]:
    cards: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []
    for prev, w in zip([None] + words[:-1], words):
        if cur and prev is not None:
            gap = w["s"] - prev["e"]
            chars = sum(len(x["w"]) for x in cur) + len(cur)
            broke = gap > 0.35 or len(cur) >= max_words or chars > max_chars
            if prev["w"].rstrip()[-1:] in ".!?":
                broke = True
            elif prev["w"].rstrip()[-1:] in ",;:" and len(cur) >= 2:
                broke = True
            if broke:
                cards.append(cur)
                cur = []
        cur.append(w)
    if cur:
        cards.append(cur)
    return cards


def ass_time(t: float) -> str:
    t = max(0.0, float(t))
    cs_total = int(round(t * 100))
    h, rem = divmod(cs_total, 360000)
    m, rem = divmod(rem, 6000)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def choose_keyword(seg: dict[str, Any]) -> str | None:
    kw = seg.get("keyword")
    if kw:
        return str(kw).strip('.,!?";:\u201c\u201d').lower()
    for w in seg.get("words", []):
        bare = w["w"].strip('.,!?";:\u201c\u201d')
        if NUMISH.search(bare):
            return bare.lower()
    return None


def _escape_ass_text(text: str) -> str:
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")


def _apply_caps(word: str, mode: str | None) -> str:
    if mode == "upper":
        return word.upper()
    return word


def wl_e(card: list[dict[str, Any]]) -> float:
    return float(card[-1]["e"])


def build_caption_cards(plan: dict[str, Any], seg_offsets: dict[str, float]) -> list[dict[str, Any]]:
    """Build final-timeline caption cards for SRT/VTT export and drawtext fallback."""
    out: list[dict[str, Any]] = []
    for seg in plan.get("segments", []):
        if seg["id"] not in seg_offsets:
            continue
        delta = seg_offsets[seg["id"]] - seg["src_start"]
        words = [{**w, "s": w["s"] + delta, "e": w["e"] + delta} for w in seg.get("words", [])]
        if not words:
            continue
        caps_mode = seg.get("caption_caps") or ("upper" if seg["type"] == "a-roll-hook" else "sentence")

        if seg["type"] == "b-roll" and (seg.get("broll") or {}).get("kind") == "keyword":
            kw_big = str(seg["broll"]["param"]).upper()
            out.append({
                "seg_id": seg["id"],
                "start": round(max(0.0, words[0]["s"]), 3),
                "end": round(words[-1]["e"] + 0.35, 3),
                "text": kw_big,
                "is_hook": False,
                "is_broll_keyword": True,
            })
            continue

        cards = split_cards(words)
        for ci, card in enumerate(cards):
            start = max(0.0, card[0]["s"])
            nxt = cards[ci + 1][0]["s"] if ci + 1 < len(cards) else wl_e(card)
            end = min(wl_e(card) + 0.25, max(nxt - 0.02, start + 0.28))
            text = " ".join(_apply_caps(x["w"], caps_mode) for x in card)
            out.append({
                "seg_id": seg["id"],
                "start": round(start, 3),
                "end": round(max(start + 0.12, end), 3),
                "text": text,
                "is_hook": seg["type"] == "a-roll-hook",
                "is_broll_keyword": False,
            })
    return out


def render_ass(
    plan: dict[str, Any],
    theme: dict[str, Any],
    seg_offsets: dict[str, float],
    font: str,
) -> tuple[str, list[float]]:
    ink = hex_to_ass(theme["ink"])
    accent = hex_to_ass(theme["accent"])
    outline = hex_to_ass(theme["bg"], 0.94)
    muted_track = hex_to_ass(theme.get("muted", "#8A8A8A"), 0.45)
    transparent = hex_to_ass(theme["bg"], 0.0)

    card_times: list[float] = []
    base_size = int(plan.get("theme", {}).get("caption_size", 62) or 62)

    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "ScaledBorderAndShadow: yes",
        "WrapStyle: 2",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Cap,{font},{base_size},{ink},{ink},{outline},{transparent},"
        f"-1,0,0,0,100,100,1.4,0,1,3.0,0,5,90,90,300,1",
        f"Style: Bar,{font},24,{accent},{accent},{transparent},{transparent},"
        f"0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    for seg in plan.get("segments", []):
        if seg["id"] not in seg_offsets:
            continue
        delta = seg_offsets[seg["id"]] - seg["src_start"]
        words = [{**w, "s": w["s"] + delta, "e": w["e"] + delta} for w in seg.get("words", [])]
        if not words:
            continue

        is_hook = seg["type"] == "a-roll-hook"
        caps_mode = seg.get("caption_caps") or ("upper" if is_hook else "sentence")
        size = round(base_size * (1.12 if is_hook else 1.0))
        size_tag = f"\\fs{size}" if size != base_size else ""
        kw = choose_keyword(seg)

        pos_key = seg.get("position") or ("lower" if is_hook and len(seg.get("text", "")) > 40 else "middle")
        pos_y = {"middle": 1220, "lower": 1360, "top": 420}.get(pos_key, 1220)

        # B-roll keyword: one big 144px accent word over pushed-in/blurred footage (rules.md § 6 & § 7)
        if seg["type"] == "b-roll" and (seg.get("broll") or {}).get("kind") == "keyword":
            kw_big = _escape_ass_text(str(seg["broll"]["param"]).upper())
            w0, wl = words[0], words[-1]
            end_t = min(seg_offsets[seg["id"]] + (seg["src_end"] - seg["src_start"]), wl["e"] + 0.35)
            text = (
                f"{{\\an5\\pos(540,960)\\fs144\\fad(70,60)\\fscx90\\fscy90"
                f"\\t(0,140,\\fscx100\\fscy100)\\1c{accent}}}{kw_big}"
            )
            lines.append(
                f"Dialogue: 0,{ass_time(w0['s'])},{ass_time(max(w0['s'] + 0.25, end_t))},Cap,,0,0,0,,{text}"
            )
            continue

        cards = split_cards(words)
        card_bounds: list[tuple[list[dict[str, Any]], float, float]] = []
        seg_end_final = seg_offsets[seg["id"]] + (seg["src_end"] - seg["src_start"])
        for ci, card in enumerate(cards):
            start = max(0.0, card[0]["s"])
            nxt = cards[ci + 1][0]["s"] if ci + 1 < len(cards) else wl_e(card)
            end = min(seg_end_final, wl_e(card) + 0.25, max(nxt - 0.02, start + 0.28))
            card_bounds.append((card, start, max(start + 0.10, end)))

        for ci, (card, cstart, cend) in enumerate(card_bounds):
            # Record card times for UI-click SFX, skipping the hook's opening card (rules.md § 8)
            if not (is_hook and ci == 0):
                card_times.append(cstart)

            for wi, w in enumerate(card):
                ev_start = cstart if wi == 0 else max(w["s"], cstart)
                wend = card[wi + 1]["s"] - 0.01 if wi + 1 < len(card) else cend
                if wend <= ev_start:
                    wend = ev_start + 0.08

                parts: list[str] = []
                for wj, x in enumerate(card):
                    disp = _escape_ass_text(_apply_caps(x["w"], caps_mode))
                    bare = x["w"].strip('.,!?";:\u201c\u201d')
                    is_kw = bool(kw and bare.lower() == kw)
                    is_active = wj == wi
                    numish = bool(NUMISH.search(bare))

                    if is_active and (is_kw or numish or not kw):
                        parts.append(f"{{\\alpha&H00&\\1c{accent}}}{disp}{{\\1c{ink}}}")
                    elif is_kw or numish:
                        alpha_tag = "\\alpha&H00&" if is_active else "\\alpha&H26&"
                        parts.append(f"{{{alpha_tag}\\1c{accent}}}{disp}{{\\1c{ink}\\alpha&H00&}}")
                    elif is_active:
                        parts.append(f"{{\\alpha&H00&}}{disp}")
                    else:
                        # 85% opacity for inactive words on the card (rules.md § 4)
                        parts.append(f"{{\\alpha&H26&}}{disp}{{\\alpha&H00&}}")

                body = " ".join(parts)
                fade_in = 50 if wi == 0 else 0
                fade_out = 45 if wi == len(card) - 1 else 0
                fad_tag = f"\\fad({fade_in},{fade_out})" if (fade_in or fade_out) else ""
                # Active word pop: scale 0.90 -> 1.00 over 120ms on card arrival
                pop_tag = "\\fscx90\\fscy90\\t(0,120,\\fscx100\\fscy100)" if wi == 0 else ""
                fx = f"{{\\q2\\an5\\pos(540,{pos_y}){size_tag}{fad_tag}{pop_tag}}}"
                lines.append(
                    f"Dialogue: 0,{ass_time(ev_start)},{ass_time(wend)},Cap,,0,0,0,,{fx}{body}"
                )

        # Badge / progress overlays for list segments (rules.md § 6)
        broll = seg.get("broll") or {}
        if broll.get("kind") == "badge":
            badge_txt = _escape_ass_text(str(broll.get("param", "")))
            text = f"{{\\an9\\pos(990,180)\\fs56\\1c{accent}\\fad(80,80)}}{badge_txt}"
            lines.append(
                f"Dialogue: 1,{ass_time(words[0]['s'])},{ass_time(words[-1]['e'])},Cap,,0,0,0,,{text}"
            )
        if broll.get("kind") == "progress" and broll.get("param") is not None:
            raw_pct = str(broll["param"]).strip().rstrip("%")
            pct = min(100, max(5, int(raw_pct))) if raw_pct.isdigit() else 50
            width = max(24, int(round(840 * pct / 100)))
            t_s, t_e = ass_time(words[0]["s"]), ass_time(words[-1]["e"])
            # Background track + animated accent progress bar using valid ASS \p1..\p0 vector drawing
            lines.append(
                f"Dialogue: 1,{t_s},{t_e},Bar,,0,0,0,,"
                f"{{\\an7\\pos(120,1780)\\p1\\1c{muted_track}}}m 0 0 l 840 0 l 840 8 l 0 8{{\\p0}}"
            )
            lines.append(
                f"Dialogue: 2,{t_s},{t_e},Bar,,0,0,0,,"
                f"{{\\an7\\pos(120,1780)\\p1\\1c{accent}\\fscx15\\t(0,380,\\fscx100)}}"
                f"m 0 0 l {width} 0 l {width} 8 l 0 8{{\\p0}}"
            )

    return "\n".join(lines) + "\n", card_times


def write_ass(path: Path | str, ass_text: str) -> None:
    Path(path).write_text(ass_text, encoding="utf-8")
