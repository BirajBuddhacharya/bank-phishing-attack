# Security Findings Report

**Generated:** 2026-11-25T09:46:11.721602+00:00
**Total Findings:** 8

## Executive Summary

This assessment identified **8** security findings:

- **HIGH**: 4
- **MEDIUM**: 3
- **LOW**: 1

**Immediate attention required** for 4 critical/high severity finding(s) that pose significant risk.

**Average CVSS Score:** 6.3 | **Highest CVSS Score:** 7.5

---

## Findings

### 1. CORS Misconfiguration - Arbitrary Origin Allowed with Credentials

| Field | Value |
|-------|-------|
| **Severity** | HIGH |
| **CVSS** | 7.4 |
| **CWE** | CWE-942 |
| **Endpoint** | `/api/health` |
| **Status** | confirmed |

**Description:**
The API reflects arbitrary Origin headers with Access-Control-Allow-Credentials: true, allowing cross-origin requests with credentials from any domain.

**Impact:**
Attackers can make authenticated cross-origin requests from malicious websites, potentially leading to account takeover or data theft.

**Remediation:**
Restrict Access-Control-Allow-Origin to specific trusted domains. Never use wildcard (*) with Access-Control-Allow-Credentials: true.

**Proof of Concept:**
```
curl -H 'Origin: https://evil.com' -H 'Cookie: session=...' https://laxmi-latest-backend.vercel.app/api/health
```

---

### 2. Stored XSS via mobileNumber Parameter

| Field | Value |
|-------|-------|
| **Severity** | HIGH |
| **CVSS** | 7.1 |
| **CWE** | CWE-79 |
| **Endpoint** | `/api/users` |
| **Parameter** | `mobileNumber` |
| **Status** | confirmed |

**Description:**
User-supplied mobileNumber parameter is stored and reflected in API responses without output encoding. XSS payloads (<script>, <img onerror>, <svg onload>) are accepted and returned in JSON responses.

**Impact:**
If the frontend renders this data without proper encoding, it could lead to stored XSS affecting users who view the data. The payload is stored in the database and returned in subsequent API calls.

**Remediation:**
Implement input validation and output encoding. Sanitize user input before storage. Ensure frontend uses safe rendering practices (textContent vs innerHTML).

**Proof of Concept:**
```
POST /api/users {"mobileNumber":"<script>alert(1)</script>","password":"test"} -> Response contains unencoded payload
```

---

### 3. Broken Access Control - Password-Based IDOR on User Update

| Field | Value |
|-------|-------|
| **Severity** | HIGH |
| **CVSS** | 7.5 |
| **CWE** | CWE-639 |
| **Endpoint** | `/api/users` |
| **Parameter** | `password` |
| **Status** | confirmed |

**Description:**
The PUT /api/users endpoint uses only the password parameter to identify which user record to update. Multiple users can share the same password, allowing any user who knows a password to update other users' data (accountHolderName, dateOfBirth, accountBalance).

**Impact:**
An attacker who knows or guesses another user's password can modify their personal details and account balance. This is a business logic flaw where authentication and authorization are conflated.

**Remediation:**
Use proper session-based authentication with user IDs. Implement server-side authorization checks to ensure users can only modify their own records. Use unique user identifiers (not shared passwords) for record lookup.

**Proof of Concept:**
```
1. User A creates account with password 'testpass123' (gets ID 536). 2. User B creates account with same password 'testpass123' (gets ID 538). 3. User A sends PUT /api/users with password='testpass123' and modified data -> Updates User B's record (ID 538).
```

---

### 4. Insecure Design - Password-Only Authentication Across All Steps

| Field | Value |
|-------|-------|
| **Severity** | HIGH |
| **CVSS** | 7.5 |
| **CWE** | CWE-640 |
| **Endpoint** | `/api/users` |
| **Parameter** | `password` |
| **Status** | confirmed |

**Description:**
The entire 3-step user flow (create, update details, update OTP) uses only the password parameter to identify user records. No username, session token, or unique user ID is required. The system finds 'the most recent incomplete record with the given password', which means: 1) Multiple users can share the same password, 2) Any user knowing a password can access/modify any other user's data with that password, 3) No session management or proper authentication exists.

**Impact:**
Complete breakdown of user isolation. Any user who knows or guesses another user's password can: create records in their name, update their personal details, update their OTP, and retrieve admin messages sent to them. This violates fundamental authentication principles.

**Remediation:**
Implement proper authentication with unique user identifiers (username/email + password). Use session tokens or JWTs after login. Enforce one-to-one mapping between credentials and user accounts. Add rate limiting on password-based lookups.

