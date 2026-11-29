import io
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bench"))

import measure


class BenchMeasureTests(unittest.TestCase):
    def test_zen_version_and_stock_extract_from_synthetic_tarball(self):
        with tempfile.TemporaryDirectory() as tmp:
            tb = Path(tmp) / "zen.tar.xz"
            ini = b"[App]\nName=Zen\nVersion=1.99b\n"
            with tarfile.open(tb, "w:xz") as tf:
                ti = tarfile.TarInfo("zen/application.ini")
                ti.size = len(ini)
                tf.addfile(ti, io.BytesIO(ini))

            self.assertEqual(measure.zen_version(tb), "1.99b")
            dest = Path(tmp) / "out"
            dest.mkdir()
            installed = measure.install_variant("stock", tb, dest)
            self.assertEqual(installed, dest / "zen")
            self.assertTrue((installed / "application.ini").is_file())

    def test_memory_mb_handles_empty_or_nonexistent_pids(self):
        self.assertEqual(measure.memory_mb([]), 0.0)
        self.assertEqual(measure.memory_mb([999999999]), 0.0)
        self.assertIn("zenlite.unloader.after-seconds", measure.ZENLITE_USER_JS)


if __name__ == "__main__":
    unittest.main()
