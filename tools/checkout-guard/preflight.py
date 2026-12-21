"""Client-side conformity checkpoint for authenticated checkout data.

The host verifies the native protocol credentials and associates its existing
buyer-approved ProveCart mandate with the same buyer. This module reconciles
that host's final cart with the native payment representation. It never
requests payment credentials or creates a mandate from a proposed cart.
"""

import base64
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
from urllib.parse import urlsplit


class UnsupportedCheckout(ValueError):
    """The checkout needs review before the agent can continue."""


def require(condition, reason):
    if not condition:
        raise UnsupportedCheckout(reason)


def money(value):
    # This prototype supports USD/EUR, both with two decimal minor units.
    try:
        amount = Decimal(str(value))
        require(amount.is_finite() and 0 <= amount <= Decimal('1000000000'), 'invalid amount')
        require(amount == amount.quantize(Decimal('0.01')), 'fractional minor unit')
        return amount
    except InvalidOperation as exc:
        raise UnsupportedCheckout('invalid amount') from exc


def minor(value):
    require(type(value) is int, 'minor units must be integers')
    return money(Decimal(value) / 100)


def domain(url):
    parsed = urlsplit(url)
    require(parsed.scheme == 'https' and parsed.hostname and not parsed.username
            and not parsed.password and parsed.port in (None, 443), 'invalid merchant URL')
    return parsed.hostname


def check_expiry(when):
    expiry = datetime.fromisoformat(when.replace('Z', '+00:00'))
    require(expiry.tzinfo is not None and expiry > datetime.now(timezone.utc), 'expired checkout')


def cart_body(cart, mandate_id):
    """Copy only the public ProveCart request fields from a trusted merchant cart."""
    require(isinstance(mandate_id, str) and mandate_id.strip(), 'missing buyer mandate')
    currency = cart['currency']
    require(currency in ('USD', 'EUR'), 'unsupported currency')
    merchant = cart['merchant']
    require(isinstance(merchant['name'], str) and merchant['name'].strip(), 'missing merchant name')
    merchant_domain = merchant['domain']
    require(domain('https://' + merchant_domain) == merchant_domain, 'invalid merchant domain')
    items = []
    subtotal = Decimal(0)
    require(isinstance(cart['items'], list) and cart['items'], 'missing items')
    for item in cart['items']:
        require(isinstance(item['name'], str) and item['name'].strip(), 'missing item name')
        quantity = item['quantity']
        require(type(quantity) is int and 1 <= quantity <= 10000, 'invalid quantity')
        amount = money(item['unit_price'])
        subtotal += amount * quantity
        line = {'name': item['name'], 'quantity': quantity, 'unit_price': float(amount)}
        for field in ('variant', 'brand', 'category'):
            if item.get(field) is not None:
                require(isinstance(item[field], str), 'invalid item attribute')
                line[field] = item[field]
        items.append(line)
    total = money(cart['total_price'])
    charges = {field: money(cart[field]) for field in ('tax', 'shipping', 'fees')}
    require(subtotal + sum(charges.values()) == total, 'cart total does not reconcile')
    return dict(mandate_id=mandate_id, merchant={'name': merchant['name'], 'domain': merchant_domain},
                items=items, currency=currency, total_price=float(total),
                **{field: float(amount) for field, amount in charges.items()})


def ap2_matches(native, body):
    # AP2 PaymentItem lacks a quantity field and may represent fees rather
    # than products. Support one explicitly reconciled merchandise line.
    contents = native['contents']
    require(bool(native.get('merchant_authorization')), 'missing AP2 merchant authorization')
    check_expiry(contents['cart_expiry'])
    require(contents['merchant_name'] == body['merchant']['name'], 'AP2 merchant mismatch')
    details = contents['payment_request']['details']
    require(not details.get('modifiers') and not details.get('shipping_options'), 'AP2 price may change')
    require(len(details['display_items']) == len(body['items']) == 1, 'unsupported AP2 cart shape')
    item, displayed = body['items'][0], details['display_items'][0]
    require(item['quantity'] == 1 and not any(body[k] for k in ('tax', 'shipping', 'fees')),
            'AP2 requires one unit with an all-inclusive item price')
    require(displayed['label'] == item['name'], 'AP2 line label mismatch')
    for payment_item, expected in ((displayed, item['unit_price']), (details['total'], body['total_price'])):
        require(payment_item.get('pending') in (False, None), 'AP2 amount is pending')
        amount = payment_item['amount']
        require(amount['currency'] == body['currency'] and money(amount['value']) == money(expected),
                'AP2 amount or currency mismatch')


