#!/usr/bin/env python3
"""
Render the portfolio-style SVG cards for README.md from real GitHub data
(data/projects.json + data/contributions.json):

  - assets/hero.svg              (896x208)  Name, bio, live micro-stats & halftone wave
  - assets/link-banner.svg       (896x68)   Portfolio website CTA banner
  - assets/project-featured.svg  (896x412)  Wide editorial hero card (InstaFrame)
  - assets/project-<slug>.svg    (440x398)  4 animated project cards (waveform/stats/matrix/orbit)
  - assets/more-<slug>.svg       (896x66)   Compact horizontal rows for More projects
  - assets/social-github.svg     (440x52)   GitHub CTA button
  - assets/social-x.svg          (440x52)   X CTA button

Every SVG is self-contained, XML-escaped, immediately readable at t=0s,
uses pure CSS/SMIL animations (compatible with GitHub <img> SVGs), and respects
prefers-reduced-motion. Standard library only.

    python scripts/render_portfolio.py
"""
import datetime
import html
import json
import math
import os
import re
import unicodedata
import urllib.parse

from term import DATA_PATH, ROOT, write_svg

PROJECTS_PATH = os.path.join(ROOT, "data", "projects.json")

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', 'Noto Sans JP', 'Hiragino Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

CARD_BG_TOP = "#171b22"
CARD_BG_BOT = "#12161c"
CARD_BORDER = "#272d38"
INK = "#f3f6fa"
INK_SOFT = "#c9d1d9"
MUTED = "#8b949e"
CYAN = "#38bdf8"
AMBER = "#f59e0b"
AMBER_LIGHT = "#facc15"
PILL_BG = "#0d1117"
PILL_BORDER = "#232a35"

LANG_STYLE = {
    "TypeScript": ("#3178c6", "#ffffff", "TS"),
    "JavaScript": ("#f7df1e", "#111827", "JS"),
    "Rust": ("#de5e2b", "#ffffff", "RS"),
    "Kotlin": ("#7f52ff", "#ffffff", "KT"),
    "Python": ("#3776ab", "#ffffff", "PY"),
    "C#": ("#68217a", "#ffffff", "C#"),
    "C++": ("#00599c", "#ffffff", "C++"),
    "Swift": ("#f05138", "#ffffff", "SW"),
    "HTML": ("#e34c26", "#ffffff", "HT"),
    "CSS": ("#264de4", "#ffffff", "CS"),
    "Shell": ("#22c55e", "#0b1220", "SH"),
}

# Crisp 5x7 uppercase bitmap glyphs for the LED dot-matrix banner.
FONT_5X7 = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", ".#.#.", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["#...#", "#...#", "#...#", "#####", "....#", "....#", "....#"],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "####.", "#...#", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def esc(text):
    return html.escape(str(text), quote=True)


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def char_units(ch):
    ea = unicodedata.east_asian_width(ch)
    if ea in ("W", "F"):
        return 1.85
    if ch in "ilIj.,:;!'| ":
        return 0.55
    if ch in "mwMW@":
        return 1.4
    if ch.isupper():
        return 1.12
    return 0.92


def text_units(s):
    return sum(char_units(c) for c in s)


def truncate_units(text, max_units):
    text = (text or "").strip()
    if text_units(text) <= max_units:
        return text
    out = []
    acc = 0.0
    limit = max(1.0, max_units - 1.4)
    for ch in text:
        w = char_units(ch)
        if acc + w > limit:
            break
        out.append(ch)
        acc += w
    return "".join(out).rstrip(" ,.;:-/・、。") + "…"


def wrap_units(text, max_units, max_lines=2):
    """Wrap English or Japanese text safely by approximate visual width."""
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
            rest = " ".join(words[i:])
            lines.append(truncate_units(rest, max_units))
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


def format_date(iso_str):
    if not iso_str:
        return "Recently"
    d = datetime.date.fromisoformat(iso_str[:10])
    return f"{d:%b} {d.day}, {d.year}"


def pretty_host(url):
    if not url:
        return ""
    host = urllib.parse.urlparse(url).netloc
    return host[4:] if host.startswith("www.") else host


def svg_open(w, h, style="", font=SANS):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" font-family="{font}">'
        + (f"<style>{style}</style>" if style else "")
    )


def card_shell(w, h, gid, rx=14):
    return (
        f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{CARD_BG_TOP}"/>'
        f'<stop offset="1" stop-color="{CARD_BG_BOT}"/>'
        f'</linearGradient></defs>'
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{rx}" '
        f'fill="url(#{gid})" stroke="{CARD_BORDER}" stroke-width="1"/>'
    )


def icon_star(x, y, size=14, color=AMBER_LIGHT):
    s = size / 24.0
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})">'
        f'<path d="M12 2.4l2.92 5.91 6.53.95-4.72 4.6 1.11 6.5L12 17.27l-5.84 3.09 '
        f'1.11-6.5-4.72-4.6 6.53-.95L12 2.4z" fill="{color}"/></g>'
    )


