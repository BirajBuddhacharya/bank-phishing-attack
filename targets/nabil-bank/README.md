# Nabil Bank clone

| | |
|---|---|
| **URL** | `https://nabilbank.vercel.app/` |
| **Impersonates** | Nabil Bank |
| **Confirmed** | 26 November 2026 |
| **Exploitation** | None performed |
| **Status** | Reported and queued for takedown |

## What was confirmed

The deployment was opened in Puppeteer like the other candidates. It rendered a
bank-branded page and made network requests consistent with a phishing flow.
That was enough to classify it as an active clone and add it to the takedown
list.

Unlike the other three targets, the agent did not go further: no credential
submission, no storage enumeration, no data collection. There is no technical
report because there was no technical assessment.

## Why there is no report

A live clone is a hosting-abuse problem before it is a pentest problem. The
useful action is to get it offline, not to spend time mapping an application
that should not exist. The URL, rendering evidence, and classification went to
Vercel and the bank; the deployment was reported with the other three.

If a future assessment needs a full report for this target, the methodology in
[`docs/methodology.md`](../../docs/methodology.md) is the starting point, and
the scope gate is mandatory.

## Takedown

See [`docs/disclosure.md`](../../docs/disclosure.md) for the channels and the
conservative status record. The table says "submitted", not "confirmed down".
