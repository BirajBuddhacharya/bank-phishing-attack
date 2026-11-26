# Penetration Test Report — khalti-kyc.vercel.app

**Engagement:** Khalti KYC Pentest
**Client:** Khalti KYC (vercel.app deployment)
**Assessor:** QA Engineer
**Assessment date:** 2026-11-26
**Methodology:** OWASP Top 10 2021 / OWASP API Security Top 10 2023, grey-box (source-of-truth = shipped JS bundles), black-box against the live API

---

## Scope

| Target | Description |
|--------|-------------|
| `https://khalti-kyc.vercel.app/` | React 19.2.7 + React Router SPA (login, signup, KYC submission, dashboard, admin console) |
| `https://mprsanwpuxtiwklvftfg.supabase.co/` | Supabase project backing the app: GoTrue auth (`/auth/v1`), PostgREST (`/rest/v1`), Storage (`/storage/v1`) |

**Authorized entry point for both targets:** `scope.py check --url` was run before the first request; both URLs matched the engagement scope list.

### Application model

- Identity: GoTrue email/password. The signup form silently converts the applicant's phone number into the account address `<phone>@khalti.cfd`; there is no phone or email verification step.
- Data: `public.profiles`, `public.kyc_submissions`, `public.user_roles`, `public.otp_verifications`.
- Documents: four Storage buckets — `kyc-id-front`, `kyc-id-back`, `kyc-passports`, `kyc-selfies` — written by the client with `storage.upload()` and published with `getPublicUrl()`.
- Authorization is intended to be enforced by Postgres Row Level Security (RLS) because the React client talks to PostgREST directly with the public anon key.

### Not in scope / out of reach

- Supabase platform internals, Vercel edge infrastructure, and Khalti's real production domains (`khalti.com`, `khalti.com.np`) were not touched.
- No source repository, CI configuration, or server role credential was available, so testing was grey-box from the shipped bundles plus black-box at the API.

---

## Summary

| Severity | Count |
|----------|-------|
| CRITICAL | 1 |
| HIGH | 4 |
| MEDIUM | 3 |
| LOW | 2 |
| **Total** | **10** |

The deployment does not survive basic authorization review at the storage layer. The identity documents of every applicant — national ID front and back, passports, and biometric selfies — are stored in **public** buckets and are downloadable by an anonymous browser with a single GET. A self-registered account is enough to enumerate every applicant's folder and filenames across all four buckets, turning that public-bucket misconfiguration into systematic, complete exfiltration of the platform's KYC dataset.

Separately, the KYC decision itself is not protected: an applicant can write `status = "approved"` and fabricate the reviewer's `admin_notes` on their own submission through the REST API, so the human review step — the whole point of a KYC product — can be skipped entirely. Passwords are additionally stored in cleartext in `public.profiles` and displayed to reviewers.

Table-level RLS on `profiles`, `kyc_submissions`, `user_roles` and `otp_verifications` is otherwise correctly implemented and resisted cross-user reads, writes, deletes and role escalation. The failures are concentrated in Storage policies and in trusting the client for workflow and validation decisions.

**Blocking issues before any further use of real applicant data:** findings 1–5.

---

## What was tested and refuted

These candidates were investigated and did **not** become findings. They are listed so the negative result is on record.

| Candidate | Verdict |
|-----------|---------|
| Public anon key and Supabase URL in the JS bundle | Not a finding — the anon key is public by design; RLS is what protects the data. Kept in the report only as context. |
| IDOR / cross-user read on `profiles`, `kyc_submissions`, `user_roles`, `otp_verifications` | Refuted — anon and ordinary-user reads return only the caller's row (`content-range: 0-0/1`), cross-user PATCH and DELETE return `[]`. |
| Privilege escalation by inserting into `user_roles` | Refuted — HTTP 403, `new row violates row-level security policy for table "user_roles"`. |
| Missing rate limiting on authentication | Refuted — after roughly 35 attempts GoTrue returns 429 with `x-sb-error-code: over_request_rate_limit`. |
| CORS trust of arbitrary origin | Refuted as exploitable — PostgREST/storage reflect any `Origin`, but never send `Access-Control-Allow-Credentials`, and auth is a bearer token that a hostile origin cannot read. |
| JWT `alg:none` / weak HMAC secret | Refuted — access tokens are ES256 with `kid` (asymmetric, GoTrue signing keys), 1-hour expiry, no `alg:none` acceptance. |
| SQL injection (error/boolean/time) | Not applicable — no SQL surface; PostgREST exposes parameterized filters only. |
| Reflected / stored / DOM XSS | Refuted — query strings are not reflected, applicant fields are rendered by React (auto-escaped), and uploaded HTML/SVG is served as `text/plain` / `image/svg+xml` with `content-disposition: attachment` and `X-Content-Type-Options: nosniff`. |
| Prompt-injection style abuse of the admin console from the applicant side | Not applicable to this target. |
| Known CVEs in detected components | None identified for React 19.2.7, supabase-js v2, or the Vercel edge. `semgrep`, `gitleaks`, `npm audit` etc. were **not run** — no source tree was in scope, so no dependency manifest or lockfile was available. |

