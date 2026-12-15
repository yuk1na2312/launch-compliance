import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCANNER = ROOT / "plugins/launch-compliance/skills/audit/scripts/detect_signals.py"


class DriftTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.policy = self.root / "privacy.html"
        self.policy.write_text("We collect email.", encoding="utf-8")
        self.code = self.root / "app.tsx"
        self.code.write_text('<input type="email" name="phone" />', encoding="utf-8")
        self.baseline = self.root / ".launch-compliance/policy-baseline.json"

    def scan(self, *args):
        result = subprocess.check_output([sys.executable, str(SCANNER), str(self.root), *args])
        return json.loads(result)["policy_drift"]

    def test_no_implicit_writes_and_invalid_baseline(self):
        self.assertEqual(self.scan()["status"], "no-baseline")
        self.assertFalse(self.baseline.exists())
        self.assertTrue(self.scan("--save-baseline")["saved"])
        self.baseline.write_text("broken", encoding="utf-8")
        self.assertEqual(self.scan()["status"], "invalid-baseline")
        result = subprocess.run([sys.executable, str(SCANNER), str(self.root), "--save-baseline"],
                                capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.baseline.read_text(), "broken")

    def test_stable_snapshot_and_review_lifecycle(self):
        self.scan("--save-baseline")
        saved = self.baseline.read_bytes()
        self.code.write_text('\n\n<input type="email" name="phone" />', encoding="utf-8")
        self.assertEqual(self.scan()["status"], "unchanged")
        self.code.write_text('<input name="phone"/><input name="passport"/>', encoding="utf-8")
        (self.root / "package.json").write_text(
            json.dumps({"dependencies": {"openai": "1", "posthog-js": "1"}}), encoding="utf-8")
        drift = self.scan()
        self.assertEqual(drift["status"], "review")
        changes = {c["fact"]: c for c in drift["changes"]}
        self.assertEqual(changes["field:passport"]["change"], "added")
        self.assertEqual(changes["signal:collects_email"]["change"], "removed")
        self.assertEqual(changes["vendor:OpenAI"]["review"]["privacy"], "unchanged")
        self.assertEqual(changes["vendor:PostHog"]["review"]["cookie"], "not-found")
        self.assertEqual(self.baseline.read_bytes(), saved)
        self.policy.write_text("OpenAI and PostHog. privatevalue", encoding="utf-8")
        self.assertEqual(self.scan("--save-baseline")["documents"]["privacy"], "edited")
        self.assertNotIn("privatevalue", self.baseline.read_text())
        self.assertEqual(self.scan()["status"], "unchanged")
        (self.root / "package.json").unlink()
        self.assertTrue(any(c["change"] == "removed" and c["fact"] == "vendor:OpenAI"
                            for c in self.scan()["changes"]))

    def test_policy_only_changes_do_not_create_fake_behavior(self):
        self.scan("--save-baseline")
        self.policy.write_text("Delete account, newsletter, passport, api.openai.com", encoding="utf-8")
        drift = self.scan()
        self.assertEqual(drift["changes"], [])
        self.assertEqual(drift["documents"]["privacy"], "edited")
        self.policy.unlink()
        self.assertEqual(self.scan()["documents"]["privacy"], "removed")

    def test_cookie_implementation_is_not_a_cookie_policy(self):
        self.scan("--save-baseline")
        api = self.root / "app/api"
        api.mkdir(parents=True)
        (api / "cookies.ts").write_text('res.cookie("language", value)', encoding="utf-8")
        drift = self.scan()
        self.assertEqual(drift["documents"]["cookie"], "not-found")
        self.assertEqual(drift["changes"][0]["fact"], "signal:cookies")

    def test_report_output_stays_separate_from_snapshot(self):
        out = self.root / ".launch-compliance/signals.json"
        args = [sys.executable, str(SCANNER), str(self.root), "--out"]
        subprocess.check_call(args + [str(out), "--save-baseline"])
        self.assertTrue(json.loads(out.read_text())["policy_drift"]["saved"])
        self.assertEqual(self.scan()["status"], "unchanged")
        result = subprocess.run(args + [str(self.baseline)], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.scan()["status"], "unchanged")
