"""End-to-end checks with fictional data in an isolated workspace."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


PACK = Path(__file__).resolve().parents[1]
ROOT = PACK.parents[1]


class PublicEdition(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name)
        self.worker("mode", "set", "manual", "--scope", "publish", "--account-label", "example")

    def worker(self, *args, error=None):
        result = subprocess.run(
            [sys.executable, str(PACK / "scripts/oyyo_x_worker.py"),
             "--workspace", str(self.workspace), "--json", *args],
            capture_output=True, text=True
        )
        if error:
            self.assertEqual(result.returncode, 2)
            self.assertIn(error, result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_review_uses_snapshot(self):
        source = self.workspace / "draft.txt"
        source.write_text("First version", encoding="utf-8")
        row = self.worker("action", "add", "publish_post", "Snapshot", "--payload-file", str(source))
        source.write_text("Changed", encoding="utf-8")
        review = self.worker("action", "show", row["id"])
        self.assertEqual(review["content"], "First version")
        self.assertEqual(review["payload_file"], "")
        self.worker("action", "approve", row["id"])
        path = self.workspace / "action-queue.json"
        queue = json.loads(path.read_text(encoding="utf-8"))
        queue[0]["content"] = "Unreviewed version"
        path.write_text(json.dumps(queue), encoding="utf-8")
        self.worker("action", "finish", row["id"], "succeeded", error="action changed")
        self.assertFalse((self.workspace / "action-receipts.jsonl").exists())

    def test_account_switch_requires_new_review(self):
        row = self.worker("action", "add", "publish_post", "Post", "--content", "Draft")
        self.worker("action", "approve", row["id"])
        self.worker("mode", "set", "manual", "--scope", "publish", "--account-label", "other")
        self.worker("action", "finish", row["id"], "succeeded", error="account, mode or scope")

    def test_target_required(self):
        for kind in ("reply", "quote_post"):
            self.worker("action", "add", kind, "Missing target", "--content", "Text", error="target")

    def test_empty_text_file_is_rejected(self):
        source = self.workspace / "blank.txt"
        source.write_text("   ", encoding="utf-8")
        self.worker("action", "add", "publish_post", "Empty", "--payload-file", str(source),
                    error="requires --content")

    def test_example_metrics(self):
        result = subprocess.check_output(
            [sys.executable, str(PACK / "scripts/oyyo_x.py"), "analytics",
             str(ROOT / "examples/content-log.csv")], text=True
        )
        rates = json.loads(result)["overall"]["rates"]
        self.assertAlmostEqual(rates["reply_rate"], 0.01)
        self.assertAlmostEqual(rates["follow_per_impression"], 0.005)
