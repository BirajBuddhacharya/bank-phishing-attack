# Security Findings Report

> **Public-mirror note:** the recipient mailbox embedded in the form action is
> redacted below. Scope, evidence, and request details are otherwise unchanged.

**Generated:** 2026-11-26T10:28:39.693447+00:00
**Total Findings:** 7

## Executive Summary

This assessment identified **7** security findings:

- **CRITICAL**: 1
- **HIGH**: 1
- **MEDIUM**: 1
- **LOW**: 2
- **INFO**: 2

**Immediate attention required** for 2 critical/high severity finding(s) that pose significant risk.

**Average CVSS Score:** 5.6 | **Highest CVSS Score:** 9.3

---

## Findings

### 1. Credential harvesting page impersonating Global IME Bank

| Field | Value |
|-------|-------|
| **Severity** | CRITICAL |
| **CVSS** | 9.3 |
| **CWE** | CWE-522 |
| **Endpoint** | `https://globalimebank.vercel.app/` |
| **Parameter** | `form action` |
| **Status** | confirmed |

**Description:**
The deployment at https://globalimebank.vercel.app/ is a single static page titled 'KYC Submission' that presents the Global IME Bank name, the bank's real logo hotlinked from gibl-assets.gibl.com.np, and a form collecting First Name, Last Name, Date of Birth, Mobile Number, account password and 4-digit transaction PIN. The form action is https://formsubmit.co/[redacted-email] with hidden fields _subject='KYC Demo Submission' and _captcha=false, so submitted values are relayed by FormSubmit.co as an email to an unaffiliated personal Gmail mailbox. The page has no relationship to Global IME Bank's real online-banking domain (globalimebank.com), no privacy notice, no regulatory footer and no legitimate financial workflow. Anyone who reaches the page and fills it in hands live banking credentials to a third party.

**Impact:**
Full compromise of victim retail-banking accounts: the password and transaction PIN are sufficient to authenticate and authorise funds transfers on Global IME Bank's mobile/internet banking. Also mass PII (name, DOB, mobile) and a credential corpus for reuse against other services. Reputational and regulatory exposure for the impersonated bank.

**Remediation:**
Take the deployment down. Report the URL to Vercel abuse and to the FormSubmit.co operator. Report the destination mailbox to Google. Notify Global IME Bank's fraud team so the URL can be blocklisted. There is no code fix: the page has no legitimate use.

**Proof of Concept:**
```
GET https://globalimebank.vercel.app/ -> single 2863-byte document whose only form is <form action="https://formsubmit.co/[redacted-email]" method="POST"> with hidden _subject='KYC Demo Submission' and _captcha=false, and inputs named 'First Name', 'Last Name', 'Date of Birth', 'Mobile Number', 'passwords', 'pin'. No submission was performed against the relay: the sink is outside the authorised scope, so the finding rests on the served markup.
```

**Evidence:**

- **[POC]** GET https://globalimebank.vercel.app/ -> <form action="https://formsubmit.co/[redacted-email]" method="POST"> containing hidden _subject=KYC Demo Submission, hidden _captcha=false, and inputs named 'First Name','Last Name','Date of Birth','Mobile Number','passwords','pin'.
- **[NOTE]** Logo is hotlinked to https://gibl-assets.gibl.com.np/uploads/About US/global-ime-logo-svg.svg (the genuine bank CDN), which is the only brand asset on the page.
- **[NOTE]** Deployment metadata observed: server: Vercel, last-modified 2026-11-26T10:13:06Z, x-vercel-cache HIT, single document of 2863 bytes, no JavaScript, no backend.

---

### 2. Password and transaction PIN fields render in cleartext (no input masking)

| Field | Value |
|-------|-------|
| **Severity** | HIGH |
| **CVSS** | 6.5 |
| **CWE** | CWE-549 |
| **Endpoint** | `/` |
| **Parameter** | `passwords, pin` |
| **Status** | confirmed |

