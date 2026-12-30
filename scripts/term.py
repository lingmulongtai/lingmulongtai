"""
Shared palette + quiet editorial dark graphite card chrome for the activity
SVGs (contribution graph, stats card, and achievements panel), unified with
render_portfolio.py.
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_PATH = os.path.join(ROOT, "data", "contributions.json")
ASSETS = os.path.join(ROOT, "assets")

USER = os.environ.get("GH_PROFILE_USER", "lingmulongtai")
PROMPT = "ryuta@github"
DISPLAY_NAME = "Ryuta"

SANS = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', sans-serif"
FONT = "'JetBrains Mono', ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"

BG_TOP = "#121418"
BG_BOTTOM = "#121418"
FRAME = "#242830"
PANEL = "#16191f"
PANEL_EDGE = "#232730"
MUTED = "#8492a6"
INK = "#ededef"
CYAN = "#68b1ff"
BLUE = "#3872b3"
VIOLET = "#ededef"
GLOW = "#bae6fd"

# Restrained slate-to-sky contribution ramp
LEVELS = ["#191c23", "#1c3150", "#254b7c", "#3872b3", "#68b1ff"]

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
    """Flat matte dark graphite card with an 8% white hairline border."""
    bar = bar_height(scale)
    fs = 13.5 * scale
    clean_title = title.lstrip("./").replace(".sh", "").replace("-", " ").capitalize()
    if title.startswith("http") or " " in title:
        clean_title = title
    parts = [
        f'<rect x="0.5" y="0.5" width="{w - 1:g}" height="{h - 1:g}" rx="12" '
        f'fill="{BG_TOP}" stroke="#ffffff" stroke-opacity="0.08"/>',
        f'<line x1="20" y1="{bar}" x2="{w - 20:g}" y2="{bar}" stroke="#ffffff" stroke-opacity="0.06"/>',
        f'<text x="22" y="{bar / 2 + fs * 0.36:g}" fill="{INK}" font-size="{fs:g}" font-weight="500">'
        f'{clean_title}</text>',
    ]
    if right:
        parts.append(
            f'<text x="{w - 22:g}" y="{bar / 2 + fs * 0.34:g}" fill="#6b7280" font-size="{11.5 * scale:g}" '
            f'text-anchor="end" font-family="{FONT}">{right}</text>'
        )
    return "".join(parts)


def write_svg(name, svg):
    os.makedirs(ASSETS, exist_ok=True)
    path = os.path.join(ASSETS, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"wrote assets/{name} ({len(svg) // 1024} KB)")
