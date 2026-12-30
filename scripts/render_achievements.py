#!/usr/bin/env python3
"""
Render the achievements panel in the restrained dark graphite style:
flat monochrome/mineral tokens, sentence-case labels, no blurred neon glows,
and no laser shine sweeps.

Reads data/achievements.json (fetch_achievements.py) and data/contributions.json.

    python scripts/render_achievements.py
"""
import datetime
import html
import json
import math
import os

from term import CYAN, FONT, INK, ROOT, TITLEBAR_H, load_data, svg_open, window, write_svg

W = 896
PAD = 22
GAP = 12
COLS = 4
CARD_W = (W - 2 * PAD - (COLS - 1) * GAP) / COLS
CARD_H = 116
LABEL_H = 24
MEDAL_R = 17
TEXT_CHARS = 26

SECONDARY = "#9ea4b0"
LABEL = "#6b7280"
TILE_BG = "#16191f"

# Restrained mineral accents (sentence case, no neon glow)
TIER_STYLE = {
    1: ("Unlocked", "#93c5fd"),
    2: ("Bronze · x2", "#cfa07a"),
    3: ("Silver · x3", "#cbd5e1"),
    4: ("Gold · x4", "#dec078"),
}
LOCKED = "#525866"

ICONS = {
    "fin": '<path d="M4 17C8 15 11 10 12.5 3C15 8 18.5 13 21 17Z"/>'
           '<path d="M2 20.5q2.5-2 5 0t5 0t5 0t5 0" fill="none" stroke="currentColor" stroke-width="1.6"/>',
    "star": '<polygon points="12,2 14.9,8.6 22,9.3 16.6,14 18.2,21 12,17.3 5.8,21 7.4,14 2,9.3 9.1,8.6"/>',
    "pair": '<circle cx="8.5" cy="8" r="3.2"/><circle cx="15.5" cy="8" r="3.2"/>'
            '<path d="M2.5 20c0-4 2.7-6.5 6-6.5s6 2.5 6 6.5z"/><path d="M9.5 20c0-4 2.7-6.5 6-6.5s6 2.5 6 6.5z"/>',
    "galaxy": '<ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(-30 12 12)" fill="none" '
              'stroke="currentColor" stroke-width="1.6"/><circle cx="12" cy="12" r="3"/><circle cx="19.3" cy="6.6" r="1.4"/>',
    "bolt": '<polygon points="13,2 4,14 11,14 10,22 20,9.5 13,9.5"/>',
    "rocket": '<path d="M12 2c3.5 2.5 5 6.5 5 10.5l-2 3.5H9l-2-3.5C7 8.5 8.5 4.5 12 2z"/>'
              '<polygon points="9.5,17 12,22 14.5,17"/><polygon points="7,12.5 4,17.5 7.8,16"/>'
              '<polygon points="17,12.5 20,17.5 16.2,16"/>',
    "heart": '<path d="M12 21l-1.4-1.3C5.4 15 2 11.9 2 8.2 2 5.1 4.4 2.8 7.5 2.8c1.7 0 3.4.8 4.5 2.1 '
             '1.1-1.3 2.8-2.1 4.5-2.1 3.1 0 5.5 2.3 5.5 5.4 0 3.7-3.4 6.8-8.6 11.5z"/>',
    "burst": "<polygon points=\"{}\"/>".format(" ".join(
        f"{12 + (10.2 if i % 2 == 0 else 4.8) * math.cos(math.pi * i / 8 - math.pi / 2):.2f},"
        f"{12 + (10.2 if i % 2 == 0 else 4.8) * math.sin(math.pi * i / 8 - math.pi / 2):.2f}"
        for i in range(16))),
    "flame": '<path d="M12 2.5c.8 3.6 5.5 5.6 5.5 11a5.5 5.5 0 0 1-11 0c0-2.8 1.6-4.6 2.8-5.6 0 1.8.8 3 2 3.2-.6-3.2.2-6 .7-8.6z"/>',
    "bars": '<rect x="3" y="13" width="4.5" height="8" rx="1"/><rect x="9.75" y="8" width="4.5" height="13" rx="1"/>'
            '<rect x="16.5" y="3" width="4.5" height="18" rx="1"/>',
    "calendar": '<rect x="3" y="4.5" width="18" height="16.5" rx="2" fill="none" stroke="currentColor" stroke-width="1.6"/>'
                '<rect x="3" y="4.5" width="18" height="4.5" rx="1.5"/>'
                + "".join(f'<rect x="{x}" y="{y}" width="3" height="3" rx=".6"/>' for y in (11.5, 15.5) for x in (6, 10.5, 15)),
    "unknown": '<text x="12" y="17.5" font-size="14" font-weight="500" text-anchor="middle">?</text>',
}

