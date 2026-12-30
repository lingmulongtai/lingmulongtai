#!/usr/bin/env python3
"""
Render quiet, editorial portfolio SVG cards for README.md from live GitHub
metadata (data/projects.json + data/contributions.json) and real product
screenshots in assets/previews/*.jpg.

Design principles (unslop):
  - One neutral dark graphite surface (#121418) with 8% white hairlines
  - No rainbow card gradients, no colored glows, no pulsing status pills,
    no colored language stickers, and no 800-weight shouting
  - Real shipped product screenshots carry the color and craft
  - Hierarchy through size and three neutral text roles (weights 400-500)
  - Strict 4px spacing scale, nested border radii, and aligned tabular columns

Standard library only.
"""
import base64
import html
import json
import os
import re
import unicodedata
import urllib.parse

from term import DATA_PATH, ROOT, write_svg

PROJECTS_PATH = os.path.join(ROOT, "data", "projects.json")
PREVIEWS_DIR = os.path.join(ROOT, "assets", "previews")

SANS = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', 'Noto Sans JP', 'Hiragino Sans', sans-serif"
MONO = "'JetBrains Mono', ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"

CARD_BG = "#121418"
FRAME_BG = "#181b20"
HAIRLINE = "rgba(255,255,255,0.08)"
HAIRLINE_HEX = "#ffffff"
HAIRLINE_OP = "0.08"
INNER_RIM_OP = "0.10"

INK = "#ededef"
SECONDARY = "#9ea4b0"
MUTED = "#6b7280"


def esc(text):
    return html.escape(str(text), quote=True)


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def char_units(ch):
    ea = unicodedata.east_asian_width(ch)
    if ea in ("W", "F"):
        return 1.82
    if ch in "ilIj.,:;!'| ":
        return 0.52
    if ch in "mwMW@":
        return 1.35
    if ch.isupper():
        return 1.08
    return 0.90


def text_units(s):
    return sum(char_units(c) for c in s)


def truncate_units(text, max_units):
    text = (text or "").strip()
    if text_units(text) <= max_units:
        return text
    out = []
    acc = 0.0
    limit = max(1.0, max_units - 1.3)
    for ch in text:
        w = char_units(ch)
        if acc + w > limit:
            break
        out.append(ch)
        acc += w
    return "".join(out).rstrip(" ,.;:-/・、。") + "…"


def wrap_units(text, max_units, max_lines=2):
    text = (text or "").strip()
    if not text:
        return []
    is_cjk = sum(1 for c in text if unicodedata.east_asian_width(c) in ("W", "F")) > len(text) * 0.25
    lines = []
    cur = ""
    if is_cjk:
        for ch in text:
            if text_units(cur + ch) > max_units and cur:
                lines.append(cur)
                cur = ch
                if len(lines) == max_lines - 1:
                    break
            else:
                cur += ch
        used = sum(len(ln) for ln in lines)
        rest = text[used:].strip()
        if rest:
            lines.append(truncate_units(rest, max_units))
        return lines[:max_lines]

    words = text.split()
    i = 0
    while i < len(words) and len(lines) < max_lines:
        if len(lines) == max_lines - 1:
            lines.append(truncate_units(" ".join(words[i:]), max_units))
            break
        w = words[i]
        cand = f"{cur} {w}".strip()
        if text_units(cand) <= max_units or not cur:
            cur = cand
            i += 1
        else:
            lines.append(cur)
            cur = ""
    if cur and len(lines) < max_lines:
        lines.append(truncate_units(cur, max_units))
    return lines


def pretty_host(url):
    if not url:
        return ""
    parsed = urllib.parse.urlparse(url)
    host = parsed.netloc
    if host.startswith("www."):
        host = host[4:]
    path = parsed.path.strip("/")
    if host.endswith("github.io") and path:
        return f"{host}/{path.split('/')[0]}"
    return host


def load_preview_data_uri(filename):
    if not filename:
        return ""
    path = os.path.join(PREVIEWS_DIR, filename)
    if not os.path.exists(path):
        return ""
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    mime = "image/png" if filename.lower().endswith(".png") else "image/jpeg"
    return f"data:{mime};base64,{b64}"


def svg_open(w, h, style="", font=SANS):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" font-family="{font}">'
        + (f"<style>{style}</style>" if style else "")
    )


def card_shell(w, h, rx=12):
    return (
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{rx}" '
        f'fill="{CARD_BG}" stroke="{HAIRLINE_HEX}" stroke-opacity="{HAIRLINE_OP}" stroke-width="1"/>'
    )


def icon_arrow_ne(x, y, size=12, color=MUTED):
    s = size / 16.0
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})" fill="none" '
        f'stroke="{color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M4 12L12 4M6 4h6v6"/></g>'
    )


