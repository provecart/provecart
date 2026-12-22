# Rate limits and verification quotas

ProveCart's production REST API is at https://api.provecart.com. Use an authorized API key for transaction verification.

| Limit | Current policy |
| --- | --- |
| Lifetime trial allowance | 25 completed rules-only verification checks per trial or builder key. No automatic overage charges. |
| Approved partner pilot allowance | 100 total lifetime rules-only checks on an existing approved key, including prior usage. Request approval privately through [ProveCart contact](https://provecart.com/#contact). No automatic charges. |
| Authenticated trial/builder requests | 60 requests per 60-second window per key on API-key-protected transaction access routes. |
| Enrollment | Public onboarding and signup endpoints enforce separate abuse limits. |
| Paid integrations | Limits and terms depend on the authorized integration. For per-check payment requirements, consult the current x402 catalog. |

The operational limits can be adjusted to protect availability. Read the [current onboarding terms](https://api.provecart.com/agents/onboard) and the authenticated `GET /builders/usage` response for the active allowance and remaining checks.

## Handling errors

- `429 Too Many Requests`: stop the current burst and respect the `Retry-After` header when present (seconds for trial/builder request limits). Back off before retrying. Signup throttling can require a longer wait. Do not create additional identities to evade a limit.
- `402` with `FREE_TIER_EXHAUSTED`: the lifetime allowance is depleted. Waiting does not replenish it. Contact ProveCart through [the upgrade link](https://provecart.com/#contact) or use a separately authorized paid integration. An exhausted trial never authorizes payment.
- `401` or `403`: use an authorized credential with the correct scope. Never send credentials in logs or public messages.
- Reuse the documented idempotency key for an exact retry of the same operation. An unavailable check does not authorize a purchase.

See the [OpenAPI contract](https://api.provecart.com/openapi.json), [authentication guide](https://provecart.com/auth.md), [pricing](https://provecart.com/pricing.md), [x402 catalog](https://api.provecart.com/x402/catalog), and [live verification quickstart](live-verification.md).
