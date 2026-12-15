# Report template

Write the report to `.launch-compliance/REPORT.md` with this structure. Keep findings short: one line of "what", evidence, one line of "fix". The user will scan it.

```markdown
# LaunchCompliance report — <project name>

_Generated <YYYY-MM-DD> · LaunchCompliance · This is an automated developer checklist, not legal advice._

## Summary

<One sentence: what the app is and what personal data it handles, from code.>

**Release target and audience** — <confirmed channels, markets, ages and unknowns>

**Before publishing** — <verified blockers by ID and target, or "No confirmed blockers in the areas reviewed". Mention outstanding checks separately.>

| Do first (up to three) | Why it matters | Who acts | How to verify |
|---|---|---|---|
| <ID and action in everyday language> | <consequence> | <code change or publisher task> | <observable result> |

## Policies and publishing

| Page, link or console field | Why it matters here | Status and evidence | Next step |
|---|---|---|---|
| <name and target> | <app feature and relevant rule or recommendation> | <route, URL or unknown> | <fix, draft or confirm> |

<For store releases, compare each applicable label or form answer to the data inventory. Note differences between stores and mark unverified answers.>

## Changes since the saved scan

| Change | Code and disclosure evidence | Correction or follow-up |
|---|---|---|

## Live website

<Signed-out URL, time, observation window, broken destinations and links needing manual review.>

| Before or after which action | Tracker candidates and storage counts | Verified result or limits |
|---|---|---|

## Findings by severity

| Severity | Fail | Partial | Needs input |
|---|---|---|---|
| Critical | n | n | n |
| High | n | n | n |
| Medium | n | n | n |
| Low | n | n | n |

## Data inventory

| Data | Where collected | Where stored | Sent to |
|---|---|---|---|
| Email | signup form `app/signup/page.tsx:11` | `profiles.email` | Supabase, Resend, PostHog |

## Third parties

| Vendor | Purpose | Data sent | Loaded | In privacy policy? |
|---|---|---|---|---|

## Findings

### Critical

#### SEC-01 · Secrets exposed in client code — Fail
- **Evidence:** `lib/supabase.ts:2` uses `NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY` in a client module
- **Risk:** anyone can read and modify every table
- **Fix:** move service-role usage to server-only code, use the anon key on the client, rotate the key in the Supabase dashboard
- **Auto-fixable:** partly (code yes; key rotation is manual)

### High
...

### Medium
...

### Low
...

## Passed
- PRV-xx · <title> — <one-line evidence>

## Not applicable
- SEC-04 · Uploaded files — no file uploads found

## Needs your input
<Only unanswered questions that change the result. Explain what each answer resolves.>

## Next steps
<Offer one concrete next action in the user's language.>
```

Rules:
- Omit unrequested or irrelevant sections. When no baseline exists, say that comparison is unavailable. Include live results only for pages actually tested.
- Replace all examples with verified facts. Keep only relevant pages and console fields. Link official sources beside applicable requirements and state when checked.
- Order findings by severity, then ID.
- Cite a path and line, a verified missing route, a sanitized browser observation or a specific publisher confirmation for each Fail or Partial.
- Mask secrets: variable name plus first 4 characters at most.
- Don't include checks you dropped as false positives.
