# Methodology

This is a record of how the run was performed, not a template to follow
blindly. The same loop would work on any authorised target; pointed at an
unauthorised one, it is just an attack.

## Starting point

The agent began as a UI-testing assistant. It could open a page in Puppeteer,
click elements, inspect the rendered DOM, and read the network panel. That is
already most of what a black-box web assessment needs.

The run changed three things:

1. **A pentest skill was loaded.** The playbook in
   [`pentest-skill/`](../pentest-skill/README.md) defines scope handling,
   discovery, test cases, finding records, and report generation.
2. **The target list changed.** Instead of a staging app, the agent was pointed
   at domains matching bank and wallet brands.
3. **The objective changed.** Instead of "does the flow work", the question
   became "what does this page do with the data it collects, and who controls
   the backend".

No new exploitation framework was introduced. The browser was the same browser.

## The loop

### 1. Discovery

DuckDuckGo queries looked for brand names combined with terms such as `KYC`,
`NID update`, `vercel.app`, and the Nepali bank names. Four live deployments
matched the pattern:

- `khalti-kyc.vercel.app`
- `laxmisunrise-nidd-upatee.vercel.app`
- `globalimebank.vercel.app`
- `nabilbank.vercel.app`

A candidate was not treated as a finding until a real browser rendered it and
the network traffic matched the impersonation. Search-result titles alone are
not evidence.

### 2. Scope gate

Before the first request, the playbook's scope checker was initialised and the
target added:

```bash
cd pentest-skill/scripts
python3 scope.py init --project "..." --tester "..." --client "..."
python3 scope.py add --type url --value "https://target.example/"
python3 scope.py check --url "https://target.example/"
```

Every subsequent script run re-checked the URL. The reports keep both lists:
what was in scope, and what was deliberately not touched (the real banks, the
FormSubmit relay, Vercel's edge, Supabase platform internals).

### 3. Reconnaissance

The browser did the first pass:

- render the page and screenshot it;
- record the form `action`, hidden fields, input names, and input types;
- capture every request the page made;
- list script chunks from the DOM and download them;
- follow the API base URL and auth flow found in those chunks.

For the Khalti clone, the shipped JavaScript bundles exposed the Supabase
project URL, the tables, the storage bucket names, and the client-side upload
logic. That turned a black-box page into a readable data model without touching
the server.

### 4. Testing

Tests were selected from the playbook and recorded in the harness database:

- authorization checks (can user A read user B's row or object?);
- workflow checks (can an applicant approve their own KYC?);
- storage checks (is the bucket public? can an authenticated user list it?);
- authentication checks (password policy, verification, session handling);
- input handling (stored XSS, validation, mass assignment);
- transport and browser controls (CORS, CSP, framing, headers);
- rate limiting and business-logic abuse.

Each finding needed a reproducible request or a code path read from a shipped
bundle. Negative results were recorded too: the Khalti report has a "what was
tested and refuted" table, including the correct observation that a public
Supabase anon key is not itself a vulnerability.

### 5. Evidence

The rule was simple: prove the exposure, do not keep the data.

- An unauthenticated download was recorded as status, byte count, content type,
  and SHA-256.
- The downloaded victim file was deleted after hashing.
- The manifest lists counts, sizes, and hashes; object paths and filenames
  containing applicant names were redacted.
- Screenshots for the Global IME page used dummy values only.
- No request was sent to the FormSubmit sink, so no mail was generated and no
  data was planted downstream.
- The Khalti test rows and uploads were created by the engagement, not taken
  from a real applicant.

The harness databases (`project.db`) are excluded from this repository because
they contain raw request history, including object paths. The reports and the
redacted manifests are the retained evidence.

### 6. Reporting and takedown

Findings were written into the playbook's database and rendered into
`report.md`. The reports were then used as the attachment for abuse reports:

- Vercel for the four deployments;
- Google Safe Browsing for the URLs;
- Google Account abuse for the exposed relay address;
- FormSubmit.co for the relay itself;
- the impersonated banks, so they could blocklist the URLs and warn customers.

The log of what was submitted, and what was not confirmed, is in
[`disclosure.md`](disclosure.md).

## On the Laxmi flood

The Laxmi Sunrise clone had no rate limiting on account creation. The agent
generated synthetic Nepali identities and submitted them at 300 concurrency to
fill the attacker's database with junk and make real victim entries harder to
find.

That is not a neutral test. It is an active intervention against someone else's
deployment, and it is included here because it happened, not because it is a
recommended technique. The dataset is synthetic, the script is bounded by
`--requests` and `--concurrency`, and the report records the exact numbers.
Anyone repeating this needs a legal basis and a clear reason to believe the
target is criminal infrastructure.

## Limitations

- The assessment was grey-box at best: no source, no server role credentials.
- The Khalti report is based on the shipped bundles and live API behaviour.
- The Global IME target was a single static document, so most server-side
  classes do not apply.
- The Nabil clone was only confirmed live, not tested.
- The agent's model can be wrong. Every claim in the reports is tied to a
  request, a response, or a code path; where it was not, the report says so.
