# Publishing checks (PUB)

Use the user's intended release channel, even if detection missed it. A mobile dependency can belong to a library or a web-only build. A login package can be unused. If the target is unclear, group the possible stores into one question. Skip unrelated channels. Evaluate each confirmed store separately.

Check the linked official guidance for the target release. Cite the relevant page and date checked next to the finding. If offline, label requirements for rechecking. Record unknown console settings, externally hosted pages and untested behavior as **Needs input**. A missing local file alone cannot prove an external page is absent. Never submit forms or change console settings during an audit.

## PUB-01 Google OAuth homepage and policy links — High

**Why.** [Google's production OAuth policy](https://developers.google.com/identity/protocols/oauth2/policies) covers apps using Sign in with Google, including those whose login runs through an authentication provider.

**Verify.** Trace the Google button or authorization request to the production client. Identify who manages that client. Check the public homepage while signed out. Does it identify the product, explain what it does and link to Privacy and Terms? Compare URLs with [Google Auth Platform branding](https://support.google.com/cloud/answer/15549049?hl=en). Ask the owner to confirm domain verification and any unseen branding fields. Don't request credentials.

**Pass when** the homepage works without signing in on a verified domain the operator owns, explains the app, links both documents and uses the same privacy URL as the consent screen on the homepage domain.

**Fix.** Add a short public introduction and working links outside the login guard. Give the owner the exact URLs to compare in Branding. If the domain is unknown, provide route paths and flag the missing host. Check [scope verification](https://developers.google.com/identity/protocols/oauth2/production-readiness/overview) separately if the app requests sensitive or restricted access.

## PUB-02 Apple App Store privacy disclosures — High

**Why.** [App Review Guidelines §5.1](https://developer.apple.com/app-store/review/guidelines/#privacy) and [App Privacy details](https://developer.apple.com/app-store/app-privacy-details/) call for a policy link and disclosures covering the app and its integrated partners.

**Verify.** Find the in-app privacy link and compare its destination with App Store Connect, even for an offline app. Trace data leaving the device, including SDK defaults and backend forwarding. For each data type check purpose, linkage to identity and tracking under Apple's definitions. For personal data sent to third parties, including AI providers, check clear disclosure and explicit permission before sharing (§5.1.2). Check what happens on refusal.

If the app supports account creation, including automatic guest accounts or registration via a website, check [Apple's deletion guidance](https://developer.apple.com/help/app-review/guideline-reference/5-1-1-account-deletion). Users must be able to start deletion in the app. A direct link to complete deletion on the web can work. Support-only email is generally insufficient. Check regulated-industry exceptions and explain ongoing Apple billing separately.

**Pass when** the accessible policy link, App Store Connect URL and App Privacy answers match verified behavior, with any applicable permission and deletion paths confirmed.

**Fix.** Link the policy in Settings, gate personal data sharing on explicit permission where required, and address deletion via PRV-08. Provide proposed App Privacy corrections with evidence for the owner to review.

## PUB-03 Google Play privacy policy and Data safety — High

**Why.** [Google Play's User Data policy](https://support.google.com/googleplay/android-developer/answer/10144311?hl=en) covers apps even when they collect no personal data. The [Data safety form](https://support.google.com/googleplay/android-developer/answer/10787469?hl=en) covers closed testing, open testing and production. Check exemptions such as exclusively internal testing before requiring the form.

**Verify.** Check for policy text or a link in the app and a public, working, non-geofenced, non-editable web page in Play Console. PDFs are unsuitable. Check the policy names the app or listed developer. Compare SDK and backend behavior with the form, including what leaves the device, purposes, collection versus sharing under Play definitions and deletion answers.

For a mobile app offering account creation, even optionally or by linking to signup, check [Play's deletion rules](https://support.google.com/googleplay/android-developer/answer/13327111?hl=en). Verify both an in-app starting point and a web URL in Play Console. The same page can serve both. With the app uninstalled, users must still be able to find the app or developer name and submit a request from that page, for example via a form or email. Check exemptions for offline-only accounts, private deployments and non-mobile devices.

**Pass when** the policy, listing and applicable Data safety answers match verified behavior, and both deletion paths work where required.

**Fix.** Link the policy and, if applicable, the deletion request page in the app. Give the owner the URLs and proposed form corrections. Follow PRV-08 for what actually happens to the data.
