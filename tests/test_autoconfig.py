import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class AutoconfigLoaderTests(unittest.TestCase):
    def test_autoconfig_js_points_to_zen_lite_cfg_unobscured(self):
        txt = (ROOT / "src" / "autoconfig.js").read_text(encoding="utf-8")
        prefs = dict(re.findall(r'pref\(\s*"([^"]+)"\s*,\s*([^)]+)\s*\);', txt))
        self.assertEqual(prefs.get("general.config.filename"), '"zen-lite.cfg"')
        self.assertEqual(prefs.get("general.config.obscure_value"), "0")
        self.assertEqual(prefs.get("general.config.sandbox_enabled"), "false")

    def test_zen_lite_cfg_references_loader_marker_and_all_unloader_prefs(self):
        txt = (ROOT / "src" / "zen-lite.cfg").read_text(encoding="utf-8")
        self.assertIn("zenLiteUnloader", txt)
        for key in ("enabled", "after-seconds", "check-seconds", "include-pinned"):
            self.assertIn(key, txt)


if __name__ == "__main__":
    unittest.main()