**Description:**
Both secret inputs are declared without a type attribute, so the browser treats them as type=text. DOM inspection returns type 'text' for input[name=passwords] and input[name=pin], and a screenshot taken after typing shows the dummy password 'DummyPass123!' and PIN '4711' rendered in plain characters on screen. Neither field sets autocomplete, maxlength or pattern.

**Impact:**
Anyone looking over the user's shoulder, screen-sharing, or capturing the screen (helpdesk session, malware screen-grabber, in-store camera) reads the banking password and transaction PIN directly. Browsers also persist type=text values in form-history autofill, so the credentials are cached and re-suggested on the same device and can be recovered from the profile store.

**Remediation:**
Declare type="password" on both secret inputs, add autocomplete="off" (or current-password for the login case), and cap the PIN with inputmode="numeric" maxlength=4 pattern="[0-9]{4}".

**Evidence:**

- **[NOTE]** document.querySelector('input[name=passwords]').type === 'text'; document.querySelector('input[name=pin]').type === 'text'. Screenshot evidence: evidence/plaintext-password-pin.png (captured in the engagement workspace from the rendered page).

---

### 3. Clickjacking: credential form has no anti-framing control

| Field | Value |
|-------|-------|
| **Severity** | MEDIUM |
| **CVSS** | 5.4 |
| **CWE** | CWE-1021 |
| **Endpoint** | `/` |
| **Status** | confirmed |