def vi_matches(native, body):
    # Host supplies the authenticated, fully disclosed final checkout and
    # payment mandate claims from the native VI verifier, not an unverified JWT.
    checkout, payment = native['checkout'], native['payment']
    require(checkout['vct'] == 'mandate.checkout.1' and payment['vct'] == 'mandate.payment.1',
            'unsupported VI mandate type')
    jwt = checkout['checkout_jwt']
    require(isinstance(jwt, str) and jwt.count('.') == 2, 'missing VI checkout JWT')
    digest = base64.urlsafe_b64encode(hashlib.sha256(jwt.encode('ascii')).digest()).rstrip(b'=').decode()
    require(checkout['checkout_hash'] == payment['transaction_id'] == digest, 'VI checkout binding mismatch')
    amount = payment['payment_amount']
    require(amount['currency'] == body['currency'] and minor(amount['amount']) == money(body['total_price']),
            'VI amount or currency mismatch')
    require(domain(payment['payee']['website']) == body['merchant']['domain'], 'VI payee mismatch')
    # Require all lines in the disclosure, in merchant-cart order. The host
    # additionally authenticates each line against the merchant checkout JWT.
    require(len(checkout['line_items']) == len(body['items']), 'VI line count mismatch')
    for line, item in zip(checkout['line_items'], body['items']):
        require(line['currency'] == body['currency'] and line['name'] == item['name']
                and type(line['quantity']) is int and line['quantity'] == item['quantity']
                and minor(line['unit_price']) == money(item['unit_price']), 'VI item mismatch')


def visa_matches(native, body):
    # The documented VIC transactionData subset, built locally before the
    # credentials-for-instruction or subsequent credentials request.
    require(native['merchantName'] == body['merchant']['name']
            and domain(native['merchantUrl']) == body['merchant']['domain'], 'Visa merchant mismatch')
    amount = native['transactionAmount']
    require(amount['transactionCurrencyCode'] == body['currency']
            and money(amount['transactionAmount']) == money(body['total_price']), 'Visa amount or currency mismatch')
    references = native['mandateReferenceData']
    require(len(references) == 1 and isinstance(references[0]['mandateId'], str)
            and references[0]['mandateId'].strip(), 'Visa mandate reference is missing or ambiguous')


def _totals(entries, expected, *, acp=False):
    """Reconcile supported authoritative totals without inventing a discount."""
    require(isinstance(entries, list) and entries, 'missing checkout totals')
    by_type = {}
    for entry in entries:
        kind = entry['type']
        amount = minor(entry['amount'])
        require(kind in ('subtotal', 'total', 'fulfillment', 'tax', 'fee', 'discount',
                         'items_discount', 'items_base_amount'), 'unsupported charge or credit')
        if kind in ('discount', 'items_discount'):
            require(not amount, 'discount requires explicit reconciliation')
        if kind in ('subtotal', 'total', 'items_base_amount'):
            require(kind not in by_type, 'duplicate aggregate total')
        by_type[kind] = by_type.get(kind, Decimal(0)) + amount
    require('subtotal' in by_type and 'total' in by_type, 'missing subtotal or total')
    subtotal = sum(money(i['unit_price']) * i['quantity'] for i in expected['items'])
    require(by_type['subtotal'] == subtotal, 'subtotal mismatch')
    require('items_base_amount' not in by_type or (acp and by_type['items_base_amount'] == subtotal), 'base amount mismatch')
    for kind, field in (('fulfillment', 'shipping'), ('tax', 'tax'), ('fee', 'fees')):
        require(by_type.get(kind, Decimal(0)) == money(expected[field]), f'{kind} mismatch')
    require(by_type['total'] == money(expected['total_price']) == subtotal + sum(by_type.get(k, Decimal(0)) for k in ('tax','fee','fulfillment')), 'total mismatch')


