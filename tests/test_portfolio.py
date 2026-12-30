import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fetch_repos = load_module("fetch_repos")
render_portfolio = load_module("render_portfolio")


def sample_projects(desc="Fast <tool> & demo \"app\""):
    return {
        "username": "lingmulongtai",
        "generated_at": "2026-12-30T00:00:00Z",
        "profile": {
            "login": "lingmulongtai",
            "display_name": "Ryuta",
            "bio": "Studying Engineering in Japan",
            "location": "Kyoto, Japan",
            "blog": "https://my-github-portfolio-ten.vercel.app/",
            "followers": 13,
            "public_repos": 50,
            "x_url": "https://x.com/lingmu_dev",
        },
        "total_stars": 30,
        "featured": {
            "repo": "InstaFrame",
            "cta_label": "Visit website",
            "name": "InstaFrame",
            "description": desc,
            "language": "JavaScript",
            "languages": ["JavaScript", "CSS", "HTML"],
            "topics": ["exif", "heic"],
            "stars": 1,
            "forks": 0,
            "pushed_at": "2026-12-20T05:02:08Z",
            "homepage": "https://lingmulongtai.github.io/InstaFrame/",
            "html_url": "https://github.com/lingmulongtai/InstaFrame",
        },
        "cards": [
            {
                "repo": "Keylume",
                "theme": "waveform",
                "headline": ["Reactive MIDI lighting", "and piano", "for Launchkey."],
                "name": "Keylume",
                "description": desc,
                "language": "Rust",
                "languages": ["Rust"],
                "topics": ["midi"],
                "stars": 3,
                "forks": 0,
                "pushed_at": "2026-12-25T17:12:16Z",
                "homepage": "",
                "html_url": "https://github.com/lingmulongtai/Keylume",
            },
            {
                "repo": "OceanFPV",
                "theme": "stats",
                "name": "OceanFPV",
                "description": "ブラウザで遊べるFPVドローン飛行ゲーム。FFTの海・船・島を探索。",
                "language": "TypeScript",
                "languages": ["TypeScript"],
                "topics": [],
                "stars": 2,
                "forks": 1,
                "pushed_at": "2026-11-21T21:31:35Z",
                "homepage": "https://lingmulongtai.github.io/OceanFPV/",
                "html_url": "https://github.com/lingmulongtai/OceanFPV",
            },
            {
                "repo": "Takibi",
                "theme": "matrix",
                "matrix_lines": ["TAKIBI", "WEBGL2"],
                "name": "Takibi",
                "description": "Photorealistic WebGL2 twilight beach campfire.",
                "language": "JavaScript",
                "languages": ["JavaScript"],
                "topics": [],
                "stars": 0,
                "forks": 0,
                "pushed_at": "2026-12-14T16:32:33Z",
                "homepage": "https://lingmulongtai.github.io/Takibi/",
                "html_url": "https://github.com/lingmulongtai/Takibi",
            },
            {
                "repo": "AeroGrid-3D",
                "theme": "orbit",
                "name": "AeroGrid-3D",
                "description": "Aviation-focused 3D atlas with live aircraft and orbits.",
                "language": "TypeScript",
                "languages": ["TypeScript"],
                "topics": [],
                "stars": 0,
                "forks": 0,
                "pushed_at": "2026-11-29T09:23:25Z",
                "homepage": "https://aerogrid-3d-120246363924.us-west1.run.app",
                "html_url": "https://github.com/lingmulongtai/AeroGrid-3D",
            },
        ],
        "more": [
            {
                "repo": "KUAS-reception",
                "name": "KUAS-reception",
                "description": "京都先端科学大学のオープンキャンパス向け受付・配席アプリ。",
                "language": "JavaScript",
                "stars": 4,
                "forks": 0,
                "pushed_at": "2026-11-21T20:56:01Z",
                "homepage": "",
                "html_url": "https://github.com/lingmulongtai/KUAS-reception",
            }
        ],
    }


class PortfolioRenderTests(unittest.TestCase):
    def test_all_svgs_are_valid_xml_and_escape_special_chars(self):
        contrib = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))
        projects = sample_projects()
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(render_portfolio, "write_svg") as mock_write:
                written = render_portfolio.render_all(projects, contrib)
                self.assertEqual(len(written), 10)
                for call in mock_write.call_args_list:
                    filename, svg = call.args
                    ET.fromstring(svg)
                    self.assertIn("prefers-reduced-motion", svg) if filename in (
                        "hero.svg", "link-banner.svg", "project-featured.svg",
                        "project-keylume.svg", "project-oceanfpv.svg",
                        "project-takibi.svg", "project-aerogrid-3d.svg",
                    ) else None
                    if filename == "project-featured.svg":
                        self.assertIn("&lt;tool&gt;", svg)
                        self.assertIn("&amp;", svg)
                    if filename == "project-takibi.svg":
                        # 0 stars should not clutter the pill button with "0"
                        self.assertNotIn(">0<", svg)
            self.assertTrue(tmp)

    def test_use_repo_link_suppresses_upstream_homepage(self):
        fake_repo = {
            "name": "GlassCode",
            "description": "Android fork",
            "language": "TypeScript",
            "topics": [],
            "stargazers_count": 2,
            "forks_count": 0,
            "pushed_at": "2026-12-30T00:00:00Z",
            "homepage": "https://t3.codes",
            "html_url": "https://github.com/lingmulongtai/GlassCode",
        }
        with patch.object(fetch_repos, "api_get", return_value=fake_repo):
            entry = fetch_repos.fetch_repo_entry({"repo": "GlassCode", "use_repo_link": True})
        self.assertEqual(entry["homepage"], "")

    def test_cjk_wrapping_keeps_lines_bounded(self):
        jp = "京都先端科学大学のオープンキャンパス向け受付・配席アプリ。名簿管理・自動割り当て・Excel/PDF出力をブラウザ内で処理。"
        lines = render_portfolio.wrap_units(jp, 50, max_lines=2)
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[-1].endswith("…"))
        for ln in lines:
            self.assertLessEqual(render_portfolio.text_units(ln), 51.0)


if __name__ == "__main__":
    unittest.main()