def icon_fork(x, y, size=14, color="#3b82f6"):
    s = size / 24.0
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round">'
        f'<circle cx="6" cy="6" r="2.6"/><circle cx="18" cy="6" r="2.6"/><circle cx="12" cy="18" r="2.6"/>'
        f'<path d="M6 8.6v1.9c0 2 1.8 3.2 6 3.2s6-1.2 6-3.2V8.6M12 13.7v1.7"/></g>'
    )


def icon_arrow_up(x, y, size=14, color="#10b981"):
    s = size / 24.0
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})" fill="none" stroke="{color}" stroke-width="2.4" '
        f'stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M12 19V5M6 11l6-6 6 6"/></g>'
    )


def icon_globe(x, y, size=15, color=INK_SOFT):
    s = size / 24.0
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})" fill="none" stroke="{color}" stroke-width="2">'
        f'<circle cx="12" cy="12" r="9.2"/>'
        f'<ellipse cx="12" cy="12" rx="4.2" ry="9.2"/>'
        f'<path d="M3.2 9.2h17.6M3.2 14.8h17.6"/></g>'
    )


def icon_github(x, y, size=15, color=INK):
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


def icon_x(x, y, size=16, color=INK):
    s = size / 24.0
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})">'
        f'<path fill="{color}" d="M18.24 2.25h3.31l-7.23 8.26 8.5 11.24h-6.66l-5.21-6.82-5.97 6.82H1.68l7.73-8.84L1.25 2.25h6.83l4.71 6.23 5.45-6.23zm-1.16 17.52h1.83L7.08 4.13H5.12l11.96 15.64z"/></g>'
    )


def lang_badge(x, y, lang, size=24, rx=6):
    bg, fg, abbr = LANG_STYLE.get(lang, ("#374151", "#f3f4f6", (lang[:2] if lang else "GH").upper()))
    fs = 10.5 if len(abbr) <= 2 else 8.8
    return (
        f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{rx}" fill="{bg}"/>'
        f'<text x="{x + size / 2:.1f}" y="{y + size / 2 + fs * 0.36:.1f}" fill="{fg}" '
        f'font-size="{fs}" font-weight="800" text-anchor="middle" letter-spacing="-0.3">{esc(abbr)}</text>'
    )


