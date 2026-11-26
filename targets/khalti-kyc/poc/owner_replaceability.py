#!/usr/bin/env python3
"""
Focused follow-up: can the OWNER replace their own document, and can metadata-only
be changed? Completes the replaceability matrix.

Also verifies what the app itself would hit: the shipped service calls
  storage.from(bucket).upload(path, file, {upsert: true, cacheControl: "3600"})
so an owner-side upsert is the realistic production path.
"""
import hashlib
import json
import time
import urllib.error
import urllib.request

BASE = "https://mprsanwpuxtiwklvftfg.supabase.co"
ANON = ("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
        "eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im1wcnNhbndwdXh0aXdrbHZmdGZnIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODIwOTU1NjYsImV4cCI6MjA5NzY3MTU2Nn0."
        "X8-OV8TnOqXAQB91ZCMYTew-CMstvh7xz55r8mxXogA")
BUCKET = "kyc-id-front"
ORIG = b"OWNER-ORIGINAL-CONTENT"
REPL = b"OWNER-REPLACEMENT-CONTENT"
OUT = []


def call(m, p, h=None, b=None):
    d = json.dumps(b).encode() if isinstance(b, (dict, list)) else b
    r = urllib.request.Request(BASE + p, method=m, data=d)
    for k, v in (h or {}).items():
        r.add_header(k, v)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return None, str(e).encode()


def state(path):
    code, body = call("GET", f"/storage/v1/object/public/{path}")
    sha = hashlib.sha256(body).hexdigest() if code == 200 else None
    if sha == hashlib.sha256(ORIG).hexdigest():
        s = "ORIGINAL"
    elif sha == hashlib.sha256(REPL).hexdigest():
        s = "REPLACED"
    else:
        s = "OTHER" if code == 200 else "GONE"
    return code, s, len(body)


def acct(tag):
    e = f"own.{tag}.{int(time.time())}@example.com"
    for _ in range(4):
        r = urllib.request.Request(BASE + "/auth/v1/signup", method="POST",
                                   data=json.dumps({"email": e, "password": "Owner-Probe-2026"}).encode())
        r.add_header("apikey", ANON)
        r.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(r, timeout=30) as resp:
                d = json.load(resp)
            return d["access_token"], d["user"]["id"]
        except urllib.error.HTTPError as ex:
            if ex.code == 429:
                time.sleep(15)
                continue
            raise
    raise SystemExit("rate limited")


def log(label, code, body, st):
    txt = body.decode("utf-8", "replace")[:150]
    OUT.append({"test": label, "status": code, "body": txt, "state_after": st})
    print(f"  [{code:>4}] {label:<50} state={st:<9} {txt[:70]}")


if __name__ == "__main__":
    print("=" * 82)
    print("OWNER-SIDE REPLACEABILITY — can a user overwrite their own document?")
    print("=" * 82)

    jwt, uid = acct("o")
    H = {"apikey": ANON, "Authorization": f"Bearer {jwt}"}
    path = f"{BUCKET}/{uid}/own-doc.jpg"
    rel = f"{uid}/own-doc.jpg"
    print(f"  owner: {uid}")

    code, body = call("POST", f"/storage/v1/object/{path}",
                      {**H, "Content-Type": "image/jpeg"}, ORIG)
    c, s, n = state(path)
    log("owner creates own document", code, body, s)

    code, body = call("POST", f"/storage/v1/object/{path}",
                      {**H, "Content-Type": "image/jpeg",
                       "x-upsert": "true", "cache-control": "3600"}, REPL)
    c, s, n = state(path)
    log("owner POST x-upsert (app-shaped upload())", code, body, s)

    code, body = call("PUT", f"/storage/v1/object/{path}",
                      {**H, "Content-Type": "image/jpeg"}, REPL)
    c, s, n = state(path)
    log("owner PUT (object update)", code, body, s)

    code, body = call("POST", f"/storage/v1/object/{path}",
                      {**H, "Content-Type": "image/jpeg",
                       "x-upsert": "true", "x-metadata": json.dumps({"mimetype": "text/html"})}, REPL)
    c, s, n = state(path)
    log("owner POST x-upsert + x-metadata swap", code, body, s)

    print("\n  -- control: what DOES succeed for the owner --")
    newp = f"{uid}/own-doc-v2.jpg"
    code, body = call("POST", f"/storage/v1/object/{BUCKET}/{newp}",
                      {**H, "Content-Type": "image/jpeg"}, REPL)
    c, s, n = state(f"{BUCKET}/{newp}")
    log("owner creates a SECOND (new path) document", code, body, s)

    code, body = call("POST", "/storage/v1/object/move",
                      {**H, "Content-Type": "application/json", "x-upsert": "true"},
                      {"bucketId": BUCKET, "sourceKey": newp,
                       "destinationKey": rel})
    c, s, n = state(path)
    log("owner move SECOND over FIRST (x-upsert)", code, body, s)

    print("\n  final state of the original path:")
    c, s, n = state(path)
    print(f"    {s}  HTTP {c}  {n} B")

    json.dump(OUT, open("evidence/owner-replaceability.json", "w"), indent=2)
    print("\nWrote owner-replaceability.json")
