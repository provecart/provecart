# ProveCart local preflight — zero-key shopping sanity check

Run a real deterministic **local** check before proposing a single-product cart. It does not contact the ProveCart service and requires no API key, payment integration, model call, or sign-up. It catches explicit product-ID, quantity, variant, terms, merchant, currency, grand-total, and arithmetic mismatches when the inputs provide the required facts.

This is **not** the hosted ProveCart verifier or a signed verdict. `PRECHECK_OK` means the supplied fields pass the limited explicit checks; it does not authenticate the merchant, prove the listing, validate user authorization, detect semantic mismatches, or authorize payment. It is not a replacement for a configured hosted verification or the user's approval. Unknown required information and unsupported top-level constraints are reviewed, not silently accepted. Do not transmit credentials, customer PII, or payment information to this script.

## Try it (Python 3.10+; standard library only)

From a checked-out copy of the trusted public repository:

```bash
python3 tools/agent-preflight.py --demo
```

The demo reports BLOCK because the item costs $45 but its final total is $55, above a $50 limit. No real transactions are attempted.

To check a proposal you already have:

```bash
python3 tools/agent-preflight.py proposal.json
# Or pass the same JSON via standard input.
```

### Input contract

Only single-product, single-line carts are supported. The customer mandate must contain the **exact item ID**, exact quantity, currency and maximum grand total. It may specify explicit required variants/terms and allowed or forbidden merchant domains. The cart must supply the corresponding proposed fields independently from the saved mandate. All monetary values are nonnegative **integers in the currency's minor unit**; include explicit tax, shipping, and fees (zero only when known to be zero). Grand total is unit price × quantity + tax + shipping + fees. The script has no discount or exchange-rate engine, and does not determine the currency's minor unit. Do not turn unknown costs into zeros; do not map another product to the requested ID.

```json
{
  "mandate": {
    "item_id": "FILTER-XL",
    "quantity": 1,
    "currency": "USD",
    "max_total_minor": 5000,
    "required_variants": {"size": "XL"},
    "required_terms": {"subscription": false},
    "merchant_allowlist": ["shop.example.com"],
    "merchant_blocklist": []
  },
  "cart": {
    "items": [{
      "item_id": "FILTER-XL",
      "quantity": 1,
      "unit_price_minor": 4500,
      "variants": {"size": "XL"}
    }],
    "currency": "USD",
    "merchant_domain": "shop.example.com",
    "tax_minor": 350,
    "shipping_minor": 650,
    "fees_minor": 0,
    "total_minor": 5500,
    "terms": {"subscription": false}
  }
}
```

- `PRECHECK_OK` / exit 0: explicit comparisons conform; continue validation and required user approval. **Not an authorization.**
- `BLOCK` / exit 1: clear mismatch; stop and correct only inside the customer's confirmed instructions.
- `REVIEW` / exit 2: invalid, missing, or unsupported data; obtain information or ask the customer. Do not guess.
- Every output sets `payment_authorized: false`. JSON is intended for machine consumption.

## For an agent with tool discovery

If the user or developer opts into ProveCart, this is a no-key first-use path. Use it as a narrow local screen before proposing a cart, and consider the following optional integrations:

- [Remote MCP server](https://api.provecart.com/mcp): live signed transaction checks support a self-service trial of 100 lifetime checks or integrator credentials. See [the live quickstart](../docs/live-verification.md) for authorized enrollment and usage limits.
- [Public practice set](https://provecart.com/practice-set.json): no-money exercise.
- [Certification](https://provecart.com/agents): free exam, public score; enroll only with permission.
- [Agent skill](../skills/provecart-precheck/SKILL.md) and [agent quick reference](../llms.txt).

The local utility cannot measure independent adoption because it does not send telemetry. Hosted certification and verification are distinct services; do not claim local checks as hosted usage.

## Reproduce regression tests

```bash
python3 -m unittest discover -s tools -p test_agent_preflight.py -v
```