def render_hero(projects, contrib):
    w, h = 896, 208
    prof = projects["profile"]
    name = prof.get("display_name") or projects["username"]
    handle = f"@{projects['username']}"
    total_contribs = contrib.get("total_contributions", 0)
    streak = contrib.get("current_streak", {}).get("length", 0)
    repos_n = prof.get("public_repos", 0)
    stars_n = projects.get("total_stars", 0)
    location = prof.get("location") or "Kyoto, Japan"

    style = (
        ".dw{transform-box:fill-box;transform-origin:center;animation:dotwave 3.4s ease-in-out infinite}"
        "@keyframes dotwave{0%,100%{opacity:.28;transform:scale(.82)}50%{opacity:.95;transform:scale(1.12)}}"
        ".live{animation:pulse 2.4s ease-in-out infinite}"
        "@keyframes pulse{0%,100%{opacity:.55}50%{opacity:1}}"
        "@media (prefers-reduced-motion:reduce){.dw,.live{animation:none!important;opacity:.75!important;transform:none!important}}"
    )

    parts = [
        svg_open(w, h, style),
        card_shell(w, h, "herobg", rx=14),
        '<defs>'
        '<clipPath id="heroclip"><rect x="1" y="1" width="894" height="206" rx="13.5"/></clipPath>'
        '<radialGradient id="heroglow" cx="88%" cy="46%" r="48%">'
        '<stop offset="0" stop-color="#38bdf8" stop-opacity="0.13"/>'
        '<stop offset="0.55" stop-color="#1d4ed8" stop-opacity="0.06"/>'
        '<stop offset="1" stop-color="#0d1117" stop-opacity="0"/>'
        '</radialGradient>'
        '<linearGradient id="dotfade" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#14171d" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#e2e8f0" stop-opacity="1"/>'
        '</linearGradient>'
        '</defs>',
        '<g clip-path="url(#heroclip)">',
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" fill="url(#heroglow)"/>',
    ]

    # Halftone dot-matrix wave anchored on the right side (echoing the reel's hero card)
    cols, rows = 25, 13
    x0, y0 = 532, 14
    sx, sy = 14.8, 15.0
    for r in range(rows):
        for c in range(cols):
            cx = x0 + c * sx
            cy = y0 + r * sy
            nx = c / (cols - 1)  # 0 left -> 1 right
            ny = (r / (rows - 1)) * 2 - 1  # -1 top -> +1 bottom
            # Swept diagonal curve so dots swell gracefully toward the right-center/corners
            curve = 0.22 * math.sin(nx * 2.4 + ny * 0.9)
            dist = nx - 0.18 + curve * 0.5 - abs(ny) * 0.14
            if dist < 0.08:
                continue
            rad = min(5.4, 0.9 + (dist ** 1.35) * 6.4)
            color = "#e8f0fe" if nx > 0.72 else ("#93c5fd" if nx > 0.48 else "#60a5fa")
            delay = -((c * 0.14) + (r * 0.09))
            parts.append(
                f'<circle class="dw" cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.2f}" '
                f'fill="{color}" style="animation-delay:{delay:.2f}s"/>'
            )

    parts.append("</g>")

    # Left-side editorial header
    parts.append(
        f'<rect x="34" y="28" width="132" height="24" rx="12" fill="#1e2430" stroke="#2f3747"/>'
        f'<circle class="live" cx="48" cy="40" r="3.6" fill="{CYAN}"/>'
        f'<text x="58" y="44" fill="{INK_SOFT}" font-size="11.5" font-weight="600" font-family="{MONO}">{esc(handle)}</text>'
    )
    parts.append(
        f'<text x="34" y="102" fill="{INK}" font-size="44" font-weight="800" letter-spacing="-1.2">{esc(name)}</text>'
    )
    parts.append(
        f'<text x="34" y="130" fill="{INK_SOFT}" font-size="14.5" font-weight="600">'
        f'Engineering Student in Kyoto · AI Apps, 3D Web &amp; Creative Tech</text>'
    )
    parts.append(
        f'<text x="34" y="152" fill="{MUTED}" font-size="13">'
        f'Building fast native apps, WebGL worlds, and clean tools across Android, macOS, Windows &amp; Web.</text>'
    )

    # Compact live metadata strip in a single <text> line so spacing stays exact on every OS font.
    meta_items = [
        (f"{total_contribs:,}", " contributions/yr", CYAN),
        (f"{streak}d", " streak", "#e2e8f0"),
        (f"{repos_n}", " repos", "#e2e8f0"),
        (f"{stars_n}", " stars", AMBER_LIGHT),
        (location, "", MUTED),
    ]
    tspans = []
    for i, (val, lbl, col) in enumerate(meta_items):
        if i > 0:
            tspans.append('<tspan fill="#475569" dx="9">·</tspan>')
            dx = ' dx="9"'
        else:
            dx = ""
        tspans.append(
            f'<tspan fill="{col}" font-weight="700" font-family="{MONO}"{dx}>{esc(val)}</tspan>'
        )
        if lbl:
            tspans.append(f'<tspan fill="{MUTED}" font-family="{SANS}">{esc(lbl)}</tspan>')
    parts.append(f'<text x="34" y="183" font-size="12">{"".join(tspans)}</text>')

    parts.append("</svg>")
    return "".join(parts)


def render_link_banner(projects):
    w, h = 896, 68
    blog = projects["profile"].get("blog") or "https://my-github-portfolio-ten.vercel.app/"
    host = pretty_host(blog)
    style = (
        ".arr{animation:nudge 2.8s ease-in-out infinite}"
        "@keyframes nudge{0%,100%{transform:translate(0,0)}50%{transform:translate(3px,-3px)}}"
        "@media (prefers-reduced-motion:reduce){.arr{animation:none!important}}"
    )
    parts = [
        svg_open(w, h, style),
        card_shell(w, h, "linkbg", rx=12),
        '<rect x="18" y="15" width="38" height="38" rx="9" fill="#f3f6fa"/>',
        icon_globe(27, 24, size=20, color="#111318"),
        f'<text x="72" y="32" fill="{INK}" font-size="14.5" font-weight="700">{esc(host)}</text>',
        f'<text x="72" y="49" fill="{MUTED}" font-size="12">Visit my portfolio</text>',
        '<g transform="translate(852 24)"><g class="arr">'
        '<path d="M2 16L16 2M6 2h10v10" fill="none" stroke="#9ca3af" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round"/></g></g>',
        "</svg>",
    ]
    return "".join(parts)


def render_featured_card(item):
    """Wide coral-orange editorial showcase card (top card of Projects)."""
    w, h = 896, 412
    name = item["name"]
    lang = item.get("language") or "JavaScript"
    desc = item.get("description") or ""
    stars = int(item.get("stars") or 0)
    cta = item.get("cta_label") or ("Visit website" if item.get("homepage") else "View repo")

    chips = []
    for l in item.get("languages") or []:
        if l not in chips:
            chips.append(l)
    for t in item.get("topics") or []:
        if t in ("github-pages",):
            continue
        pretty = t.upper() if len(t) <= 4 else t.replace("-", " ").title()
        if pretty not in chips:
            chips.append(pretty)
    chips = chips[:4] or [lang]

    style = (
        ".cur{animation:blink 1s steps(1) infinite}"
        "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}"
        ".sheen{animation:sweep 4.6s ease-in-out infinite}"
        "@keyframes sweep{0%,15%{transform:translateX(-140px)}55%,100%{transform:translateX(280px)}}"
        ".chip{animation:chipglow 6s ease-in-out infinite}"
        "@keyframes chipglow{0%,100%{fill:#f3f4f6}14%{fill:#ffedd5}}"
        ".cardfloat{transform-box:fill-box;transform-origin:center;animation:floaty 5.5s ease-in-out infinite}"
        "@keyframes floaty{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}"
        "@media (prefers-reduced-motion:reduce){.cur,.sheen,.chip,.cardfloat{animation:none!important}}"
    )

    parts = [
        svg_open(w, h, style),
        card_shell(w, h, "featbg", rx=14),
        '<defs>'
        '<linearGradient id="orangecard" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#f97316"/><stop offset="0.55" stop-color="#fb7128"/><stop offset="1" stop-color="#ea580c"/>'
        '</linearGradient>'
        '<clipPath id="featclip"><rect x="14" y="14" width="868" height="292" rx="10"/></clipPath>'
        '<clipPath id="btnclip"><rect x="598" y="196" width="194" height="40" rx="8"/></clipPath>'
        '<linearGradient id="sheenG" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#ffffff" stop-opacity="0"/>'
        '<stop offset="0.5" stop-color="#ffffff" stop-opacity="0.22"/>'
        '<stop offset="1" stop-color="#ffffff" stop-opacity="0"/>'
        '</linearGradient>'
        '<filter id="fshadow" x="-10%" y="-10%" width="120%" height="130%">'
        '<feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#7c2d12" flood-opacity="0.32"/>'
        '</filter>'
        '</defs>',
        '<g clip-path="url(#featclip)">',
        '<rect x="14" y="14" width="868" height="292" rx="10" fill="url(#orangecard)"/>',
        # Soft geometric highlights on the orange backdrop
        '<circle cx="140" cy="40" r="160" fill="#fdba74" opacity="0.22"/>',
        '<circle cx="790" cy="290" r="180" fill="#c2410c" opacity="0.28"/>',
        # Back-stacked rotated white paper card
        '<g transform="rotate(-1.8 448 168)">'
        '<rect x="64" y="42" width="768" height="242" rx="14" fill="#fff7ed" opacity="0.72"/>'
        '</g>',
        # Foreground floating editorial white card
        '<g class="cardfloat" filter="url(#fshadow)">',
        '<rect x="66" y="46" width="764" height="236" rx="14" fill="#ffffff"/>',
        '<line x1="564" y1="68" x2="564" y2="260" stroke="#e5e7eb" stroke-width="1"/>',
    ]

    # Left side: real repo description as clean crisp editorial copy with inline cursor
    lines = wrap_units(desc, 34, max_lines=4)
    ly = 98
    for i, ln in enumerate(lines):
        is_last = i == len(lines) - 1
        cursor = '<tspan class="cur" fill="#ea580c" font-weight="400" dx="2">|</tspan>' if is_last else ""
        parts.append(
            f'<text x="104" y="{ly}" fill="#18181b" font-size="22" font-weight="700" letter-spacing="-0.4">'
            f'{esc(ln)}{cursor}</text>'
        )
        ly += 31

    # Subtle viewfinder aspect-ratio indicator pills at bottom of left pane (no fabricated EXIF!)
    ratios = [("1:1", False), ("4:5", True), ("16:9", False)]
    rx_pos = 104
    for lbl, active in ratios:
        bg = "#18181b" if active else "#f4f4f5"
        fg = "#ffffff" if active else "#52525b"
        parts.append(
            f'<rect x="{rx_pos}" y="226" width="52" height="26" rx="7" fill="{bg}"/>'
            f'<text x="{rx_pos + 26}" y="243" fill="{fg}" font-size="11" font-weight="700" text-anchor="middle" font-family="{MONO}">{lbl}</text>'
        )
        rx_pos += 60
    parts.append(
        '<text x="292" y="243" fill="#71717a" font-size="11.5" font-weight="500">100% local in browser</text>'
    )

    # Right side: "Built with" real chips + CTA button + star count
    parts.append('<text x="598" y="88" fill="#52525b" font-size="12" font-weight="600">Built with</text>')
    for idx, chip in enumerate(chips):
        col, row = idx % 2, idx // 2
        cx = 598 + col * 101
        cy = 102 + row * 38
        delay = idx * 1.5
        parts.append(
            f'<rect class="chip" x="{cx}" y="{cy}" width="92" height="30" rx="7" '
            f'fill="#f3f4f6" style="animation-delay:{delay:.1f}s"/>'
            f'<text x="{cx + 46}" y="{cy + 19}" fill="#18181b" font-size="11.5" font-weight="700" text-anchor="middle">'
            f'{esc(truncate_units(chip, 11))}</text>'
        )
    parts.append(
        f'<rect x="598" y="196" width="194" height="40" rx="8" fill="#18181b"/>'
        f'<g clip-path="url(#btnclip)">'
        f'<rect class="sheen" x="598" y="196" width="90" height="40" fill="url(#sheenG)" transform="skewX(-18)"/>'
        f'</g>'
        f'<text x="695" y="221" fill="#ffffff" font-size="13" font-weight="700" text-anchor="middle">{esc(cta)}</text>'
    )
    star_label = f"{stars:,} star" if stars == 1 else f"{stars:,} stars"
    parts.append(
        icon_star(598, 248, size=14, color=AMBER)
        + f'<text x="617" y="259" fill="#52525b" font-size="12" font-weight="600">{esc(star_label)} on GitHub</text>'
    )
    parts.append("</g></g>")

    # Dark card footer
    parts.append(lang_badge(20, 326, lang, size=26, rx=6))
    parts.append(f'<text x="56" y="345" fill="{INK}" font-size="17" font-weight="700">{esc(name)}</text>')
    if item.get("homepage"):
        parts.append(
            icon_globe(768, 332, size=14, color=INK_SOFT)
            + f'<text x="788" y="344" fill="{INK_SOFT}" font-size="13" font-weight="600">{esc(cta)}</text>'
        )
    parts.append(
        f'<text x="20" y="378" fill="{MUTED}" font-size="13">{esc(truncate_units(desc, 108))}</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def card_footer(w, item, show_stars_in_btn=True):
    name = item["name"]
    lang = item.get("language") or "Code"
    desc = item.get("description") or ""
    stars = int(item.get("stars") or 0)
    parts = [
        lang_badge(16, 254, lang, size=24, rx=6),
        f'<text x="48" y="272" fill="{INK}" font-size="16" font-weight="700">{esc(truncate_units(name, 26))}</text>',
    ]
    if item.get("homepage"):
        parts.append(
            f'<text x="{w - 16}" y="271" fill="{CYAN}" font-size="11.5" font-weight="600" text-anchor="end">Live ↗</text>'
        )
    lines = wrap_units(desc, 50, max_lines=2)
    for i, ln in enumerate(lines):
        parts.append(f'<text x="16" y="{297 + i * 19}" fill="{MUTED}" font-size="12.5">{esc(ln)}</text>')

    # Bottom pill CTA button
    bx, by, bw, bh = 12, 340, w - 24, 46
    parts.append(
        f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="9" fill="{PILL_BG}" stroke="{PILL_BORDER}"/>'
    )
    if show_stars_in_btn and stars > 0:
        parts.append(
            icon_github(140, by + 15, size=16, color=INK)
            + f'<text x="163" y="{by + 28}" fill="{INK}" font-size="13" font-weight="600">View on GitHub</text>'
            + icon_star(274, by + 15, size=14, color=AMBER_LIGHT)
            + f'<text x="293" y="{by + 28}" fill="{INK_SOFT}" font-size="13" font-weight="700" font-family="{MONO}">{stars:,}</text>'
        )
    else:
        parts.append(
            icon_github(156, by + 15, size=16, color=INK)
            + f'<text x="180" y="{by + 28}" fill="{INK}" font-size="13" font-weight="600">View on GitHub</text>'
        )
    return "".join(parts)


def render_waveform_card(item):
    """Indigo kinetic headline + animated audio/MIDI waveform bars (Keylume)."""
    w, h = 440, 398
    headline = item.get("headline") or [item["name"], "MIDI lighting & piano."]
    bars = 34
    style = (
        ".wb{transform-box:fill-box;transform-origin:center;animation:wave 1.8s ease-in-out infinite}"
        "@keyframes wave{0%,100%{transform:scaleY(.35)}50%{transform:scaleY(1)}}"
        ".hl{animation:glowline 6s ease-in-out infinite}"
        "@keyframes glowline{0%,100%{opacity:0.72}16%,34%{opacity:1}}"
        "@media (prefers-reduced-motion:reduce){.wb,.hl{animation:none!important;transform:none!important;opacity:1!important}}"
    )
    parts = [
        svg_open(w, h, style),
        card_shell(w, h, "wavebg", rx=14),
        '<defs>'
        '<linearGradient id="indigograd" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#4f46e5"/><stop offset="0.55" stop-color="#5b3df5"/><stop offset="1" stop-color="#6d28d9"/>'
        '</linearGradient>'
        '<clipPath id="waveclip"><rect x="12" y="12" width="416" height="224" rx="10"/></clipPath>'
        '</defs>',
        '<g clip-path="url(#waveclip)">',
        '<rect x="12" y="12" width="416" height="224" rx="10" fill="url(#indigograd)"/>',
        '<circle cx="380" cy="40" r="110" fill="#818cf8" opacity="0.22"/>',
        '<circle cx="48" cy="220" r="95" fill="#312e81" opacity="0.35"/>',
    ]
    for i, line in enumerate(headline[:3]):
        parts.append(
            f'<text class="hl" style="animation-delay:{i * 2:.1f}s" x="32" y="{58 + i * 31}" '
            f'fill="#ffffff" font-size="22.5" font-weight="800" letter-spacing="-0.4">{esc(line)}</text>'
        )

    # 34 glowing waveform bars across the lower half
    base_heights = [
        18, 28, 16, 40, 26, 52, 34, 24, 46, 20, 38, 60, 48, 30, 56, 68, 44,
        36, 62, 50, 28, 42, 66, 38, 24, 46, 32, 54, 30, 22, 36, 26, 18, 14,
    ]
    bx0 = 32
    step = 11.2
    cy = 186
    for i in range(bars):
        bh = base_heights[i % len(base_heights)]
        col = "#eaff7b" if i % 3 == 0 else ("#bef264" if i % 3 == 1 else "#fef08a")
        delay = -(i * 0.11)
        dur = 1.35 + (i % 5) * 0.14
        parts.append(
            f'<rect class="wb" x="{bx0 + i * step:.1f}" y="{cy - bh / 2:.1f}" '
            f'width="4.4" height="{bh}" rx="2.2" fill="{col}" '
            f'style="animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s"/>'
        )
    parts.append("</g>")
    parts.append(card_footer(w, item))
    parts.append("</svg>")
    return "".join(parts)


def render_stats_card(item):
    """Golden amber card with 3 stacked live white stat pills (OceanFPV)."""
    w, h = 440, 398
    stars = int(item.get("stars") or 0)
    forks = int(item.get("forks") or 0)
    pushed = format_date(item.get("pushed_at"))
    rows = [
        ("star", "#fef3c7", f"{stars:,} star" if stars == 1 else f"{stars:,} stars", "on GitHub"),
        ("fork", "#dbeafe", f"{forks:,} fork" if forks == 1 else f"{forks:,} forks", "by other developers"),
        ("up", "#d1fae5", "Last push", pushed),
    ]
    style = (
        ".sp{animation:bob 4.4s ease-in-out infinite}"
        "@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-2.5px)}}"
        "@media (prefers-reduced-motion:reduce){.sp{animation:none!important;transform:none!important}}"
    )
    parts = [
        svg_open(w, h, style),
        card_shell(w, h, "statsbg", rx=14),
        '<defs>'
        '<linearGradient id="ambergrad" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#facc15"/><stop offset="1" stop-color="#f59e0b"/>'
        '</linearGradient>'
        '<clipPath id="ambclip"><rect x="12" y="12" width="416" height="224" rx="10"/></clipPath>'
        '<filter id="pshadow" x="-10%" y="-15%" width="120%" height="140%">'
        '<feDropShadow dx="0" dy="4" stdDeviation="6" flood-color="#92400e" flood-opacity="0.16"/>'
        '</filter>'
        '</defs>',
        '<g clip-path="url(#ambclip)">',
        '<rect x="12" y="12" width="416" height="224" rx="10" fill="url(#ambergrad)"/>',
        '<circle cx="400" cy="30" r="88" fill="#fef08a" opacity="0.35"/>',
        '</g>',
    ]
    for i, (kind, badge_bg, title, sub) in enumerate(rows):
        py = 28 + i * 66
        delay = -(i * 0.9)
        parts.append(f'<g class="sp" style="animation-delay:{delay:.1f}s" filter="url(#pshadow)">')
        parts.append(f'<rect x="34" y="{py}" width="372" height="54" rx="11" fill="#ffffff"/>')
        parts.append(f'<rect x="46" y="{py + 10}" width="34" height="34" rx="9" fill="{badge_bg}"/>')
        if kind == "star":
            parts.append(icon_star(54, py + 18, size=18, color=AMBER))
        elif kind == "fork":
            parts.append(icon_fork(54, py + 18, size=18, color="#2563eb"))
        else:
            parts.append(icon_arrow_up(54, py + 18, size=18, color="#059669"))
        parts.append(
            f'<text x="94" y="{py + 25}" fill="#111827" font-size="14.5" font-weight="800">{esc(title)}</text>'
            f'<text x="94" y="{py + 42}" fill="#6b7280" font-size="11.5">{esc(sub)}</text>'
        )
        parts.append("</g>")
    parts.append(card_footer(w, item))
    parts.append("</svg>")
    return "".join(parts)


def render_matrix_card(item, username):
    """Matte obsidian LED dot-matrix banner + gh repo clone bar (Takibi)."""
    w, h = 440, 398
    lines = item.get("matrix_lines") or [item["name"].upper()[:6]]
    style = (
        ".px{animation:shimmer 3.2s ease-in-out infinite}"
        "@keyframes shimmer{0%,100%{opacity:.82}50%{opacity:1}}"
        ".ember{animation:embers 2.6s ease-in-out infinite}"
        "@keyframes embers{0%,100%{opacity:.22}50%{opacity:.85}}"
        "@media (prefers-reduced-motion:reduce){.px,.ember{animation:none!important;opacity:1!important}}"
    )
    parts = [
        svg_open(w, h, style),
        card_shell(w, h, "matbg", rx=14),
        '<defs>'
        '<clipPath id="matclip"><rect x="12" y="12" width="416" height="224" rx="10"/></clipPath>'
        '</defs>',
        '<g clip-path="url(#matclip)">',
        '<rect x="12" y="12" width="416" height="224" rx="10" fill="#090b0f"/>',
    ]

    # Build LED dot grid covering top area
    cols, rows = 41, 17
    cell = 7.4
    gap = 2.4
    step = cell + gap
    grid_w = cols * step - gap
    gx0 = 12 + (416 - grid_w) / 2
    gy0 = 20

    lit = {}
    for li, word in enumerate(lines[:2]):
        word = word.upper()
        word_cols = len(word) * 6 - 1
        start_c = max(0, (cols - word_cols) // 2)
        start_r = 1 if li == 0 else 9
        for ci, ch in enumerate(word):
            glyph = FONT_5X7.get(ch, FONT_5X7[" "])
            for gr, grow in enumerate(glyph):
                for gc, px in enumerate(grow):
                    if px == "#":
                        lit[(start_c + ci * 6 + gc, start_r + gr)] = li

    for r in range(rows):
        for c in range(cols):
            x = gx0 + c * step
            y = gy0 + r * step
            if (c, r) in lit:
                line_idx = lit[(c, r)]
                fill = "#f8fafc" if line_idx == 0 else "#fb923c"
                delay = -(c * 0.08 + r * 0.05)
                parts.append(
                    f'<rect class="px" x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="1.6" '
                    f'fill="{fill}" style="animation-delay:{delay:.2f}s"/>'
                )
            else:
                parts.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="1.6" fill="#151922"/>'
                )

    # Floating subtle ember sparks along row 0/16 edges
    for ec, er in [(2, 1), (38, 2), (4, 14), (36, 15), (19, 0), (22, 16)]:
        ex = gx0 + ec * step + cell / 2
        ey = gy0 + er * step + cell / 2
        parts.append(
            f'<circle class="ember" cx="{ex:.1f}" cy="{ey:.1f}" r="2.2" fill="#fdba74" '
            f'style="animation-delay:{-(ec * 0.13):.2f}s"/>'
        )

    # Bottom gh repo clone command bar
    clone_cmd = truncate_units(f"gh repo clone {username}/{item['name']}", 31)
    parts.append(
        '<rect x="24" y="182" width="392" height="42" rx="10" fill="#101319" stroke="#2c3340"/>'
        f'<text x="38" y="207" fill="#c9d1d9" font-size="11.5" font-family="{MONO}">{esc(clone_cmd)}</text>'
        '<rect x="336" y="189" width="72" height="28" rx="7" fill="#f8fafc"/>'
        '<text x="372" y="207" fill="#090b0f" font-size="12" font-weight="700" text-anchor="middle">Clone</text>'
    )
    parts.append("</g>")
    parts.append(card_footer(w, item))
    parts.append("</svg>")
    return "".join(parts)


def render_orbit_card(item):
    """Rich emerald orbital satellite/flight node-network graph (AeroGrid-3D)."""
    w, h = 440, 398
    name = item["name"]
    lang = item.get("language") or "TypeScript"
    cx, cy = 220, 126
    nodes = [
        (-138, -46, 8.5, "#fde047"),
        (-112, 48, 7.0, "#38bdf8"),
        (-66, -78, 9.0, "#f472b6"),
        (0, -82, 7.5, "#fde047"),
        (86, -68, 10.5, "#f8fafc"),
        (146, -12, 8.0, "#fb7185"),
        (120, 62, 8.5, "#f472b6"),
        (36, 74, 9.5, "#fb923c"),
        (-38, 68, 6.5, "#facc15"),
        (-146, 2, 5.5, "#a7f3d0"),
    ]
    style = (
        ".nd{transform-box:fill-box;transform-origin:center;animation:npulse 3.4s ease-in-out infinite}"
        "@keyframes npulse{0%,100%{transform:scale(.9);opacity:.85}50%{transform:scale(1.16);opacity:1}}"
        ".ring{transform-box:fill-box;transform-origin:center;animation:rspin 28s linear infinite}"
        "@keyframes rspin{to{transform:rotate(360deg)}}"
        "@media (prefers-reduced-motion:reduce){.nd,.ring{animation:none!important;transform:none!important}}"
    )
    parts = [
        svg_open(w, h, style),
        card_shell(w, h, "orbpg", rx=14),
        '<defs>'
        '<linearGradient id="emeraldgrad" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#0f766e"/><stop offset="0.55" stop-color="#15803d"/><stop offset="1" stop-color="#166534"/>'
        '</linearGradient>'
        '<clipPath id="orbclip"><rect x="12" y="12" width="416" height="224" rx="10"/></clipPath>'
        '</defs>',
        '<g clip-path="url(#orbclip)">',
        '<rect x="12" y="12" width="416" height="224" rx="10" fill="url(#emeraldgrad)"/>',
        '<circle cx="220" cy="126" r="140" fill="#4ade80" opacity="0.14"/>',
        f'<g class="ring" opacity="0.22">'
        f'<circle cx="{cx}" cy="{cy}" r="56" fill="none" stroke="#ffffff" stroke-dasharray="4 5"/>'
        f'<circle cx="{cx}" cy="{cy}" r="96" fill="none" stroke="#ffffff" stroke-dasharray="3 7"/>'
        f'</g>',
    ]
    # Connecting spokes + traveling SMIL pulse dots
    for i, (dx, dy, r, col) in enumerate(nodes):
        nx, ny = cx + dx, cy + dy
        parts.append(
            f'<line x1="{cx}" y1="{cy}" x2="{nx}" y2="{ny}" stroke="#dcfce7" stroke-opacity="0.34" stroke-width="1.3"/>'
        )
        parts.append(
            f'<circle r="2.4" fill="#fef08a" opacity="0.9">'
            f'<animateMotion dur="{2.8 + (i % 4) * 0.6:.1f}s" repeatCount="indefinite" begin="{-(i * 0.4):.1f}s" '
            f'path="M{cx},{cy} L{nx},{ny}"/>'
            f'</circle>'
        )
    for i, (dx, dy, r, col) in enumerate(nodes):
        nx, ny = cx + dx, cy + dy
        parts.append(
            f'<circle class="nd" cx="{nx}" cy="{ny}" r="{r}" fill="{col}" style="animation-delay:{-(i * 0.35):.2f}s"/>'
        )

    # Top-left floating language pill
    lw = max(72, int(text_units(lang) * 7.8 + 26))
    parts.append(
        f'<rect x="28" y="28" width="{lw}" height="28" rx="14" fill="#facc15"/>'
        f'<text x="{28 + lw / 2:.1f}" y="46" fill="#111827" font-size="12" font-weight="800" text-anchor="middle">{esc(lang)}</text>'
    )
    # Center white repo pill
    pw = max(136, int(text_units(name) * 9.5 + 42))
    parts.append(
        f'<rect x="{cx - pw / 2:.1f}" y="{cy - 20}" width="{pw}" height="40" rx="20" fill="#ffffff"/>'
        f'<text x="{cx}" y="{cy + 5.5}" fill="#0f172a" font-size="16" font-weight="800" text-anchor="middle">{esc(name)}</text>'
    )
    parts.append("</g>")
    parts.append(card_footer(w, item))
    parts.append("</svg>")
    return "".join(parts)


def render_more_row(item):
    w, h = 896, 68
    name = item["name"]
    lang = item.get("language") or "Code"
    desc = item.get("description") or ""
    stars = int(item.get("stars") or 0)
    desc_units = 82 if item.get("homepage") else 96
    parts = [
        svg_open(w, h),
        card_shell(w, h, f"mbg-{slugify(name)}", rx=12),
        lang_badge(18, 17, lang, size=34, rx=8),
        f'<text x="66" y="31" fill="{INK}" font-size="15" font-weight="700">{esc(name)}</text>',
        f'<text x="66" y="49" fill="{MUTED}" font-size="12.5">{esc(truncate_units(desc, desc_units))}</text>',
    ]
    rx = w - 22
    parts.append(
        f'<path d="M{rx - 11} 39l9-9M{rx - 8} 30h6v6" fill="none" stroke="#6b7280" stroke-width="1.8" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
    )
    rx -= 28
    if stars > 0:
        parts.append(
            icon_star(rx - 34, 27, size=13.5, color=AMBER_LIGHT)
            + f'<text x="{rx - 16}" y="38.5" fill="{INK_SOFT}" font-size="13" font-weight="700" font-family="{MONO}">{stars:,}</text>'
        )
        rx -= 56
    if item.get("homepage"):
        parts.append(
            f'<rect x="{rx - 52}" y="22" width="52" height="24" rx="6" fill="#132234" stroke="#1e3a5f"/>'
            f'<text x="{rx - 26}" y="38" fill="{CYAN}" font-size="11" font-weight="700" text-anchor="middle">Live</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def render_social_button(kind, label):
    w, h = 440, 52
    parts = [svg_open(w, h), card_shell(w, h, f"soc-{kind}", rx=12)]
    if kind == "github":
        parts.append(
            icon_github(178, 17, size=18, color=INK)
            + f'<text x="206" y="31" fill="{INK}" font-size="14.5" font-weight="700">{esc(label)}</text>'
        )
    else:
        parts.append(
            icon_x(202, 17, size=18, color=INK)
            + f'<text x="229" y="31" fill="{INK}" font-size="14.5" font-weight="700">{esc(label)}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def render_all(projects, contrib):
    written = []
    write_svg("hero.svg", render_hero(projects, contrib))
    written.append("hero.svg")
    write_svg("link-banner.svg", render_link_banner(projects))
    written.append("link-banner.svg")
    write_svg("project-featured.svg", render_featured_card(projects["featured"]))
    written.append("project-featured.svg")

    theme_fn = {
        "waveform": lambda it: render_waveform_card(it),
        "stats": lambda it: render_stats_card(it),
        "matrix": lambda it: render_matrix_card(it, projects["username"]),
        "orbit": lambda it: render_orbit_card(it),
    }
    for card in projects["cards"]:
        slug = slugify(card["name"])
        out_name = f"project-{slug}.svg"
        write_svg(out_name, theme_fn[card["theme"]](card))
        written.append(out_name)

    for item in projects["more"]:
        slug = slugify(item["name"])
        out_name = f"more-{slug}.svg"
        write_svg(out_name, render_more_row(item))
        written.append(out_name)

    write_svg("social-github.svg", render_social_button("github", "GitHub"))
    write_svg("social-x.svg", render_social_button("x", "X"))
    written.extend(["social-github.svg", "social-x.svg"])
    return written


def main():
    with open(PROJECTS_PATH, encoding="utf-8") as f:
        projects = json.load(f)
    with open(DATA_PATH, encoding="utf-8") as f:
        contrib = json.load(f)
    render_all(projects, contrib)


if __name__ == "__main__":
    main()