def _line_totals(line, expected, *, acp=False):
    # Per-line authoritative subtotal is required. Any nonzero unsupported
    # discount/credit, nested, fractional or split-price shape needs review.
    entries = line['totals']
    seen = {}
    for entry in entries:
        kind, amount = entry['type'], minor(entry['amount'])
        require(kind in ('subtotal','total','tax','fee','fulfillment','discount','items_discount','items_base_amount'), 'unsupported line charge')
        if kind in ('discount','items_discount'):
            require(amount == 0, 'line discount requires explicit reconciliation')
        if kind in ('subtotal','total','items_base_amount'):
            require(kind not in seen, 'duplicate line total')
        seen[kind] = seen.get(kind, Decimal(0)) + amount
    subtotal = money(expected['unit_price']) * expected['quantity']
    require(seen.get('subtotal') == subtotal, 'line subtotal mismatch')
    require('items_base_amount' not in seen or (acp and seen['items_base_amount'] == subtotal), 'line base amount mismatch')
    require(seen.get('total') == subtotal + sum(seen.get(k, Decimal(0)) for k in ('tax','fee','fulfillment')), 'line total mismatch')
    return {k: seen.get(k, Decimal(0)) for k in ('tax','fee','fulfillment')}


def _checkout_matches(protocol, native, authenticated_cart, body):
    ucp = protocol == 'ucp'
    if ucp:
        require(native.get('ucp', {}).get('status', 'success') == 'success', 'UCP checkout response failed')
    require(native['status'] == ('ready_for_complete' if ucp else 'ready_for_payment'), 'checkout is not ready for completion')
    require(native.get('id'), 'missing checkout identity')
    if native.get('expires_at'):
        check_expiry(native['expires_at'])
    require(not native.get('actions'), 'outstanding checkout action')
    require(not (native.get('payment') or {}).get('terms') and not native.get('payment_terms'), 'deferred or recurring checkout terms require review')
    require(not any(m.get('type') in ('error', 'warning') for m in native.get('messages', [])), 'checkout requires review')
    require(native['currency'].upper() == body['currency'], 'checkout currency mismatch')
    require(not native.get('presentment_currency') or native['presentment_currency'].upper() == body['currency'], 'multiple currencies require review')
    lines = native['line_items']
    require(len(lines) == len(body['items']) == len(authenticated_cart['items']), 'line count mismatch')
    line_charges = {k: Decimal(0) for k in ('tax','fee','fulfillment')}
    ids = set()
    for line, expected, trusted in zip(lines, body['items'], authenticated_cart['items']):
        identity = line['id']
        require(isinstance(identity, str) and identity and identity not in ids and not line.get('parent_id'), 'ambiguous checkout line')
        ids.add(identity)
        item = line['item']
        require(item['id'] == trusted.get('native_item_id') and isinstance(item['id'], str) and item['id'], 'native item identity mismatch')
        if ucp:
            unit = item.get('quantity_unit')
            require(unit is None or (unit.get('unit') == 'C62' and unit.get('scale') == 0), 'fractional quantity requires review')
            require(item.get('unit_price') is None, 'nonstandard price basis requires review')
            name, price = item['title'], item['price']
        else:
            require(not line.get('marketplace_seller_details'), 'multi-seller checkout requires review')
            name = line.get('name') or item.get('name')
            price = line.get('unit_amount', item.get('unit_amount'))
            if line.get('unit_amount') is not None and item.get('unit_amount') is not None:
                require(line['unit_amount'] == item['unit_amount'], 'conflicting unit prices')
        require(name == expected['name'] and line['quantity'] == expected['quantity'] and type(line['quantity']) is int
                and minor(price) == money(expected['unit_price']), 'checkout item, quantity or price mismatch')
        charges = _line_totals(line, expected, acp=not ucp)
        for k, value in charges.items():
            line_charges[k] += value
    _totals(native['totals'], body, acp=not ucp)
    for kind, field in (('tax','tax'),('fee','fees'),('fulfillment','shipping')):
        require(line_charges[kind] <= money(body[field]), 'line charges exceed checkout charges')


