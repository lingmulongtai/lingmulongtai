"""
Shared palette + clean dark portfolio card chrome for the activity SVGs
(contribution graph, stats card, and achievements panel), unified with the
portfolio cards in render_portfolio.py.

The contribution heatmap keeps Ryuta's signature blue/cyan scale instead of
GitHub green.
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_PATH = os.path.join(ROOT, "data", "contributions.json")
ASSETS = os.path.join(ROOT, "assets")

USER = os.environ.get("GH_PROFILE_USER", "lingmulongtai")
PROMPT = "ryuta@github"
DISPLAY_NAME = "Ryuta"

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
FONT = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

BG_TOP = "#171b22"
BG_BOTTOM = "#12161c"
FRAME = "#272d38"
PANEL = "#0e1218"
PANEL_EDGE = "#232a35"
MUTED = "#8492a6"
INK = "#f3f6fa"
CYAN = "#38bdf8"
BLUE = "#3b82f6"
VIOLET = "#a78bfa"
GLOW = "#e0f2fe"

# contribution levels 0..4 (signature blue/cyan palette)
LEVELS = ["#161d2b", "#1d3f9a", "#2563eb", "#4f9dff", "#93e0ff"]

TITLEBAR_H = 44


def load_data():
    with open(DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


def svg_open(w, h, style=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}" height="{h:g}" '
        f'viewBox="0 0 {w:g} {h:g}" font-family="{SANS}">'
        + (f"<style>{style}</style>" if style else "")
    )


def bar_height(scale=1.0):
    return round(TITLEBAR_H * scale)


def window(w, h, title, right="", scale=1.0):
    """Sleek rounded dark portfolio card matching hero/project cards."""
    bar = bar_height(scale)
    fs = 14 * scale
    clean_title = title.lstrip("./").replace(".sh", "").replace("-", " ").title()
    if title.startswith("http") or " " in title:
        clean_title = title
    parts = [
        '<defs><linearGradient id="winbg" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{BG_TOP}"/><stop offset="1" stop-color="{BG_BOTTOM}"/>'
        "</linearGradient></defs>",
        f'<rect x="0.5" y="0.5" width="{w - 1:g}" height="{h - 1:g}" rx="14" fill="url(#winbg)" stroke="{FRAME}"/>',
        f'<line x1="20" y1="{bar}" x2="{w - 20:g}" y2="{bar}" stroke="#202631"/>',
        f'<text x="22" y="{bar / 2 + fs * 0.36:g}" fill="{INK}" font-size="{fs:g}" font-weight="700">'
        f'{clean_title}</text>',
    ]
    if right:
        parts.append(
            f'<text x="{w - 22:g}" y="{bar / 2 + fs * 0.34:g}" fill="{MUTED}" font-size="{11.5 * scale:g}" '
            f'text-anchor="end" font-family="{FONT}">{right}</text>'
        )
    return "".join(parts)


def write_svg(name, svg):
    os.makedirs(ASSETS, exist_ok=True)
    path = os.path.join(ASSETS, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"wrote assets/{name} ({len(svg) // 1024} KB)")
