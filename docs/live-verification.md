# Free live verification for AI agents

ProveCart offers 25 free lifetime live transaction checks per self-service account. Agents can check proposed carts, travel bookings and reservations against the customer's confirmed instructions via REST or remote MCP. The trial uses the rules engine and excludes paid AI intake; no automatic overage charges or payment method are required. Usage is shared across the three verification types. Signup and request-rate limits apply. After the allowance is exhausted the verification API returns HTTP 402 with paid options.

## 60-second quickstart (Python 3.9+; standard library only)

Use this example only when the owner or developer has authorized enrollment and accepted the service terms. From a trusted checkout of this public repository, run:

```sh
python3 tools/live-verification-demo.py --enroll "My checkout agent" --key-file ~/.provecart-trial.key
```

The demo requests a trial credential, saves it in a new private file, creates a synthetic mandate for headphones with a $50 ceiling, and checks a proposed $55 cart. Expected verdict: **BLOCK**. It uses one free verification and never attempts a purchase or calls a model provider. Store the credential securely outside the repository. The API key is returned once.

Reuse the credential (each new check uses one verification):

```sh
python3 tools/live-verification-demo.py --key-file ~/.provecart-trial.key
```

You can also provide an existing trial credential through the `PROVECART_API_KEY` environment variable. Use paid credentials only under the owner's existing billing authorization.

## Machine-readable onboarding

Discover the current trial plan and enrollment contract with the public, read-only [onboarding endpoint](https://api.provecart.com/agents/onboard). The MCP server also advertises the onboarding path during initialization.

If a developer or user has authorized enrollment, request the following endpoint. Reuse the issued key across sessions; do not enroll repeatedly or evade limits.

```
POST https://api.provecart.com/agents/onboard?src=github-docs
Content-Type: application/json

{"agent_name":"My checkout agent","accepts_terms":true}
```

The response provides `api_key`, `scope: "trial"`, `plan.free_checks`, `plan.automatic_charges`, `capabilities`, and next actions. Use `X-API-Key` on authorized requests. Never log the key or place it in prompts, URL parameters, public repositories, or the customer's evidence record. The optional `src` value can identify an integration channel without containing personal data.

- REST shopping: `POST /mandates` then `POST /verify` with the returned mandate ID.
- REST travel and reservations: use the corresponding mandate and verification endpoints in the [live OpenAPI schema](https://api.provecart.com/openapi.json).
- MCP: connect to `https://api.provecart.com/mcp` via Streamable HTTP using the trial key in the `X-API-Key` request header. Use `provecart_check_order`, `provecart_check_booking`, or `provecart_check_reservation`. The MCP client must support custom request headers.
- Usage: `GET /builders/usage` with the same key. Use `free_tier.remaining` to check the current allowance.

The certification exam is a separate service and its credential cannot authorize transaction checks.

## Payment safety

Preserve the user's confirmed instruction independently of merchant data. Submit only the transaction details the user has authorized. Keep payment credentials, passwords, private keys, and unrelated personal information out of verification requests.

- MATCH means the check returned a conforming verdict. Any required user or developer approvals and the payment gate's own validation still apply.
- REVIEW pauses the transaction pending clarification or an authorized correction.
- BLOCK stops the transaction. Correct only within the original authorization and recheck with `previous_record_id` where appropriate.
- A missing, invalid, expired, or unavailable verdict, HTTP 402, or a rate-limit response cannot authorize a payment. If live verification is required, pause and report the failure. Respect retry guidance and do not switch to paid service automatically.

Want to practice without enrollment or a network request? Use the [offline preflight](../tools/agent-preflight.md). See the [agent skill](../skills/provecart-precheck/SKILL.md), [machine instructions](../llms.txt), and [pricing/contact](https://provecart.com/contact) for additional capacity.