GITHUB = {
    "pull-shark": ("Pull Shark", "fin", "merged PRs", None),
    "starstruck": ("Starstruck", "star", "★", None),
    "pair-extraordinaire": ("Pair Extraordinaire", "pair", "co-authored PRs", None),
    "galaxy-brain": ("Galaxy Brain", "galaxy", "accepted answers", None),
    "quickdraw": ("Quickdraw", "bolt", None, "close an issue in < 5 min"),
    "yolo": ("YOLO", "rocket", None, "merge a PR without review"),
    "public-sponsor": ("Public Sponsor", "heart", None, "sponsor someone on GitHub"),
}
TIERS = {
    "pull-shark": [2, 16, 128, 1024],
    "starstruck": [16, 128, 512, 4096],
    "pair-extraordinaire": [1, 10, 24, 48],
    "galaxy-brain": [2, 8, 16, 32],
}


def tier_of(value, tiers):
    return sum(1 for t in tiers if value >= t)


def progress(tier, value, tiers, unit):
    if not tiers:
        return (1.0, "unlocked") if tier else (0.0, None)
    if tier >= len(tiers):
        shown = f"{value:,}" if value is not None else f"{tiers[-1]:,}+"
        return 1.0, f"{shown} {unit} · max"
    nxt = tiers[tier]
    if value is None:
        if not tier:
            return 0.0, f"? / {nxt:,} {unit}"
        floor = tiers[tier - 1]
        return floor / nxt, f"{floor:,}+ / {nxt:,} {unit}"
    return min(1.0, value / nxt), f"{value:,} / {nxt:,} {unit}"


def clip(text):
    return text if len(text) <= TEXT_CHARS else text[:TEXT_CHARS - 1] + "…"


contrib = load_data()
with open(os.path.join(ROOT, "data", "achievements.json"), encoding="utf-8") as f:
    ach = json.load(f)

available = ach.get("available", True)
github_cards = []
for slug, state in (ach["badges"].items() if available else []):
    name, icon, unit, hint = GITHUB.get(slug, (slug.replace("-", " ").title(), "unknown", None, None))
    tiers = TIERS.get(slug, [])
    value, tier = state.get("value"), state.get("tier", 0)
    if value is not None and tiers and tier and value < tiers[min(tier, len(tiers)) - 1]:
        value = None
    if slug == "starstruck" and state.get("repo"):
        unit = f"★ {state['repo']}"
    ratio, text = progress(tier, value, tiers, unit)
    if not tier:
        ratio, text = 0.0, "not shown publicly"
    github_cards.append({"name": name, "icon": icon, "tier": min(tier, 4), "ratio": ratio,
                         "text": text or hint or "", "group": "github", "max_tier": len(tiers) or 1})
for slug, (name, icon, unit, hint) in GITHUB.items():
    if available and slug not in ach["badges"]:
        github_cards.append({"name": name, "icon": icon, "tier": 0, "ratio": 0.0,
                             "text": "not shown publicly", "group": "github",
                             "max_tier": len(TIERS.get(slug, [])) or 1})
github_cards.sort(key=lambda c: (c["tier"] == 0, -c["tier"], -c["ratio"], c["name"]))
earned_github = [c for c in github_cards if c["tier"]]
unshown_github = [c for c in github_cards if not c["tier"]]

local_defs = [
    ("Big Bang", "burst", contrib["best_day"]["count"], [50, 200, 500, 1000], "in one day"),
    ("Streak Runner", "flame", contrib["longest_streak"]["length"], [7, 14, 30, 100], "day streak"),
    ("Year in Code", "bars", contrib["total_contributions"], [500, 1000, 2500, 5000], "contribs"),
    ("Daily Driver", "calendar", contrib["active_days"], [50, 100, 200, 300], "active days"),
]
local_cards = []
for name, icon, value, tiers, unit in local_defs:
    tier = tier_of(value, tiers)
    ratio, text = progress(tier, value, tiers, unit)
    local_cards.append({"name": name, "icon": icon, "tier": tier, "ratio": ratio, "text": text,
                        "group": "local", "max_tier": len(tiers), "value": value, "tiers": tiers, "unit": unit})

candidates = [c for c in earned_github + local_cards if 0 < c["ratio"] < 1]
closest = max(candidates, key=lambda c: c["ratio"], default=None)
gh_unlocked = len(earned_github)
local_unlocked = sum(1 for c in local_cards if c["tier"])

SUMMARY_H = 52 if (available and unshown_github) else 36
gh_rows = math.ceil(len(earned_github) / COLS) if available else 0
local_rows = math.ceil(len(local_cards) / COLS)
top = TITLEBAR_H + 14
gh_top = top + LABEL_H
if available:
    summary_y = gh_top + (gh_rows * (CARD_H + GAP) if gh_rows else 0)
    local_label = summary_y + SUMMARY_H + 14
else:
    summary_y = gh_top
    local_label = gh_top + 48
local_top = local_label + LABEL_H
H = local_top + local_rows * (CARD_H + GAP) - GAP + 20


