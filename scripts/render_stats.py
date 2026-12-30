#!/usr/bin/env python3
"""
Render the full-width activity stats card from data/contributions.json:
six clean tiles (3x2) over a 12-month bar chart, styled to match the
portfolio README cards.

Every figure and bar is immediately visible at t=0s so screenshots, slow
viewers, and prefers-reduced-motion environments never show empty boxes.

    python scripts/render_stats.py
"""
import datetime
import html

from term import (BLUE, CYAN, FONT, INK, MUTED, PANEL, PANEL_EDGE, TITLEBAR_H, VIOLET,
                  load_data, svg_open, window, write_svg)

W, H = 896, 514
PAD = 22
GAP = 14
COLS, ROWS = 3, 2
TILE_W = (W - 2 * PAD - (COLS - 1) * GAP) / COLS
TILE_H = 122
TILES_TOP = TITLEBAR_H + 18
CHART_TOP = TILES_TOP + ROWS * TILE_H + (ROWS - 1) * GAP + 16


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
        ("contributions", f'{data["total_contributions"]:,}', "", "in the last year", CYAN),
        ("best day", f'{best["count"]:,}', "", short(best["date"]), INK),
        ("longest streak", f'{lng["length"]:,}', " days", span(lng), INK),
        ("current streak", f'{cur["length"]:,}', " days", span(cur), INK),
        ("active days", f'{data["active_days"]:,}', f" / {n_days}", f'{data["active_days"] / n_days:.0%} of the year', INK),
        ("busiest weekday", wd["name"], "", f'avg {wd["avg"]:g} / day', VIOLET),
    ]

    style = (
        ".b{transform-box:fill-box;transform-origin:bottom;animation:breathe 4.4s ease-in-out infinite}"
        "@keyframes breathe{0%,100%{opacity:.92}50%{opacity:1}}"
        ".static-num{display:inline}"
        "@media (prefers-reduced-motion:reduce){.b{animation:none!important;opacity:1!important}}"
    )
    parts = [
        svg_open(W, H, style),
        window(W, H, "Activity stats", right=updated),
        '<defs><linearGradient id="peak" x1="0" y1="1" x2="0" y2="0">'
        f'<stop offset="0" stop-color="{BLUE}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient></defs>',
    ]

    for i, (label, value, suffix, caption, color) in enumerate(tiles):
        x = PAD + (i % COLS) * (TILE_W + GAP)
        y = TILES_TOP + (i // COLS) * (TILE_H + GAP)
        parts.append(f'<rect x="{x:.1f}" y="{y}" width="{TILE_W:.1f}" height="{TILE_H}" rx="11" fill="{PANEL}" stroke="{PANEL_EDGE}"/>')
        parts.append(f'<text x="{x + 18:.1f}" y="{y + 28}" fill="{MUTED}" font-size="12" font-weight="600">{html.escape(label)}</text>')
        parts.append(
            f'<text class="static-num" x="{x + 18:.1f}" y="{y + 82}" opacity="1" font-size="52" font-weight="700" '
            f'fill="{color}" font-family="{FONT}" letter-spacing="-1.5">'
            f'{html.escape(value)}<tspan font-size="16" font-weight="400" fill="{MUTED}" letter-spacing="0">{html.escape(suffix)}</tspan></text>'
        )
        parts.append(f'<text x="{x + 18:.1f}" y="{y + 106}" fill="{MUTED}" font-size="11.5">{html.escape(caption)}</text>')

    monthly = data["monthly"][-12:]
    cx, cw, ch = PAD, W - 2 * PAD, H - PAD - CHART_TOP
    parts.append(f'<rect x="{cx}" y="{CHART_TOP}" width="{cw}" height="{ch}" rx="11" fill="{PANEL}" stroke="{PANEL_EDGE}"/>')
    parts.append(f'<text x="{cx + 18}" y="{CHART_TOP + 28}" fill="{MUTED}" font-size="12.5" font-weight="600">contributions / month (12m)</text>')
    if latest_is_partial:
        parts.append(
            f'<text x="{cx + cw - 18}" y="{CHART_TOP + 28}" fill="{MUTED}" font-size="11.5" '
            f'text-anchor="end" opacity="0.85">dashed = in progress</text>'
        )

    plot_top, plot_bot = CHART_TOP + 54, CHART_TOP + ch - 30
    plot_l, plot_r = cx + 22, cx + cw - 22
    slot = (plot_r - plot_l) / len(monthly)
    bar_w = slot * 0.56
    peak = max(m["total"] for m in monthly) or 1
    for i, m in enumerate(monthly):
        bh = max(4, (plot_bot - plot_top) * m["total"] / peak)
        bx = plot_l + i * slot + (slot - bar_w) / 2
        mid = bx + bar_w / 2
        is_partial = latest_is_partial and i == len(monthly) - 1
        fill = "url(#peak)" if m["total"] == peak else BLUE
        extra = f' fill-opacity="0.7" stroke="{CYAN}" stroke-width="1.4" stroke-dasharray="4 3"' if is_partial else ""
        parts.append(
            f'<rect class="b" x="{bx:.1f}" y="{plot_bot - bh:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="4" '
            f'fill="{fill}"{extra} style="animation-delay:{-(i * 0.3):.2f}s"/>'
        )
        parts.append(
            f'<text x="{mid:.1f}" y="{plot_bot - bh - 7:.1f}" fill="{INK if m["total"] == peak else MUTED}" '
            f'font-size="11" font-family="{FONT}" text-anchor="middle">{compact(m["total"])}</text>'
        )
        month = datetime.date.fromisoformat(m["month"] + "-01").strftime("%b")
        parts.append(
            f'<text x="{mid:.1f}" y="{plot_bot + 19}" fill="{INK if is_partial else MUTED}" '
            f'font-size="11" text-anchor="middle">{month}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


if __name__ == "__main__":
    write_svg("stats.svg", render(load_data()))
