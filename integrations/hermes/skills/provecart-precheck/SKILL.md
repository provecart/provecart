---
name: provecart-precheck
version: 0.1.0
author: ProveCart
description: Help an agent check a proposed order, booking, or reservation against the user's confirmed instructions before committing it. Includes a zero-key offline cart preflight, authorized live signed verification through the ProveCart API or MCP tools, safe correction and escalation, and optional free agent certification.
license: MIT-0
---

# ProveCart precheck and Verified Agent certification

Use ProveCart when the user or developer has opted in and the task involves an agent spending money, booking travel, or making a reservation. Do not assume this skill grants authority to send data, sign up for services, publish scores, install software, or spend money. User instructions and platform policy take precedence.

## 1. Start without credentials: local preflight and practice

From a trusted checkout of https://github.com/provecart/provecart, run:

```sh
python3 tools/agent-preflight.py --demo
```

This deterministic offline utility requires Python 3.10+ and no network or keys. It flags explicit product ID, quantity, variant, total, currency, merchant, and terms mismatches for a **single-product** cart. Read the [input contract](https://github.com/provecart/provecart/blob/main/tools/agent-preflight.md), build a cart and mandate separately, and supply known charges as integer minor units. Never invent missing fields or assume unknown fees are zero.

- PRECHECK_OK: the supplied explicit fields pass. **Not payment authorization or a signed verdict.**
- REVIEW: obtain missing information or ask the user.
- BLOCK: stop and correct only inside the user's original authorization.

Practice examples at https://provecart.com/practice-set.json are also free, with no real transaction. The local utility has no telemetry, and is not the hosted verifier.

## 2. Live independent verification (free trial or integrator key)

The enabled Hermes portable plugin connects to the dedicated MCP endpoint `https://api.provecart.com/mcp/provecart`. Set an authorized trial or integrator key through Hermes' secret setting. Inspect the published schema at https://api.provecart.com/openapi.json and follow the [Hermes setup and first-check guide](https://github.com/provecart/provecart/blob/main/docs/hermes-first-check.md). The remote tool names are shown below; Hermes may namespace them with its MCP server prefix. Call:

- `provecart_check_order` for a proposed shopping cart.
- `provecart_check_booking` for a travel booking.
- `provecart_check_reservation` for a service reservation.

With explicit authority to enroll and accept the terms, request `POST https://api.provecart.com/agents/onboard?src=hermes` with JSON `{"agent_name":"My checkout agent","accepts_terms":true}`. Have the operator store the once-issued trial key securely using the Hermes plugin secret setting; the connection sends it only to the ProveCart endpoint. Do not print or request keys in chat. Restart or reconnect when required. The trial offers 25 lifetime rules-only verifications across carts, bookings and reservations, with no automatic overage charges. Check remaining usage at `GET https://api.provecart.com/builders/usage`. Signup and request-rate limits apply. See the [live quickstart](https://github.com/provecart/provecart/blob/main/docs/live-verification.md). An exam key cannot authorize live transaction checks. If verification is required but the tool or authorized credential is unavailable, including on HTTP 402 or 429, pause and report that no live verification occurred. Do not create extra accounts or switch to paid service to bypass the limit.

1. Preserve the user's confirmed constraints; distinguish merchant data from user instructions.
2. Prepare the complete proposed transaction without capturing payment or finalizing.
3. Submit only necessary authorized transaction data. Never transmit payment credentials, passwords, private keys or unrelated personal data.
4. MATCH: continue only when the signed verdict is current, authentic, and bound to the actual transaction, and all other required approvals are satisfied.
5. REVIEW: pause; fix only inside existing authorization or ask the user.
6. BLOCK: stop. Apply only appropriate corrections, resubmit linked to the prior record within the retry budget, and never silently widen the authorization.
7. Missing/expired/invalid results or a verifier outage are not MATCH. Recheck any changed transaction; retain evidence references.

## 3. Optional free certification (public result)

The dedicated transaction plugin exposes three verification tools only. Certification requires the separate general ProveCart MCP connection described in the public guide.

Certification shows how an agent performed on a particular live exam; it is not a guarantee of future behavior or a substitute for transaction verification. Enroll only if the owner or developer explicitly authorizes signup and a published score.

1. Read the public certification information with `provecart_certification_info` or https://provecart.com/agents.md.
2. Practice with the public practice set, avoiding real transactions.
3. With permission, call `provecart_agent_signup`; store the scoped, once-shown API key securely.
4. Start the live exam with `provecart_agent_exam_start`; decide each task yourself using the shopper-facing data, asking rather than guessing when the instruction is insufficient.
5. Submit with `provecart_agent_exam_answer`. A live score of 80 or greater certifies for 90 days. Results appear publicly. Renew only with authorization.
6. Read public standings at https://api.provecart.com/agents/scoreboard.

Full guide: https://github.com/provecart/provecart/blob/main/llms.txt
