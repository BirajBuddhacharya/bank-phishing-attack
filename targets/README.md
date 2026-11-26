# Targets

Four deployments were confirmed as live brand-impersonation pages during the
run on 25–26 November 2026. Each target directory holds the report and the
artifacts that support it.

| Directory | URL | Impersonates | Result | Severity |
|---|---|---|---|---|
| [`khalti-kyc/`](khalti-kyc/) | `khalti-kyc.vercel.app` | Khalti | Public KYC storage, enumerable buckets, self-approval | 1 critical, 4 high, 3 medium, 2 low |
| [`laxmi-sunrise/`](laxmi-sunrise/) | `laxmisunrise-nidd-upatee.vercel.app` | Laxmi Sunrise Bank | Password-only auth, IDOR, stored XSS, no rate limit | 4 high, 3 medium, 1 low |
| [`global-ime-bank/`](global-ime-bank/) | `globalimebank.vercel.app` | Global IME Bank | Credential form relayed through FormSubmit | 1 critical, 1 high, 1 medium, 2 low, 2 info |
| [`nabil-bank/`](nabil-bank/) | `nabilbank.vercel.app` | Nabil Bank | Confirmed live; no exploitation | — |

The URLs are historical evidence. They were live when assessed and were
reported for takedown; do not assume they are still reachable, and do not
interact with them.

## How to read a target directory

- **`report.md`** — the finding record, including scope, evidence, impact, and
  remediation. This is the primary document.
- **`evidence/`** — redacted screenshots, manifests, and result JSON. No victim
  documents or personal data.
- **`poc/`** or `*_test.py` — the scripts that produced the findings.
- **`recon/`** — captured assets such as shipped JavaScript bundles and endpoint
  lists, where relevant.

The `pentest-skill/` directory at the repository root is the shared playbook
used for all three full assessments.