def _ap2_v2_matches(native, authenticated_cart, body):
    checkout, payment = native['checkout'], native['payment']
    require(checkout['vct'] == 'mandate.checkout.1' and payment['vct'] == 'mandate.payment.1', 'unsupported AP2 mandate type')
    require(checkout.get('_sd_alg', 'sha-256') == 'sha-256', 'unsupported checkout hash algorithm')
    jwt = checkout['checkout_jwt']
    require(isinstance(jwt, str) and jwt.count('.') == 2, 'missing AP2 checkout JWT')
    digest = base64.urlsafe_b64encode(hashlib.sha256(jwt.encode('ascii')).digest()).rstrip(b'=').decode()
    require(checkout['checkout_hash'] == payment['transaction_id'] == digest, 'AP2 checkout binding mismatch')
    require(domain(payment['payee']['website']) == body['merchant']['domain'] and payment['payee']['name'] == body['merchant']['name'], 'AP2 payee mismatch')
    amount = payment['payment_amount']
    require(amount['currency'] == body['currency'] and minor(amount['amount']) == money(body['total_price']), 'AP2 payment amount mismatch')
    # Decode the exact JWT already authenticated by the host, never an unrelated copy.
    payload = jwt.split('.')[1]
    raw = json.loads(base64.urlsafe_b64decode(payload + '=' * (-len(payload) % 4)))
    if 'ucp' in raw:
        _checkout_matches('ucp', raw, authenticated_cart, body)
        return
    # AP2's illustrative merchant checkout shape; supports explicit all-in
    # matching when no extra charges are present. Native schema is extensible.
    require(raw['currency'] == body['currency'] and money(raw['total_price']) == money(body['total_price']), 'AP2 checkout total mismatch')
    require(domain(raw['merchant']['website']) == body['merchant']['domain'] and raw['merchant']['name'] == body['merchant']['name'], 'AP2 checkout merchant mismatch')
    require(not any(body[k] for k in ('tax','shipping','fees')), 'AP2 checkout fee breakdown requires review')
    require(len(raw['line_items']) == len(body['items']), 'AP2 checkout line count mismatch')
    for line, expected, trusted in zip(raw['line_items'], body['items'], authenticated_cart['items']):
        product = line['product']
        require(product['id'] == trusted.get('native_item_id') and product['title'] == expected['name']
                and product['currency'] == body['currency'] and type(line['quantity']) is int
                and line['quantity'] == expected['quantity'] and money(product['price']) == money(expected['unit_price']), 'AP2 checkout line mismatch')


MATCHERS = {'ap2': ap2_matches, 'vi': vi_matches, 'visa': visa_matches}


def build_checkout_subject(protocol, native, authenticated_cart, mandate_id):
    """Reconcile a host-authenticated checkout and return only public API fields."""
    body = cart_body(authenticated_cart, mandate_id)
    if protocol in ('ucp', 'acp'):
        _checkout_matches(protocol, native, authenticated_cart, body)
    elif protocol == 'ap2_v2':
        _ap2_v2_matches(native, authenticated_cart, body)
    else:
        MATCHERS[protocol](native, body)
    return body


def check(protocol, native, authenticated_cart, mandate_id, verify):
    """Return the checkpoint decision using the host's trusted /verify client.

    Call only on freshly authenticated native data and independently approved
    mandate state. The caller must use the identical final checkout immediately
    after MATCH and continue all native authorization and replay checks.
    `verify(body)` must use the trusted ProveCart API origin over TLS (or a
    local test transport), an existing credential, and a fresh idempotency key.
    """
    try:
        body = build_checkout_subject(protocol, native, authenticated_cart, mandate_id)
        response = verify(body)
        verdict = response.get('verdict')
        require(verdict in ('MATCH', 'REVIEW', 'BLOCK'), 'unknown verification result')
        require(all(isinstance(response.get(key), str) and response[key].strip()
                    for key in ('record_id', 'verdict_token', 'cart_hash')), 'missing verification evidence')
        require(not response.get('error'), 'verification error')
        return {'proceed': verdict == 'MATCH', 'verdict': verdict, 'record_id': response['record_id'],
                'cart_hash': response['cart_hash'], 'verdict_token': response['verdict_token'],
                'corrections': response.get('corrections', [])}
    except Exception:
        # The payment boundary must also close on transport/client failures.
        return {'proceed': False, 'verdict': 'REVIEW', 'reason': 'Checkout reconciliation or verification unavailable'}
