#!/usr/bin/env python3
"""plan_edit.py — build work/plan.json from work/transcript.json.

Auto mode applies the rule book: filler drops, pause tightening (0.18s inside
sentences / 0.28s between / hard cuts > 1.5s, with 30ms word pre-roll),
opening hook selection, line scoring, full-screen promotion
(stat/list/quote/statement/question), and second-half b-roll placement.

  python plan_edit.py work/transcript.json --auto --out work/plan.json
  python plan_edit.py work/transcript.json --schema             # print plan schema
  python plan_edit.py work/plan.json --apply-notes notes.json   # Xtrox review loop
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import VALID_CAPTION_STYLES, load_theme, read_json, write_json  # noqa: E402

KEEP_INSIDE, KEEP_BETWEEN, KEEP_HARD = 0.18, 0.28, 0.10
THRESH_INSIDE, THRESH_BETWEEN, THRESH_HARD = 0.40, 0.60, 1.50
PREROLL_PAD, TAIL_PAD = 0.03, 0.04
TARGET_DUR, MIN_DUR, MAX_DUR = 32.0, 20.0, 55.0

STRONG = {
    "mistake", "wrong", "best", "worst", "secret", "never", "always", "stop",
    "fix", "rule", "trick", "reason", "dead", "fail", "failed", "win", "free",
    "easy", "fast", "truth", "nobody", "everyone", "everything", "insane",
    "kill", "hurts", "promise", "matters", "watch", "notice",
}
NUM_RE = re.compile(r"(\$?\d[\d,.]*\s?%?|\b\d+\b|\b(?:one|two|three|four|five|six|seven|eight|nine|ten)\b)", re.I)
LIST_RE = re.compile(
    r"\b(one|two|three|four|five|\d)\b[^.!?]*\b(things|rules|steps|reasons|mistakes|edits|ways|tips|parts)\b",
    re.I,
)
QUOTE_RE = re.compile(r'["\u201c].+["\u201d]')
FILLER_LEAD = re.compile(r"^(so|and|but|okay|well|yeah|um+|uh+|erm+|like|right|now|look)[,\s]*$", re.I)
BAD_KEYWORDS = {
    "first", "second", "third", "fourth", "fifth", "last", "next", "that",
    "this", "there", "these", "those", "which", "because", "always", "never",
    "before", "after", "every", "really", "actually", "template", "human",
    "things", "people", "something", "nothing", "around", "should", "would",
}

FS_DEFAULT_FRAME = {
    "statement": "FS-001",
    "question": "FS-013",
    "list": "FS-021",
    "stat": "FS-029",
    "quote": "FS-039",
}

SCHEMA_DOC = """plan.json schema (version 2)
{
  "version": 2,
  "source": "input.mp4",
  "theme": {
    "palette": "warm-paper|obsidian-neon|linear-violet|apple-keynote|monochrome-ink|sunset-studio|pure-dark|mint-clinic|sand-editorial|ink-highcontrast",
    "font": "mono|grotesk",
    "caption_style": "minimal-pop|pill-highlight|karaoke-glow|editorial-clean|kinetic-stack",
    "caption_size": 62
  },
  "reframe": {"offset_x": 0.5, "offset_y": 0.5, "mode": "auto|manual"},
  "bgm": null | {"path": "music.mp3" | "procedural-ambient", "level_db": -24, "duck": true},
  "segments": [
    {"id": "S01", "type": "a-roll-hook|a-roll|b-roll",
     "src_start": 1.2, "src_end": 3.9,
     "text": "Nobody talks about this.",
     "words": [{"w":"Nobody","s":1.2,"e":1.62}],
     "caption_caps": "upper|sentence",
     "broll": null | {"kind": "keyword|badge|progress|insert", "param": "..."},
     "keyword": "talks",
     "zoom_punch": false,
     "frames": ["AH-001"],
     "sfx": "auto" | "none" | {"cut": "whoosh-mid", "entry": null},
     "hard_cut_in": false}
  ],
  "fullscreens": [
    {"id": "FS01", "kind": "statement|question|list|stat|quote",
     "after": "S03", "hold": 2.2,
     "text": "$1,204", "sub": "from one 40-second clip",
     "keyword": "$1,204", "frames": ["FS-029"]}
  ],
  "outro": "downer",
  "notes": "free text — plan rationale"
}
"""


def score_sentence(words: list[dict[str, Any]], text: str) -> int:
    score = 0
    n = len(words)
    if 4 <= n <= 16:
        score += 2
    if NUM_RE.search(text):
        score += 2
    if re.search(r"\?\s*$", text):
        score += 1
    lowered = [w["w"].lower().strip('.,!?";:\u201c\u201d') for w in words]
    score += sum(1 for w in lowered if w in STRONG)
    if n > 24:
        score -= 2
    if words and words[0]["w"][:1].islower():
        score -= 1
    return score


def select_sentences(sentences: list[dict[str, Any]], words: list[dict[str, Any]], target: float) -> list[dict[str, Any]]:
    """Greedily pick highest-scored sentences until ~target seconds of speech."""
    for idx_s, s in enumerate(sentences):
        start_idx = int(s.get("word_idx") or 0)
        s["_start_idx"] = start_idx
        if idx_s + 1 < len(sentences) and sentences[idx_s + 1].get("word_idx") is not None:
            s["_end_idx"] = max(start_idx, int(sentences[idx_s + 1]["word_idx"]))
        else:
            s["_end_idx"] = len(words)
            for j in range(start_idx, len(words)):
                if words[j]["e"] >= s["end"] - 0.005:
                    s["_end_idx"] = j + 1
                    break
    scored = []
    for s in sentences:
        w_slice = words[s["_start_idx"]: s["_end_idx"]]
        dur = sum(w["e"] - w["s"] for w in w_slice) or max(0.2, s["end"] - s["start"])
        scored.append({"s": s, "dur": dur, "score": score_sentence(w_slice, s["text"])})
    total = sum(sc["dur"] for sc in scored)
    if total <= target:
        return list(scored)
    scored.sort(key=lambda x: -x["score"])
    kept, acc = [], 0.0
    for sc in scored:
        if acc + sc["dur"] <= target * 1.15 or not kept:
            kept.append(sc)
            acc += sc["dur"]
        if acc >= target:
            break
    kept.sort(key=lambda x: x["s"]["start"])
    return kept


def tighten_ranges(
    word_slice: list[dict[str, Any]],
    source_duration: float | None = None,
) -> tuple[list[tuple[float, float]], list[bool]]:
    """Walk kept words; split into ranges at pauses, applying keep windows & pre-roll padding.

    Returns (ranges, seam_whoosh_flags). First range always has whoosh=False;
    subsequent ranges carry True if preceded by a >1.5s hard cut.
    """
    if not word_slice:
        return [], []
    ranges: list[tuple[float, float]] = []
    whoosh: list[bool] = [False]
    cur_start: float | None = max(0.0, word_slice[0]["s"] - PREROLL_PAD)
    prev: dict[str, Any] | None = None

    def clamp_end(val: float) -> float:
        return min(source_duration, val) if source_duration and source_duration > 0 else val

    for w in word_slice:
        if prev is not None:
            gap = w["s"] - prev["e"]
            if gap > THRESH_HARD:
                pad = KEEP_HARD / 2
                ranges.append((max(0.0, cur_start or 0.0), clamp_end(prev["e"] + pad)))
                whoosh.append(True)
                cur_start = max(0.0, w["s"] - max(pad, PREROLL_PAD))
            elif gap > THRESH_BETWEEN:
                pad = KEEP_BETWEEN / 2
                ranges.append((max(0.0, cur_start or 0.0), clamp_end(prev["e"] + pad)))
                whoosh.append(False)
                cur_start = max(0.0, w["s"] - pad)
            elif gap > THRESH_INSIDE:
                pad = KEEP_INSIDE / 2
                ranges.append((max(0.0, cur_start or 0.0), clamp_end(prev["e"] + pad)))
                whoosh.append(False)
                cur_start = max(0.0, w["s"] - pad)
        if cur_start is None:
            cur_start = max(0.0, w["s"] - PREROLL_PAD)
        prev = w
    if prev is not None:
        ranges.append((max(0.0, cur_start or 0.0), clamp_end(prev["e"] + TAIL_PAD)))
    return ranges, whoosh


def find_number_phrase(text: str) -> tuple[str, str, str] | None:
    m = NUM_RE.search(text)
    if not m:
        return None
    return (m.group(0).strip(), text[:m.start()].strip(" ,."), text[m.end():].strip(" ,."))


def dedupe_words(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Collapse consecutive duplicate words (Whisper stutter artifacts)."""
    out: list[dict[str, Any]] = []
    for w in words:
        if out:
            prev = out[-1]
            same = w["w"].lower().strip('.,!?";:') == prev["w"].lower().strip('.,!?";:')
            if same and w["s"] - prev["e"] < 0.8:
                out[-1] = {**prev, "e": max(prev["e"], w["e"])}
                continue
        out.append(w)
    return out


