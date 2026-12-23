# Checkout guard and agent-commerce compatibility

ProveCart's independent pre-payment check can sit beside a host's existing authorized payment flow. This client reference works with supported, unambiguous checkout shapes from Google AP2, UCP, Stripe/OpenAI ACP, Mastercard Verifiable Intent and Visa Intelligent Commerce. Native identity, credentials, cryptographic mandate verification, consent, quote freshness and payment settlement remain the host's responsibility. The adapters are tested against synthetic fixtures and the ProveCart API. They carry no payment credentials and do not establish network certification, partnerships or universal conformance across arbitrary protocol extensions.

## Install the public client

Copy `preflight.py` and `checkout_guard.py` from [tools/checkout-guard](../tools/checkout-guard/) into the trusted host project. They use Python's standard library. The hosted backend remains a separate API. Store your trial or integrator key as `PROVECART_API_KEY` in the host's secret storage. The existing free trial includes 100 lifetime checks. No automatic trial overage.

```python
import os
from checkout_guard import api_transport, check_protocol

transport = api_transport(os.environ['PROVECART_API_KEY'])
# `native_checkout` and `authenticated_cart` come from the host's authenticated,
# current merchant quote and independently approved mandate association.
# Use the same attempt ID for exact retries and a new one for a changed quote.
decision = check_protocol('ucp', native_checkout, authenticated_cart,
                          buyer_mandate_id, transport, attempt_id)
if decision['permit']:
    # The host rechecks authorization and the exact current checkout under its lock.
    # It then uses its existing, idempotent payment flow.
    pass
```

For direct cart, booking, reservation, digital-service or invoice subjects, use `check(kind, subject, transport, attempt_id)` from `checkout_guard`. Use `mode='monitor'` to observe discrepancies without a payment permission. `guarded_commit` accepts the host's transaction lock, fresh subject accessor, authorization predicate and idempotent commit callback. It validates the signed result through ProveCart and checks the current subject and approval again before invoking the callback. Commit only the exact subject under the same lock, maintaining native payment idempotency and all required buyer approvals. The sample transport uses the fixed ProveCart HTTPS origin and rejects redirects. A changed quote, missing or invalid token, expiry, quota exhaustion, timeout or unverifiable shape returns a closed gate.

## Protocol scope and references

| Adapter ID | Supported authenticated representation |
|---|---|
| `ap2` | Historical AP2 CartMandate, one explicitly priced display item, total and currency. |
| `ap2_v2` | AP2 closed Checkout and Payment Mandate disclosure payloads, exact merchant-signed Checkout JWT hash linked to the Payment Mandate and authoritative UCP or AP2 illustrative checkout payload, with amount/payee/items reconciled. |
| `ucp` | `ready_for_complete` authoritative checkout, ordinary integer count lines, item ID, title, quantity, unit price and reconciled totals. |
| `acp` | `ready_for_payment` 2026-04-17 CheckoutSession, authoritative item ID, name, quantity, unit amount and reconciled item and cart totals. |
| `vi` | Mastercard Verifiable Intent authenticated checkout/payment disclosures, checkout JWT digest, payee, amount, currency and disclosed lines. |
| `visa` | Visa Intelligent Commerce transactionData subset, merchant name/domain, amount, currency and one mandate reference, plus host-authenticated final cart. |

Each `authenticated_cart` supplies `merchant` (name/domain), `items` (name, quantity, unit_price and available variant/brand/category), `currency`, `total_price`, `tax`, `shipping` and `fees` with amounts in major currency units. For AP2 v0.2/UCP/ACP provide `native_item_id` for each item, established from the authenticated merchant quote. The adapter reconciles it locally. Native IDs, raw credentials, native JWTs and payment mandate references never enter the cart verification request. The checker supports explicitly reconciled USD and EUR two-decimal carts in this client reference. Nonzero discounts, credits, unfamiliar fees, split/nested items, fractional sale units, unresolved checkout conditions and unsupported amount shapes require review. Existing direct ProveCart verification endpoints have their own separately documented data contracts.

Primary specifications: [AP2](https://github.com/google-agentic-commerce/AP2/blob/main/docs/ap2/specification.md), [UCP checkout](https://ucp.dev/specification/shopping/checkout/), [ACP 2026-04-17](https://github.com/agentic-commerce-protocol/agentic-commerce-protocol/tree/main/spec/2026-04-17), [Verifiable Intent](https://verifiableintent.dev/spec/credential-format/), [Visa VIC](https://developer.visa.com/docs/visa-intelligent-commerce). Native protocol verifiers and trusted buyer/mandate mapping must be supplied by the operator. Reconcile fresh native state before and during the host's commit boundary.

## Use with common agent frameworks

- **Hermes:** use [the existing Hermes first-check guide](hermes-first-check.md) for shopping, travel and reservations. For digital services and invoices, add `https://api.provecart.com/mcp/spending` as a separate remote MCP server, with the same private `X-API-Key`. Use `provecart_check_digital_service` or `provecart_check_invoice`. The host retains the final action guard.
- **OpenAI Agents SDK:** expose a read/verification tool for retrieving a proposal and a separate host-controlled payment function. In the payment function, call `guarded_commit` with a trusted subject accessor and existing buyer approval and payment lock. The agent may request a check or a correction, but receives no ability to bypass the host gate. The callable also supports non-LLM workflows.
- **Vercel AI SDK / Node.js:** copy [`checkout_guard.mjs`](../tools/checkout-guard/checkout_guard.mjs) into the trusted server-side project, and use `guardedCommit` with `createCheckoutGuard` inside the host's existing payment tool. The wrapper invokes the host's idempotent payment callback only for an unexpired, validated MATCH against the unchanged buyer-approved proposal. A missing result, changed checkout, withdrawn approval or outage closes the gate. See the copy-ready example below.

These examples are developer integration building blocks. A real transaction requires the agent operator's authorization, native credentials and buyer consent. No actual payment is initiated by the examples.


### Automatic Node.js payment boundary

```js
import { createCheckoutGuard, guardedCommit } from './checkout_guard.mjs';

const check = createCheckoutGuard(process.env.PROVECART_API_KEY);

// Each function is implemented by your existing trusted checkout system.
// withLock must hold the same transaction lock throughout verification and commit.
const result = await guardedCommit({
  check,
  kind: 'cart',
  attemptId, // stable host idempotency ID for the unchanged proposed checkout
  readSubject: () => checkout.readFinalProposal(),
  authorized: proposal => checkout.hasBuyerApproval(proposal),
  withLock: work => checkout.withTransactionLock(work),
  commit: (proposal, attemptId) => checkout.commitAuthorizedProposal(proposal, attemptId),
});
if (!result.permit) {
  // Do not invoke payment. Safely correct, verify again, or request approval.
}
```

The sample requires the host to provide its own authenticated proposal accessor,
approval predicate, transaction lock and idempotent commit implementation. To
rehearse safely, replace the commit callback with a no-op and run synthetic
mutations before enabling enforcement. Keep the key in host secret storage.
Never retry a failed payment callback without reconciling the original attempt.
