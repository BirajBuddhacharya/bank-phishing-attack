# Khalti KYC clone

| | |
|---|---|
| **URL** | `https://khalti-kyc.vercel.app/` |
| **Impersonates** | Khalti — wallet / KYC verification |
| **Assessed** | 26 November 2026 |
| **Backend** | Supabase project `mprsanwpuxtiwklvftfg` (GoTrue, PostgREST, Storage) |
| **Result** | 1 critical, 4 high, 3 medium, 2 low (10 findings) |

## What it was

A React 19 SPA with login, signup, KYC submission, dashboard, and an `/admin`
console. It talked directly to Supabase using the public anon key shipped in
the JavaScript bundle. Signup silently turned a phone number into
`<phone>@khalti.cfd`; there was no verification step.

The application model was readable from the shipped chunks: four storage
buckets (`kyc-id-front`, `kyc-id-back`, `kyc-passports`, `kyc-selfies`),
`profiles`, `kyc_submissions`, `user_roles`, and `otp_verifications`.

## The important findings

1. **CRITICAL — public buckets.** All four KYC buckets were public. A `GET` with
   no `apikey` and no `Authorization` header returned another applicant's
   document. This is a single-request, mass-scale PII exposure.
2. **HIGH — enumerable storage.** Any self-registered account could call
   `/storage/v1/object/list/<bucket>` and walk every applicant's UUID folder and
   filenames. Public buckets plus enumeration made the exposure systematic.
3. **HIGH — self-approving KYC.** An applicant could write `status = "approved"`
   and forge `admin_notes` on their own submission through PostgREST, skipping
   the human review the product exists to provide.
4. **HIGH — cleartext passwords.** Passwords were stored in `public.profiles`
   and rendered in the reviewer UI.
5. **HIGH — no verification.** Sessions were issued already confirmed; identity
   was an unverified phone number.

The remaining findings cover client-only validation, unrestricted uploads,
missing security headers, a weak password policy, and single-factor admin
login. Table-level RLS on the other tables was otherwise sound; the failures
concentrated in Storage policies and in trusting the client for workflow
decisions.

## Artifacts

| Path | What it is |
|---|---|
| [`report.md`](report.md) | Full report with scope, evidence, and remediation. |
| [`poc/public_bucket_exfil_minimal.py`](poc/public_bucket_exfil_minimal.py) | Shortest proof that a known object in a public bucket is downloadable without credentials. Requires `requests`. |
| [`poc/public_bucket_enumeration.py`](poc/public_bucket_enumeration.py) | Full chain: register, list buckets, list folders, fetch public URLs. Stdlib only. |
| [`poc/replaceability_proof.py`](poc/replaceability_proof.py) | Tests whether one user can replace another user's KYC object. |
| [`poc/owner_replaceability.py`](poc/owner_replaceability.py) | Tests whether an owner can replace their own object or metadata. |
| [`evidence/manifest-redacted.json`](evidence/manifest-redacted.json) | Counts, sizes, and hashes of the exposed objects. Paths and names redacted. |
| [`evidence/replaceability.json`](evidence/replaceability.json) | Result matrix for the replacement vectors. |
| [`evidence/injection-verify.json`](evidence/injection-verify.json) | Per-bucket write/read verification. |
| [`recon/`](recon/) | Shipped JS bundles, endpoint list, asset list, and tester-owned upload markers. |

## Running the PoCs

Run from this directory so the relative paths resolve:

```bash
cd targets/khalti-kyc
python3 poc/public_bucket_exfil_minimal.py
python3 poc/public_bucket_enumeration.py
```

The full-chain script reads `recon/keys/anon.jwt` (the public anon key from the
bundle) and writes metadata to `evidence/`. It does not print document contents.

## Data handling

No victim document, filename, or object path is stored in this repository. The
original downloads were hashed, recorded in the manifest, and deleted. The
test accounts, uploads, and rows created by the assessment are described in the
report so the client could remove them with a service-role key.

The attacker's Supabase project reference and anon key are retained because
they are part of the finding and were already public in the shipped bundle. The
test-account session tokens are not.

The harness database (`project.db`) is also not included: it contains raw
request history and object paths. The report keeps the test-case counts,
dispositions, and evidence instead.
