import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCANNER = ROOT / "plugins/launch-compliance/skills/audit/scripts/detect_signals.py"


def scan(path):
    output = subprocess.check_output([sys.executable, str(SCANNER), str(path)])
    report = json.loads(output)
    return {c["id"]: c for c in report["checks"] if c["status"] != "not-applicable"}


def scan_file(name, content):
    with tempfile.TemporaryDirectory() as directory:
        (Path(directory) / name).write_text(content, encoding="utf-8")
        return scan(directory)


def publishing(checks):
    return {key: c["status"] for key, c in checks.items() if key.startswith("PUB-")}


class PublishingTests(unittest.TestCase):
    def test_web_analytics_without_google_login(self):
        checks = scan(ROOT / "examples/vibe-app")
        self.assertIn("PRV-03", checks)
        self.assertEqual(publishing(checks), {})

    def test_mobile_login_and_email_deletion_are_unverified(self):
        checks = scan(ROOT / "examples/publishing")
        self.assertEqual(publishing(checks), {
            "PUB-01": "needs-input", "PUB-02": "needs-input", "PUB-03": "needs-input",
        })
        self.assertEqual(checks["PRV-08"]["status"], "present-verify")
        self.assertTrue(any("App.tsx:" in e for e in checks["PUB-01"]["evidence"]))

    def test_google_login_through_provider_on_web(self):
        checks = scan_file("login.ts", "auth.signInWithOAuth({ provider: 'google' })")
        self.assertEqual(publishing(checks), {"PUB-01": "needs-input"})
        self.assertIn("PRV-01", checks)
        self.assertIn("LEG-01", checks)

    def test_native_projects_without_accounts(self):
        for name, content, check in [
            ("AndroidManifest.xml", "<manifest><application /></manifest>", "PUB-03"),
            ("project.pbxproj", 'productType = "com.apple.product-type.application"; SDKROOT = iphoneos;', "PUB-02"),
        ]:
            with self.subTest(name=name):
                checks = scan_file(name, content)
                self.assertEqual(publishing(checks), {check: "needs-input"})
                self.assertNotIn("PRV-08", checks)

    def test_flutter_without_native_folders(self):
        checks = scan_file("pubspec.yaml", "dependencies:\n  flutter:\n    sdk: flutter\n")
        self.assertEqual(publishing(checks), {"PUB-02": "needs-input", "PUB-03": "needs-input"})