def icon_globe(x, y, size=15, color=SECONDARY):
    s = size / 24.0
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})" fill="none" stroke="{color}" stroke-width="1.6">'
        f'<circle cx="12" cy="12" r="9"/>'
        f'<ellipse cx="12" cy="12" rx="4" ry="9"/>'
        f'<path d="M3.5 9h17M3.5 15h17"/></g>'
    )


def icon_github(x, y, size=15, color=SECONDARY):
    s = size / 24.0
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})">'
        f'<path fill="{color}" d="M12 2C6.48 2 2 6.58 2 12.23c0 4.52 2.87 8.35 6.84 9.7.5.1.68-.22.68-.49 '
        f'0-.24-.01-1.04-.01-1.89-2.78.62-3.37-1.21-3.37-1.21-.45-1.18-1.11-1.49-1.11-1.49-.91-.64.07-.63.07-.63 '
        f'1 .07 1.53 1.05 1.53 1.05.9 1.57 2.35 1.12 2.92.85.09-.66.35-1.12.64-1.38-2.22-.26-4.56-1.14-4.56-5.06 '
        f'0-1.12.39-2.03 1.03-2.75-.1-.26-.45-1.3.1-2.71 0 0 .84-.28 2.75 1.05a9.3 9.3 0 0 1 5 0c1.91-1.33 '
        f'2.75-1.05 2.75-1.05.55 1.41.2 2.45.1 2.71.64.72 1.03 1.63 1.03 2.75 0 3.93-2.34 4.8-4.57 5.05.36.32.68.94.68 1.9 '
        f'0 1.37-.01 2.48-.01 2.82 0 .27.18.6.69.49A10.22 10.22 0 0 0 22 12.23C22 6.58 17.52 2 12 2z"/></g>'
    )


def icon_x(x, y, size=14, color=SECONDARY):
    s = size / 24.0
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})">'
        f'<path fill="{color}" d="M18.24 2.25h3.31l-7.23 8.26 8.5 11.24h-6.66l-5.21-6.82-5.97 6.82H1.68l7.73-8.84L1.25 2.25h6.83l4.71 6.23 5.45-6.23zm-1.16 17.52h1.83L7.08 4.13H5.12l11.96 15.64z"/></g>'
    )


def format_meta(item, include_host=False):
    bits = []
    if include_host and item.get("homepage"):
        bits.append(pretty_host(item["homepage"]))
    lang = item.get("language")
    if lang:
        bits.append(lang)
    stars = int(item.get("stars") or 0)
    if stars > 0:
        bits.append(f"★ {stars:,}")
    return " · ".join(bits)


