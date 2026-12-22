# Portage: optional ProveCart one-cart pilot

This is a client-side reference for one direct-merchant, one-product, one-time Portage purchase in USD or EUR using native UCP 2026-08-25. Enable it only for an explicitly opted-in operator. Nonzero discounts, split checkouts and other unsupported checkout shapes need review. Existing Portage approval, spend policy, freshness, native authorization, payment credentials and settlement idempotency remain under Portage's control.

## Setup

Copy [portage_precheck.py](../tools/checkout-guard/portage_precheck.py), [preflight.py](../tools/checkout-guard/preflight.py) and [checkout_guard.py](../tools/checkout-guard/checkout_guard.py) into the trusted host. These standard-library Python files use only the public REST API. Store the key in private secret storage, outside the repository.

A trial key can be obtained through the [authorized enrollment quickstart](live-verification.md). Early pilot partners can receive a total lifetime allocation of 100 rules-only checks. Contact us privately using the account/key ID from authenticated `GET /builders/usage`; never send an API key or customer information.

## First check, without completing an order

Use one synthetic checkout first, then one real cart that its buyer already intends to purchase. Create the mandate from the buyer's original confirmed requirements: product identity (including the exact approved merchant item identifier where available), quantity, merchant, currency, all-in maximum and required specifications. Keep the mandate independent from the proposed merchant checkout.

```python
import os
from checkout_guard import api_transport, check
from portage_precheck import build_subject

# Supplied by the authenticated Portage host:
# state: native ConfidenceState; raw: fresh native UCP checkout
# buyer_mandate_id: buyer-authorized, independently created mandate
# attempt_id: stable identifier for this unchanged logical attempt
# native_approved and complete_one_time_direct_sale: independently established host flags
transport = api_transport(os.environ["PROVECART_API_KEY"])
subject = build_subject(
    state, raw, buyer_mandate_id,
    native_approved=native_approved,
    complete_one_time_direct_sale=complete_one_time_direct_sale,
)
observed = check("cart", subject, transport, attempt_id, mode="monitor")
# This returns observations; never use a monitoring response as payment permission.
```

## Opt-in final gate

After the observation is satisfactory, use the adapter inside Portage's existing trusted checkout lock immediately before its native completion step. The given callbacks must read the fresh checkout and confirm that the buyer's authorization and complete evidence are still current.

```python
from portage_precheck import precheck

decision = precheck(
    read_checkout, approved_and_complete, buyer_mandate_id,
    transport, attempt_id,
)
if not decision["permit"]:
    # Pause the checkout. Review the finding or obtain renewed buyer approval.
    pass
# The host may continue only if the checked quote remains current under its
# own transaction lock and its native approval and settlement guards also pass.
```

Use separate attempt IDs for monitoring and enforcement (each is a distinct logical verification). For an unchanged exact retry, reuse the same idempotency key. Bind each logical attempt to the host's checkout identity and buyer-approval generation, using a new attempt after re-approval or a changed proposal. The host must reject already-completed checkouts and reused approval generations, reconcile uncertain payment outcomes, and keep its native quote clock accurate. The verifier authenticates conformity of the supplied subject; the host establishes native quote freshness and single settlement. Unknown or unsupported evidence, a changed quote, an unavailable service, or any verdict that cannot be validated closes the enforcement gate. The example does not complete any purchase. 

The reference has been tested locally using Portage's public native Ruby summary components and synthetic UCP checkout fixtures, including negative and concurrent retry cases, strict expiry boundaries, malformed responses and type-sensitive detection of checkout edits during verification. Portage itself has yet to run this integration. The public contract is available at [REST quickstart](live-verification.md) and [OpenAPI](https://api.provecart.com/openapi.json).

For the initial real-cart evaluation, an optional report containing only the project name, scenario type, resulting verdict and whether the host proceeded is enough. Please keep buyer identity, payment details, keys and transaction identifiers private.