def _pick_hook_keyword(words: list[dict[str, Any]]) -> str | None:
    for w in words:
        bare = w["w"].strip('.,!?";:\u201c\u201d')
        if NUM_RE.fullmatch(bare) or bare.lower() in STRONG:
            return bare
    cands = [
        w["w"].strip('.,!?";:\u201c\u201d')
        for w in words
        if len(w["w"].strip('.,!?";:\u201c\u201d')) >= 4
        and w["w"].lower().strip('.,!?";:\u201c\u201d') not in BAD_KEYWORDS
    ]
    return max(cands, key=len) if cands else None


def auto_plan(
    transcript: dict[str, Any],
    target: float,
    palette: str | None,
    keep_order: bool = False,
    preset: str | None = None,
    caption_style: str | None = None,
    font: str | None = None,
) -> dict[str, Any]:
    resolved_theme = load_theme(palette=palette, font=font, caption_style=caption_style, preset=preset)
    theme_block = {
        "palette": resolved_theme["name"],
        "font": resolved_theme["font_family"],
        "caption_style": resolved_theme["caption_style"],
        "caption_size": int(resolved_theme.get("default_caption_size", 62)),
    }
    words = transcript["words"]
    sentences = transcript["sentences"]
    source_dur = float(transcript.get("meta", {}).get("source_duration") or 0) or None
    selected = select_sentences(sentences, words, target)

    kept_words: list[dict[str, Any]] = []
    kept_ranges: list[tuple[int, int, int, list[dict[str, Any]]]] = []
    for si, sc in enumerate(selected):
        s = sc["s"]
        w_slice = list(words[s["_start_idx"]: s["_end_idx"]])
        while w_slice and FILLER_LEAD.match(w_slice[0]["w"].strip()):
            w_slice = w_slice[1:]
        if not w_slice:
            continue
        seg_start = len(kept_words)
        kept_words.extend(w_slice)
        kept_ranges.append((si, seg_start, len(kept_words), w_slice))

    flat = [(w, si) for si, _, _, ws in kept_ranges for w in ws]
    deduped = dedupe_words([w for w, _ in flat])
    surviving_starts = {round(d["s"], 3) for d in deduped}
    flat = [(w, si) for (w, si) in flat if round(w["s"], 3) in surviving_starts]

    ranges, whoosh_flags = tighten_ranges(deduped, source_duration=source_dur)

    segs = []
    for i, (start, end) in enumerate(ranges):
        hard = bool(whoosh_flags[i]) if i < len(whoosh_flags) else False
        in_range = [
            (w, si)
            for (w, si) in flat
            if w["e"] > start + 1e-3 and w["s"] < end - 1e-3
        ]
        if not in_range:
            continue
        seg_words = [w for w, _ in in_range]
        si = in_range[0][1]
        segs.append({"start": start, "end": end, "words": seg_words, "si": si, "hard": hard})

    # Merge consecutive ranges from same sentence with tiny gaps (<0.20s)
    merged: list[dict[str, Any]] = []
    for sg in segs:
        if merged and sg["si"] == merged[-1]["si"] and sg["start"] - merged[-1]["end"] < 0.20:
            merged[-1]["end"] = sg["end"]
            merged[-1]["words"].extend(sg["words"])
            merged[-1]["hard"] = merged[-1]["hard"] or sg["hard"]
        else:
            merged.append(dict(sg))

    if not merged:
        return {
            "version": 2,
            "source": None,
            "theme": theme_block,
            "reframe": {"offset_x": 0.5, "offset_y": 0.5, "mode": "auto"},
            "bgm": None,
            "segments": [],
            "fullscreens": [],
            "outro": "downer",
            "notes": "empty plan",
        }

    # Hook selection (rules.md § 2 + scenes.md: a-roll-hook is ALWAYS first)
    window = min(len(merged), max(2, (len(merged) * 2 + 4) // 5))
    seg0_score = score_sentence(merged[0]["words"], " ".join(w["w"] for w in merged[0]["words"]))
    best_hook_score, best_hook_i = seg0_score, 0
    for i, m in enumerate(merged[:window]):
        txt = " ".join(w["w"] for w in m["words"])
        sc = score_sentence(m["words"], txt)
        if len(m["words"]) <= 14 and sc > best_hook_score:
            best_hook_score, best_hook_i = sc, i

    # Pull stronger hook forward to position 0 when it meaningfully beats chronological segment 0
    if not keep_order and best_hook_i > 0 and best_hook_score >= seg0_score + 2:
        hook_seg = dict(merged.pop(best_hook_i))
        hook_seg["hard"] = False
        if merged:
            merged[0]["hard"] = True
        merged.insert(0, hook_seg)

    plan_segments: list[dict[str, Any]] = []
    kept_dur = sum(m["end"] - m["start"] for m in merged)

    for i, m in enumerate(merged):
        text = " ".join(w["w"] for w in m["words"]).strip()
        is_hook = i == 0
        typ = "a-roll-hook" if is_hook else "a-roll"
        kw = _pick_hook_keyword(m["words"]) if is_hook else None
        seg = {
            "id": f"S{i + 1:02d}",
            "type": typ,
            "src_start": round(m["start"], 3),
            "src_end": round(m["end"], 3),
            "text": text,
            "words": [{"w": w["w"], "s": round(w["s"], 3), "e": round(w["e"], 3)} for w in m["words"]],
            "caption_caps": "upper" if is_hook else "sentence",
            "broll": None,
            "keyword": kw,
            "frames": ["AH-001"] if is_hook else (["AB-004"] if kw else ["AB-001"]),
            "sfx": "auto",
            "hard_cut_in": False if is_hook else bool(m["hard"]),
        }
        plan_segments.append(seg)

    # ---- full-screen promotion (rules.md § 5) ----
    fullscreens: list[dict[str, Any]] = []
    budget = max(1, min(3, int(kept_dur // 15)))
    cum = 0.0
    last_fs_time = -99.0
    taken: set[str] = set()
    for i, seg in enumerate(plan_segments):
        cum += seg["src_end"] - seg["src_start"]
        if len(fullscreens) >= budget:
            break
        if cum < 6.0 or not seg["words"]:
            continue
        # Enforce non-consecutive spacing (>= 8s between full-screens)
        if cum - last_fs_time < 8.0:
            continue
        text = seg["text"]
        num = find_number_phrase(text)
        fs: dict[str, Any] | None = None
        if QUOTE_RE.search(text):
            fs = {"kind": "quote", "text": text.strip('" \u201c\u201d'), "sub": "— from the clip"}
        elif LIST_RE.search(text) and len(seg["words"]) <= 12:
            fs = {"kind": "list", "text": text.upper(), "sub": ""}
        elif num and (seg["src_end"] - seg["src_start"]) <= 6.5 and score_sentence(seg["words"], text) >= 3:
            parts = text.split(num[0], 1)
            before = parts[0] if len(parts) > 0 else ""
            after = parts[1] if len(parts) > 1 else ""
            fs = {
                "kind": "stat",
                "text": num[0].upper(),
                "sub": (before + " " + after).strip(" ,.")[:60],
                "keyword": num[0].upper(),
            }
        elif (
            score_sentence(seg["words"], text) >= 5
            and len(seg["words"]) <= 10
            and i >= len(plan_segments) // 2
            and not re.search(r"\?\s*$", text)
        ):
            fs = {
                "kind": "statement",
                "text": text.upper(),
                "sub": "",
                "keyword": _pick_hook_keyword(seg["words"]),
            }
        elif re.search(r"\?\s*$", text) and 5 <= len(seg["words"]) <= 12 and i >= 1:
            fs = {
                "kind": "question",
                "text": text.upper().rstrip("?").strip(),
                "sub": "",
                "keyword": _pick_hook_keyword(seg["words"]),
            }
        if fs:
            kind = fs["kind"]
            fs.update({
                "id": f"FS{len(fullscreens) + 1:02d}",
                "after": seg["id"],
                "hold": round(min(3.0, max(1.6, len(fs["text"]) / 9)), 2),
                "keyword": fs.get("keyword"),
                "frames": [FS_DEFAULT_FRAME.get(kind, "FS-001")],
            })
            fullscreens.append(fs)
            taken.add(seg["id"])
            last_fs_time = cum

    # ---- b-roll: keyword insert in the second half (rules.md § 6) ----
    elapsed = 0.0
    total = kept_dur
    broll_count = 0
    prev_was_broll = False
    for seg in plan_segments:
        elapsed += seg["src_end"] - seg["src_start"]
        if seg["type"] == "a-roll-hook":
            prev_was_broll = False
            continue
        if broll_count >= 2 or elapsed < total * 0.45 or seg["id"] in taken or prev_was_broll:
            prev_was_broll = False
            continue
        cands = [
            w["w"].strip('.,!?";:\u201c\u201d')
            for w in seg["words"]
            if len(w["w"].strip('.,!?";:\u201c\u201d')) > 5
            and w["w"].lower().strip('.,!?";:\u201c\u201d') not in BAD_KEYWORDS
            and not w["w"].strip('.,!?";:\u201c\u201d').isdigit()
        ]
        if cands and not any(f["after"] == seg["id"] for f in fullscreens):
            kw = max(cands, key=len)
            seg["type"] = "b-roll"
            seg["broll"] = {"kind": "keyword", "param": kw}
            seg["keyword"] = kw
            seg["frames"] = ["BR-001"]
            broll_count += 1
            prev_was_broll = True
        else:
            prev_was_broll = False

    # ---- 2-camera emphasis punch-ins on strong A-roll beats (scenes.md: max ~1 per 6s) ----
    t_acc = 0.0
    last_punch_t = -99.0
    for idx_seg, seg in enumerate(plan_segments):
        dur_s = seg["src_end"] - seg["src_start"]
        if seg["type"] == "a-roll" and idx_seg > 0 and (t_acc - last_punch_t) >= 6.0:
            sc = score_sentence(seg["words"], seg["text"])
            if sc >= 3 and dur_s <= 6.5:
                seg["zoom_punch"] = True
                if not seg.get("keyword"):
                    seg["keyword"] = _pick_hook_keyword(seg["words"])
                last_punch_t = t_acc
            else:
                seg["zoom_punch"] = False
        else:
            seg["zoom_punch"] = False
        t_acc += dur_s

    return {
        "version": 2,
        "source": None,
        "theme": theme_block,
        "reframe": {"offset_x": 0.5, "offset_y": 0.5, "mode": "auto"},
        "bgm": None,
        "segments": plan_segments,
        "fullscreens": fullscreens,
        "outro": "downer",
        "notes": (
            f"auto plan: {len(plan_segments)} segments, {len(fullscreens)} full-screen, "
            f"style={theme_block['palette']}/{theme_block['caption_style']}, target {target:.0f}s"
        ),
    }


def apply_notes(plan: dict[str, Any], notes: dict[str, Any]) -> dict[str, Any]:
    """Idempotently merge Xtrox or plain-language notes.json overrides into plan.json."""
    if isinstance(notes.get("theme"), dict):
        plan.setdefault("theme", {}).update(notes["theme"])

    # Merge or replace fullscreens without duplicating existing IDs
    incoming_fs = notes.get("fullscreens")
    if incoming_fs is not None:
        if notes.get("generated") == "xtrox-local" or notes.get("replace_fullscreens"):
            merged_fs = []
            for idx, fs in enumerate(incoming_fs, start=1):
                entry = dict(fs)
                entry.setdefault("id", f"FS{idx:02d}")
                entry.setdefault("kind", "statement")
                entry.setdefault("hold", 2.0)
                entry.setdefault("sub", "")
                entry.setdefault("keyword", None)
                entry.setdefault("frames", [FS_DEFAULT_FRAME.get(entry["kind"], "FS-001")])
                merged_fs.append(entry)
            plan["fullscreens"] = merged_fs
        else:
            by_id = {f["id"]: dict(f) for f in plan.get("fullscreens", [])}
            order = [f["id"] for f in plan.get("fullscreens", [])]
            for fs in incoming_fs:
                entry = dict(fs)
                fid = entry.get("id") or f"FS{len(by_id) + 1:02d}"
                entry["id"] = fid
                entry.setdefault("kind", "statement")
                entry.setdefault("hold", 2.0)
                entry.setdefault("sub", "")
                entry.setdefault("keyword", None)
                entry.setdefault("frames", [FS_DEFAULT_FRAME.get(entry["kind"], "FS-001")])
                if fid not in by_id:
                    order.append(fid)
                by_id[fid] = {**by_id.get(fid, {}), **entry}
            plan["fullscreens"] = [by_id[fid] for fid in order]

    # Segment-level overrides (including promoting a segment to a full-screen card)
    seg_overrides = notes.get("segments") or {}
    for seg_id, ov in seg_overrides.items():
        for seg in plan["segments"]:
            if seg["id"] != seg_id:
                continue
            if "theme" in ov and isinstance(ov["theme"], dict):
                plan["theme"].update(ov["theme"])
            req_type = ov.get("type")
            if req_type == "full-screen":
                # Keep spoken audio in A-roll and schedule a matching full-screen card right after it
                already = any(f.get("after") == seg_id for f in plan.get("fullscreens", []))
                if not already:
                    fs_id = f"FS{len(plan.get('fullscreens', [])) + 1:02d}"
                    txt = (ov.get("text") or seg.get("text") or "").upper()
                    kw = ov.get("keyword") or seg.get("keyword")
                    plan.setdefault("fullscreens", []).append({
                        "id": fs_id,
                        "kind": ov.get("fs_kind", "statement"),
                        "after": seg_id,
                        "hold": round(min(3.0, max(1.6, len(txt) / 9)), 2),
                        "text": txt,
                        "sub": ov.get("sub", ""),
                        "keyword": kw,
                        "frames": ["FS-001"],
                    })
                seg.update({k: v for k, v in ov.items() if k not in ("theme", "type", "fs_kind", "sub")})
            else:
                seg.update({k: v for k, v in ov.items() if k != "theme"})
                if req_type == "b-roll" and not seg.get("broll"):
                    kw = seg.get("keyword") or _pick_hook_keyword(seg.get("words", [])) or "FOCUS"
                    seg["broll"] = {"kind": "keyword", "param": kw}
                    seg["keyword"] = kw
                elif req_type in ("a-roll", "a-roll-hook"):
                    seg["broll"] = None
                    seg["caption_caps"] = "upper" if req_type == "a-roll-hook" else "sentence"

    # Drop segments and re-anchor or prune any fullscreens referencing dropped segments
    drop_ids = set(notes.get("drop") or [])
    if drop_ids:
        prev_surviving: dict[str, str | None] = {}
        last_alive: str | None = None
        for seg in plan["segments"]:
            if seg["id"] in drop_ids:
                prev_surviving[seg["id"]] = last_alive
            else:
                last_alive = seg["id"]
        plan["segments"] = [s for s in plan["segments"] if s["id"] not in drop_ids]
        cleaned_fs = []
        for fs in plan.get("fullscreens", []):
            after = fs.get("after")
            if after in drop_ids:
                new_anchor = prev_surviving.get(after)
                if not new_anchor:
                    continue
                fs = {**fs, "after": new_anchor}
            cleaned_fs.append(fs)
        plan["fullscreens"] = cleaned_fs

    # Guarantee segment 0 remains the opening hook
    if plan["segments"]:
        has_hook = any(s["type"] == "a-roll-hook" for s in plan["segments"])
        if not has_hook or plan["segments"][0]["type"] != "a-roll-hook":
            for s in plan["segments"]:
                if s["type"] == "a-roll-hook":
                    s["type"] = "a-roll"
                    s["caption_caps"] = "sentence"
            plan["segments"][0]["type"] = "a-roll-hook"
            plan["segments"][0]["caption_caps"] = "upper"

    for c in notes.get("comments") or []:
        plan.setdefault("review_comments", []).append(c)
    if notes.get("drawings"):
        plan["review_drawings"] = notes["drawings"]

    plan["notes"] = (plan.get("notes") or "") + f" | notes applied: {len(notes.get('comments') or [])} comments"
    return plan


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", nargs="?", default=None, help="transcript.json (auto) or plan.json (apply-notes)")
    ap.add_argument("--auto", action="store_true", help="build plan automatically from the rule book")
    ap.add_argument("--target", type=float, default=TARGET_DUR, help="target duration seconds")
    ap.add_argument("--palette", default=None, help="theme palette override")
    ap.add_argument("--preset", default=None, help="one-click style preset (creator-viral, ai-tech, podcast-editorial, ...)")
    ap.add_argument("--caption-style", default=None, choices=list(VALID_CAPTION_STYLES), help="caption engine style")
    ap.add_argument("--font", default=None, choices=["mono", "grotesk"], help="font stack override")
    ap.add_argument("--reframe", default="auto", choices=["auto", "center"], help="smart speaker reframe or dead-center")
    ap.add_argument("--ambient-bed", action="store_true", help="enable subtle royalty-free ducked ambient background pad")
    ap.add_argument("--bgm", default=None, help="optional background music audio path (auto-ducked under voice)")
    ap.add_argument("--keep-order", action="store_true", help="never pull a stronger hook forward ahead of line 1")
    ap.add_argument("--out", default="work/plan.json")
    ap.add_argument("--source", default=None, help="video path to record in the plan")
    ap.add_argument("--schema", action="store_true", help="print the plan.json schema")
    ap.add_argument("--apply-notes", default=None, metavar="notes.json")
    args = ap.parse_args()

    if args.schema:
        print(SCHEMA_DOC)
        return

    if not args.input:
        print("Nothing to do: pass transcript.json --auto, --schema, or plan.json --apply-notes notes.json.")
        return

    if args.apply_notes:
        plan = read_json(args.input)
        notes = read_json(args.apply_notes)
        plan = apply_notes(plan, notes)
        write_json(args.out, plan, indent=1)
        print(f"notes applied -> {args.out}")
        return

    if not args.auto:
        print("Nothing to do: pass --auto (build from transcript), --schema, or --apply-notes.")
        return

    transcript = read_json(args.input)
    plan = auto_plan(
        transcript,
        args.target,
        args.palette,
        keep_order=args.keep_order,
        preset=args.preset,
        caption_style=args.caption_style,
        font=args.font,
    )
    src_video = args.source or transcript.get("source")
    plan["source"] = src_video
    if args.reframe == "auto" and src_video and Path(src_video).exists():
        try:
            from auto_reframe import detect_subject_offset
            rf = detect_subject_offset(Path(src_video))
            plan["reframe"] = {"offset_x": rf["offset_x"], "offset_y": rf["offset_y"], "mode": rf["method"]}
        except Exception:
            pass
    elif args.reframe == "center":
        plan["reframe"] = {"offset_x": 0.5, "offset_y": 0.5, "mode": "manual"}

    if args.bgm:
        plan["bgm"] = {"path": args.bgm, "level_db": -22, "duck": True}
    elif args.ambient_bed:
        plan["bgm"] = {"path": "procedural-ambient", "level_db": -25, "duck": True}
    if not plan["segments"]:
        raise SystemExit("plan came out empty — check the transcript")
    write_json(args.out, plan, indent=1)

    kept = sum(s["src_end"] - s["src_start"] for s in plan["segments"])
    fs_hold = sum(f["hold"] for f in plan["fullscreens"])
    print(
        f"segments: {len(plan['segments'])}  kept: {kept:.1f}s  "
        f"full-screens: {len(plan['fullscreens'])} (+{fs_hold:.1f}s)"
    )
    print(f"final runtime ≈ {kept + fs_hold:.1f}s")
    hook = plan["segments"][0]
    print(f"hook [{hook['id']}]: {hook['text'][:70]}")
    for f in plan["fullscreens"]:
        print(f"  full-screen {f['kind']:9s} after {f['after']}: {f['text'][:48]}")
    for s in plan["segments"]:
        if s["type"] == "b-roll":
            print(f"  b-roll keyword on {s['id']}: {s['keyword']}")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
