#!/usr/bin/env python3
"""
Render the activity stats card from data/contributions.json in a restrained,
editorial Swiss layout: hairline-divided tabular figures above a neutral-ramp
12-month bar chart with a single accent on the current/peak month.

    python scripts/render_stats.py
"""
import datetime
import html

from term import CYAN, FONT, INK, TITLEBAR_H, load_data, svg_open, window, write_svg

W, H = 896, 404
PAD = 22
COLS, ROWS = 3, 2
CELL_W = (W - 2 * PAD) / COLS
CELL_H = 88
TILES_TOP = TITLEBAR_H + 8
CHART_TOP = TILES_TOP + ROWS * CELL_H + 14

LABEL = "#6b7280"
SECONDARY = "#9ea4b0"
BAR_NEUTRAL = "#262c38"
BAR_PEAK = "#496180"


def short(d):
    d = datetime.date.fromisoformat(d)
    return f"{d:%b} {d.day}"


def span(s):
    return f'{short(s["start"])} – {short(s["end"])}' if s["length"] else "next commit starts one"


def compact(n):
    return f"{n / 1000:.1f}k".replace(".0k", "k") if n >= 1000 else str(n)


def render(data):
    cur, lng, best, wd = data["current_streak"], data["longest_streak"], data["best_day"], data["busiest_weekday"]
    n_days = len(data["days"])
    updated = "updated " + short(data["generated_at"][:10])
    last_day = datetime.date.fromisoformat(data["days"][-1]["date"])
    latest_is_partial = (last_day + datetime.timedelta(days=1)).month == last_day.month

    tiles = [
        ("Contributions", f'{data["total_contributions"]:,}', "", "in the last year", INK),
        ("Best day", f'{best["count"]:,}', "", short(best["date"]), INK),
        ("Longest streak", f'{lng["length"]:,}', " days", span(lng), INK),
        ("Current streak", f'{cur["length"]:,}', " days", span(cur), INK),
        ("Active days", f'{data["active_days"]:,}', f" / {n_days}", f'{data["active_days"] / n_days:.0%} of the year', INK),
        ("Busiest weekday", wd["name"], "", f'avg {wd["avg"]:g} / day', INK),
    ]

    style = (
        ".static-num{display:inline}"
        "@media (prefers-reduced-motion:reduce){.b{animation:none!important;opacity:1!important}}"
    )
    parts = [
        svg_open(W, H, style),
        window(W, H, "Activity overview", right=updated),
    ]

    # Hairline dividers instead of nested dark boxes inside a card
    parts.append(
        f'<line x1="{PAD}" y1="{TILES_TOP + CELL_H}" x2="{W - PAD}" y2="{TILES_TOP + CELL_H}" '
        f'stroke="#ffffff" stroke-opacity="0.06"/>'
    )
    for c in (1, 2):
        vx = PAD + c * CELL_W
        parts.append(
            f'<line x1="{vx:.1f}" y1="{TILES_TOP + 8}" x2="{vx:.1f}" y2="{TILES_TOP + ROWS * CELL_H - 8}" '
            f'stroke="#ffffff" stroke-opacity="0.06"/>'
        )

    for i, (label, value, suffix, caption, color) in enumerate(tiles):
        x = PAD + (i % COLS) * CELL_W + (0 if i % COLS == 0 else 20)
        y = TILES_TOP + (i // COLS) * CELL_H
        parts.append(f'<text x="{x:.1f}" y="{y + 24}" fill="{LABEL}" font-size="12" font-weight="400">{html.escape(label)}</text>')
        parts.append(
            f'<text class="static-num" x="{x:.1f}" y="{y + 58}" opacity="1" font-size="30" font-weight="500" '
            f'fill="{color}" font-family="{FONT}" letter-spacing="-0.6">'
            f'{html.escape(value)}<tspan font-size="13" font-weight="400" fill="{LABEL}" letter-spacing="0">{html.escape(suffix)}</tspan></text>'
        )
        parts.append(f'<text x="{x:.1f}" y="{y + 76}" fill="{LABEL}" font-size="11.5">{html.escape(caption)}</text>')

    # 12-month bar chart on quiet neutral ramp, with accent only on the active/current month
    monthly = data["monthly"][-12:]
    cx, cw, ch = PAD, W - 2 * PAD, H - 18 - CHART_TOP
    parts.append(
        f'<line x1="{PAD}" y1="{CHART_TOP}" x2="{W - PAD}" y2="{CHART_TOP}" stroke="#ffffff" stroke-opacity="0.06"/>'
        f'<text x="{cx}" y="{CHART_TOP + 24}" fill="{LABEL}" font-size="12" font-weight="400">contributions / month (12m)</text>'
    )
    if latest_is_partial:
        parts.append(
            f'<text x="{cx + cw}" y="{CHART_TOP + 24}" fill="{LABEL}" font-size="11" '
            f'text-anchor="end">dashed = in progress</text>'
        )

    plot_top, plot_bot = CHART_TOP + 48, CHART_TOP + ch - 22
    plot_l, plot_r = cx + 8, cx + cw - 8
    slot = (plot_r - plot_l) / len(monthly)
    bar_w = slot * 0.54
    peak = max(m["total"] for m in monthly) or 1
    for i, m in enumerate(monthly):
        bh = max(3, (plot_bot - plot_top) * m["total"] / peak)
        bx = plot_l + i * slot + (slot - bar_w) / 2
        mid = bx + bar_w / 2
        is_partial = latest_is_partial and i == len(monthly) - 1
        if is_partial:
            fill = CYAN
            extra = f' fill-opacity="0.28" stroke="{CYAN}" stroke-width="1.2" stroke-dasharray="3 3"'
        elif m["total"] == peak:
            fill = BAR_PEAK
            extra = ""
        else:
            fill = BAR_NEUTRAL
            extra = ""
        parts.append(
            f'<rect class="b" x="{bx:.1f}" y="{plot_bot - bh:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="3" '
            f'fill="{fill}"{extra}/>'
        )
        parts.append(
            f'<text x="{mid:.1f}" y="{plot_bot - bh - 6:.1f}" fill="{SECONDARY if m["total"] == peak or is_partial else LABEL}" '
            f'font-size="10.5" font-family="{FONT}" text-anchor="middle">{compact(m["total"])}</text>'
        )
        month = datetime.date.fromisoformat(m["month"] + "-01").strftime("%b")
        parts.append(
            f'<text x="{mid:.1f}" y="{plot_bot + 17}" fill="{INK if is_partial else LABEL}" '
            f'font-size="11" text-anchor="middle">{month}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


if __name__ == "__main__":
    write_svg("stats.svg", render(load_data()))
