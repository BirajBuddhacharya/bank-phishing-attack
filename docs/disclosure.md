# Disclosure and takedown log

The run ended with reports, not just findings. This is the record of where they
went. Statuses are deliberately conservative: "submitted" means a report was
sent, not that a platform confirmed action.

## Timeline

| Date (2026) | Action | Destination |
|---|---|---|
| 25 Nov | Laxmi Sunrise clone assessed; concurrent synthetic-data test run. | — |
| 25 Nov | Report prepared for `laxmisunrise-nidd-upatee.vercel.app` and its API. | — |
| 26 Nov | Khalti KYC clone assessed; redacted evidence manifest produced. | — |
| 26 Nov | Global IME clone assessed; screenshots captured with dummy values. | — |
| 26 Nov | Nabil clone confirmed live via Puppeteer. No exploitation. | — |
| 26 Nov | All four deployment URLs reported for hosting abuse. | Vercel |
| 26 Nov | Four URLs submitted for blocklisting. | Google Safe Browsing |
| 26 Nov | Exposed relay mailbox reported for account abuse. | Google |
| 26 Nov | FormSubmit relay on the Global IME clone reported. | FormSubmit.co |
| 26 Nov | Bank fraud/security teams notified of the impersonation. | Khalti, Laxmi Sunrise, Global IME, Nabil |

## What was sent

### Vercel

- The four `*.vercel.app` URLs.
- The served page title, impersonated brand, and the request/response evidence
  from the reports.
- For the Khalti clone: the backing Supabase project reference and the
  unauthenticated object download evidence.
- For the Global IME clone: the form action pointing at the FormSubmit relay.

### Google Safe Browsing

- The four URLs, marked as phishing / brand impersonation.

### Google Account abuse

- The recipient address embedded in the Global IME form action. The address is
  redacted in this repository; it is present in the private report submitted to
  the abuse channel.

### FormSubmit.co

- The `globalimebank.vercel.app` form and the fact that `_captcha=false` was
  set, with the destination mailbox.

### Impersonated institutions

- The URL, a short description of what the page collects, and a pointer to the
  evidence. The banks were not asked to test anything; the purpose was
  blocklisting and customer warning.

## Status

| Target | Hosting report | Blocklist request | Bank notified |
|---|---|---|---|
| `khalti-kyc.vercel.app` | Submitted | Submitted | Submitted |
| `laxmisunrise-nidd-upatee.vercel.app` | Submitted | Submitted | Submitted |
| `globalimebank.vercel.app` | Submitted | Submitted | Submitted |
| `nabilbank.vercel.app` | Submitted | Submitted | Submitted |

No platform confirmation is recorded in this repository. Do not read the table
as "taken down". If you are reviewing this later, check the current status of
the domains yourself before relying on it.

## What was not done

- The real bank domains (`khalti.com`, `globalimebank.com`, and so on) were out
  of scope and were not touched.
- The FormSubmit relay was never POSTed to; no mail was generated at the
  destination.
- Vercel, Google, Supabase, and FormSubmit infrastructure was not probed beyond
  the public endpoints needed to confirm the finding.
- No victim record was modified or deleted.
- No victim document was retained. Downloads were hashed and removed.

## If you are responding to this repository

If you operate one of the impersonated brands or a hosting provider and need the
unredacted evidence, the material exists in the private assessment record. This
public repository keeps only what is needed to understand and verify the
findings. Open an issue with a verifiable organisational contact and the
request will be routed appropriately.
