import importlib.util
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
import threading
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/launch-compliance/skills/audit/scripts"
sys.path.insert(0, str(SCRIPTS))
import live_audit


class UrlTests(unittest.TestCase):
    def test_hosts_and_invalid_urls(self):
        self.assertIsNone(live_audit.tracker("https://notposthog.com/example"))
        self.assertIsNone(live_audit.tracker("https://example.org/?q=posthog.com"))
        self.assertEqual(live_audit.tracker("https://us.i.posthog.com/e"), "PostHog")
        for url in ("file:///etc", "https://name:secret@example.org", "http://[", "https://example.org:abc"):
            self.assertIsNone(live_audit.web_url(url))


class Site(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/terms":
            self.send_error(404)
            return
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/terms")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        if self.path == "/cli":
            self.wfile.write(b'<a href="/redirect">Privacy</a>')
            return
        if self.path.startswith("/privacy"):
            self.wfile.write(b"Policy")
            return
        self.wfile.write(b"""
            <a href="/terms">Terms</a>
            <a href="https://external.invalid/refunds">Refunds</a>
            <a hidden href="/cookies">Cookies</a>
            <div role="dialog">Cookie consent
              <button onclick="document.cookie='choice=privatevalue'">Reject all</button>
              <button onclick="new Image().src='https://www.google-analytics.com/g/collect?privatevalue'">Accept all</button>
            </div>
            <script>
                document.cookie='id=privatevalue';
                localStorage.setItem('a','privatevalue');
                new Image().src='https://us.i.posthog.com/e?privatevalue';
                document.body.insertAdjacentHTML("beforeend", '<a href="/privacy?privatevalue">Privacy</a>');
                if (location.pathname === "/ambiguous") {
                  document.querySelector('div').insertAdjacentHTML("beforeend", "<button>Accept all</button>")
                }
            </script>
        """)


@unittest.skipUnless(importlib.util.find_spec("playwright"), "Optional Playwright dependency missing")
class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        driver = sync_playwright().start()
        cls.addClassCleanup(driver.stop)
        cls.browser = driver.chromium.launch(channel="chromium")
        cls.addClassCleanup(cls.browser.close)
        server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
        cls.addClassCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d" % server.server_port

    def run_audit(self, path, consent):
        # Intercept all third-party browser traffic. No real tracking service is contacted.
        class TestBrowser:
            def new_context(inner, **options):
                context = self.browser.new_context(**options)
                context.route("**/*", lambda r: r.continue_() if r.request.url.startswith(self.url + "/") else r.abort())
                return context

        return live_audit.audit(TestBrowser(), self.url + path, consent, settle_ms=150)

    def test_rendered_links_and_isolated_consent(self):
        report = self.run_audit("/?privatevalue", True)
        self.assertNotIn("privatevalue", json.dumps(report))
        page = report["page"]
        self.assertEqual(page["before_choice"]["tracker_candidates"], ["PostHog"])
        self.assertEqual(page["before_choice"]["storage_keys"], 1)
        self.assertIn("cookie", page["no_visible_link"])
        links = {item["policies"][0]: item["status"] for item in page["links"]}
        self.assertEqual(links, {"terms": "broken", "refund": "external-review", "privacy": "reachable"})
        reject = report["consent"]["reject"]
        accept = report["consent"]["accept"]
        self.assertEqual(reject["after_click"]["cookie_count"], 2)
        self.assertEqual(reject["after_click"]["tracker_candidates"], [])
        self.assertEqual(accept["before_choice"]["cookie_count"], 1)
        self.assertEqual(accept["after_click"]["tracker_candidates"], ["Google Analytics"])

    def test_unclear_choice_and_failed_page(self):
        report = self.run_audit("/ambiguous", True)
        self.assertEqual(report["consent"]["accept"]["status"], "no-unambiguous-button")
        failed = self.run_audit("/terms", True)
        self.assertEqual(failed["page"]["http_status"], 404)
        self.assertEqual(failed["consent"], {})

    def test_cli_leaves_redirects_for_review_and_skips_clicks_by_default(self):
        data = subprocess.check_output([sys.executable, str(SCRIPTS / "live_audit.py"), self.url + "/cli"])
        report = json.loads(data)
        self.assertEqual(report["page"]["links"][0]["status"], "redirect-review")
        self.assertEqual(report["consent"], {})
