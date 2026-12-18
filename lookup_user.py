#!/usr/bin/env python3
"""
Finds the user ID(s) for an account from its email and password.

  1. POST the login address  with {"email": ..., "password": ...}
  2. Takes the token (JWT) from the response and reads the IDs inside it
  3. GET the user address with header Session-Token: <token>, and reads the IDs in that response

Every ID found is a "candidate". The search later keeps only events whose user_id equals a
candidate, and the report says which ID matched.

Never prints the password or the token. Needs only the Python standard library.

Environment variables: ENVIRONMENT (QA or PROD), LOOKUP_EMAIL, LOOKUP_PASSWORD,
LOGIN_URL_QA, USER_URL_QA, LOGIN_URL_PROD, USER_URL_PROD
Output: appends USER_IDS=<id1,id2,...> to the file named by GITHUB_ENV (when set).
"""
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request

UUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
JWT = re.compile(r"^eyJ[\w-]+\.[\w-]+\.[\w-]+$")


def summary(text):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(text + "\n")


def fail(title, why, fix):
    print(f"::error title={title}::{why} {fix}")
    summary(f"## ❌ {title}\n\n**What went wrong:** {why}\n\n**What to do:** {fix}\n")
    sys.exit(1)


def call(method, url, headers=None, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("accept", "application/json")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return None, str(e)


def parse(text):
    try:
        return json.loads(text)
    except ValueError:
        return None


def field_names(value, path="", out=None):
    """Field names only (never values), to explain failures safely."""
    out = [] if out is None else out
    if isinstance(value, dict):
        for k, v in value.items():
            field_names(v, f"{path}.{k}" if path else k, out)
    else:
        out.append(path)
    return out


def find_token(value):
    if isinstance(value, dict):
        for v in value.values():
            hit = find_token(v)
            if hit:
                return hit
    elif isinstance(value, list):
        for v in value:
            hit = find_token(v)
            if hit:
                return hit
    elif isinstance(value, str) and JWT.match(value):
        return value
    return None


def token_claims(token):
    try:
        part = token.split(".")[1]
        part += "=" * (-len(part) % 4)
        return json.loads(base64.urlsafe_b64decode(part))
    except Exception:
        return None


def uuids_in(value, path, found, depth=0):
    """Collect {id: field name} for UUID-looking values. Lists are skipped on purpose."""
    if isinstance(value, dict):
        for k, v in value.items():
            uuids_in(v, f"{path}.{k}" if path else k, found, depth + 1)
    elif isinstance(value, str) and UUID.match(value):
        found.setdefault(value.lower(), path)


def main():
    email = os.environ.get("LOOKUP_EMAIL", "").strip()
    password = os.environ.get("LOOKUP_PASSWORD", "")
    env_name = os.environ.get("ENVIRONMENT", "").strip().upper()
    login_url = os.environ.get(f"LOGIN_URL_{env_name}", "").strip()
    user_url = os.environ.get(f"USER_URL_{env_name}", "").strip()

    if not login_url or not user_url:
        fail("Lookup not available",
             f"The login and user lookup addresses for {env_name or 'this environment'} are not set up.",
             f"Ask the repo admin to add the repository variables LOGIN_URL_{env_name} and USER_URL_{env_name} "
             "(Settings > Secrets and variables > Actions > Variables).")

    print(f"STEP 1 of 5: Looking up the user ID. Logging in as {email} ({env_name})")
    status, text = call("POST", login_url, body={"email": email, "password": password})
    if status is None:
        fail("Could not reach the login service", f"The connection failed ({text}).",
             "Run it again in a few minutes. If it keeps failing, tell the repo admin.")
    if status in (400, 401, 403):
        fail("Login failed", f"The login service did not accept that email and password (HTTP {status}).",
             "Check the email and password, and that the account is a " + (env_name or "this environment") + " account, then run it again.")
    if status >= 400:
        fail("Login service error", f"The login service returned HTTP {status}.",
             "Run it again later. If it keeps failing, tell the repo admin.")

    data = parse(text)
    if data is None:
        fail("Unexpected login response", "The login service did not return JSON.", "Tell the repo admin.")
    token = find_token(data)
    if not token:
        fail("No token in the login response",
             "The login worked but no token was found. Fields received: " + ", ".join(field_names(data)[:15]) + ".",
             "Tell the repo admin so the lookup can be adjusted.")
    print(f"::add-mask::{token}")  # keep the token out of the logs
    print("  Login OK.")

    candidates = {}
    claims = token_claims(token)
    if claims:
        uuids_in(claims, "token", candidates)

    status, text = call("GET", user_url, headers={"Session-Token": token})
    if status is not None and status < 400:
        user_data = parse(text)
        if user_data is not None:
            uuids_in(user_data, "user", candidates)
    else:
        print(f"::warning title=User details unavailable::The user API call did not work (HTTP {status}). Using the IDs inside the token only.")

    if not candidates:
        fail("No user ID found", "No user ID could be read from the token or the user details.",
             "Tell the repo admin so the lookup can be adjusted.")

    print("  Found these ID fields (values are used for the search):")
    for uid, field in candidates.items():
        print(f"  {field}")

    ids = ",".join(candidates.keys())
    path = os.environ.get("GITHUB_ENV")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"USER_IDS={ids}\n")
            f.write(f"LOOKUP_FIELDS={'; '.join(sorted(set(candidates.values())))}\n")
    summary(f"Found {len(candidates)} ID(s) for this account: {', '.join(sorted(set(candidates.values())))}. The report lists the one that matched the logs.\n")


if __name__ == "__main__":
    main()