def render_hero(projects, contrib):
    """Editorial dark-graphite masthead with monochrome halftone dot-matrix wave on the right."""
    w, h = 896, 192
    prof = projects["profile"]
    name = prof.get("display_name") or projects["username"]
    handle = projects["username"]
    blog = prof.get("blog") or "https://my-github-portfolio-ten.vercel.app/"
    host = pretty_host(blog)
    location = prof.get("location") or "Kyoto, Japan"

    total_contribs = contrib.get("total_contributions", 0)
    streak = contrib.get("current_streak", {}).get("length", 0)
    repos_n = prof.get("public_repos", 0)

    style = (
        ".dw{transform-box:fill-box;transform-origin:center;animation:dotwave 4.2s ease-in-out infinite}"
        "@keyframes dotwave{0%,100%{opacity:.26;transform:scale(.84)}50%{opacity:.92;transform:scale(1.08)}}"
        "@media (prefers-reduced-motion:reduce){.dw{animation:none!important;opacity:.72!important;transform:none!important}}"
    )

    parts = [
        svg_open(w, h, style),
        card_shell(w, h, rx=12),
        '<defs><clipPath id="heroclip"><rect x="1" y="1" width="894" height="190" rx="11.5"/></clipPath></defs>',
        '<g clip-path="url(#heroclip)">',
    ]

    # Monochrome silver/white halftone dot-matrix wave on the right (no neon glow wash)
    import math
    cols, rows = 25, 13
    x0, y0 = 540, 12
    sx, sy = 14.4, 14.0
    for r in range(rows):
        for c in range(cols):
            cx = x0 + c * sx
            cy = y0 + r * sy
            nx = c / (cols - 1)
            ny = (r / (rows - 1)) * 2 - 1
            curve = 0.22 * math.sin(nx * 2.5 + ny * 0.95)
            dist = nx - 0.16 + curve * 0.48 - abs(ny) * 0.15
            if dist < 0.07:
                continue
            rad = min(5.0, 0.75 + (dist ** 1.4) * 5.8)
            tone = "#ededef" if nx > 0.74 else ("#a1a6b0" if nx > 0.46 else "#5c6270")
            delay = -((c * 0.15) + (r * 0.10))
            parts.append(
                f'<circle class="dw" cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.2f}" '
                f'fill="{tone}" style="animation-delay:{delay:.2f}s"/>'
            )

    parts.append("</g>")

    # Left editorial typography (no status pill badge, calm 500 weight)
    parts.append(
        f'<text x="30" y="58" fill="{INK}" font-size="34" font-weight="500" letter-spacing="-0.8">{esc(name)}'
        f'<tspan fill="{MUTED}" font-size="13" font-weight="400" font-family="{MONO}" letter-spacing="0" dx="12">@{esc(handle)}</tspan></text>'
    )
    parts.append(
        f'<text x="30" y="92" fill="{SECONDARY}" font-size="14" font-weight="400">'
        f'Engineering student in Kyoto building interactive 3D web scenes,</text>'
    )
    parts.append(
        f'<text x="30" y="114" fill="{SECONDARY}" font-size="14" font-weight="400">'
        f'photography and MIDI software, and native tools across mobile and desktop.</text>'
    )

    # Single quiet tabular metadata & link row
    meta_items = [
        (f"{total_contribs:,}", " contributions"),
        (f"{streak}d", " streak"),
        (f"{repos_n}", " repos"),
    ]
    tspans = []
    for i, (val, lbl) in enumerate(meta_items):
        dx = ' dx="9"' if i > 0 else ""
        if i > 0:
            tspans.append('<tspan fill="#3f4552" dx="9">·</tspan>')
        tspans.append(f'<tspan fill="{INK}" font-weight="500" font-family="{MONO}"{dx}>{esc(val)}</tspan>')
        tspans.append(f'<tspan fill="{MUTED}" font-family="{SANS}">{esc(lbl)}</tspan>')
    tspans.append('<tspan fill="#3f4552" dx="9">·</tspan>')
    tspans.append(f'<tspan fill="{MUTED}" font-family="{MONO}" dx="9">{esc(location)}</tspan>')
    tspans.append('<tspan fill="#3f4552" dx="9">·</tspan>')
    tspans.append(f'<tspan fill="{INK}" font-family="{MONO}" dx="9">{esc(host)} ↗</tspan>')
    parts.append(f'<text x="30" y="156" font-size="12">{"".join(tspans)}</text>')

    parts.append("</svg>")
    return "".join(parts)


def render_image_slot(x, y, w, h, rx, clip_id, data_uri, fallback_title):
    """Render an inset rounded viewport holding a real product screenshot."""
    parts = [
        f'<defs><clipPath id="{clip_id}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/></clipPath></defs>',
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{FRAME_BG}"/>',
    ]
    if data_uri:
        parts.append(
            f'<g clip-path="url(#{clip_id})">'
            f'<image href="{data_uri}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice"/>'
            f'</g>'
        )
    else:
        parts.append(
            f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + 5:.1f}" fill="{MUTED}" '
            f'font-size="13" font-family="{MONO}" text-anchor="middle">{esc(fallback_title)}</text>'
        )
    parts.append(
        f'<rect x="{x + 0.5}" y="{y + 0.5}" width="{w - 1}" height="{h - 1}" rx="{rx}" '
        f'fill="none" stroke="{HAIRLINE_HEX}" stroke-opacity="{INNER_RIM_OP}"/>'
    )
    return "".join(parts)


