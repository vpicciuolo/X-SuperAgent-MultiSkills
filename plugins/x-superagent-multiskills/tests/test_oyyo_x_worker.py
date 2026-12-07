"""Tests for the OYYO X worker contract."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "oyyo_x_worker.py"
TEST_TEMP_ROOT = Path(__file__).resolve().parent / ".tmp"
TEST_TEMP_ROOT.mkdir(exist_ok=True)
SPEC = importlib.util.spec_from_file_location("oyyo_x_worker", MODULE_PATH)
assert SPEC and SPEC.loader
worker = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = worker
SPEC.loader.exec_module(worker)


class WorkspaceTests(unittest.TestCase):
    def test_init_and_default_mode(self) -> None:
        with tempfile.TemporaryDirectory(dir=TEST_TEMP_ROOT) as directory:
            root = Path(directory)
            result = worker.initialize_workspace(root)
            config = worker.load_config(root)
        self.assertIn("config.json", result["created"])
        self.assertEqual(config["mode"], "manual")
        self.assertEqual(config["scope"], "read")

    def test_browser_assisted_requires_acknowledgement(self) -> None:
        with tempfile.TemporaryDirectory(dir=TEST_TEMP_ROOT) as directory:
            root = Path(directory)
            with self.assertRaisesRegex(ValueError, "acknowledge-browser-risk"):
                worker.set_mode(root, "browser-assisted", "publish")
            config = worker.set_mode(
                root,
                "browser-assisted",
                "publish",
                acknowledge_browser_risk=True,
            )
        self.assertTrue(config["browser_assisted"]["risk_acknowledged"])
        self.assertFalse(config["browser_assisted"]["unattended_loops"])


class QueueTests(unittest.TestCase):
    def test_write_requires_scope_and_approval(self) -> None:
        with tempfile.TemporaryDirectory(dir=TEST_TEMP_ROOT) as directory:
            root = Path(directory)
            worker.initialize_workspace(root)
            with self.assertRaisesRegex(ValueError, "scope 'publish'"):
                worker.add_action(root, "publish_post", "Ship post", content="Exact post")

            worker.set_mode(root, "manual", "publish")
            action = worker.add_action(root, "publish_post", "Ship post", content="Exact post")
            self.assertEqual(action["status"], "pending_approval")
            with self.assertRaisesRegex(ValueError, "ready or approved"):
                worker.finish_action(root, action["id"], "succeeded")
            approved = worker.approve_action(root, action["id"])
            self.assertEqual(approved["status"], "approved")
            finished = worker.finish_action(
                root,
                action["id"],
                "succeeded",
                receipt_url="https://x.com/example/status/1",
            )
            self.assertEqual(finished["status"], "succeeded")
            self.assertTrue(worker.receipts_path(root).is_file())

    def test_duplicate_content_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory(dir=TEST_TEMP_ROOT) as directory:
            root = Path(directory)
            worker.set_mode(root, "manual", "publish")
            worker.add_action(root, "publish_post", "First", content="Same useful idea")
            with self.assertRaisesRegex(ValueError, "duplicate action content"):
                worker.add_action(root, "publish_post", "Again", content=" same   useful IDEA ")

    def test_daily_cap_is_enforced(self) -> None:
        with tempfile.TemporaryDirectory(dir=TEST_TEMP_ROOT) as directory:
            root = Path(directory)
            worker.set_mode(root, "manual", "publish")
            config = worker.load_config(root)
            config["daily_caps"]["reply"] = 1
            worker.write_json(worker.config_path(root), config)
            worker.add_action(
                root,
                "reply",
                "First reply",
                target="https://x.com/a/status/1",
                content="A specific response",
            )
            with self.assertRaisesRegex(ValueError, "daily cap reached"):
                worker.add_action(
                    root,
                    "reply",
                    "Second reply",
                    target="https://x.com/b/status/2",
                    content="A different response",
                )

    def test_read_action_is_ready(self) -> None:
        with tempfile.TemporaryDirectory(dir=TEST_TEMP_ROOT) as directory:
            root = Path(directory)
            worker.initialize_workspace(root)
            action = worker.add_action(root, "inspect_feed", "Inspect current feed")
        self.assertEqual(action["status"], "ready")


if __name__ == "__main__":
    unittest.main()
