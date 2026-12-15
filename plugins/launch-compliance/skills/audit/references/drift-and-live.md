# Policy drift

Run a fresh repo scan. The scanner automatically compares against `.launch-compliance/policy-baseline.json` in the app root. Each app has its own baseline. The JSON result under `policy_drift` describes the comparison **before** any save.

- **no-baseline** — No historical comparison is possible. Compare current code against current policy text, CMS pages or the owner's last reviewed facts. Offer to save a starting point. Never claim a change without earlier evidence.
- **invalid-baseline** — Continue the current code review without claiming historical coverage. Preserve the unreadable snapshot and suggest restoring it from a known good copy.
- **review** — Group related changes such as a new provider and its AI feature. For each addition or removal, verify actual usage and payloads from current call sites. Read the affected pages and linked disclosures. Identify any missing, inaccurate or stale statement and suggest a precise correction. For a removed integration, check retained data before proposing removal of the disclosure. Also review edited or removed policy pages even when the code signals stayed the same.
- **unchanged** — No tracked differences. New uses of an existing SDK, purpose changes, external policy text and provider settings can escape detection. Follow up on changes the user mentions.

An edited file can still be wrong. An unchanged file may already cover the behavior. Use the relevant PRV or LEG check and cite the implementation and policy evidence. Distinguish confirmed mismatches from items needing verification. If only external policies exist, request the applicable URLs or text.

When the user wants to save the reviewed state, run the scanner with `--save-baseline`. It creates or replaces the snapshot. Never auto-accept a mismatch. If a snapshot is unreadable, preserve it and explain how to restore it.

# Live website audit

Use a public, signed-out page the user wants audited. Ask for the URL if missing. Avoid credentials, private links and URLs containing personal data. The command below uses the audit skill's absolute path. Omit `--out` for chat-only reviews.

```bash
python "<skill-dir>/scripts/live_audit.py" "https://example.com/" --out ".launch-compliance/live.json"
```

Add `--consent` when the user requests consent testing. It tries recognizable Reject and Accept buttons separately in fresh sessions. Ordinary visits do not click buttons. Never sign in, submit forms, make purchases or change account settings. Only test explicitly requested pages.

The optional tool needs `python -m pip install playwright` and `python -m playwright install chromium`. If unavailable, use an available browser in a clean session to perform the same observations. If browsing is unavailable, state what remains unverified.

1. Record the target, time and observation window. Report navigation failures, inaccessible links and skipped controls as unverified where appropriate. Avoid raw request URLs, identifiers, cookie values and page dumps.
2. Check visible policy links against the app's needs. A 404 or 410 is a broken destination. Check redirects, external URLs, same-page sections, localized links and missing links manually when in scope. For a reachable page, confirm the rendered text is the expected policy and accessible without login. Watch for empty pages, placeholder content and error pages returning HTTP 200. A missing footer link alone cannot establish a missing policy.
3. Compare `before_choice` with `after_click` for each consent action. Tracker candidates are attempted requests to known hosts during a short window. Verify the purpose, whether data was actually sent, whether the choice took effect and which rules apply using PRV-03. Storage counts alone cannot identify tracking. A skipped button, a blocked request or no observed traffic cannot prove consent handling works.
4. For combined audits, compare deployed disclosures to verified repo changes. Note possible release differences. Cite a sanitized page URL and action alongside code evidence, then give a fix and a repeatable check. Do not duplicate the same issue across sections.