def render_featured_card(item):
    """Wide panoramic editorial card featuring KUAS Photography Club."""
    w, h = 896, 496
    pad = 10
    img_w, img_h = w - 2 * pad, 412
    title = item.get("display_title") or item["name"]
    summary = item.get("summary") or item.get("description") or ""
    host = pretty_host(item.get("homepage") or "")
    meta = format_meta(item, include_host=False)
    data_uri = load_preview_data_uri(item.get("preview"))

    style = (
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    )
    parts = [
        svg_open(w, h, style),
        card_shell(w, h, rx=12),
        render_image_slot(pad, pad, img_w, img_h, 7, "feat-img", data_uri, title),
        # Editorial caption bar below image
        f'<text x="20" y="450" fill="{INK}" font-size="16" font-weight="500">{esc(title)}</text>',
        f'<text x="20" y="473" fill="{SECONDARY}" font-size="13" font-weight="400">{esc(truncate_units(summary, 78))}</text>',
    ]
    if host:
        parts.append(
            f'<text x="{w - 20}" y="450" fill="{INK}" font-size="12" font-weight="400" '
            f'font-family="{MONO}" text-anchor="end">{esc(host)} ↗</text>'
            f'<text x="{w - 20}" y="472" fill="{MUTED}" font-size="11.5" '
            f'font-family="{MONO}" text-anchor="end">{esc(meta)}</text>'
        )
    else:
        parts.append(
            f'<text x="{w - 20}" y="462" fill="{MUTED}" font-size="12" '
            f'font-family="{MONO}" text-anchor="end">{esc(meta)}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def render_grid_card(item):
    """2-column visual project card with real product screenshot and quiet caption."""
    w, h = 440, 316
    pad = 10
    img_w, img_h = w - 2 * pad, 224
    title = item.get("display_title") or item["name"]
    summary = item.get("summary") or item.get("description") or ""
    slug = slugify(item["name"])
    data_uri = load_preview_data_uri(item.get("preview"))

    meta = format_meta(item, include_host=False)
    if item.get("homepage"):
        meta = f"{meta} ↗" if meta else "Live ↗"

    style = (
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    )
    parts = [
        svg_open(w, h, style),
        card_shell(w, h, rx=12),
        render_image_slot(pad, pad, img_w, img_h, 7, f"clip-{slug}", data_uri, title),
        f'<text x="16" y="258" fill="{INK}" font-size="15" font-weight="500">{esc(truncate_units(title, 26))}</text>',
        f'<text x="{w - 16}" y="258" fill="{MUTED}" font-size="11.5" font-family="{MONO}" text-anchor="end">{esc(meta)}</text>',
    ]
    lines = wrap_units(summary, 52, max_lines=2)
    for i, ln in enumerate(lines):
        parts.append(
            f'<text x="16" y="{280 + i * 18}" fill="{SECONDARY}" font-size="12.5" font-weight="400">{esc(ln)}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def render_more_row(item):
    """Aligned Swiss-grid archive row: Title | Summary | Language · Stars ↗."""
    w, h = 896, 48
    name = item["name"]
    summary = item.get("summary") or item.get("description") or ""
    meta = format_meta(item, include_host=False)
    parts = [
        svg_open(w, h),
        card_shell(w, h, rx=8),
        f'<text x="18" y="29" fill="{INK}" font-size="13.5" font-weight="500">{esc(truncate_units(name, 22))}</text>',
        f'<text x="212" y="29" fill="{SECONDARY}" font-size="12.5" font-weight="400">{esc(truncate_units(summary, 66))}</text>',
        f'<text x="{w - 34}" y="29" fill="{MUTED}" font-size="11.5" font-family="{MONO}" text-anchor="end">{esc(meta)}</text>',
        icon_arrow_ne(w - 26, 18, size=12, color=MUTED),
        "</svg>",
    ]
    return "".join(parts)


def render_link_button(kind, label):
    """Quiet 3-column contact/link button (292x44)."""
    w, h = 292, 44
    parts = [svg_open(w, h), card_shell(w, h, rx=8)]
    if kind == "portfolio":
        parts.append(icon_globe(18, 14.5, size=15, color=SECONDARY))
    elif kind == "github":
        parts.append(icon_github(18, 14.5, size=15, color=SECONDARY))
    else:
        parts.append(icon_x(18, 15, size=14, color=SECONDARY))
    parts.append(
        f'<text x="42" y="27" fill="{INK}" font-size="13" font-weight="500">{esc(label)}</text>'
        + icon_arrow_ne(w - 28, 16, size=12, color=MUTED)
        + "</svg>"
    )
    return "".join(parts)


def render_all(projects, contrib):
    written = []
    write_svg("hero.svg", render_hero(projects, contrib))
    written.append("hero.svg")

    write_svg("project-featured.svg", render_featured_card(projects["featured"]))
    written.append("project-featured.svg")

    for card in projects["cards"]:
        slug = slugify(card["name"])
        out_name = f"project-{slug}.svg"
        write_svg(out_name, render_grid_card(card))
        written.append(out_name)

    for item in projects["more"]:
        slug = slugify(item["name"])
        out_name = f"more-{slug}.svg"
        write_svg(out_name, render_more_row(item))
        written.append(out_name)

    write_svg("link-portfolio.svg", render_link_button("portfolio", "Portfolio"))
    write_svg("social-github.svg", render_link_button("github", "GitHub"))
    write_svg("social-x.svg", render_link_button("x", "X · @lingmu_dev"))
    written.extend(["link-portfolio.svg", "social-github.svg", "social-x.svg"])
    return written


def main():
    with open(PROJECTS_PATH, encoding="utf-8") as f:
        projects = json.load(f)
    with open(DATA_PATH, encoding="utf-8") as f:
        contrib = json.load(f)
    render_all(projects, contrib)


if __name__ == "__main__":
    main()