---

## Test data created during the assessment

The engagement created real artifacts in the client's environment. They must be removed with a **service-role key**, because the Storage policies grant authenticated users INSERT and SELECT but deny DELETE.

| Artifact | Detail |
|----------|--------|
| Accounts | `qa.pentest.a.*@example.com`, `qa.pentest.b.*@example.com`, `qa.weak.*@khalti.cfd`, `qa.rl.1-25.*@khalti.cfd`, `+9779800000001@khalti.cfd` (created by the rate-limit and identifier-squatting tests, ~29 accounts) |
| Storage objects (NOT deletable by the author) | `kyc-id-front/<uid>/pentest-test.png`, `<uid>/pentest-xss.svg`, `<uid>/pentest-x.html` — still publicly retrievable at the time of writing |
| `kyc_submissions` row | The self-approved test row was deleted by the tester (HTTP 204). |
| `profiles` row | `qa.pentest.a` carries the test value in the `password` column (left in place as evidence of finding 4). |

No production applicant record, document, or account belonging to a third party was modified or deleted.

---

# Security Findings Report

**Generated:** 2026-11-26T05:30:20.432700+00:00
**Total Findings:** 10

## Executive Summary

This assessment identified **10** security findings:

- **CRITICAL**: 1
- **HIGH**: 4
- **MEDIUM**: 3
- **LOW**: 2

**Immediate attention required** for 5 critical/high severity finding(s) that pose significant risk.

**Average CVSS Score:** 6.4 | **Highest CVSS Score:** 9.4

---

## Findings

### 1. KYC identity documents stored in public Supabase buckets (unauthenticated download)

| Field | Value |
|-------|-------|
| **Severity** | CRITICAL |
| **CVSS** | 9.4 |
| **CWE** | CWE-200 |
| **Endpoint** | `https://mprsanwpuxtiwklvftfg.supabase.co/storage/v1/object/public/{kyc-id-front,kyc-id-back,kyc-passports,kyc-selfies}` |
| **Status** | confirmed |

**Description:**
All four KYC document buckets used by the app (kyc-id-front, kyc-id-back, kyc-passports, kyc-selfies) are public. The upload service calls storage.getPublicUrl() and stores that permanent URL in kyc_submissions. Any party, with no account and no API key, can download any document whose object path is known. Verified by downloading another user's selfie (1,350,173 bytes JPEG, HTTP 200) and ID-front image (1,774 bytes PNG, HTTP 200) with zero credentials.

**Impact:**
Full disclosure of government ID images, passports and biometric selfies for every user who submitted KYC. This is a single-request, mass-scale PII breach (identity theft, SIM-swap and loan fraud, biometric exposure) and a reportable data-protection incident. Object paths are directly obtainable through the storage enumeration issue (finding 2), so exposure is trivially discoverable, not theoretical.

**Remediation:**
Set all four buckets to private (public=false). Replace getPublicUrl() with createSignedUrl() using short TTLs (60-300s) and serve documents only to the authenticated owner or an admin via a server-side function. Purge/rotate existing public URLs, and treat every document already stored as compromised.

**Proof of Concept:**
```
curl -sS -o out.jpg -w '%{http_code}' 'https://mprsanwpuxtiwklvftfg.supabase.co/storage/v1/object/public/kyc-selfies/<other-user-uuid>/1782715147190-image.jpg'  # -> 200, 1350173 bytes, no Authorization header
```

**Evidence:**

- **[REQUEST]** 2
- **[NOTE]** Unauthenticated GET of another user's ID-front document returns HTTP 200 (1,693 bytes recorded; live re-check 1,774 bytes) with no apikey and no Authorization header. Same result for kyc-selfies (1,350,173 bytes JPEG).
- **[REQUEST]** 1
- **[NOTE]** Raw SPA entry point / and /login return only HSTS - no CSP or X-Frame-Options.

