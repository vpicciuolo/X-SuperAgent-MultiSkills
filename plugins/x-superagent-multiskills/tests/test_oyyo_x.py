"""Tests for deterministic OYYO X content tooling."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "oyyo_x.py"
TEST_TEMP_ROOT = Path(__file__).resolve().parent / ".tmp"
TEST_TEMP_ROOT.mkdir(exist_ok=True)
SPEC = importlib.util.spec_from_file_location("oyyo_x", MODULE_PATH)
assert SPEC and SPEC.loader
tool = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = tool
SPEC.loader.exec_module(tool)


class LintTests(unittest.TestCase):
    def test_clean_post(self) -> None:
        result = tool.lint_text("Model routing is infrastructure, not a feature.")
        self.assertTrue(result["ok"])
        self.assertEqual(result["hashtags"], [])

    def test_long_and_hashtag_heavy_post(self) -> None:
        result = tool.lint_text(("x" * 281) + " #AI #Agents #DePIN")
        self.assertFalse(result["ok"])
        self.assertTrue(result["warnings"])


class AnalyticsTests(unittest.TestCase):
    def test_missing_values_remain_missing(self) -> None:
        content = (
            "pillar,format,impressions,likes,replies,reposts,quotes,bookmarks,profile_visits,follows,link_clicks,meaningful_conversations\n"
            "AI,post,100,10,2,1,0,,5,1,,1\n"
            "AI,post,,4,1,0,0,1,,0,2,\n"
        )
        with tempfile.TemporaryDirectory(dir=TEST_TEMP_ROOT) as directory:
            path = Path(directory) / "content.csv"
            path.write_text(content, encoding="utf-8")
            result = tool.analytics(path)
        self.assertEqual(result["overall"]["totals"]["impressions"], 100)
        self.assertEqual(result["overall"]["observed_rows"]["impressions"], 1)
        self.assertAlmostEqual(result["overall"]["rates"]["like_rate"], 0.1)


if __name__ == "__main__":
    unittest.main()
