import io
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _build_synthetic_tarball(path: Path) -> None:
    with tarfile.open(path, "w:xz") as tf:
        for d in ("zen", "zen/defaults", "zen/defaults/pref", "zen/browser", "zen/browser/chrome/icons/default"):
            di = tarfile.TarInfo(d)
            di.type = tarfile.DIRTYPE
            di.mode = 0o755
            tf.addfile(di)
        files = [
            ("zen/zen", b"#!/bin/sh\nexit 0\n", 0o755),
            ("zen/application.ini", b"[App]\nVersion=1.25b-test\n", 0o644),
            ("zen/browser/chrome/icons/default/default128.png", b"\x89PNG\r\n\x1a\n", 0o644),
        ]
        for rel, data, mode in files:
            ti = tarfile.TarInfo(rel)
            ti.size = len(data)
            ti.mode = mode
            tf.addfile(ti, io.BytesIO(data))


class InstallOfflineTests(unittest.TestCase):
    def test_install_sh_suite_passes_offline_with_synthetic_tarball(self):
        with tempfile.TemporaryDirectory() as tmp:
            tb = Path(tmp) / "zen.tar.xz"
            _build_synthetic_tarball(tb)
            r = subprocess.run(["bash", str(ROOT / "tests" / "test_install.sh"), str(tb)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + "\n" + r.stderr)

    def test_install_macos_help_and_linux_guard(self):
        help_res = subprocess.run(["bash", str(ROOT / "install-macos.sh"), "--help"],
                                  capture_output=True, text=True)
        self.assertEqual(help_res.returncode, 0)
        self.assertIn("Zen Browser Lite", help_res.stdout)

        guard_res = subprocess.run(["bash", str(ROOT / "install-macos.sh")],
                                   capture_output=True, text=True)
        self.assertNotEqual(guard_res.returncode, 0)
        self.assertIn("macOS", guard_res.stderr)


if __name__ == "__main__":
    unittest.main()
