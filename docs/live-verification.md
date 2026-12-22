# Free live verification for AI agents

ProveCart offers 25 free lifetime live transaction checks per self-service account. Agents can check proposed carts, travel bookings, reservations, digital-service charges and approved business invoices against the customer's confirmed instructions via REST or remote MCP. The trial uses the rules engine and excludes paid AI intake; no automatic overage charges or payment method are required. Usage is shared across all five verification types and monitoring. Signup and request-rate limits apply. After the allowance is exhausted the verification API returns HTTP 402 with paid options.

### Approved early pilot partners

If your project has an existing, operator-authorized transaction workflow and needs a longer integration trial, ProveCart can approve a **100-check total lifetime allowance** on your existing trial or builder key. The allowance includes previous checks, uses rules-only verification, and has no payment method or automatic charges. Request approval through [ProveCart contact](https://provecart.com/#contact) with your project and the API key ID shown in authenticated `GET /builders/usage`. Share the identifier privately and never send the raw API key. Approval is required; ordinary self-service enrollment retains 25 checks. Reuse your existing key, and check the updated allowance in `GET /builders/usage` after approval.

## Try one real, already-authorized transaction

If you already have an AI agent preparing a shopping cart, booking or reservation, start with the synthetic example below, then check one real proposal before it is committed. Keep your buyer's original instructions separate from the merchant's proposed details. No additional purchase is required for the pilot. Read the [one-cart challenge](one-cart-challenge.md) or request free help mapping your agent's fields in [pilot support](https://github.com/provecart/provecart/issues/1). Share only your project and integration question publicly, without customer data or credentials.

If you discovered ProveCart through a marketplace, you can optionally use its non-personal source label on your authorized enrollment request: `src=clawhub`, `src=modelscope`, `src=lobehub`, `src=huggingface`, `src=corpusiq`, `src=hermes`, `src=spree`, or `src=agent402`. This helps us measure integration channels in aggregate. Leave the label out if you prefer, and reuse an existing trial key instead of enrolling again.

For digital services, subscriptions and approved invoices, see [spending verification](spending-verification.md). Its two additional MCP tools are available at `https://api.provecart.com/mcp/spending`. The [checkout guard and protocol compatibility guide](protocol-compatibility.md) provides a client for monitoring and verifying the signed verdict at the final payment gate.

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

## One MCP call with an existing key (no repository checkout)

If your host already supports remote MCP with custom authentication headers, connect to `https://api.provecart.com/mcp` using your authorized trial credential in `X-API-Key`. Enroll only with the operator’s explicit consent as described above, and reuse the credential. No local package installation is required.

Open the remote tool `provecart_check_order`. It accepts the separately confirmed mandate and proposed cart together, so an MCP client can perform the first check in one tool call. The arguments below are deliberately synthetic and exceed the buyer’s budget. Replace `REPLACE_WITH_NEAR_TERM_UTC_TIMESTAMP` with a valid future UTC ISO 8601 timestamp such as one hour from the current time. This example consumes one free check if you run it live, without initiating a purchase.

```json
{
  "mandate": {
    "user_id": "synthetic-demo",
    "item_description": "Wireless headphones",
    "item_keywords": [
      "wireless",
      "headphones"
    ],
    "category": "electronics",
    "max_total_price": 50.0,
    "max_quantity": 1,
    "currency": "USD",
    "merchant_allowlist": [
      "shop.example.com"
    ],
    "expires_at": "REPLACE_WITH_NEAR_TERM_UTC_TIMESTAMP"
  },
  "cart": {
    "merchant": {
      "name": "Example Shop",
      "domain": "shop.example.com"
    },
    "items": [
      {
        "name": "Wireless headphones",
        "quantity": 1,
        "unit_price": 55.0
      }
    ],
    "total_price": 55.0,
    "currency": "USD",
    "tax": 0.0,
    "shipping": 0.0,
    "fees": 0.0
  }
}
```

Expected verdict: **BLOCK**, because the known all-in total of $55 exceeds the $50 ceiling. Do not submit real transaction information until the operator and buyer authorize that use. For your own planned checkout, build the mandate from the independently confirmed customer instruction, and the cart from the actual merchant response. Use accurate prices, currency, quantities and known fees. Unknown charges require clarification; the explicit zero amounts in this synthetic example are known values. Do not silently substitute defaults for unknown real fees.

Keep your normal approval and payment flow. A successful tool response is insufficient by itself: confirm the signed verdict is current, authentic and bound to the exact proposed transaction. `REVIEW`, `BLOCK`, tool errors and unverifiable verdicts pause the transaction. For bookings and reservations, use the corresponding tool exposed by `tools/list`.

## Travel and reservation examples

Use the transaction-only remote MCP endpoint `https://api.provecart.com/mcp/provecart` if you only need the three transaction tools. It uses the same authorized `X-API-Key` and shares the same trial allowance. Existing integrations using `/mcp` continue to work. The [OpenAPI contract](https://api.provecart.com/openapi.json) describes REST endpoints, the required API-key header, and verification response and error shapes.

These examples are synthetic. Replace every `TRAVEL_DATE` with the same actual future date (`YYYY-MM-DD`) and `AUTHORIZATION_EXPIRY` with a near-term UTC ISO 8601 timestamp chosen within the buyer's authorization. Each authenticated example consumes one free check. No checkout or reservation is created by a verification request.

### Travel booking (`provecart_check_booking`)

**Traveler input:** the mandate contains traveler objects with `name` fields; the proposed booking contains a list of traveler-name strings. Use actual identification-form names only when necessary and authorized. Include the known itinerary and all-in price. Flight timestamps must include UTC offsets for a `MATCH`. A round trip must return to the authorized origin. For authorized lodging, supply the actual property and city (`stays[].city`), room details, and stay dates. Contradictory amounts or missing required evidence pause the transaction.

```json
{
  "mandate": {
    "user_id": "synthetic-demo",
    "travelers": [
      {
        "name": "Synthetic Traveller"
      }
    ],
    "origin": {
      "airport": "SFO"
    },
    "destination": {
      "airport": "JFK"
    },
    "departure_date": "TRAVEL_DATE",
    "cabin": "economy",
    "max_connections": 0,
    "max_total_price": 500,
    "currency": "USD",
    "merchant_allowlist": [
      "travel.example.com"
    ],
    "expires_at": "AUTHORIZATION_EXPIRY"
  },
  "booking": {
    "merchant": {
      "name": "Example Travel",
      "domain": "travel.example.com"
    },
    "travelers": [
      "Synthetic Traveller"
    ],
    "legs": [
      {
        "carrier": "XX",
        "flight_number": "XX100",
        "from_airport": "SFO",
        "to_airport": "JFK",
        "depart_at": "TRAVEL_DATET08:00:00-08:00",
        "arrive_at": "TRAVEL_DATET16:30:00-05:00"
      }
    ],
    "fare": {
      "cabin": "economy",
      "refundability": "refundable",
      "change_fee": 0
    },
    "price": {
      "total": 440,
      "base_fare": 400,
      "taxes": 30,
      "carrier_fees": 10,
      "ancillaries": 0
    },
    "currency": "USD"
  }
}
```

For REST, POST the `mandate` object to `/booking-mandates`; then POST the `booking` object plus `mandate_id` from the returned mandate to `/verify-booking`. Expected synthetic verdict: MATCH. A different destination, date, traveler, fare term or excess total requires a check before any existing approval or payment flow can continue.

### Service reservation (`provecart_check_reservation`)

```json
{
  "mandate": {
    "user_id": "synthetic-demo",
    "service_description": "Table reservation",
    "provider_name": "Example Restaurant",
    "date": "TRAVEL_DATE",
    "time": "19:00",
    "party_size": 2,
    "name_on_reservation": "Synthetic Diner",
    "max_deposit": 20,
    "max_total_price": 100,
    "currency": "USD",
    "merchant_allowlist": [
      "restaurant.example.com"
    ],
    "expires_at": "AUTHORIZATION_EXPIRY"
  },
  "reservation": {
    "service_description": "Table reservation",
    "merchant": {
      "name": "Example Restaurant",
      "domain": "restaurant.example.com"
    },
    "provider_name": "Example Restaurant",
    "date": "TRAVEL_DATE",
    "time": "19:00",
    "party_size": 2,
    "name_on_reservation": "Synthetic Diner",
    "deposit_amount": 10,
    "total_amount": 80,
    "currency": "USD"
  }
}
```

For REST, POST the `mandate` object to `/reservation-mandates`; then POST the `reservation` object plus the returned `mandate_id` to `/verify-reservation`. Expected synthetic verdict: MATCH. Wrong party size, time, provider or excessive deposit must pause the flow. Supply the actual selected `service_description` from the reservation evidence; missing or different service evidence returns `REVIEW`. A deposit must be within both the approved deposit cap and the all-in reservation total. A free-cancellation cutoff of 48 hours is earlier and less flexible than a 24-hour cutoff. Retain your normal confirmation controls.

### Additional transaction evidence

Include only evidence established by the merchant or the authorized host. Unknown fields in the transaction input are rejected so an important condition cannot be silently discarded.

- **Cart:** Use the `{value, required}` format for the `variant_constraints` keys `maximum_external_dimensions_inches` (including wheels and handles), `minimum_warranty_months`, and `sku` (exact approved SKU). Supply the observed `external_dimensions_inches`, `warranty_months` or `warranty_lifetime`, `sku`, and any conflicting `condition_claims` or `sku_claims` in the corresponding item.
- **Multiple independent cart items:** for a buyer-approved shopping list, use `line_requirements` with unique `line_id`, approved `sku`, exact `quantity`, `description`, `allow_substitution`, `max_unit_price`, `required_attributes` and `minimum_numeric_attributes` as applicable. In each actual cart item, provide `mandate_line_id`, observed `sku`, `attributes`, conflicting `attribute_claims`, `line_merchant`, and per-line delivery dates when required. Use `estimated_delivery_start_date` and `estimated_delivery_date` for the start and end of a delivery window. Establish the actual evidence from the merchant before submitting it; missing or contradictory evidence holds the transaction.
- **Flight and hotel:** use `no_add_ons` on the mandate when extras are prohibited, and report `selected_add_ons` and `charges_complete` on the proposed booking. For an authorized lodging cancellation limit, supply the actual `stays[].cancellation` terms, including `free_cancellation_hours_before`, `cancellation_fee` and known refundability. Set `require_complete_charges`, `max_payment_authorization`, `max_quote_age_seconds` and `require_merchant_hold` when mandated, and supply `payment_authorization_amount`, `quote_created_at`, `quote_expires_at`, `merchant_hold_ref` and `merchant_hold_version` as applicable. Exact fare classes may be restricted through `fare_terms.allowed_fare_classes`. A stable opaque hold reference and version enables duplicate matching-check detection for authenticated integrators on the current service. A paid pooled verification path cannot establish an integrator-scoped hold guarantee. Exact retries use the same idempotency key. Keep the final native merchant quote, approval, atomic payment idempotency and settlement controls in the host.
- **Reservation:** an explicit `service_alternates` list defines approved equivalent services. The mandate may pin `location.branch_id`, `time_zone`, `max_gratuity_amount`, `max_payment_authorization`, `allow_card_on_file`, `max_quote_age_seconds`, and `require_complete_charges`. Supply `scheduled_at` with its UTC offset, `gratuity_amount` and `gratuity_source`, `payment_authorization_amount`, `card_on_file`, `quote_created_at`, `quote_expires_at`, and `charges_complete` when required. Keep late-cancellation fees distinct from `cancellation.no_show_fee`, which is compared with the independently approved `cancellation.max_no_show_fee`. The quote timestamps are checked against the configured age and expiry. The host authenticates the merchant's quote and retains its existing payment idempotency controls.
- **Digital subscriptions:** an initial subscription charge must belong to the approved anchor cycle. Later cycles require explicit renewal authority. The optional signed `max_fees_minor` sets a ceiling on disclosed non-tax fees; `0` prohibits additional fees. Revalidate the signed decision before payment, including its authorized spending window.

Missing or conflicting required evidence pauses the action. The existing API keys, pricing and verification endpoints apply to these optional policy fields. Requests containing a payment authorization for a malformed or incomplete API body are refused before settlement when the body fails validation. A 503 from verification or health should pause the workflow.

### Handle the resulting verdict

Treat `record_id`, `verdict_token` and `cart_hash` as the evidence reference, signed verdict and exact transaction binding. `MATCH` with a valid current token, matching transaction and all existing approvals can continue; otherwise pause. `REVIEW` or `BLOCK` may carry structured `corrections`. Resubmit a permitted correction with `previous_record_id` and the appropriate changed flag when applicable. For REST retries of an unchanged body, reuse the same `Idempotency-Key`; a changed body requires a new key. HTTP 401 means the credential is missing/invalid, 403 means insufficient scope, 402 means the free allowance is exhausted, 409 means an idempotency conflict, 422 means request data needs correction, 429 means rate limited, and 503 means verification is temporarily unavailable. An overload response includes `Retry-After`; wait that long and retry the identical verification request with the same `Idempotency-Key`. A timeout or lost connection also requires the same key if the request body is unchanged. A completed durable verification can be replayed under that key without creating another verification receipt. Always revalidate the returned token against the current checkout and retain the host's separate payment idempotency. Never silently charge after free allowance exhaustion or retry a payment blindly.

## Payment safety

Preserve the user's confirmed instruction independently of merchant data. Submit only the transaction details the user has authorized. Keep payment credentials, passwords, private keys, and unrelated personal information out of verification requests.

- MATCH means the check returned a conforming verdict. Any required user or developer approvals and the payment gate's own validation still apply.
- REVIEW pauses the transaction pending clarification or an authorized correction.
- BLOCK stops the transaction. Correct only within the original authorization and recheck with `previous_record_id` where appropriate.
- A missing, invalid, expired, or unavailable verdict, HTTP 402, or a rate-limit response cannot authorize a payment. If live verification is required, pause and report the failure. Respect retry guidance and do not switch to paid service automatically.

Want to practice without enrollment or a network request? Use the [offline preflight](../tools/agent-preflight.md). See the [agent skill](../skills/provecart-precheck/SKILL.md), [machine instructions](../llms.txt), and [pricing/contact](https://provecart.com/#contact) for additional capacity.
