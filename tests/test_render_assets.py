import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import render_assets


class RenderAssetsTests(unittest.TestCase):
    def test_saving_and_fmt_mb_helpers(self):
        self.assertEqual(render_assets.saving(1000.0, 400.0), 60)
        self.assertEqual(render_assets.saving(0.0, 100.0), 0)
        self.assertEqual(render_assets.fmt_mb(512.0), "512 MB")
        self.assertEqual(render_assets.fmt_mb(1536.0), "1.50 GB")

    def test_render_chart_and_banner_emit_valid_svg(self):
        sample = {
            "zen_version": "1.24b & dev",
            "date": "2026-11-30",
            "method": {"sites": ["https://example.com"], "rounds": 3},
            "summary": {
                "stock": {"loaded_mb": 1000.0, "idle_mb": 900.0, "loaded_processes": 12, "idle_processes": 10},
                "lite": {"loaded_mb": 800.0, "idle_mb": 360.0, "loaded_processes": 8, "idle_processes": 5},
                "max": {"loaded_mb": 700.0, "idle_mb": 300.0, "loaded_processes": 6, "idle_processes": 4},
            },
        }
        chart_svg = render_assets.render_chart(sample)
        ET.fromstring(chart_svg)
        self.assertIn("1.24b &amp; dev", chart_svg)
        self.assertIn("-60%", chart_svg)

        banner_svg = render_assets.render_banner(sample)
        ET.fromstring(banner_svg)
        self.assertIn("-60% RAM when idle", banner_svg)


if __name__ == "__main__":
    unittest.main()
