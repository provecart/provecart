# Verify digital-service charges and business invoices

ProveCart compares an independently approved instruction with a proposed charge before the agent commits payment. It returns `MATCH`, `REVIEW` or `BLOCK` with a sealed record. The same existing API key and allowance apply across shopping carts, travel bookings, reservations, digital services and invoices. The free trial has **100 lifetime rules-only checks**, no payment method and no automatic overage. Monitoring checks use that same allowance. See the [live verification quickstart](live-verification.md).

These additional categories use deterministic rules, exact integer minor-unit arithmetic, and explicit authorization fields. Use independently verified merchant/supplier identities and stable opaque account, invoice and charge references. The operator supplies the correct ISO currency and minor-unit exponent. Send the minimum necessary information. Keep keys, payment credentials, underlying bank information and unrelated personal data out of these payloads.

## Digital services and recurring spending

Use `POST /digital-service-mandates` to record an approved charge or cumulative spending window and `POST /verify-digital-service` before making an API, subscription or other digital-service purchase. The operator must obtain the buyer's authorization first. The following example creates a synthetic $9 metered API budget with a $5 maximum charge and $1 per query maximum. No purchase is performed.

```python
import os, json, uuid, urllib.request, urllib.error
from datetime import datetime, timedelta, timezone

KEY = os.environ['PROVECART_API_KEY']
BASE = 'https://api.provecart.com'

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, 'redirect refused', headers, fp)

opener = urllib.request.build_opener(NoRedirect())

def post(path, payload, idem=None):
    headers = {'X-API-Key': KEY, 'Content-Type': 'application/json'}
    if idem:
        headers['Idempotency-Key'] = idem
    req = urllib.request.Request(BASE + path, data=json.dumps(payload).encode(), headers=headers, method='POST')
    with opener.open(req, timeout=10) as response:
        return json.load(response)

now = datetime.now(timezone.utc)
mandate = post('/digital-service-mandates', {
    'user_id': 'synthetic-buyer', 'currency': 'USD', 'minor_unit_exponent': 2,
    'service_id': 'search-api', 'provider_domain': 'api.example.com',
    'account_ref': 'opaque-account', 'plan_id': 'basic', 'billing_model': 'metered',
    'unit': 'query', 'max_units': 5, 'max_unit_price_minor': 100,
    'max_total_minor': 500, 'period_budget_minor': 900,
    'period_start': now.isoformat(), 'period_end': (now + timedelta(days=7)).isoformat(),
    'expires_at': (now + timedelta(days=7)).isoformat(),
})
charge = {
    'mandate_id': mandate['id'], 'currency': 'USD', 'minor_unit_exponent': 2,
    'service_id': 'search-api', 'provider_domain': 'api.example.com',
    'account_ref': 'opaque-account', 'plan_id': 'basic', 'billing_model': 'metered',
    'charge_type': 'usage', 'charge_id': 'synthetic-charge-1', 'unit': 'query',
    'units': 4, 'unit_price_minor': 100, 'tax_minor': 0, 'fees_minor': 0,
    'total_minor': 400,
}
result = post('/verify-digital-service', charge, uuid.uuid4().hex)
print(result['verdict'])  # MATCH; this only records verification, without payment.
```

For subscriptions, use `billing_model: "subscription"`, `billing_interval` (`day`, `week`, `month`, `year`) and the independently approved `billing_anchor_date` (ISO calendar date) in the mandate. The proposal supplies the same interval and its current `billing_period_start`. A renewal requires `renewal_allowed: true` and an explicit active period budget. `charge_type` must be `initial`, `usage` or `renewal` as appropriate. A mandate without a period budget allows only one approved charge. Duplicate provider charge IDs and subscription cycles are blocked within the operator account. Cumulative budgets conservatively count prior MATCH records even if the operator has not yet committed payment. Reconcile an abandoned or expired approval rather than creating a second charge identity to circumvent limits. A billing or purchase system must still enforce native payment idempotency and approval.

## Business invoices and procurement

Use `POST /invoice-mandates` to record an independently approved invoice; verify before payment with `POST /verify-invoice`. The service compares supplier, invoice, purchase order, opaque payee reference, authorized amount, currency and any approved due date. A second positive verification for the same supplier invoice under the same API account is blocked. Use stable identifiers from the finance system. A payee reference is a trusted identifier or fingerprint supplied by the operator; native payee validation remains an operator responsibility.

```python
invoice_mandate = post('/invoice-mandates', {
    'user_id': 'synthetic-business', 'currency': 'USD', 'minor_unit_exponent': 2,
    'supplier_id': 'supplier-demo', 'invoice_id': 'INV-123',
    'purchase_order_id': 'PO-123', 'payee_ref': 'approved-opaque-payee',
    'approved_total_minor': 50000, 'due_date': '2027-01-15',
    'expires_at': (now + timedelta(days=7)).isoformat(),
})
invoice = {
    'mandate_id': invoice_mandate['id'], 'currency': 'USD', 'minor_unit_exponent': 2,
    'supplier_id': 'supplier-demo', 'invoice_id': 'INV-123',
    'purchase_order_id': 'PO-123', 'payee_ref': 'approved-opaque-payee',
    'total_minor': 50000, 'due_date': '2027-01-15',
}
result = post('/verify-invoice', invoice, uuid.uuid4().hex)
print(result['verdict'])  # MATCH when all authorized fields conform and no duplicate is found.
```

## Monitoring before enforcement

To observe discrepancies without granting any payment permission, use `POST /monitor/cart`, `/monitor/booking`, `/monitor/reservation`, `/monitor/digital-service` or `/monitor/invoice` with the corresponding proposed transaction. Results include `monitoring: true` and `would_allow`; the signed authorizing token is always null. The operator's existing payment flow stays responsible for its own decisions. Monitoring evidence has a separate record kind and does not reserve a spending budget or mark an invoice/charge as already approved. Monitoring checks still count toward verification quota. `GET /monitor/summary` returns only the caller's aggregate counts by category and verdict. Use this to determine whether integration would catch real discrepancies before enforcing it. For a live transaction send only buyer-authorized data; an internal synthetic test or monitoring check does not establish independent commercial usage.

## Verify the exact verdict before committing

For an enforced MATCH, call `POST /verdicts/validate` with the verification `kind`, returned `record_id`, `verdict_token` and the exact current verification `subject` object. The service checks token integrity, record ownership, approved transaction binding, expiry, mandate status and supersession/recorded consumption. Require `permit: true`. Use the provider's native checkout lock, buyer consent, spending and payment idempotency controls before dispatch. Recheck any change; never treat a monitoring result, absent response or HTTP failure as authorization. The [checkout guard and compatibility guide](protocol-compatibility.md) includes a copy-ready client.

## MCP setup

The additional tools are discoverable at `https://api.provecart.com/mcp/spending`, alongside the existing `/mcp/provecart` connection. `provecart_check_digital_service` and `provecart_check_invoice` accept an approved `mandate_id` and `charge` or `invoice`, respectively. Use `mode: "monitor"` for observation and an `idempotency_key` for a stable existing-mandate retry. Only enable and enroll with explicit operator authorization. Existing verification keys work across the new routes; certification-only keys cannot verify transactions.

See the machine-readable [OpenAPI contract](https://api.provecart.com/openapi.json) and [onboarding information](https://api.provecart.com/agents/onboard).
