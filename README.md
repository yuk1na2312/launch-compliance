# LaunchCompliance

**What should I fix before I publish my app?** Ask your coding agent. LaunchCompliance reads your code, checks a live site when you give it a URL, and explains which policies may need updating.

## Install

In Claude Code, run these commands.

```text
/plugin marketplace add yuk1na2312/launch-compliance
/plugin install launch-compliance@launch-compliance
```

For Codex, Cursor or another compatible agent, copy the [audit](plugins/launch-compliance/skills/audit) and [policy-docs](plugins/launch-compliance/skills/policy-docs) folders into your app's `.agents/skills/` or your agent's skills directory. Start a new session.

## Ask your agent

| Goal | Example prompt |
|---|---|
| Launch review | Can I publish this on Google Play? Show me the first three things to fix. |
| Policy drafts | Draft a privacy policy from my code. Ask me about anything you can't verify. |
| Policy drift | I added PostHog. Compare the app with our last snapshot. Which disclosures changed? |
| Live audit | Check https://example.com for broken policy links and test tracking before and after rejecting or accepting cookies. |

`/launch-compliance:audit` covers privacy, code-level data leaks, terms, billing, consumer protection, accessibility and publishing. Look in `.launch-compliance/REPORT.md` for evidence, fixes and questions only you can answer. Keep this folder out of Git.

`/launch-compliance:policy-docs` drafts privacy, terms, refund, cookie and account deletion pages. Incomplete drafts stay outside public routes.

## Run the tools yourself

From this checkout, set `APP` to the app you want to scan. The repo scanner uses only Python 3.8+.

```bash
APP=examples/vibe-app
TOOLS=plugins/launch-compliance/skills/audit/scripts
python "$TOOLS/detect_signals.py" "$APP" --md --out "$APP/.launch-compliance/signals.json"
```

After reviewing the app and its policies, add `--save-baseline` to that command once. Later scans compare vendors, data fields, features and policy files with the saved snapshot. Use the flag again only to replace the snapshot after review.

The optional live check uses Playwright and Chromium. Replace the example URL with your own page.

```bash
python -m pip install playwright
python -m playwright install chromium
python "$TOOLS/live_audit.py" https://example.com --consent
```

Omit `--consent` to skip button clicks. The audit samples one signed-out page and checks up to 12 visible policy links. External links and redirects need manual review.

These checks flag things to verify. They cannot guarantee legal compliance or store approval.

[How the checks work](plugins/launch-compliance/skills/audit/SKILL.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
