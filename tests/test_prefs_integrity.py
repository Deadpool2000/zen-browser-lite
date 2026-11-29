#!/usr/bin/env python3
"""Static integrity tests for the shipped pref files.

Covers src/prefs/lite.js, src/prefs/max.js and src/zen-lite.cfg. Firefox silently
ignores a malformed pref() line, so a typo would quietly disable a setting. These
tests catch that without needing a Zen Browser download.

Usage: python3 tests/test_prefs_integrity.py
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LITE = REPO / "src" / "prefs" / "lite.js"
MAX = REPO / "src" / "prefs" / "max.js"
CFG = REPO / "src" / "zen-lite.cfg"
PREF_FILES = (LITE, MAX)

# pref("name", value);  where value is a bool, an integer or a double-quoted string.
PREF_LINE = re.compile(
    r'^pref\(\s*"(?P<name>[A-Za-z0-9_.\-]+)"\s*,\s*'
    r'(?P<value>true|false|-?\d+|"(?:[^"\\]|\\.)*")\s*\)\s*;\s*(?://.*)?$'
)
PREF_NAME = re.compile(r"^[a-z0-9_\-]+(\.[A-Za-z0-9_\-]+)+$", re.IGNORECASE)


def code_lines(path: Path):
    """Yield (line_number, text) for every non-blank, non-comment line."""
    for number, line in enumerate(path.read_text("utf-8").splitlines(), start=1):
        stripped = line.strip()
        if stripped and not stripped.startswith("//"):
            yield number, stripped


def parse_prefs(path: Path) -> list[tuple[int, str, str]]:
    prefs = []
    for number, text in code_lines(path):
        match = PREF_LINE.match(text)
        if match:
            prefs.append((number, match["name"], match["value"]))
    return prefs


def as_dict(path: Path) -> dict[str, str]:
    return {name: value for _, name, value in parse_prefs(path)}


class PrefFileSyntax(unittest.TestCase):
    def test_files_exist_and_are_plain_utf8_without_crlf_or_tabs(self):
        for path in (*PREF_FILES, CFG):
            with self.subTest(file=path.name):
                self.assertTrue(path.is_file())
                raw = path.read_bytes()
                raw.decode("utf-8")
                self.assertNotIn(b"\r", raw, "CRLF line endings are not allowed")
                self.assertNotIn(b"\t", raw, "use spaces, not tabs")

    def test_every_code_line_is_a_valid_pref_call(self):
        for path in PREF_FILES:
            with self.subTest(file=path.name):
                for number, text in code_lines(path):
                    self.assertRegex(
                        text, PREF_LINE, f"{path.name}:{number} is not a valid pref(): {text!r}"
                    )

    def test_pref_names_are_dotted_identifiers(self):
        for path in PREF_FILES:
            for number, name, _ in parse_prefs(path):
                with self.subTest(file=path.name, line=number):
                    self.assertRegex(name, PREF_NAME)

    def test_values_have_the_right_type_for_known_prefs(self):
        for path in PREF_FILES:
            prefs = as_dict(path)
            for name, value in prefs.items():
                with self.subTest(file=path.name, pref=name):
                    if name.endswith((".enabled", ".include-pinned")) or name in {
                        "fission.autostart",
                        "browser.newtab.preload",
                        "network.prefetch-next",
                        "network.dns.disablePrefetch",
                        "browser.tabs.unloadOnLowMemory",
                    }:
                        self.assertIn(value, ("true", "false"))
                    else:
                        self.assertRegex(value, r"^-?\d+$", "numeric pref must be an integer")

    def test_numeric_prefs_are_not_negative(self):
        for path in PREF_FILES:
            for name, value in as_dict(path).items():
                if re.fullmatch(r"-?\d+", value):
                    with self.subTest(file=path.name, pref=name):
                        self.assertGreaterEqual(int(value), 0)

    def test_no_user_pref_or_sticky_pref_calls(self):
        # user_pref() would override about:config choices; sticky_pref() would too.
        for path in (*PREF_FILES, CFG):
            with self.subTest(file=path.name):
                text = path.read_text("utf-8")
                self.assertNotRegex(text, r"(?m)^\s*(user_pref|sticky_pref)\s*\(")

    def test_no_duplicate_pref_keys_per_file(self):
        for path in PREF_FILES:
            with self.subTest(file=path.name):
                seen: dict[str, int] = {}
                for number, name, _ in parse_prefs(path):
                    self.assertNotIn(
                        name, seen, f"{path.name}:{number} repeats {name} (first on line {seen.get(name)})"
                    )
                    seen[name] = number

    def test_each_file_defines_at_least_one_pref(self):
        for path in PREF_FILES:
            with self.subTest(file=path.name):
                self.assertGreater(len(parse_prefs(path)), 5)


class PrefStructure(unittest.TestCase):
    def test_both_files_start_with_a_comment_header(self):
        for path in PREF_FILES:
            with self.subTest(file=path.name):
                first = path.read_text("utf-8").splitlines()[0]
                self.assertTrue(first.startswith("// Zen Browser Lite"), first)

    def test_both_files_use_the_same_section_headings_order(self):
        heading = re.compile(r"^// --- (.+?) -+$", re.MULTILINE)
        lite = heading.findall(LITE.read_text("utf-8"))
        max_ = heading.findall(MAX.read_text("utf-8"))
        self.assertTrue(lite and max_)
        self.assertEqual(lite, max_)

    def test_every_lite_pref_is_also_set_by_max(self):
        # "max" is documented as "lite, pushed further".
        missing = set(as_dict(LITE)) - set(as_dict(MAX))
        self.assertFalse(missing, f"lite prefs missing from max: {sorted(missing)}")

    def test_unloader_prefs_are_identical_in_shape(self):
        own = lambda p: sorted(n for n in as_dict(p) if n.startswith("zenlite.unloader."))
        self.assertEqual(
            own(LITE),
            [
                "zenlite.unloader.after-seconds",
                "zenlite.unloader.check-seconds",
                "zenlite.unloader.enabled",
                "zenlite.unloader.include-pinned",
            ],
        )
        self.assertEqual(own(LITE), own(MAX))

    def test_unloader_thresholds_respect_the_cfg_minimums(self):
        cfg = CFG.read_text("utf-8")
        min_check = int(re.search(r"MIN_CHECK_SECONDS\s*=\s*(\d+)", cfg)[1])
        min_after = int(re.search(r"MIN_AFTER_SECONDS\s*=\s*(\d+)", cfg)[1])
        for path in PREF_FILES:
            prefs = as_dict(path)
            with self.subTest(file=path.name):
                self.assertGreaterEqual(int(prefs["zenlite.unloader.check-seconds"]), min_check)
                self.assertGreaterEqual(int(prefs["zenlite.unloader.after-seconds"]), min_after)

    def test_every_unloader_pref_the_cfg_reads_is_shipped(self):
        cfg = CFG.read_text("utf-8")
        read = set(re.findall(r'pref(?:Int|Bool)\(\s*"([a-z\-]+)"', cfg))
        self.assertTrue(read)
        for path in PREF_FILES:
            shipped = {n.removeprefix("zenlite.unloader.") for n in as_dict(path) if n.startswith("zenlite.unloader.")}
            with self.subTest(file=path.name):
                self.assertEqual(read, shipped)

    def test_lite_keeps_site_isolation_and_max_turns_it_off(self):
        self.assertNotIn("fission.autostart", as_dict(LITE))
        self.assertEqual(as_dict(MAX).get("fission.autostart"), "false")

    def test_max_is_never_less_aggressive_than_lite(self):
        lite, max_ = as_dict(LITE), as_dict(MAX)
        for name in (
            "zenlite.unloader.after-seconds",
            "zenlite.unloader.check-seconds",
            "browser.cache.memory.capacity",
            "image.mem.surfacecache.max_size_kb",
            "browser.sessionhistory.max_total_viewers",
            "browser.tabs.min_inactive_duration_before_unload",
        ):
            with self.subTest(pref=name):
                self.assertLessEqual(int(max_[name]), int(lite[name]))
        self.assertGreaterEqual(
            int(max_["browser.low_commit_space_threshold_percent"]),
            int(lite["browser.low_commit_space_threshold_percent"]),
        )

    def test_max_header_documents_the_site_isolation_tradeoff(self):
        text = MAX.read_text("utf-8")
        self.assertIn("SITE ISOLATION", text)
        self.assertIn("FISSION", text)


class CfgFile(unittest.TestCase):
    def test_cfg_has_balanced_brackets_outside_strings_and_comments(self):
        pairs = {")": "(", "]": "[", "}": "{"}
        stack: list[str] = []
        text = CFG.read_text("utf-8")
        i, n = 0, len(text)
        while i < n:
            ch = text[i]
            if text.startswith("//", i):
                i = text.find("\n", i)
                if i < 0:
                    break
            elif ch in "\"'`":
                quote = ch
                i += 1
                while i < n and text[i] != quote:
                    i += 2 if text[i] == "\\" else 1
            elif ch in "([{":
                stack.append(ch)
            elif ch in ")]}":
                self.assertTrue(stack and stack.pop() == pairs[ch], f"unbalanced {ch!r} at offset {i}")
            i += 1
        self.assertEqual(stack, [], "unclosed brackets in zen-lite.cfg")

    def test_cfg_does_not_set_prefs_that_belong_in_the_prefs_files(self):
        # Prefs are shipped via src/prefs/*.js so users can reset them in about:config.
        self.assertEqual(parse_prefs(CFG), [])

    def test_cfg_only_reads_prefs_in_the_unloader_namespace(self):
        text = CFG.read_text("utf-8")
        for match in re.finditer(r"Services\.prefs\.\w+\(\s*([^,)]+)", text):
            with self.subTest(arg=match[1]):
                self.assertEqual(match[1].strip(), "PREFIX + name")
        self.assertIn('const PREFIX = "zenlite.unloader.";', text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
