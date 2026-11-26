# Agent vs. Phishing Kit

**How an AI agent built for UI testing mapped, exploited, and reported four live
Nepali bank phishing sites — in one run.**

This repository is the public companion to that run. It contains the reports,
the proof-of-concept scripts, and the redacted evidence, kept together so the
work can be inspected and reproduced in an authorised lab.

> [!WARNING]
> **Read this before cloning or running anything.**
>
> The targets documented here were live, criminal phishing deployments. They
> were tested for the purpose of disclosure and takedown. Every URL, hostname,
> and credential in this repository is historical and belongs to someone else.
>
> Do not point these scripts at a system you do not own or have written
> authorisation to test. Unauthorised access, data exfiltration, credential
> harvesting, and denial-of-service traffic are criminal offences in Nepal and
> almost everywhere else. The scripts here are evidence and teaching material,
> not a turnkey attack kit.

---

## TL;DR

| Target | Brand impersonated | What the agent found | Report |
|---|---|---|---|
| [`khalti-kyc.vercel.app`](https://khalti-kyc.vercel.app/) | Khalti (wallet / KYC) | Public Supabase buckets leaking applicant ID cards, passports, and selfies; any registered user could enumerate every document path; applicants could approve their own KYC. | [Report](targets/khalti-kyc/report.md) |
| [`laxmisunrise-nidd-upatee.vercel.app`](https://laxmisunrise-nidd-upatee.vercel.app/) | Laxmi Sunrise Bank | Password-only identity across the whole flow (IDOR), no rate limiting on account creation, admin endpoint with no working token validation, stored XSS, CORS with credentials. | [Report](targets/laxmi-sunrise/report.md) |
| [`globalimebank.vercel.app`](https://globalimebank.vercel.app/) | Global IME Bank | Credential-harvesting form that relays account password and 4-digit PIN through FormSubmit to a personal inbox. | [Report](targets/global-ime-bank/report.md) |
| [`nabilbank.vercel.app`](https://nabilbank.vercel.app/) | Nabil Bank | Confirmed live clone via Puppeteer and network inspection; queued for takedown. No exploitation performed. | [Notes](targets/nabil-bank/README.md) |

All four deployments were reported to Vercel. The credential relay and the
exposed identifiers were reported to Google and FormSubmit.co. See
[docs/disclosure.md](docs/disclosure.md).

---

## How the run happened

The agent was not built for phishing research. It started as a UI-testing
assistant: drive a browser with Puppeteer, click through a flow, watch the
network tab, and assert what happened.

Changing the job was a matter of loading a different skill and a different
target list.

```
DuckDuckGo search
      │
      ▼
Candidate .vercel.app clones ──► scope gate ──► Puppeteer MCP
      │                                            │
      │                                            ├── live page + screenshot
      │                                            ├── network requests / form actions
      │                                            └── JS bundles + API map
      │
      ▼
LangChain Deep Agents loop
      │
      ├── load web-pentest skill
      ├── run recon + test cases
      ├── write findings to project.db
      ├── generate report.md
      └── produce PoC scripts + evidence
```

The pattern that mattered: **the browser was already trusted to look at
network traffic.** Reading a phishing page's form action, finding a Supabase
URL in a JavaScript chunk, or noticing an unauthenticated upload endpoint is
the same observation whether you call it a UI test or a pentest.

### Stack

| Layer | Tool |
|---|---|
| Agent framework | [LangChain Deep Agents](https://github.com/langchain-ai/deepagents) (`deepagent`) |
| Model | DeepSeek v4 Flash, plus free endpoints from [tashfeenahmed/freellmapi](https://github.com/tashfeenahmed/freellmapi) |
| Browser / recon | Puppeteer MCP (live interaction, rendered DOM, network capture) |
| Discovery | DuckDuckGo search |
| Pentest playbook | [strobes-security/web-pentest-sample](https://github.com/strobes-security/web-pentest-sample) |

The vendored copy of the playbook's scripts is in
[`pentest-skill/`](pentest-skill/README.md). One shared copy is kept so the
reports can be traced back to the tooling that produced them.

---

## Findings

### Khalti KYC clone — `khalti-kyc.vercel.app`

A React SPA backed directly by Supabase (GoTrue + PostgREST + Storage). The
application's authorization model was effectively "the client decides."

- **CRITICAL — public KYC buckets.** All four storage buckets (`kyc-id-front`,
  `kyc-id-back`, `kyc-passports`, `kyc-selfies`) were public. An unauthenticated
  `GET` returned another applicant's identity document. No key, no token.
- **HIGH — enumerable storage.** A self-registered account could list every
  applicant's UUID folder and filenames. Public buckets plus enumeration turned
  a misconfiguration into a complete dataset exposure.
- **HIGH — self-approving KYC.** An applicant could write `status = "approved"`
  and forge `admin_notes` on their own submission through PostgREST.
- **HIGH — cleartext passwords.** Passwords were stored in `public.profiles`
  and rendered in the reviewer UI.
- Plus missing verification, client-only validation, unrestricted uploads,
  missing security headers, weak password policy, and single-factor admin
  login.

Full report: [`targets/khalti-kyc/report.md`](targets/khalti-kyc/report.md)
(1 critical, 4 high, 3 medium, 2 low).

### Laxmi Sunrise clone — `laxmisunrise-nidd-upatee.vercel.app`

A three-step "NID update" flow on top of an API at
`laxmi-latest-backend.vercel.app`. The API used the account password as the
only identifier for every operation.

- **HIGH — password-based IDOR.** Two users with the same password could read
  and update each other's records.
- **HIGH — no authentication boundary.** Create, update, OTP, and message
  retrieval all keyed off a shared password; no session or user ID.
- **HIGH — stored XSS** through `mobileNumber`.
- **HIGH — permissive CORS** reflecting arbitrary origins with credentials.
- **MEDIUM — race condition** in OTP update.
- Plus an admin endpoint with no working token validation, missing input
  validation on `accountBalance`, and an OpenAPI title left as "NIC Asia
  Backend API".

The submission API had no rate limiting. The agent generated synthetic Nepali
form data and ran it at **300 concurrent requests** to bury real victim entries
in the attacker's database. That is documented, with the exact script, in
[`targets/laxmi-sunrise/rate_limit_test.py`](targets/laxmi-sunrise/rate_limit_test.py).

Full report: [`targets/laxmi-sunrise/report.md`](targets/laxmi-sunrise/report.md)
(4 high, 3 medium, 1 low).

### Global IME Bank clone — `globalimebank.vercel.app`

A single static page titled "KYC Submission". It used the real bank logo,
asked for first/last name, date of birth, mobile number, account password, and
a 4-digit transaction PIN, then posted the form to:

```
https://formsubmit.co/[redacted-email]
```

FormSubmit puts the destination mailbox in the POST URL, so the recipient was
visible in the page source and in Puppeteer's network tab. The report keeps the
finding; the personal address is redacted in this public mirror.

Also documented: password and PIN fields rendered in cleartext, the page was
frameable (clickjacking), CORS was wildcard, security headers were missing, and
FormSubmit's CAPTCHA was explicitly disabled with `_captcha=false`.

Full report: [`targets/global-ime-bank/report.md`](targets/global-ime-bank/report.md)
(1 critical, 1 high, 1 medium, 2 low, 2 info).

### Nabil Bank clone — `nabilbank.vercel.app`

Confirmed live as an active clone through Puppeteer rendering and network
inspection. No exploitation was performed; it was reported and queued for
takedown. See [`targets/nabil-bank/README.md`](targets/nabil-bank/README.md).

---

## Takedowns

| Channel | What was submitted |
|---|---|
| **Vercel abuse** | All four deployment URLs, with request/response captures and evidence of impersonation. |
| **Google Safe Browsing** | The four URLs for blocklisting. |
| **Google Account abuse** | The exposed recipient address from the FormSubmit relay. |
| **FormSubmit.co** | Abuse report for the `globalimebank.vercel.app` relay. |
| **Impersonated banks** | Notified so the URLs could be blocklisted and customers warned. |

The exact channels, dates, and conservative status are in
[docs/disclosure.md](docs/disclosure.md). Where a platform did not send a
confirmation, the log says so rather than claiming a takedown.

---

## Repository layout

```text
.
├── README.md                     ← you are here
├── LICENSE
├── requirements.txt
├── docs/
│   ├── methodology.md            ← how the agent was run
│   └── disclosure.md             ← takedown log
├── pentest-skill/                ← shared, vendored pentest playbook
│   ├── README.md
│   └── scripts/
│       ├── scope.py              ← scope gate used before every request
│       ├── sitemap.py
│       ├── discover.py
│       ├── intruder.py
│       ├── turbo.py
│       ├── testcase.py
│       ├── finding.py
│       └── ...
└── targets/
    ├── README.md                 ← target index
    ├── khalti-kyc/
    │   ├── README.md
    │   ├── report.md
    │   ├── poc/                  ← public-bucket and replaceability proofs
    │   ├── evidence/             ← redacted manifest + result JSON
    │   ├── recon/                ← shipped JS bundles, endpoints, assets
    │   └── test-files/           ← tester-owned upload markers
    ├── laxmi-sunrise/
    │   ├── README.md
    │   ├── report.md
    │   ├── rate_limit_test.py    ← concurrent synthetic-data test
    │   └── nepali_test_data.py
    ├── global-ime-bank/
    │   ├── README.md
    │   ├── report.md
    │   └── evidence/             ← redacted screenshots
    └── nabil-bank/
        └── README.md
```

Each target directory is self-contained: the report, the evidence, and the
scripts that produced it sit together. The pentest playbook is shared because
all three engagements used the same copy.

---

## Running the artifacts

These scripts are preserved for review. Several still point at the historical
target URLs, which means **running them as-is can send traffic to a third
party**. Change the target, get authorisation, and record it before anything
else.

### Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### The scope gate

Every engagement in this repository started with the playbook's scope check:

```bash
cd pentest-skill/scripts
python3 scope.py init --project "lab-target" --tester "you" --client "your-org"
python3 scope.py add --type url --value "https://lab.example.com/"
python3 scope.py check --url "https://lab.example.com/"
```

`project.db` is created locally and is gitignored. Do not commit it: it holds
raw request data.

### Khalti PoCs

```bash
cd targets/khalti-kyc
python3 poc/public_bucket_exfil_minimal.py   # requires: requests
python3 poc/public_bucket_enumeration.py     # stdlib only; reads recon/keys/anon.jwt
python3 poc/replaceability_proof.py          # creates its own test accounts
python3 poc/owner_replaceability.py
```

The full-chain enumerator writes metadata and hashes to `evidence/`; it does
not print document contents. The original run deleted the downloaded victim
files after hashing. The manifest in
[`targets/khalti-kyc/evidence/manifest-redacted.json`](targets/khalti-kyc/evidence/manifest-redacted.json)
records counts, sizes, and hashes only.

### Laxmi flood test

```bash
cd targets/laxmi-sunrise
python3 rate_limit_test.py --url "https://lab.example.com/api/users" \
  --requests 100 --concurrency 10 --step all
```

The historical run used `--concurrency 300`. Do not repeat that against
infrastructure you do not own. The synthetic dataset is in
[`nepali_test_data.py`](targets/laxmi-sunrise/nepali_test_data.py); it contains
no real person's data.

### Global IME evidence

This target was a static page. There is nothing to execute: the report and the
two screenshots are the evidence. No request was ever submitted to the
FormSubmit sink.

---

## A note on consent and evidence

Three things kept the run bounded, and they are requirements for anything
similar:

1. **The targets were criminal infrastructure, not the banks.** The real
   domains (`khalti.com`, `globalimebank.com`, and so on) were out of scope and
   were not touched.
2. **The scope was written down and checked before every request.** The
   playbook's `scope.py check --url` ran first; the engagement records in the
   reports show the exact in-scope and out-of-scope lists.
3. **Victim data was not retained.** Documents were downloaded only far enough
   to prove the bucket was public, then hashed and deleted. Filenames that
   contained applicant names were redacted. No victim record was modified.

What is **not** in this repository, on purpose:

- victim documents, images, names, or object paths;
- session tokens, JWTs for test accounts, or harness databases;
- the attacker's personal email address (redacted in the report);
- unrelated agent tooling and duplicated skill installs that were accidentally
  vendored during the original run.

See [`docs/methodology.md`](docs/methodology.md) for the full workflow and
[`docs/disclosure.md`](docs/disclosure.md) for the reporting trail.

---

## Credits

- [strobes-security/web-pentest-sample](https://github.com/strobes-security/web-pentest-sample) — the pentest skill and CLI scripts, vendored under `pentest-skill/`.
- [tashfeenahmed/freellmapi](https://github.com/tashfeenahmed/freellmapi) — free model endpoints used alongside DeepSeek v4 Flash.
- [LangChain Deep Agents](https://github.com/langchain-ai/deepagents) — agent harness.
- Puppeteer MCP — browser control and network capture.
- The fraud and abuse teams at Vercel, Google, FormSubmit.co, and the
  impersonated banks, for the reporting channels.

---

## License

Code and scripts: [MIT](LICENSE).
Reports, write-up, and evidence descriptions: CC BY 4.0.

The brand names and logos referred to in the reports belong to their respective
owners. Nothing here is affiliated with or endorsed by Khalti, Laxmi Sunrise
Bank, Global IME Bank, or Nabil Bank.
