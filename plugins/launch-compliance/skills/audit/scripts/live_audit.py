#!/usr/bin/env python3
"""Observe a signed-out web page and its visible policy links with Playwright."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

POLICIES = {
    "privacy": r"privacy|bảo mật|bao-mat",
    "terms": r"\bterms\b|terms-of-|điều khoản|dieu-khoan",
    "cookie": r"cookies?\b",
    "refund": r"refund|returns?\b|hoàn tiền|hoan-tien",
    "deletion": r"(delete|close|remove)[- ](my[- ])?account|account[- ]deletion|xóa tài khoản",
}
# A request to a known host is a lead, including when the request failed.
TRACKERS = {
    "google-analytics.com": "Google Analytics",
    "googletagmanager.com": "Google tags",
    "doubleclick.net": "DoubleClick",
    "connect.facebook.net": "Meta SDK",
    "analytics.tiktok.com": "TikTok",
    "posthog.com": "PostHog",
    "hotjar.com": "Hotjar",
    "clarity.ms": "Clarity",
    "mixpanel.com": "Mixpanel",
    "amplitude.com": "Amplitude",
    "fullstory.com": "FullStory",
    "segment.io": "Segment",
}
CHOICES = {
    "reject": re.compile(r"^(reject all|decline all|reject all cookies|reject non-essential cookies|từ chối tất cả)$", re.I),
    "accept": re.compile(r"^(accept all|accept all cookies|allow all cookies|chấp nhận tất cả)$", re.I),
}
MAX_LINKS = 12


def web_url(url):
    try:
        parts = urlsplit(url)
        if (parts.scheme in ("http", "https") and parts.hostname
                and parts.username is None and parts.password is None and parts.port != 0
                and not re.search(r"[\s\\]", url)):
            return parts
    except ValueError:
        pass
    return None


def safe_url(parts):
    return parts._replace(query="", fragment="").geturl()


def tracker(url):
    parts = web_url(url)
    if parts:
        host = parts.hostname
        if host in ("facebook.com", "www.facebook.com") and parts.path.rstrip("/") == "/tr":
            return "Meta Pixel"
        for domain, provider in TRACKERS.items():
            if host == domain or host.endswith("." + domain):
                return provider
    return None


def collect_links(page):
    # Use rendered anchors, including client-side routes added after hydration.
    links = page.locator("a[href]:visible").evaluate_all("""
        nodes => nodes.map(a => [a.href, a.innerText || a.getAttribute('aria-label') || ''])
    """)
    found = {}
    for href, label in links:
        if not isinstance(href, str):
            continue
        parts = web_url(href)
        text = label + " " + (parts.path + "#" + parts.fragment if parts else "")
        kinds = [k for k, pattern in POLICIES.items() if re.search(pattern, text, re.I)]
        if kinds:
            found[href] = sorted(set(found.get(href, [])) | set(kinds))
    return found


def observe(page, context, settle_ms, events):
    page.wait_for_timeout(settle_ms)
    # Only counts. The report must never store cookie values or raw requests.
    return {"tracker_candidates": sorted(events), "cookie_count": len(context.cookies()),
            "storage_keys": page.evaluate("""() => {
                try { return localStorage.length + sessionStorage.length }
                catch { return null }
            }""")}


def choose(page, choice):
    # Skip ambiguous controls, links, forms and generic 'Accept' buttons.
    controls = page.locator('[role="dialog"], [role="alertdialog"], dialog, '
                            '[id*="cookie" i], [class*="cookie" i], [id*="consent" i], '
                            '[class*="consent" i]').filter(has_text=re.compile(r"cookie|consent|tracking", re.I))
    buttons = controls.get_by_role("button", name=CHOICES[choice]).and_(page.locator("button:visible"))
    if buttons.count() != 1 or buttons.evaluate("b => !!b.form || !!b.closest('a')"):
        return False
    buttons.click(timeout=2000)
    return True


def check_link(context, homepage, url, kinds, error):
    target = web_url(url)
    item = {"policies": kinds, "url": safe_url(target) if target else None}
    if not target:
        return dict(item, status="unsupported")
    if (target.scheme, target.netloc) != (homepage.scheme, homepage.netloc):
        return dict(item, status="external-review")
    if safe_url(target) == safe_url(homepage) and target.query == homepage.query:
        return dict(item, status="same-page-review")
    # Request only the linked document, without following redirects automatically.
    try:
        response = context.request.get(url, max_redirects=0, timeout=6000)
        code = response.status
        response.dispose()
    except error:
        return dict(item, status="unreachable")
    if code in (404, 410):
        state = "broken"
    elif 300 <= code < 400:
        state = "redirect-review"
    elif 200 <= code < 300:
        state = "reachable"
    else:
        state = "http-review"
    return dict(item, status=state, http_status=code)


def visit(browser, url, settle_ms, choice, error):
    context = browser.new_context(accept_downloads=False)
    events = set()

    def record(request):
        name = tracker(request.url)
        if name:
            events.add(name)

    try:
        page = context.new_page()
        page.on("request", record)
        response = page.goto(url, wait_until="domcontentloaded", timeout=15000)
        if not response or not response.ok:
            return {"status": "page-error", "http_status": response.status if response else None}
        initial = observe(page, context, settle_ms, events)
        homepage = web_url(page.url)
        if not homepage:
            return {"status": "unsupported-destination"}
        result = {"status": "observed", "url": safe_url(homepage), "before_choice": initial}
        if choice:
            events.clear()
            if choose(page, choice):
                result["after_click"] = observe(page, context, settle_ms, events)
            else:
                result["status"] = "no-unambiguous-button"
        else:
            links = collect_links(page)
            result["links"] = [check_link(context, homepage, href, kinds, error)
                               for href, kinds in list(links.items())[:MAX_LINKS]]
            result["links_skipped"] = max(0, len(links) - MAX_LINKS)
            result["no_visible_link"] = sorted(set(POLICIES).difference(
                kind for kinds in links.values() for kind in kinds))
        return result
    except error:
        return {"status": "observation-error"}
    finally:
        context.close()


def audit(browser, url, consent=False, settle_ms=1500):
    from playwright.sync_api import Error
    if not web_url(url):
        raise ValueError("Use a complete HTTP(S) page URL without credentials.")
    result = {"page": visit(browser, url, settle_ms, None, Error),
              "observation_ms": settle_ms, "consent": {},
              "note": "Candidates only. Verify page content, actual data sent and applicable consent rules."}
    if consent and result["page"]["status"] == "observed":
        for choice in CHOICES:
            result["consent"][choice] = visit(browser, url, settle_ms, choice, Error)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Public page to visit")
    parser.add_argument("--consent", action="store_true", help="Try reject and accept buttons in separate fresh sessions")
    parser.add_argument("--out", type=Path, help="Save JSON instead of printing it")
    args = parser.parse_args()
    if not web_url(args.url):
        parser.error("Use a complete HTTP(S) page URL without credentials.")
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        parser.error("Install Playwright with python -m pip install playwright and python -m playwright install chromium")
    try:
        with sync_playwright() as driver:
            browser = driver.chromium.launch(channel="chromium")
            try:
                result = audit(browser, args.url, args.consent)
            finally:
                browser.close()
    except (Error, OSError):
        parser.error("Could not run Chromium. Check permissions and run python -m playwright install chromium.")
    data = json.dumps(result, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(data + "\n", encoding="utf-8")
    else:
        print(data)
    if result["page"]["status"] != "observed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
