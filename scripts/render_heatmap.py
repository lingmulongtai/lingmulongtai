#!/usr/bin/env python3
"""
Render data/contributions.json as a calm, restrained contribution heatmap
inside the dark graphite card chrome. No laser scanlines or flashing strobes.

    python scripts/render_heatmap.py
"""
import datetime

from term import CYAN, FONT, INK, LEVELS, MUTED, TITLEBAR_H, load_data, svg_open, window, write_svg

CELL, GAP = 12, 3.2
STEP = CELL + GAP
LABEL_W = 34
MONTH_H = 22
FOOTER_H = 38

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
MIN_MONTH_GAP = 3


def render(data):
    days = data["days"]
    first = datetime.date.fromisoformat(days[0]["date"])
    week0 = first - datetime.timedelta(days=(first.weekday() + 1) % 7)

    def slot(date_str):
        d = datetime.date.fromisoformat(date_str)
        return (d - week0).days // 7, (d.weekday() + 1) % 7

    n_weeks = slot(days[-1]["date"])[0] + 1
    w = 896
    grid_w = n_weeks * STEP - GAP
    grid_h = 7 * STEP - GAP
    inner_w = LABEL_W + grid_w
    left_offset = (w - inner_w) / 2
    grid_x = left_offset + LABEL_W
    grid_y = TITLEBAR_H + 18 + MONTH_H
    h = round(grid_y + grid_h + FOOTER_H + 14)

    style = (
        ".c{opacity:1}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    )

    updated = datetime.date.fromisoformat(data["generated_at"][:10])
    parts = [svg_open(w, h, style), window(w, h, "Contributions", right=f"updated {updated:%b} {updated.day}")]

    month_marks = []
    for col in range(n_weeks):
        month_days = [week0 + datetime.timedelta(days=col * 7 + r) for r in range(7)]
        firsts = [d for d in month_days if d.day == 1 and d >= first]
        if firsts and col <= n_weeks - 2:
            month_marks.append((col, firsts[0].month))
    if not month_marks or month_marks[0][0] >= MIN_MONTH_GAP:
        first_col_days = [week0 + datetime.timedelta(days=r) for r in range(7)]
        month_marks.insert(0, (0, first_col_days[-1].month))

    last_col = -MIN_MONTH_GAP
    last_month = None
    for col, month in month_marks:
        if month != last_month and col - last_col >= MIN_MONTH_GAP:
            last_month = month
            last_col = col
            parts.append(
                f'<text x="{round(grid_x + col * STEP)}" y="{round(grid_y - 9)}" fill="{MUTED}" font-size="12">'
                f"{MONTHS[month - 1]}</text>"
            )

    for name, row in [("Mon", 1), ("Wed", 3), ("Fri", 5)]:
        parts.append(
            f'<text x="{left_offset:.1f}" y="{grid_y + row * STEP + CELL - 1.5:.1f}" fill="#6b7280" font-size="11">{name}</text>'
        )

    for d in days:
        col, row = slot(d["date"])
        x, y = grid_x + col * STEP, grid_y + row * STEP
        parts.append(
            f'<rect class="c" x="{x:.1f}" y="{y:.1f}" width="{CELL}" height="{CELL}" rx="2.5" '
            f'fill="{LEVELS[d["level"]]}"/>'
        )

    # Quiet hairline indicator on the latest day
    col, row = slot(days[-1]["date"])
    parts.append(
        f'<rect x="{grid_x + col * STEP - 1:.1f}" y="{grid_y + row * STEP - 1:.1f}" '
        f'width="{CELL + 2}" height="{CELL + 2}" rx="3" fill="none" stroke="{CYAN}" stroke-opacity="0.7" stroke-width="1"/>'
    )

    foot_y = grid_y + grid_h + 29
    parts.append(
        f'<text x="{grid_x:.1f}" y="{foot_y:.1f}" fill="{INK}" font-size="13" font-weight="500" font-family="{FONT}">'
        f'{data["total_contributions"]:,}<tspan fill="#6b7280" font-weight="400" font-family="sans-serif"> contributions in the last year</tspan></text>'
    )
    lx = grid_x + grid_w - 36 - (5 * STEP - GAP)
    parts.append(f'<text x="{lx - 8:.1f}" y="{foot_y:.1f}" fill="#6b7280" font-size="11" text-anchor="end">less</text>')
    for i, color in enumerate(LEVELS):
        parts.append(f'<rect x="{lx + i * STEP:.1f}" y="{foot_y - 10:.1f}" width="{CELL}" height="{CELL}" rx="2.5" fill="{color}"/>')
    parts.append(f'<text x="{grid_x + grid_w:.1f}" y="{foot_y:.1f}" fill="#6b7280" font-size="11" text-anchor="end">more</text>')

    parts.append("</svg>")
    return "".join(parts)


if __name__ == "__main__":
    write_svg("contrib-heatmap.svg", render(load_data()))
