#!/usr/bin/env python3
"""social_pack.py — Retention Scorecard + publish-ready multi-platform copy pack.

Evaluates a finished plan.json on 6 short-form retention telemetry metrics (0-100)
and generates ready-to-paste titles, cover text, descriptions, hashtags, and
pinned comments for TikTok, Instagram Reels, YouTube Shorts, and LinkedIn.

  python social_pack.py work/plan.json --out-dir output --stem short
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import compute_timeline, read_json, write_json  # noqa: E402

STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "from", "your", "have", "just",
    "into", "what", "when", "where", "which", "about", "there", "their", "they",
    "them", "then", "than", "only", "also", "very", "most", "more", "some", "here",
    "could", "would", "should", "every", "everyone", "thinks", "last", "month",
}
NUM_TOKEN_RE = re.compile(r"\$?\d[\d,.]*%?")


def extract_topic_tags(plan: dict[str, Any], limit: int = 5) -> list[str]:
    words: list[str] = []
    for seg in plan.get("segments", []):
        if seg.get("keyword"):
            words.append(str(seg["keyword"]))
        for w in seg.get("words", []):
            words.append(str(w["w"]))
    freq: dict[str, int] = {}
    for raw in words:
        clean = re.sub(r"[^a-zA-Z0-9]", "", raw).lower()
        if len(clean) >= 4 and not clean.isdigit() and clean not in STOPWORDS:
            freq[clean] = freq.get(clean, 0) + 1
    ranked = sorted(freq.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))
    tags = [k for k, _ in ranked[:limit]]
    return tags or ["shorts", "creator", "storytelling"]


def score_retention(plan: dict[str, Any]) -> dict[str, Any]:
    segments = plan.get("segments", [])
    fullscreens = plan.get("fullscreens", [])
    _, scenes, final_dur = compute_timeline(plan)
    if not segments:
        return {"score": 0, "grade": "F", "breakdown": [], "runtime": 0.0}

    hook = segments[0]
    hook_dur = hook["src_end"] - hook["src_start"]
    hook_words = len(hook.get("words", []))

    breakdown: list[dict[str, Any]] = []

    # 1. Hook speed & brevity (22 pts)
    if hook_words <= 12 and hook_dur <= 3.6:
        pts_hook, note_hook = 22, f"Tight {hook_words}-word opening hook ({hook_dur:.1f}s)"
    elif hook_words <= 16 and hook_dur <= 4.8:
        pts_hook, note_hook = 16, f"Solid hook ({hook_words} words, {hook_dur:.1f}s)"
    else:
        pts_hook, note_hook = 9, f"Long opening hook ({hook_words} words, {hook_dur:.1f}s — aim <=12 words)"
    breakdown.append({"metric": "Hook Velocity", "points": pts_hook, "max": 22, "note": note_hook})

    # 2. Retention duration window (20 pts)
    if 24.0 <= final_dur <= 45.0:
        pts_dur, note_dur = 20, f"Sweet-spot runtime ({final_dur:.1f}s in 24-45s peak completion band)"
    elif 18.0 <= final_dur <= 56.0:
        pts_dur, note_dur = 16, f"Healthy short runtime ({final_dur:.1f}s)"
    else:
        pts_dur, note_dur = 10, f"Runtime {final_dur:.1f}s sits outside the 25-55s sweet spot"
    breakdown.append({"metric": "Runtime Window", "points": pts_dur, "max": 20, "note": note_dur})

    # 3. Visual momentum / event cadence (20 pts)
    punches = sum(1 for s in segments if s.get("zoom_punch"))
    brolls = sum(1 for s in segments if s.get("type") == "b-roll")
    visual_events = len(segments) + len(scenes) + punches
    sec_per_event = final_dur / max(1, visual_events)
    if sec_per_event <= 3.6:
        pts_cad, note_cad = 20, f"High visual momentum (1 visual change every {sec_per_event:.1f}s)"
    elif sec_per_event <= 5.0:
        pts_cad, note_cad = 15, f"Balanced cadence (1 visual change every {sec_per_event:.1f}s)"
    else:
        pts_cad, note_cad = 9, f"Static stretches ({sec_per_event:.1f}s/event — add B-roll or punch-ins)"
    breakdown.append({"metric": "Visual Momentum", "points": pts_cad, "max": 20, "note": note_cad})

    # 4. Pattern interrupt full-screen pivot (16 pts)
    if len(fullscreens) >= 1:
        pts_fs, note_fs = 16, f"{len(fullscreens)} full-screen typographic pivot(s) scheduled"
    else:
        pts_fs, note_fs = 7, "No full-screen pivot card — consider promoting a stat or thesis flip"
    breakdown.append({"metric": "Pattern Interrupts", "points": pts_fs, "max": 16, "note": note_fs})

    # 5. Concrete specificity / numbers (12 pts)
    full_text = " ".join(s.get("text", "") for s in segments)
    nums = NUM_TOKEN_RE.findall(full_text)
    if nums:
        pts_num, note_num = 12, f"Concrete proof/numbers present ({', '.join(nums[:3])})"
    else:
        pts_num, note_num = 8, "Pure narrative (no numeric anchors detected)"
    breakdown.append({"metric": "Concrete Specificity", "points": pts_num, "max": 12, "note": note_num})

    # 6. Second-half attention recovery (10 pts)
    if brolls >= 1 or punches >= 1:
        pts_b, note_b = 10, f"Second-half variety active ({brolls} B-roll, {punches} camera punch-in)"
    else:
        pts_b, note_b = 5, "No B-roll or camera punch-ins in second half"
    breakdown.append({"metric": "Mid-Video Recovery", "points": pts_b, "max": 10, "note": note_b})

    total = sum(b["points"] for b in breakdown)
    grade = "A+" if total >= 92 else ("A" if total >= 85 else ("B+" if total >= 76 else "B"))
    return {
        "score": total,
        "grade": grade,
        "runtime": round(final_dur, 1),
        "visual_events": visual_events,
        "sec_per_event": round(sec_per_event, 2),
        "breakdown": breakdown,
    }


def generate_social_pack(plan: dict[str, Any]) -> dict[str, Any]:
    segments = plan.get("segments", [])
    fullscreens = plan.get("fullscreens", [])
    scorecard = score_retention(plan)
    tags = extract_topic_tags(plan)

    hook_text = segments[0]["text"].strip().rstrip(".") if segments else "The rule nobody talks about"
    closing_text = segments[-1]["text"].strip() if len(segments) > 1 else hook_text
    stat_card = next((f for f in fullscreens if f.get("kind") == "stat"), None)
    stat_highlight = f"{stat_card['text']} ({stat_card.get('sub', '').strip()})" if stat_card else None

    # 3 A/B Hook / Title angles
    title_curiosity = hook_text if len(hook_text) <= 58 else hook_text[:55].rsplit(" ", 1)[0] + "..."
    title_contrarian = f"Stop making this {tags[0]} mistake"
    title_proof = (
        f"How {stat_highlight} changed everything"
        if stat_highlight
        else f"The 1 {tags[0]} rule that actually works"
    )[:62]

    # Cover thumbnail text (3-5 uppercase punchy words)
    hook_words = [w.strip('.,!?";:') for w in hook_text.split() if w.strip('.,!?";:')]
    cover_badge = " ".join(hook_words[:4]).upper() if hook_words else "WATCH THIS"

    # Key takeaways bullets (top 3 body segments)
    takeaways = [s["text"].strip() for s in segments[1:4] if s.get("text", "").strip()]
    if not takeaways:
        takeaways = [hook_text]

    hashtags = " ".join(f"#{t}" for t in tags[:4])

    return {
        "retention_scorecard": scorecard,
        "cover_text": cover_badge,
        "ab_titles": [
            {"angle": "Direct Hook", "title": title_curiosity},
            {"angle": "Proof / Result", "title": title_proof},
            {"angle": "Contrarian Pattern-Interrupt", "title": title_contrarian},
        ],
        "platforms": {
            "youtube_shorts": {
                "title": title_curiosity[:60],
                "description": f"{hook_text}.\n\nKey takeaway: {closing_text}\n\n{hashtags} #shorts",
            },
            "tiktok": {
                "caption": f"{hook_text}. {closing_text} {hashtags}",
            },
            "instagram_reels": {
                "caption": (
                    f"{hook_text}.\n\n"
                    + "\n".join(f"• {t}" for t in takeaways)
                    + f"\n\nSave this before your next {tags[0]} sprint.\n\n{hashtags}"
                ),
            },
            "linkedin": {
                "post": (
                    f"{hook_text}.\n\n"
                    + "\n\n".join(takeaways)
                    + f"\n\n{closing_text}\n\nAgree or disagree? 👇"
                ),
            },
        },
        "pinned_comment_cta": f"Which part hit hardest for you? Drop a comment if you want the full breakdown on {tags[0]}.",
    }


def render_social_markdown(pack: dict[str, Any]) -> str:
    sc = pack["retention_scorecard"]
    lines = [
        f"# Publish Pack & Retention Scorecard — `{sc['score']}/100 ({sc['grade']})`",
        "",
        f"- **Final Runtime**: `{sc['runtime']}s`",
        f"- **Visual Momentum**: `{sc['visual_events']}` visual events (`1` every `{sc['sec_per_event']}s`)",
        f"- **Cover Frame Overlay Text**: **`{pack['cover_text']}`**",
        "",
        "## Retention Telemetry Breakdown",
        "",
        "| Metric | Score | Diagnostic |",
        "|---|---|---|",
    ]
    for b in sc["breakdown"]:
        lines.append(f"| **{b['metric']}** | `{b['points']}/{b['max']}` | {b['note']} |")

    lines.extend([
        "",
        "## A/B Hook & Title Variations",
        "",
    ])
    for idx, t in enumerate(pack["ab_titles"], start=1):
        lines.append(f"{idx}. **{t['angle']}**: `{t['title']}`")

    p = pack["platforms"]
    lines.extend([
        "",
        "## Platform-Ready Copy",
        "",
        "### YouTube Shorts",
        f"**Title:** {p['youtube_shorts']['title']}",
        "",
        "```text",
        p["youtube_shorts"]["description"],
        "```",
        "",
        "### Instagram Reels",
        "```text",
        p["instagram_reels"]["caption"],
        "```",
        "",
        "### TikTok",
        "```text",
        p["tiktok"]["caption"],
        "```",
        "",
        "### LinkedIn Vertical Video",
        "```text",
        p["linkedin"]["post"],
        "```",
        "",
        "## Pinned First-Comment CTA",
        f"> {pack['pinned_comment_cta']}",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("plan", help="path to work/plan.json")
    ap.add_argument("--out-dir", default="output", help="directory to write social pack files")
    ap.add_argument("--stem", default="short", help="output filename prefix (<stem>-social.md / .json)")
    args = ap.parse_args()

    plan = read_json(args.plan)
    pack = generate_social_pack(plan)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    md_path = out_dir / f"{args.stem}-social.md"
    json_path = out_dir / f"{args.stem}-social.json"
    md_path.write_text(render_social_markdown(pack), encoding="utf-8")
    write_json(json_path, pack, indent=2)

    sc = pack["retention_scorecard"]
    print(f"Retention Score: {sc['score']}/100 ({sc['grade']})  |  Cover text: {pack['cover_text']}")
    print(f"wrote {md_path} and {json_path}")


if __name__ == "__main__":
    main()