def slot_xy(i, y0):
    return PAD + (i % COLS) * (CARD_W + GAP), y0 + (i // COLS) * (CARD_H + GAP)


style = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
earned_at = ach.get("earned_at", ach.get("generated_at"))
updated = datetime.date.fromisoformat(earned_at[:10]) if available and earned_at else None
status = f"updated {updated:%b} {updated.day}" if updated else "GitHub data unavailable"
parts = [
    svg_open(W, H, style),
    window(W, H, "Milestones", right=status),
]


def medal(cx, cy, card):
    k = card["tier"]
    icon = ICONS[card["icon"]]
    s = 0.88
    place = f'transform="translate({cx - 12 * s:.1f} {cy - 12 * s:.1f}) scale({s})"'
    if k:
        accent = TIER_STYLE[k][1]
        return (
            f'<circle cx="{cx:.1f}" cy="{cy}" r="{MEDAL_R}" fill="{accent}" fill-opacity="0.12" '
            f'stroke="{accent}" stroke-opacity="0.45" stroke-width="1"/>'
            f'<g {place} fill="{accent}" color="{accent}">{icon}</g>'
        )
    return (
        f'<circle cx="{cx:.1f}" cy="{cy}" r="{MEDAL_R}" fill="none" stroke="#ffffff" stroke-opacity="0.10" stroke-dasharray="2 3"/>'
        f'<g {place} fill="{LOCKED}" color="{LOCKED}">{icon}</g>'
    )


def card_svg(x, y, card):
    k = card["tier"]
    label, color = (TIER_STYLE[k][0], TIER_STYLE[k][1]) if k else (
        "Not shown" if card["group"] == "github" else "Locked", LABEL)
    if k and card["max_tier"] == 1:
        label = "Unlocked"
    bar_w = CARD_W - 28
    out = [
        '<g>',
        f'<rect x="{x:.1f}" y="{y}" width="{CARD_W:.1f}" height="{CARD_H}" rx="8" '
        f'fill="{TILE_BG}" stroke="#ffffff" stroke-opacity="0.07"/>',
        medal(x + 30, y + 31, card),
        f'<text x="{x + 56:.1f}" y="{y + 28}" fill="{INK if k else SECONDARY}" font-size="13" font-weight="500">{html.escape(card["name"])}</text>',
        f'<text x="{x + 56:.1f}" y="{y + 44}" fill="{color}" font-size="11" font-family="{FONT}">{label}</text>',
        f'<rect x="{x + 14:.1f}" y="{y + 70}" width="{bar_w:.1f}" height="3" rx="1.5" fill="#232833"/>',
    ]
    if card["ratio"] > 0:
        out.append(
            f'<rect x="{x + 14:.1f}" y="{y + 70}" width="{max(4, bar_w * card["ratio"]):.1f}" '
            f'height="3" rx="1.5" fill="{color}" opacity="{0.9 if k else 0.5}"/>'
        )
    out.append(
        f'<text x="{x + 14:.1f}" y="{y + 96}" fill="{LABEL}" font-size="11" font-family="{FONT}">'
        f'{html.escape(clip(card["text"]))}</text></g>'
    )
    return "".join(out)


def summary_bar_svg(y):
    bar_w = W - 2 * PAD
    out = [
        f'<rect x="{PAD}" y="{y}" width="{bar_w}" height="{SUMMARY_H}" rx="8" '
        f'fill="{TILE_BG}" stroke="#ffffff" stroke-opacity="0.06"/>',
        f'<text x="{PAD + 14}" y="{y + 22}" fill="{LABEL}" font-size="11.5" font-family="{FONT}">'
        f'<tspan fill="{INK}" font-weight="500">{gh_unlocked}/{len(github_cards)}</tspan> public  ·  '
        f'<tspan fill="{INK}" font-weight="500">{local_unlocked}/{len(local_cards)}</tspan> local</text>',
    ]
    if closest:
        nxt = TIER_STYLE.get(closest["tier"] + 1, ("",))[0].split(" ")[-1] if closest["tier"] else "unlock"
        nxt_label = f'{closest["name"]} {nxt} ({closest["text"]})'
        out.append(
            f'<text x="{W - PAD - 14}" y="{y + 22}" fill="{LABEL}" font-size="11" text-anchor="end">'
            f'Next: <tspan fill="{SECONDARY}">{html.escape(nxt_label)}</tspan></text>'
        )
    if unshown_github:
        names = " · ".join(c["name"] for c in unshown_github)
        out.append(
            f'<text x="{PAD + 14}" y="{y + 40}" fill="{LABEL}" font-size="11">'
            f'not shown publicly: {html.escape(names)}</text>'
        )
    return "".join(out)


parts.append(f'<text x="{PAD}" y="{top + 14}" fill="{LABEL}" font-size="11.5">Public GitHub badges</text>')
for i, card in enumerate(earned_github):
    x, y = slot_xy(i, gh_top)
    parts.append(card_svg(x, y, card))
if available:
    parts.append(summary_bar_svg(summary_y))
else:
    parts.append(f'<text x="{PAD}" y="{gh_top + 28}" fill="{LABEL}" font-size="13">'
                 'GitHub achievements unavailable; retrying on the next update.</text>')

parts.append(f'<text x="{PAD}" y="{local_label + 14}" fill="{LABEL}" font-size="11.5">Contribution milestones</text>')
for j, card in enumerate(local_cards):
    x, y = slot_xy(j, local_top)
    parts.append(card_svg(x, y, card))

parts.append("</svg>")
write_svg("achievements.svg", "".join(parts))
