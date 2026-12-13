import datetime
import importlib.util
from pathlib import Path
import re
import sys
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fetch_contrib = load_module("fetch_contributions")
render_heatmap = load_module("render_heatmap")
render_stats = load_module("render_stats")


def make_days(start_date, count_days, count_fn=lambda i: 1):
    start = datetime.date.fromisoformat(start_date)
    days = []
    for i in range(count_days):
        d = start + datetime.timedelta(days=i)
        c = count_fn(i)
        days.append({"date": d.isoformat(), "count": c, "level": min(4, c)})
    return days


class ContributionsFetchTests(unittest.TestCase):
    def test_parse_calendar_extracts_counts_and_levels(self):
        html = (
            '<table><td id="c0" data-date="2026-01-01" data-level="0"></td>'
            '<td id="c1" data-date="2026-01-02" data-level="3"></td></table>'
            '<tool-tip for="c0">No contributions on January 1st.</tool-tip>'
            '<tool-tip for="c1">1,234 contributions on January 2nd.</tool-tip>'
        )
        days = fetch_contrib.parse_calendar(html)
        self.assertEqual(days, [
            {"date": "2026-01-01", "count": 0, "level": 0},
            {"date": "2026-01-02", "count": 1234, "level": 3},
        ])

    def test_parse_calendar_rejects_missing_tooltip_counts(self):
        html = '<td id="c1" data-date="2026-01-02" data-level="2"></td>'
        with self.assertRaises(ValueError):
            fetch_contrib.parse_calendar(html)

    def test_current_streak_tolerates_empty_today(self):
        days = make_days("2026-01-01", 5, lambda i: 0 if i in (0, 4) else 3)
        self.assertEqual(fetch_contrib.current_streak(days), {
            "length": 3, "start": "2026-01-02", "end": "2026-01-04",
        })
        self.assertEqual(fetch_contrib.longest_streak(days)["length"], 3)


class RenderHeatmapTests(unittest.TestCase):
    def test_adjacent_month_labels_never_overlap(self):
        # Starts Dec 28 -> Jan 1 falls in week 0/1, so Dec must not collide with Jan.
        days = make_days("2025-12-28", 365, lambda i: 2 if i % 3 == 0 else 0)
        data = fetch_contrib.build(days, "test")
        svg = render_heatmap.render(data)
        ET.fromstring(svg)
        xs = [int(m) for m in re.findall(r'<text x="(\d+)" y="\d+" fill="#8492a6" font-size="12">(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)</text>', svg)]
        self.assertGreaterEqual(len(xs), 11)
        for a, b in zip(xs, xs[1:]):
            self.assertGreaterEqual(b - a, render_heatmap.MIN_MONTH_GAP * render_heatmap.STEP)


class RenderStatsTests(unittest.TestCase):
    def test_monthly_chart_caps_at_12_months_and_has_reduced_motion_fallback(self):
        # 365 days from Dec 14 -> 13 calendar months in data["monthly"]
        days = make_days("2025-12-14", 365, lambda i: 5 if i > 30 else 0)
        data = fetch_contrib.build(days, "test")
        self.assertEqual(len(data["monthly"]), 13)
        svg = render_stats.render(data)
        ET.fromstring(svg)
        bars = re.findall(r'<rect class="b" ', svg)
        self.assertEqual(len(bars), 12)
        self.assertIn("contributions / month (12m)", svg)
        self.assertIn('class="static-num"', svg)
        self.assertIn('opacity="1" font-size="52"', svg)
        self.assertIn("dashed = in progress", svg)


if __name__ == "__main__":
    unittest.main()
