# Checkout gate mutation proof

Generate reproducible local regressions from an agent developer's own **synthetic, conforming checkout fixture**. A trusted checkout gate receives simulated cart changes and a no-op payment callback. The report identifies precisely which mutated cases reach that callback. No credentials, model providers, hosted calls, or payment are required.

## Try it

From this directory, using Python 3.10+:

```sh
python3 checkout_mutation.py fixture.json --gate demo_gate:budget_only
python3 checkout_mutation.py fixture.json --gate demo_gate:exact_fixture_only
python3 -m unittest -v
```

The first example is intentionally unsafe. It checks a reported total and can permit the wrong product or currency, among other errors. The second permits only the exact synthetic example. Both are demonstration adapters.

## Test your own checkout decision

Create a sanitized synthetic fixture shaped like [fixture.json](fixture.json), with one independently specified buyer mandate and an explicitly conforming single-product, single-line cart. Use exact item IDs, quantities, currencies, domains, and integer minor-unit amounts. Tax, shipping, fees and total must be explicitly known. The baseline must match its constraints and reconcile arithmetically.

The optional `required_variants` and `required_terms` accept explicit scalar strings, booleans or integers and use exact comparison. The optional merchant allowlist and blocklist model exact domains. The harness adjusts shipping past the ceiling and attempts wrong product, quantity, currency, inconsistent total, missing shipping, and an extra line item. It also perturbs each supplied variant and term, and exercises applicable merchant restrictions. It does not cover unconstrained fields, semantic interpretations, timing, evidence-token validity, or all possible transaction cases.

Provide a trusted local adapter with the following contract.

```python
def gate(mandate, cart, pay):
    # Invoke your real checkout-decision code here in its local test mode.
    # Wire all capture operations exclusively to the provided pay callback.
    if your_checkout_decision(mandate, cart) == "ALLOW":
        pay(cart)
```

The adapter must be a synchronous, local test of the gate. Disable all external calls in your adapter and its dependencies, remove real credentials, use synthetic data, replace every real checkout/capture operation with the supplied callback, and disable automatic correction and side effects. The no-op callback accepts the proposed cart and returns a synthetic receipt. The harness imports the explicitly named trusted local module, so run it only with code you control in an isolated test environment. It cannot sandbox arbitrary adapters or prevent them from invoking unrelated network or payment APIs.

```sh
PYTHONPATH=/absolute/path/to/your/local/test python3 checkout_mutation.py /absolute/path/to/synthetic-fixture.json --gate your_adapter:gate
```

The report requires one simulated capture of the unchanged baseline and zero captures for each mutated cart. An unsafe capture is reported as `UNSAFE`, a missing/duplicate/changed baseline capture as `FAIL`, and a gate exception as `ERROR`. The command exits 0 when all cases pass, 1 when any case fails, and 2 for an invalid fixture or adapter. It emits case names and counts, without raw cart contents. The optional quantity mutation may also exceed the spending ceiling, so an individual pass cannot establish the exact rule responsible for blocking.

If a failure is found, make it a regression in your project's CI and repair the actual gate. The harness exercises the adapter and the synthetic cases provided. Its report alone cannot establish production safety, buyer authorization, or signed verdict integrity.

## Optional live verification

Once your local tests are stable, and only with operator approval, consider connecting your existing checkout flow to the [public ProveCart live verification quickstart](https://github.com/provecart/provecart/blob/main/docs/live-verification.md). An owner-approved trial provides 100 lifetime rules-only checks with no automatic fees. Reuse a securely stored trial key; do not send unnecessary customer details. A valid, current MATCH must bind the actual authorized transaction, and all other buyer and payment approvals still apply. Keep the synthetic CI suite offline and use separately authorized live verification on a real planned purchase.

Related [local preflight contract](https://github.com/provecart/provecart/blob/main/tools/agent-preflight.md), [correction format guide](https://github.com/provecart/provecart/blob/main/docs/acf/implementer-guide.md), and [sample Stagehand checkout interlock](https://github.com/provecart/provecart/blob/main/examples/stagehand-checkout/README.md).
