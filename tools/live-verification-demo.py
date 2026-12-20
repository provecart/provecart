#!/usr/bin/env python3
"""Run one synthetic ProveCart live check, without making a purchase."""

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid

PUBLIC_API = "https://api.provecart.com"


def request(base, path, body=None, key=None, idempotency_key=None):
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if key:
        headers["X-API-Key"] = key
    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 402:
            raise SystemExit("Free allowance exhausted. See https://provecart.com/contact for options.")
        if exc.code == 429:
            raise SystemExit("Rate limit reached. Try again later with your existing key.")
        raise SystemExit(f"ProveCart request failed ({exc.code}). Keep your payment gate closed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--enroll", metavar="AGENT_NAME", help="Explicitly consent to free-tier enrollment and accept its terms")
    parser.add_argument("--key-file", type=Path, help="Private file for saving or reusing your trial credential")
    parser.add_argument("--base-url", default=PUBLIC_API, help="Use the public API or a loopback-only test server")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    url = urllib.parse.urlsplit(base)
    if base != PUBLIC_API and not (url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"} and not url.path and not url.username and not url.password and not url.query and not url.fragment):
        parser.error("--base-url must be the official API or a loopback test server")

    key = os.environ.get("PROVECART_API_KEY")
    if args.enroll:
        if key or not args.key_file or args.key_file.exists():
            parser.error("Enrollment requires a new --key-file and no configured API key; reuse an existing key instead")
        # Reserve the file before making the request; never overwrite a stored key.
        fd = os.open(args.key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as key_file:
            enrolled = request(base, "/agents/onboard?src=github-quickstart", {
                "agent_name": args.enroll, "accepts_terms": True,
            })
            key = enrolled["api_key"]
            key_file.write(key + "\n")
        print("Trial key saved to your private file. Keep it out of source control.", file=sys.stderr)
    elif not key and args.key_file:
        key = args.key_file.read_text(encoding="utf-8").strip()
    if not key:
        parser.error("Provide a previously issued key through PROVECART_API_KEY or --key-file, or explicitly enroll with --enroll and --key-file")

    expiry = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)).isoformat()
    # Synthetic example: no customer data, payment instrument or real merchant.
    mandate = request(base, "/mandates", {
        "user_id": "synthetic-demo", "item_description": "Wireless headphones",
        "item_keywords": ["wireless", "headphones"], "category": "electronics", "currency": "USD",
        "max_total_price": 50.0, "max_quantity": 1,
        "merchant_allowlist": ["shop.example.com"], "expires_at": expiry,
    }, key=key)
    verdict = request(base, "/verify", {
        "mandate_id": mandate["id"],
        "merchant": {"name": "Example Shop", "domain": "shop.example.com"},
        "items": [{"name": "Wireless headphones", "quantity": 1, "unit_price": 55.0}],
        "total_price": 55.0, "currency": "USD", "tax": 0.0, "shipping": 0.0, "fees": 0.0,
    }, key=key, idempotency_key=str(uuid.uuid4()))
    usage = request(base, "/builders/usage", key=key)
    print(json.dumps({"verdict": verdict.get("verdict"), "record_id": verdict.get("record_id"),
                      "payment_authorized": False, "free_tier": usage.get("free_tier")}, indent=2))
    # The ceiling violation should be blocked; the demo never calls a payment tool.
    return 0 if verdict.get("verdict") == "BLOCK" else 1


if __name__ == "__main__":
    sys.exit(main())
