# ProveCart conformity plugin for Agorio

Reference implementation for Agorio's `EnterprisePlugin` interface, targeting the
0.9.x SDK. Version 0.1.0 is a community contribution candidate, not an official Agorio listing or production certification.

Agorio's governance hooks can stop `submit_payment` before a merchant checkout
completes. ProveCart adds a different check from spending caps and manual approvals:
does the checkout actually match the buyer's previously signed instructions?

## Behavior

- MATCH: allow the payment tool only after a trusted host binds the signed verdict
  to the exact checkout hold. A single plugin instance never reuses that verdict.
- BLOCK: refuse payment and expose the known correction work order through
  `provecart_status`. A changed checkout can be rechecked against the same signed
  mandate with `previous_record_id`, within the smaller of the local and server
  retry budgets. Only repairs within the original authorization are allowed.
- REVIEW, unknown verdicts, exhausted retry budget, or integration errors: refuse
  payment and escalate. A new buyer authorization requires a new plugin instance.

## Integration

Install the SDK and plugin in a host project (use a local checkout of this directory until the npm package is published):

```sh
npm install @agorio/sdk@0.9.0 @provecart/agorio-plugin-conformity
```
The following is **host integration pseudocode**; the merchant/processor functions
are application-specific and not implemented by Agorio or this package.

```js
import { ShoppingAgent } from '@agorio/sdk';
import { createProveCartPlugin } from '@provecart/agorio-plugin-conformity';

const gate = createProveCartPlugin({
  apiKey: process.env.PROVECART_API_KEY,
  mandateId: buyerApprovedMandateId,
  getCheckout: async ({ merchant, sessionId, cart }) => {
    // Read the merchant's actual checkout, not LLM-supplied data and not
    // Agorio's subtotal. Return the resolved cart and all charges in USD.
    // The cart parameter is only a cross-check for product IDs and quantities.
    return merchantCheckoutService.readFinalQuote({ merchant, sessionId, cart });
  },
  bindMatch: async ({ sessionId, quote, recordId, mandateId, cartHash, verdictToken }) => {
    // Trusted payment service must enforce exact hold/mandate/subject/token
    // binding, signature/expiry, and single use at capture, not just save a token.
    // Return true ONLY if this enforcement is installed for this checkout.
    return paymentService.armVerifiedHold({
      sessionId, quote, recordId, mandateId, cartHash, verdictToken,
    });
  },
});

const agent = new ShoppingAgent({ llm, plugins: [gate] });
```

Register the gate **last** after plugins that may modify checkout or payment
arguments. Instantiate a new gate and agent per buyer-approved purchase, do not
share the instance across sessions or resume it after a process restart. Store
the signed mandate outside the LLM's control. Persist the evidence record with
the order through your trusted payment service. Do not expose verdict tokens or
integrator credentials to the LLM. Do not reuse them for a new checkout.

The required quote object:

```js
{
  sessionId: 'checkout-123',
  merchant: { name: 'Example Shop', domain: 'shop.example.com' },
  items: [
    { productId: 'sku-1', name: 'Blue cotton shirt', quantity: 1,
      unit_price: 20, variant: 'blue', category: 'clothing' }
  ],
  currency: 'USD',
  tax: 2,
  shipping: 3,
  fees: 0,
  total_price: 25
}
```

This initial reference supports USD and a reconciled all-in price. Discounts
must already be reflected in the merchant's final per-unit prices. A missing,
misaligned, or unreconciled quote is never treated as zero or approved.

## Limitations / review questions

- This is an agent-side gate of the SDK's built-in `submit_payment` tool; it does
  not intercept a separate MCP tool, AP2 call, or external payment path.
- The current Agorio `PluginContext` exposes a cart subtotal, not a universal
  authoritative final payable quote, and does not itself enforce a processor-side
  hold. Production deployments **must** implement the two callbacks from their
  merchant/payment infrastructure. No default binding or subtotal fallback exists.
- The plugin reads ProveCart's response over HTTPS, checks required response
  fields, and forwards the signed token privately. Cryptographic signature,
  expiry, hold binding and atomic consumption are the payment service's job.
- No auto-editing of cart or authorization; no payment capture by ProveCart.
- End-to-end tests use the published Agorio 0.9.0 SDK with its real UCP and ACP mock
  merchant servers, a local mock HTTP verifier, and a simulated hold-binding
  boundary. Live ProveCart OpenAPI request fields were checked; no authenticated
  live verdict or production payment has been tested yet.

## Tests

Node 20 or newer. Unit tests and end-to-end tests are offline after installing
public test dependencies; no payment credentials or real customer data required.

```sh
npm ci
npm run check
npm run typecheck
npm test
npm audit
npm pack --dry-run
```

27 automated tests (13 unit tests and 14 actual SDK UCP/ACP mock-merchant tests).
For a verification-only authenticated smoke test, provide an authorized test
account API key in `PROVECART_TEST_API_KEY` using your shell or secret manager,
set `PROVECART_ALLOW_LIVE_TEST=1`, then run `npm run test:live`. This creates synthetic
mandates and sealed records and may use the key's quota; it never attempts payment.
Do not use real customer information or publish credentials.

References:

- Agorio plugin development: https://github.com/Nolpak14/agorio/blob/main/docs/guides/plugin-development.md
- ProveCart: https://github.com/provecart/provecart
- ProveCart correction format: https://provecart.com/standards/correction-format
- ProveCart API: https://api.provecart.com/openapi.json
