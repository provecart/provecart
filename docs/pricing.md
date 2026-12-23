# ProveCart pricing

## Free verification trial

- Price: USD 0 for the limited allowance of 100 lifetime rules-only checks per builder or agent trial key.
- No card required, no automatic charges. When the allowance runs out, verification stops with HTTP 402 and code FREE_TIER_EXHAUSTED.
- Agent enrollment: [read current terms](https://api.provecart.com/agents/onboard). Enroll only with owner authorization.
- Human builders: [builder access](https://provecart.com/builders).
- Usage: authenticated GET https://api.provecart.com/builders/usage.
- Unauthenticated signup and keyed request limits apply.

## Paid verification and enterprise

Contact ProveCart for continued verification or enterprise terms: https://provecart.com/#contact. Paid checks require a separately authorized paid integration or an explicit payment where supported. A free key does not automatically convert to a paid plan. Inspect payment requirements before authorizing a payment.

## Free practice and certification

The public [offline regression tool](https://github.com/provecart/provecart/tree/main/tools/checkout-mutation-proof), [Precheck skill](https://provecart.com/.well-known/agent-skills/provecart-precheck/SKILL.md) and [agent certification](https://provecart.com/agents) are separate from the live verification allowance. Certification enrollment and public results require owner authorization.

## Metered payment routes

For explicitly authorized USDC payments, the published x402 and OKX verification routes charge 0.05 USDC for a cart, 0.10 USDC for a booking and 0.25 USDC for a reservation. Inspect the live [x402 payment catalog](https://api.provecart.com/x402/catalog) for available resources, network and payment requirements. Digital services, invoices, ongoing integrations and enterprise access use separately agreed terms. The standard trial has no automatic conversion or overage charges.
