# ProveCart security and reliability

## Authorization and data minimization

Use a dedicated trial or integrator key over HTTPS. Store it in secret settings. The verification service receives the transaction fields necessary to evaluate confirmed buyer requirements. Never send card numbers, passwords, private keys or unrelated data. See the [privacy policy](https://provecart.com/privacy) for current data handling terms.

## Verify the evidence

The current verdict token uses server-side HMAC-SHA-256 authentication. Integrators validate the returned token, record ID, transaction kind and exact proposed transaction using POST /verdicts/validate in the [OpenAPI contract](https://api.provecart.com/openapi.json). The server checks authenticity and conformity to the proposal. Third parties cannot verify the HMAC offline without the server secret. The API DID Ed25519 key is for agent certification credentials, a separate function from transaction verdict authentication. A transaction verdict is server-authenticated evidence, and recognition by a payment network or dispute adjudicator is not guaranteed. Verification is separate from payment authorization. Recheck after any cart or booking change.

## Retention and service providers

The [privacy policy](https://provecart.com/privacy) describes current storage. Mandates and submitted transaction details are retained in sealed evidence records, and those records are not deleted through account deletion. Account and agent registry data can be requested for deletion at hello@provecart.com. Minimize or redact unnecessary fields, including for monitoring tests; use fictional data when evaluating. Hosting, optional AI review and contact-form service providers process data as described in the privacy policy. Rules-only trial verification does not invoke the optional AI review. No independent security audit or formal availability commitment is claimed.

## Recovery and integration

Use stable idempotency keys for logical requests and do not blindly retry payment. Treat timeouts, malformed responses, 401, 403, 402 and 429 as verification unavailable; back off on rate limits. A MATCH is necessary when the operator requires enforcement. REVIEW and BLOCK require a correction or confirmation within the original authorization. For a controlled pilot, monitoring mode provides a verdict without issuing a payment-authorizing token. The checkout host controls its own fallback policy. Monitoring consumes the same trial allowance and is available through POST /monitor/cart, /monitor/booking, /monitor/reservation, /monitor/digital-service and /monitor/invoice. See the [pilot guide](https://github.com/provecart/provecart/blob/main/docs/portage-pilot.md) for an end-to-end example.

The [public evaluation](https://provecart.com/evaluation/README.md) is synthetic and reproducible; it does not establish an SLA or production accuracy. See [health](https://api.provecart.com/health), [pricing](https://provecart.com/pricing) and [contact](https://provecart.com/#contact) for integration support and incident reporting.