**Description:**
Responses carry no X-Frame-Options and no Content-Security-Policy frame-ancestors directive, and the form sets no frame-busting JavaScript. The page was successfully rendered inside a cross-origin iframe (a data: URL document framing https://globalimebank.vercel.app/), so any site can overlay it and capture or relay the credentials a victim types.

**Impact:**
An attacker page can transparently overlay the real credential form and use clickjacking/decoys to have the victim submit, or simply frame it under their own branding to increase trust. Combined with finding #1 the framing turns an already hostile form into an embeddable widget.

**Remediation:**
Send Content-Security-Policy: frame-ancestors 'none' (or a tight allow-list) and X-Frame-Options: DENY.

**Evidence:**

- **[NOTE]** Verified: navigating to a data: URL containing <iframe src="https://globalimebank.vercel.app/" width=900 height=1000> rendered the full KYC form inside the frame with no refusal. Screenshot: evidence/clickjacking-frame.png.

---

### 4. Wildcard CORS header on the impersonation page

| Field | Value |
|-------|-------|
| **Severity** | LOW |
| **CVSS** | 3.1 |
| **CWE** | CWE-942 |
| **Endpoint** | `https://globalimebank.vercel.app/` |
| **Parameter** | `N/A` |
| **Status** | confirmed |

**Description:**
Every response from the in-scope origin carries Access-Control-Allow-Origin: *. Confirmed with GET / using Origin: https://evil.example (ACAO: * returned) and with an OPTIONS preflight using the same attacker Origin (204, no ACAO reproduced and no Access-Control-Allow-Credentials, so no credentialed cross-origin read is possible). The page itself serves one unauthenticated static HTML document and sets no session cookie, so the practical impact is close to nil; the control is nevertheless wrong and would become exploitable the moment real data is served from the same origin.

**Impact:**
Minimal in isolation. It does signal that the origin has no per-origin policy, so any future authenticated content added under the same deployment would be readable from arbitrary sites.

**Remediation:**
Replace the wildcard with an explicit allow-list; drop the header entirely on pages that are never consumed cross-origin.

**Proof of Concept:**
```
GET / with header 'Origin: https://evil.example' returns 'access-control-allow-origin: *'. OPTIONS / with the same Origin returns 204 with no ACAO and no allow-credentials header.
```

---

### 5. Missing Content-Security-Policy, X-Content-Type-Options, Referrer-Policy and Permissions-Policy

| Field | Value |
|-------|-------|
| **Severity** | LOW |
| **CVSS** | 3.7 |
| **CWE** | CWE-693 |
| **Endpoint** | `/` |
| **Status** | confirmed |

**Description:**
Response headers contain only access-control-allow-origin, cache-control, content-disposition, content-type, etag, last-modified, server, strict-transport-security (max-age=63072000; includeSubDomains; preload) and the x-vercel-* pair. There is no Content-Security-Policy, no X-Content-Type-Options: nosniff, no Referrer-Policy, no Permissions-Policy, no X-Frame-Options and no Cross-Origin-Opener-Policy. HSTS is present and HTTP requests receive a 308 redirect to https. There is also no meta http-equiv CSP in the document.

**Impact:**
Reduced defence in depth: no CSP to constrain injected or third-party content on a page that solicits banking credentials, no nosniff against content-type confusion on 404 plain-text responses, and no referrer policy so the URL is sent in full to the hotlinked bank CDN and to formsubmit.co.

**Remediation:**
Add Content-Security-Policy (default-src 'self'; img-src https://gibl-assets.gibl.com.np; form-action https://<the intended recipient>), X-Content-Type-Options: nosniff, Referrer-Policy: no-referrer, Permissions-Policy denying camera/microphone/geolocation.

---

### 6. Anti-automation disabled on the form-submission endpoint (_captcha=false)

| Field | Value |
|-------|-------|
| **Severity** | INFO |
| **CWE** | CWE-799 |
| **Endpoint** | `/` |
| **Parameter** | `_captcha` |
| **Status** | confirmed |

**Description:**
The rendered form carries <input type="hidden" name="_captcha" value="false">, which instructs FormSubmit.co to skip its CAPTCHA for this form. There is no client-side or server-side challenge, no rate limiting and no proof-of-work on the page. Exploitation requires POSTing to formsubmit.co, which is outside the authorised scope, so this was not actively exercised.

**Impact:**
The relay endpoint can be driven by a script: an attacker can flood the destination mailbox with arbitrary 'KYC submission' emails (mailbox denial of service, loss of the real submissions among noise) and can also use the form as an open redirect-free email relay that appears to originate from a bank-branded page.

**Remediation:**
Enable FormSubmit CAPTCHA (_captcha=true) or an equivalent challenge, add per-IP rate limiting at the edge, and validate submissions server-side.

---

### 7. No server-side validation on submitted KYC data

| Field | Value |
|-------|-------|
| **Severity** | INFO |
| **CWE** | CWE-602 |
| **Endpoint** | `/` |
| **Parameter** | `Mobile Number, Date of Birth` |
| **Status** | confirmed |

**Description:**
The deployment is a static document with no JavaScript and no backend. All constraints are HTML attributes (required on every field, type=date on Date of Birth). Mobile Number is type=text with no pattern, maxlength or inputmode, so any string is accepted, and there is no format check on the PIN (type=text, no maxlength or pattern). Because the submission is a direct cross-origin POST to FormSubmit.co there is no server-side component of this application able to enforce anything.

**Impact:**
Junk and mis-formatted data reach the destination mailbox unchecked, and the absence of any server-side component means there is no audit trail, no logging, and no way to detect or stop abuse from the application side.

**Remediation:**
If this form were legitimate, validate and normalise on a controlled backend (mobile E.164 with pattern, PIN exactly 4 digits), and log submissions server-side. As the page is not legitimate, the fix is removal.

---

## Scope, Methodology and Limitations

### Target and authorisation

| Item | Value |
|------|-------|
| In scope | `https://globalimebank.vercel.app/` (scope entry: domain `globalimebank.vercel.app`, url `https://globalimebank.vercel.app/`) |
| Out of scope, not touched | `https://formsubmit.co/*` (the form sink), `gibl.com.np` and `gibl-assets.gibl.com.np` (the impersonated bank and its CDN), `globalimebank.com` |
| Requests made to the target | ~45 (document fetch, 20-path discovery probe, header/CORS checks, in-browser rendering, framing test) |
| Destructive or state-changing requests | none submitted to any endpoint |

Every request to the target was preceded by `scope.py check --url`. The FormSubmit relay was never POSTed to, so no mail was generated at the destination mailbox and no data was planted downstream.

### Stack detected

`Server: Vercel`, `X-Vercel-Cache: HIT`, static hosting of one hand-written HTML document (2863 bytes) with an inline `<style>` block, **zero JavaScript**, zero dependencies, no package manifest, no framework fingerprint, no backend route. `X-Vercel-Id` and `X-Vercel-Mitigated: challenge` observed on a non-browser client indicate the project sits behind the Vercel Security Checkpoint; a real browser session resolves it normally.

Because the deployment has no dependency tree and no disclosed software versions beyond the Vercel edge, the CVE-research and dependency-audit playbooks have no material to work with. The Vercel platform version is not operator-controlled and not disclosed, so no CVE claim is made against it.

### Analysis performed

- Static review of the served document: form action, hidden fields, input types, attribute-level validation, absence of client-side script.
- Rendered-DOM inspection in a real browser: input `type` resolution, `autocomplete`/`maxlength`/`pattern`, computed form target, script and iframe inventory.
- Live header audit: HSTS, CSP, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, `X-Frame-Options`, `Cross-Origin-Opener-Policy`, plus scheme downgrade behaviour.
- CORS behaviour: `GET` with attacker `Origin`, `OPTIONS` preflight with `Access-Control-Request-Method`/`-Headers`, credential-header check.
- Content discovery: 20 well-known paths (admin, login, API, config, VCS, security.txt, sitemap, robots, favicon) — all 404 except `/` and `/index.html`.
- Framing test: cross-origin `data:` document iframing the target.
- Credential-field exposure test with dummy values (`DummyPass123!` / `4711`), screenshot captured and stored.

### Not run, and why

| Check | Status |
|-------|--------|
| SQLi, NoSQLi, LDAP, SSTI, command injection, SSRF, deserialisation | Not applicable — no server-side code, no database, no query interface, no URL-accepting parameter |
| IDOR / BOLA / privilege escalation / forced browsing | Not applicable — no accounts, roles, sessions or protected routes |
| JWT, session fixation, password reset, brute force, default credentials | Not applicable — the target issues no token, cookie or login endpoint |
| Dependency CVE scan (`npm audit`, `pip-audit`, `semgrep`, `gitleaks`) | Not run — no manifest, lockfile or source tree is exposed; the deployment is a single static document. `curl` was also unavailable in the sandbox, so raw HTTP was issued through `urllib`/the browser instead. |
| Submission-flow behaviour at the sink | Not run by design — `formsubmit.co` is outside the authorised scope |
| TLS cipher enumeration | Not run — edge termination is Vercel-managed; only HSTS and the HTTP→HTTPS 308 redirect were observed |

Test-case ledger: 49 cases, 6 passed, 6 failed, 37 skipped with reasons recorded in `project.db`.

### What this target actually is

This is not a banking application, and the report should be read accordingly. It is a **brand-impersonation and credential-harvesting page** — bank name, genuine bank logo, "KYC Submission" framing, and a form that asks for an account password and a 4-digit transaction PIN and forwards both to `formsubmit.co` addressed to a personal Gmail mailbox. Findings 2–7 are the technical supporting detail of that one fact; finding 1 is the engagement's actual result.

### Recommended immediate action

1. Submit the URL to Vercel abuse (`abuse@vercel.com`) for takedown — the deployment is on their infrastructure.
2. Report the FormSubmit form and the destination mailbox to FormSubmit.co and to Google.
3. Notify Global IME Bank's fraud/security team so the URL is blocklisted and customers warned.
4. If the deployment belongs to the client and was intended as a demo, it must be deleted, not fixed: there is no legitimate configuration of a page that collects and relays banking passwords.
