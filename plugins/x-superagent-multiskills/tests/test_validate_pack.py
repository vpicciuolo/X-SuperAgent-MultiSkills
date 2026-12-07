"""Tests for the OYYO X pack validator."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "validate_pack.py"
SPEC = importlib.util.spec_from_file_location("validate_pack", MODULE_PATH)
assert SPEC and SPEC.loader
validator = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = validator
SPEC.loader.exec_module(validator)


class PackTests(unittest.TestCase):
    def test_pack_is_valid(self) -> None:
        self.assertEqual(validator.validate(), [])


if __name__ == "__main__":
    unittest.main()
