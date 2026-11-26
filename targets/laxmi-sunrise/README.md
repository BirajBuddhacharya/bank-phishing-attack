# Laxmi Sunrise "NID update" clone

| | |
|---|---|
| **Frontend** | `https://laxmisunrise-nidd-upatee.vercel.app/` |
| **API** | `https://laxmi-latest-backend.vercel.app/api/` |
| **Impersonates** | Laxmi Sunrise Bank — National ID update / KYC |
| **Assessed** | 25 November 2026 |
| **Result** | 4 high, 3 medium, 1 low (8 findings) |

## What it was

A three-step form (create account, update details, submit OTP) that collected a
mobile number, password, account holder name, date of birth, balance, and OTP.
The API was shipped with an OpenAPI document that still called itself the
"NIC Asia Backend API".

## Findings

| # | Severity | Finding |
|---|---|---|
| 1 | HIGH | CORS reflects arbitrary origins with `Access-Control-Allow-Credentials: true`. |
| 2 | HIGH | Stored XSS through `mobileNumber`; payloads are accepted and returned in JSON. |
| 3 | HIGH | Password-based IDOR: `PUT /api/users` identifies the record by password alone. |
| 4 | HIGH | Password-only identity across create, update, OTP, and message retrieval. |
| 5 | MEDIUM | Race condition in OTP update; concurrent writes hit the same incomplete record. |
| 6 | MEDIUM | Admin endpoint returns 401 but does not appear to validate the bearer token. |
| 7 | MEDIUM | `accountBalance` accepts arbitrary strings, negatives, and extreme values. |
| 8 | LOW | OpenAPI metadata still says "NIC Asia Backend API". |

The first and fourth are the same design flaw seen from two angles: the
password is both the credential and the record identifier. Two users who pick
the same password can read and update each other's data.

## The concurrent synthetic-data test

The submission API had no rate limiting. During the run, the agent generated
synthetic Nepali identities and posted them at high concurrency to fill the
attacker's database with junk records and make real victim entries harder to
find.

The script is preserved as [`rate_limit_test.py`](rate_limit_test.py), with the
synthetic dataset in [`nepali_test_data.py`](nepali_test_data.py).

```bash
cd targets/laxmi-sunrise
python3 rate_limit_test.py \
  --url "https://lab.example.com/api/users" \
  --requests 100 --concurrency 10 --step all
```

The historical run used `--concurrency 300` and many more requests. That is
**not** a safe default and should not be repeated against infrastructure you do
not own. The script keeps going until `--requests` is reached; the numbers are
bounded only by what you pass.

Why include it at all? Because it happened, and because "no rate limiting"
is easier to understand as a victim-impact problem when you see the exact tool
that was used. It is documented as an intervention, not a recommended test.

## Artifacts

| Path | What it is |
|---|---|
| [`report.md`](report.md) | Full report with request/response evidence. |
| [`rate_limit_test.py`](rate_limit_test.py) | Concurrent submission test with synthetic data. |
| [`nepali_test_data.py`](nepali_test_data.py) | Name, address, mobile, DOB, and balance generators. |

## Notes

- The dataset is synthetic. No real person's identity was used.
- The report's own test accounts and records are described in the assessment;
  no production record was modified.
- The OpenAPI title mismatch is a useful reminder that these kits are copied
  from one bank to the next.
