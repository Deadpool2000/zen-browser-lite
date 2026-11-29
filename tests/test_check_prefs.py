import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import check_prefs


class CheckPrefsTests(unittest.TestCase):
    def test_omni_texts_and_known_pref_names_collect_js_and_xpt(self):
        with tempfile.TemporaryDirectory() as tmp:
            inst = Path(tmp)
            (inst / "application.ini").write_text("[App]\nVersion=1.0\n", encoding="utf-8")
            omni = inst / "omni.ja"
            with zipfile.ZipFile(omni, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("modules/prefs.js", 'const p = "dom.ipc.processPrelaunch.enabled";')
                zf.writestr("assets/icon.png", b"\x89PNG\r\n")
            pref_dir = inst / "defaults" / "pref"
            pref_dir.mkdir(parents=True)
            (pref_dir / "custom.js").write_text('pref("network.prefetch-next", false);\n', encoding="utf-8")
            (inst / "libxul.so").write_bytes(b"\x00browser.cache.memory.capacity\x00xx\x00")

            texts = list(check_prefs.omni_texts(omni))
            self.assertEqual(len(texts), 1)
            self.assertIn("dom.ipc.processPrelaunch.enabled", texts[0])

            names = check_prefs.known_pref_names(inst)
            self.assertIn("dom.ipc.processPrelaunch.enabled", names)
            self.assertIn("network.prefetch-next", names)
            self.assertIn("browser.cache.memory.capacity", names)

    def test_main_rejects_bad_usage_and_incomplete_install(self):
        self.assertEqual(check_prefs.main(["check_prefs.py"]), 2)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(check_prefs.main(["check_prefs.py", tmp, str(ROOT / "src/prefs/lite.js")]), 2)
            (Path(tmp) / "application.ini").write_text("[App]\n", encoding="utf-8")
            self.assertEqual(check_prefs.main(["check_prefs.py", tmp, str(ROOT / "src/prefs/lite.js")]), 2)


if __name__ == "__main__":
    unittest.main()