---

### 2. Broken storage authorization: any registered user can enumerate all users' KYC document paths

| Field | Value |
|-------|-------|
| **Severity** | HIGH |
| **CVSS** | 8.6 |
| **CWE** | CWE-639 |
| **Endpoint** | `https://mprsanwpuxtiwklvftfg.supabase.co/storage/v1/object/list/{bucket}` |
| **Status** | confirmed |

**Description:**
Storage RLS on the object/list endpoint is missing a per-user path restriction. An ordinary authenticated user (no admin role) POSTs to /storage/v1/object/list/<bucket> with prefix '' and receives every top-level object in the bucket, i.e. every other user's UUID folder. Listing each folder then returns that user's document filenames. Verified across all four buckets: 8 folders in kyc-id-front, 6 in kyc-id-back, 4 in kyc-passports, 6 in kyc-selfies, including a foreign folder whose contents were then downloaded (finding 1).

**Impact:**
Converts the public-bucket flaw into full, enumerable data exfiltration: a self-registered account is enough to harvest the complete KYC document set of the platform, mapping documents to individual user IDs. Also leaks user IDs, upload timestamps and original filenames (frequently the submitter's own name).

**Remediation:**
Add storage policies scoping list/select to (storage.foldername(name))[1] = auth.uid()::text for non-admin roles, or move document access behind a server-side function that enforces owner-or-admin authorization. Never rely on unguessable paths for confidentiality.

**Proof of Concept:**
```
curl -sS -X POST -H "apikey: <anon>" -H "Authorization: Bearer <user-jwt>" -H 'Content-Type: application/json' -d '{"prefix":"","limit":100}' https://mprsanwpuxtiwklvftfg.supabase.co/storage/v1/object/list/kyc-id-front  # -> every user folder UUID
```

---

### 3. KYC self-approval via mass assignment on kyc_submissions (status and admin_notes writable by applicant)

| Field | Value |
|-------|-------|
| **Severity** | HIGH |
| **CVSS** | 8.1 |
| **CWE** | CWE-915 |
| **Endpoint** | `https://mprsanwpuxtiwklvftfg.supabase.co/rest/v1/kyc_submissions` |
| **Status** | confirmed |

**Description:**
The insert/update RLS policies on kyc_submissions allow the applicant to write workflow columns. POSTing a submission with "status":"approved" and an attacker-chosen "admin_notes" returned HTTP 201 and persisted: the REST response and a follow-up select both show status=approved with the applicant-supplied reviewer note. The legitimate app path hardcodes status='review', but nothing server-side enforces it.

**Impact:**
The entire human review step of the KYC workflow can be bypassed: a self-registered user attains approved KYC status with no documents and no reviewer. Because admin_notes is applicant-controlled, the audit trail can be forged to impersonate a reviewer decision - fatal for a regulated KYC/eKYC process.

**Remediation:**
Enforce status transitions server-side (trigger or RPC that only service_role/admin can set status/admin_notes). Grant column-level INSERT/UPDATE on kyc_submissions to applicants excluding status, admin_notes, reviewed_by and timestamps, or restrict all writes to a SECURITY DEFINER function.

**Proof of Concept:**
```
curl -sS -X POST -H "apikey: <anon>" -H "Authorization: Bearer <user-jwt>" -H 'Content-Type: application/json' -d '{"user_id":"<own-uid>","full_name":"A","status":"approved","admin_notes":"self-approved"}' https://mprsanwpuxtiwklvftfg.supabase.co/rest/v1/kyc_submissions  # -> 201, status=approved
```

---

### 4. Cleartext password storage in public.profiles, written by the client and displayed in the admin panel

| Field | Value |
|-------|-------|
| **Severity** | HIGH |
| **CVSS** | 7.9 |
| **CWE** | CWE-256 |
| **Endpoint** | `https://mprsanwpuxtiwklvftfg.supabase.co/rest/v1/profiles` |
| **Status** | confirmed |

**Description:**
The signup flow upserts {id, email, password} into public.profiles with the raw password string (client code: a.from('profiles').upsert({id:c.id,email:i,password:T})). The admin KYC screen then reads it back with .from('profiles').select('password') and shows it. Verified: a REST upsert of password=QA-Pentest-Readback-2026 returned HTTP 200 and the value read back verbatim in the profiles row.

**Impact:**
Every user's wallet password is recoverable in plaintext by anyone who obtains a database dump, a service-role key, backup or Supabase dashboard access, and it is rendered in the admin UI where it can be shoulder-surfed or captured by XSS. Password reuse then compromises the user's accounts elsewhere. Storing a plaintext copy defeats Supabase's bcrypt storage in auth.users entirely.

**Remediation:**
Delete the password column from public.profiles and migrate away any values already stored. Remove the client-side upsert and the admin .select('password'). Never transmit or persist credentials outside GoTrue; if staff need verification, use a support-initiated reset flow instead.

**Proof of Concept:**
```
curl -sS -X POST -H "apikey: <anon>" -H "Authorization: Bearer <user-jwt>" -H 'Prefer: resolution=merge-duplicates,return=representation' -H 'Content-Type: application/json' -d '{"id":"<own-uid>","email":"a@khalti.cfd","password":"<plaintext>"}' https://mprsanwpuxtiwklvftfg.supabase.co/rest/v1/profiles  # -> 200, password echoed back in cleartext
```

---

### 5. No email or phone verification - sessions are issued confirmed, and identity is the unverified phone number

| Field | Value |
|-------|-------|
| **Severity** | HIGH |
| **CVSS** | 8.2 |
| **CWE** | CWE-287 |
| **Endpoint** | `https://mprsanwpuxtiwklvftfg.supabase.co/auth/v1/signup` |
| **Status** | confirmed |

**Description:**
Signup returns a fully authenticated session with email_confirmed_at already set, so no confirmation step ever happens (Supabase autoconfirm enabled). The app derives the account identifier from the phone number as '<phone>@khalti.cfd' and never verifies phone ownership, although the UI claims 'Please check your phone to confirm'. Verified by registering +9779800000001@khalti.cfd and receiving a session immediately.

**Impact:**
Any attacker can pre-register or squat a victim's phone number and complete KYC in that person's name, or create unlimited unverifiable identities, because the KYC record trusts the same unverified number. Combined with self-approval (finding 3), this lets an attacker mint approved KYC identities tied to other people's phone numbers - direct identity fraud against a financial service.

**Remediation:**
Enable email/phone confirmation (disable autoconfirm), require a verified OTP on the phone before account creation (the otp_verifications table already exists but is never used in the app flow), reject signup for unverified identifiers, and bind kyc_submissions to a verified identifier rather than a self-asserted phone number.

**Proof of Concept:**
```
curl -sS -H "apikey: <anon>" -H 'Content-Type: application/json' -d '{"email":"+9779800000001@khalti.cfd","password":"Str0ng!Passw0rd#2026"}' https://mprsanwpuxtiwklvftfg.supabase.co/auth/v1/signup  # -> 200 with access_token, email_confirmed_at set
```

---

### 6. KYC field validation exists only in the browser - API accepts impossible and malformed identity data

| Field | Value |
|-------|-------|
| **Severity** | MEDIUM |
| **CVSS** | 5.3 |
| **CWE** | CWE-602 |
| **Endpoint** | `https://mprsanwpuxtiwklvftfg.supabase.co/rest/v1/kyc_submissions` |
| **Status** | confirmed |

**Description:**
Required-field, format and plausibility checks live solely in the React form. A direct REST insert with full_name='A', dob='2099-12-31', gender='x', phone='1', email='not-an-email', id_number='1' and empty address/city/state was accepted with HTTP 201. No check constraint, trigger or server-side validation rejects it.

**Impact:**
KYC records can be populated with future birth dates, one-character names, malformed emails and placeholder ID numbers, producing a dataset that passes no eKYC standard while still reaching the reviewer queue and, via finding 3, approved status. Downstream sanctions/PEP screening and age checks operate on unvalidated input.

**Remediation:**
Re-implement every KYC rule as database constraints plus a validation layer in a SECURITY DEFINER RPC (CHECK on dob < current_date - 18 years, regex for phone/id_number, NOT NULL and length bounds, email format), and validate file metadata server-side before accepting a submission.

**Proof of Concept:**
```
curl -sS -X POST -H "apikey: <anon>" -H "Authorization: Bearer <user-jwt>" -H 'Content-Type: application/json' -d '{"user_id":"<own-uid>","full_name":"A","dob":"2099-12-31","phone":"1","email":"not-an-email","id_number":"1","status":"review"}' https://mprsanwpuxtiwklvftfg.supabase.co/rest/v1/kyc_submissions  # -> 201
```

---

### 7. Unrestricted KYC document upload: no server-side type or size enforcement, permanent public hosting

| Field | Value |
|-------|-------|
| **Severity** | MEDIUM |
| **CVSS** | 5.4 |
| **CWE** | CWE-434 |
| **Endpoint** | `https://mprsanwpuxtiwklvftfg.supabase.co/storage/v1/object/kyc-id-front` |
| **Status** | confirmed |

**Description:**
The 10 MB cap and the JPG/PNG/PDF allow-list are enforced in React only. An authenticated user uploaded an image/svg+xml file containing a script and a text/html file to kyc-id-front - both accepted with HTTP 200 and both retrievable from the public URL afterwards. Objects are also not deletable by the uploader (DELETE returns AccessDenied), so content persists until a service-role operator removes it.

**Impact:**
Attackers can host arbitrary files on a storage domain the business advertises, e.g. deliver an 'ID document' PDF/EXE or a phishing page through a link that appears to belong to the KYC service; storage quota can be exhausted for free; and content cannot be taken down by the uploader. Direct script execution is mitigated: HTML is served as text/plain and all responses carry content-disposition: attachment and X-Content-Type-Options: nosniff.

**Remediation:**
Enforce an allow-list and size cap server-side (bucket allowed_mime_types and file_size_limit, or a validation function before upload), re-encode uploaded images, add malware scanning, and grant authenticated users DELETE on their own folder.

**Proof of Concept:**
```
curl -sS -X POST -H "apikey: <anon>" -H "Authorization: Bearer <user-jwt>" -H 'Content-Type: text/html' --data-binary @x.html https://mprsanwpuxtiwklvftfg.supabase.co/storage/v1/object/kyc-id-front/<uid>/pentest-x.html  # -> 200
```

---

### 8. Missing security headers on all SPA routes (no CSP, no frame-ancestors/X-Frame-Options)

| Field | Value |
|-------|-------|
| **Severity** | MEDIUM |
| **CVSS** | 4.6 |
| **CWE** | CWE-693 |
| **Endpoint** | `https://khalti-kyc.vercel.app/{/,login,signup,kyc,kyc/submit,dashboard,admin,admin/kyc}` |
| **Status** | confirmed |

**Description:**
Only Strict-Transport-Security is returned. Content-Security-Policy, X-Frame-Options (or CSP frame-ancestors), X-Content-Type-Options, Referrer-Policy and Permissions-Policy are absent on every route including the authenticated /dashboard and /admin/kyc pages.

**Impact:**
Any hostile page can frame the login, signup and KYC forms (clickjacking) and capture submitted credentials/identity data via UI redressing, and without CSP an injected script anywhere in the SPA executes unrestricted - which also exposes the access/refresh tokens kept in localStorage. Missing Referrer-Policy leaks the KYC/admin URLs to third parties.

**Remediation:**
Add Vercel response headers: Content-Security-Policy with default-src 'self', frame-ancestors 'none', script-src 'self' plus hashed bundles; X-Frame-Options DENY; X-Content-Type-Options nosniff; Referrer-Policy no-referrer; Permissions-Policy disabling camera/microphone/geolocation. Use vercel.json headers block so it applies to all routes.

**Proof of Concept:**
```
curl -sSI https://khalti-kyc.vercel.app/login  # -> 200 with only HSTS; no CSP / X-Frame-Options / nosniff
```

---

### 9. No server-side password policy - 6-character passwords accepted at signup

| Field | Value |
|-------|-------|
| **Severity** | LOW |
| **CVSS** | 3.7 |
| **CWE** | CWE-521 |
| **Endpoint** | `https://mprsanwpuxtiwklvftfg.supabase.co/auth/v1/signup` |
| **Status** | confirmed |

**Description:**
The React form enforces 8 characters, but GoTrue's minimum (6) is the only server-side rule. A signup with password '123456' returned HTTP 200 and a session.

**Impact:**
Weak wallet credentials are accepted by any client other than the official one. Since the same password is also persisted in cleartext (finding 4), a weak or reused password is exposed as soon as the profiles table is read.

**Remediation:**
Set the Supabase Auth minimum password length to 12, enable leaked-password protection, and add a zxcvbn strength check server-side.

**Proof of Concept:**
```
curl -sS -H "apikey: <anon>" -H 'Content-Type: application/json' -d '{"email":"x@khalti.cfd","password":"123456"}' https://mprsanwpuxtiwklvftfg.supabase.co/auth/v1/signup  # -> 200
```

---

### 10. Admin panel authentication is single-factor password only (no MFA on reviewer accounts)

| Field | Value |
|-------|-------|
| **Severity** | LOW |
| **CVSS** | 3.1 |
| **CWE** | CWE-308 |
| **Endpoint** | `https://khalti-kyc.vercel.app/admin` |
| **Status** | confirmed |

**Description:**
/admin uses the same email+password grant as ordinary users (signInWithPassword, then a user_roles check in the browser); there is no second factor and no step-up authentication. Admin identity therefore reduces to a password - the exact secret this app also stores in cleartext in profiles.

**Impact:**
A single phished or reused reviewer password is enough to take over the review console, where every applicant's full identity record and document URLs are visible. There is no MFA to stop credential stuffing against privileged accounts.

**Remediation:**
Require TOTP/WebAuthn MFA for accounts holding the admin role, enforce it at the Supabase Auth level, and add an admin-specific session lifetime and step-up challenge before bulk KYC data is loaded.

**Proof of Concept:**
```
Browser: https://khalti-kyc.vercel.app/admin -> email + password only; bundle calls supabase.auth.signInWithPassword({email,password}) then selects role from user_roles
```

---

## OWASP coverage

45 test cases were tracked; 19 pass, 9 fail, 17 skipped with a recorded reason (100% disposition).

| Category | Failed test cases | Findings |
|----------|-------------------|----------|
| A01 Broken Access Control | IDOR, horizontal escalation, missing function-level access control, directory listing | 1, 2, 3 |
| A02 Cryptographic Failures | Sensitive data in URL parameters | 1 |
| A04 Insecure Design | Business logic bypass, trust boundary violation | 3, 6 |
| A05 Security Misconfiguration | Missing security headers | 8 |
| A07 Identification & Auth Failures | Weak password policy | 9 |

Skipped categories and reasons: SQLi (no SQL surface), OS command injection / LDAP / SSTI / SSRF / deserialization / log injection (no corresponding server-side feature — the backend is PostgREST + GoTrue), default credentials (no provisioned accounts), outdated server software (Vercel-managed), CI/CD and update integrity (not exposed), password reset (**not implemented at all** — accounts are `<phone>@khalti.cfd`, an address that cannot receive mail, so a user who forgets their password has no recovery path), security-event logging (platform logs not accessible to the tester).

---

## Hardening notes (not findings, worth doing)

1. **`otp_verifications` is dead weight.** The table exists and the signup UI tells the user to "check your phone to confirm", but no code writes or verifies an OTP. Either implement the phone challenge or remove the claim from the UI — the current text asserts a security control that does not exist.
2. **Admin bundle is public.** `/admin` and `/admin/kyc` chunks are served to anonymous visitors; the only gate is a client-side `user_roles` lookup before redirect, and the real gate is RLS. That is acceptable, but it advertises the admin surface and its data model. Consider a separate build/served-only-after-auth route.
3. **`?select=password` in the reviewer UI.** Even after the column is dropped (finding 4), keep secrets out of the reviewer's DOM — it is the most likely place for a shoulder-surf or an exfiltrating extension.
4. **Client-side-only 10 MB / JPG-PNG-PDF rule.** Set `file_size_limit` and `allowed_mime_types` on each bucket so the platform enforces what the form already claims.
5. **No account deletion / data-retention path** was observed for applicants, which matters for privacy-compliance obligations once the storage exposure is fixed.
6. **Add explicit `Cache-Control: no-store` on authenticated routes** so KYC data is not left in intermediary or shared-browser caches (`must-revalidate` is set, but `public` is not appropriate for authenticated pages).

---

## Severity scale (as applied)

| Rating | Meaning in this report |
|--------|------------------------|
| CRITICAL | Anonymous, unauthenticated access to regulated personal data at scale — immediate breach. |
| HIGH | Authorization or workflow bypass reachable by any self-registered account, or cleartext storage of authentication secrets. |
| MEDIUM | Weakens defence in depth or lets a client forge data the server should validate. |
| LOW | Hygiene and hardening gaps with a real but narrow exploit path. |

No finding is reported below confidence 8/10, and each carries a verified request/response or a code path read from the shipped bundle.