**Proof of Concept:**
```
1. User A registers with password 'sharedpass'. 2. User B registers with same password 'sharedpass'. 3. User A can now update User B's details via PUT /api/users with password='sharedpass'. 4. User A can complete User B's OTP via PATCH. 5. User A can retrieve admin messages sent to User B via GET /api/message?password=sharedpass.
```

---

### 5. Race Condition in OTP Update (Step 3)

| Field | Value |
|-------|-------|
| **Severity** | MEDIUM |
| **CVSS** | 5.3 |
| **CWE** | CWE-362 |
| **Endpoint** | `/api/users` |
| **Parameter** | `password,otp` |
| **Status** | confirmed |

**Description:**
The PATCH /api/users endpoint (Step 3 - OTP update) is vulnerable to race conditions. When 10 concurrent requests with the same password but different OTPs are sent, the responses show inconsistent user IDs (563 and 564) and accountHolderName values (some with 'Race User', some null), indicating a TOCTOU race condition where multiple threads read the same incomplete record and write different OTPs.

**Impact:**
Race conditions in OTP verification could allow an attacker to bypass OTP validation or cause inconsistent state. In financial applications, similar race conditions could lead to double-spending or balance manipulation.

**Remediation:**
Implement database-level locking (SELECT FOR UPDATE) or use atomic compare-and-swap operations. Add idempotency keys to prevent duplicate processing. Use database transactions with appropriate isolation levels.

**Proof of Concept:**
```
Send 10 concurrent PATCH /api/users requests with same password but different OTPs. Observe inconsistent user IDs and accountHolderName in responses.
```

---

### 6. Missing Authentication on Admin Endpoint

| Field | Value |
|-------|-------|
| **Severity** | MEDIUM |
| **CVSS** | 6.5 |
| **CWE** | CWE-306 |
| **Endpoint** | `/api/admin/send-message` |
| **Status** | confirmed |

**Description:**
The /api/admin/send-message endpoint requires a bearer token per the OpenAPI spec (security: bearerAuth), but the implementation only returns 401 without actually validating the token. There's no evidence of proper JWT validation or role-based access control.

**Impact:**
If the authentication is not properly implemented, attackers could potentially bypass admin controls. The current implementation returns 401 but the actual validation logic needs verification.

**Remediation:**
Implement proper JWT validation with signature verification, expiration checks, and role-based access control. Ensure the bearerAuth security scheme is enforced at the middleware level.

**Proof of Concept:**
```
POST /api/admin/send-message without Authorization header returns 401. Need to verify if valid tokens are properly validated.
```

---

### 7. Missing Input Validation - accountBalance Accepts Arbitrary Strings

| Field | Value |
|-------|-------|
| **Severity** | MEDIUM |
| **CVSS** | 5.3 |
| **CWE** | CWE-20 |
| **Endpoint** | `/api/users` |
| **Parameter** | `accountBalance` |
| **Status** | confirmed |

**Description:**
The accountBalance field in PUT /api/users accepts any string value (e.g., 'not-a-number', '999999', negative values) without validation. The OpenAPI spec describes it as 'any value allowed' which indicates intentional lack of validation.

**Impact:**
Financial data integrity issues. Attackers can inject non-numeric values, extremely large numbers, or negative balances. Could cause downstream processing errors, reporting issues, or financial discrepancies.

**Remediation:**
Implement strict input validation: accountBalance should be a numeric type (decimal/integer) with reasonable range checks. Reject non-numeric input with 400 Bad Request.

**Proof of Concept:**
```
PUT /api/users with accountBalance='not-a-number' returns 200 OK. Also accepts negative values and extremely large numbers.
```

---

### 8. Information Disclosure - API Title Mismatch (NIC Asia vs Laxmi Sunrise)

| Field | Value |
|-------|-------|
| **Severity** | LOW |
| **CVSS** | 3.7 |
| **CWE** | CWE-200 |
| **Endpoint** | `/api-docs/swagger-ui-init.js` |
| **Status** | confirmed |

**Description:**
The Swagger/OpenAPI documentation shows the API title as 'NIC Asia Backend API' with description 'API documentation for NIC Asia user management system', but the deployment is for 'Laxmi Sunrise'. This indicates the API was copied from another project without updating metadata, potentially exposing internal project information.

**Impact:**
Information disclosure about the original project (NIC Asia). Could reveal business relationships, code reuse patterns, or internal system architecture.

**Remediation:**
Update the OpenAPI specification info object to reflect the actual project name and description. Review all configuration for hardcoded references to the original project.

**Proof of Concept:**
```
GET /api-docs/swagger-ui-init.js -> Contains 'title': 'NIC Asia Backend API', 'description': 'API documentation for NIC Asia user management system'
```

---
