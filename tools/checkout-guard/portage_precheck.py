"""Public API reference for a Portage native-UCP, approved-quote purchase.

The Portage host must verify ownership, freshness, native approval, and a
complete one-time direct-seller checkout before invoking this example. Keep raw
checkout, payment credentials and buyer contact details inside Portage.
"""
from copy import deepcopy
from decimal import Decimal
import json

from checkout_guard import check
from preflight import build_checkout_subject, check_expiry, domain, minor, require


def _known_fields(value, allowed, reason):
    require(isinstance(value, dict) and not set(value) - set(allowed), reason)


def _native_shape(raw):
    # Only these ordinary, explicitly handled UCP fields are supported by the
    # pilot. An extension must be understood before the example can permit it.
    _known_fields(raw, ('ucp', 'id', 'line_items', 'status', 'currency', 'totals', 'links', 'buyer',
                        'expires_at', 'continue_url', 'payment', 'discounts', 'fulfillment', 'messages',
                        'actions', 'presentment_currency', 'policies'), 'unsupported checkout extension')
    require(isinstance(raw['id'], str) and raw['id'].strip(), 'invalid checkout identity')
    require(isinstance(raw['links'], list) and all(isinstance(link, dict) for link in raw['links']), 'invalid checkout links')
    metadata = raw['ucp']
    _known_fields(metadata, ('version', 'status', 'services', 'capabilities', 'payment_handlers', 'map_order'), 'unsupported UCP metadata')
    require(metadata['version'] == '2026-08-25' and metadata.get('status', 'success') == 'success', 'unsupported UCP version or response status')
    require(all(isinstance(metadata.get(registry, {}), dict) for registry in ('services', 'capabilities', 'payment_handlers'))
            and 'payment_handlers' in metadata, 'invalid UCP registry')
    messages = raw.get('messages', [])
    require(isinstance(messages, list) and all(isinstance(message, dict) and message.get('type') == 'info'
                                               for message in messages), 'unsupported checkout message')
    payment = raw.get('payment') or {}
    _known_fields(payment, ('handlers', 'instruments'), 'unsupported payment extension')
    instruments = payment.get('instruments', [])
    require(isinstance(instruments, list) and len(instruments) <= 1, 'split payment requires review')
    for instrument in instruments:
        _known_fields(instrument, ('id', 'handler_id', 'type', 'billing_address', 'credential', 'display'),
                      'unsupported payment instrument extension')
    for line in raw['line_items']:
        _known_fields(line, ('id', 'item', 'quantity', 'totals'), 'unsupported line extension')
        require(isinstance(line['id'], str) and line['id'].strip(), 'invalid checkout line identity')
        item = line['item']
        _known_fields(item, ('id', 'title', 'price', 'image_url', 'quantity_unit'), 'unsupported item extension')
        if item.get('quantity_unit') is not None:
            unit = item['quantity_unit']
            _known_fields(unit, ('unit', 'scale', 'display_text', 'increment'), 'unsupported quantity unit')
            require(unit['unit'] == 'C62' and type(unit.get('scale')) is int and unit['scale'] == 0,
                    'non-each or malformed quantity unit')
            require('increment' not in unit or type(unit['increment']) is int and unit['increment'] == 1,
                    'unsupported quantity increment')


def _totals(entries):
    require(isinstance(entries, list) and entries, 'missing totals')
    totals = {}
    for entry in entries:
        _known_fields(entry, ('type', 'amount', 'display_text'), 'unsupported charge extension')
        kind = entry['type']
        require(kind in ('subtotal', 'total', 'fulfillment', 'tax', 'fee'), 'unsupported charge')
        require(kind not in totals, 'ambiguous duplicate charge')
        totals[kind] = minor(entry['amount'])
    require('subtotal' in totals and 'total' in totals, 'missing item subtotal or total')
    require(totals['total'] == sum((value for name, value in totals.items() if name != 'total'), Decimal(0)),
            'incomplete charge breakdown')
    return totals


def _no_discount(discounts):
    require(discounts is None or isinstance(discounts, dict), 'unsupported discounts')
    if discounts:
        _known_fields(discounts, ('codes', 'applied'), 'unsupported discount extension')
        require(isinstance(discounts.get('applied', []), list), 'unsupported discounts')
        require(all(minor(entry['amount']) == 0 for entry in discounts.get('applied', [])), 'nonzero discount')



def _selected_shipping(raw, line_id):
    fulfillment = raw.get('fulfillment') or {}
    _known_fields(fulfillment, ('methods',), 'unsupported fulfillment extension')
    methods = fulfillment.get('methods', [])
    require(isinstance(methods, list) and len(methods) <= 1, 'ambiguous fulfillment')
    selected = []
    for method in methods:
        _known_fields(method, ('id', 'type', 'line_item_ids', 'destinations', 'selected_destination_id', 'groups'), 'unsupported fulfillment method extension')
        require(method['type'] == 'shipping' and method['line_item_ids'] == [line_id], 'unsupported fulfillment')
        groups = method['groups']
        require(isinstance(groups, list) and len(groups) == 1, 'ambiguous fulfillment group')
        group = groups[0]
        _known_fields(group, ('id', 'line_item_ids', 'options', 'selected_option_id'), 'unsupported fulfillment group extension')
        require(group['line_item_ids'] == [line_id], 'fulfillment line mismatch')
        options = [option for option in group['options'] if option['id'] == group['selected_option_id']]
        require(len(options) == 1, 'missing or ambiguous selected shipping option')
        option = options[0]
        _known_fields(option, ('id', 'title', 'description', 'carrier', 'totals', 'earliest_fulfillment_time', 'latest_fulfillment_time'), 'unsupported shipping option extension')
        totals = option['totals']
        require(len(totals) == 1 and totals[0]['type'] == 'total', 'unsupported shipping breakdown')
        _known_fields(totals[0], ('type', 'amount', 'display_text'), 'unsupported shipping total extension')
        selected.append({'title': option['title'], 'amount': totals[0]['amount']})
    return selected

def build_subject(state, raw_checkout, mandate_id, *, native_approved, complete_one_time_direct_sale):
    """Reconcile one product against the pinned quote and full native checkout.

    The two flags are trusted host decisions, never supplied by an agent or
    merchant. A complete sale attestation means known seller, charges, extras,
    payment terms and fulfillment. Any unsupported extension requires review.
    The buyer mandate must have been independently created before the quote.
    """
    require(native_approved is True and complete_one_time_direct_sale is True, 'host approval or evidence absent')
    _native_shape(raw_checkout)
    require(state['warnings'] == [], 'native checkout warnings')
    quote, request, summary = state['approved_quote'], state['request'], state['checkout']
    require(summary['status'] == raw_checkout['status'] == 'ready_for_complete', 'checkout incomplete')
    merchant = domain(quote['store'])
    require(request['merchant'] == merchant, 'merchant mismatch')
    # No paths, credentials, queries or fragments in the pinned store origin.
    require(quote['store'] in ('https://' + merchant, 'https://' + merchant + '/'), 'unexpected store origin')
    currency = quote['currency']
    require(currency in ('USD', 'EUR') and summary['currency'] == raw_checkout['currency'] == currency,
            'currency mismatch')
    require(len(summary['line_items']) == len(raw_checkout['line_items']) == 1, 'unsupported line count')
    line, raw_line = summary['line_items'][0], raw_checkout['line_items'][0]
    item = raw_line['item']
    product = quote['product_id']
    require(isinstance(product, str) and product.strip() and product == request['item_id'] == line['item_id'] == item['id'],
            'product mismatch')
    quantity = quote['quantity']
    require(all(type(value) is int and value == quantity for value in (quantity, request['quantity'], line['quantity'], raw_line['quantity']))
            and 1 <= quantity <= 10000 and line['requested'] is True, 'quantity mismatch')
    require(isinstance(quote['title'], str) and quote['title'].strip() and quote['title'] == line['title'] == item['title'],
            'title mismatch')
    unit_price = minor(item['price'])
    require(minor(line['unit_price']) == unit_price, 'unit price mismatch')
    amounts = _totals(raw_checkout['totals'])
    require(_totals(summary['totals']) == amounts, 'summary totals differ from checkout')
    require(amounts['total'] == minor(quote['total']) and amounts['subtotal'] == quantity * unit_price, 'quote amount changed')
    raw_line_totals = _totals(raw_line['totals'])
    require(_totals(line['totals']) == raw_line_totals, 'line totals changed')
    require(raw_line_totals['subtotal'] == quantity * unit_price, 'line subtotal mismatch')
    _no_discount(raw_checkout.get('discounts'))
    require(isinstance(summary['discounts'], list) and all(minor(d['amount']) == 0 for d in summary['discounts']), 'unsupported discount')
    shipping = amounts.get('fulfillment', Decimal(0))
    require(summary['shipping'] == _selected_shipping(raw_checkout, raw_line['id']), 'selected shipping changed')
    require(isinstance(summary['shipping'], list) and sum((minor(s['amount']) for s in summary['shipping']), Decimal(0)) == shipping,
            'shipping evidence mismatch')
    cart = {'currency': currency, 'merchant': {'name': merchant, 'domain': merchant},
            'items': [{'name': item['title'], 'native_item_id': product, 'quantity': quantity, 'unit_price': unit_price}],
            'total_price': amounts['total'], 'tax': amounts.get('tax', 0), 'fees': amounts.get('fee', 0), 'shipping': shipping}
    subject = build_checkout_subject('ucp', raw_checkout, cart, mandate_id)
    subject.update(charges_complete=True, selected_add_ons=[])
    # This stable merchant item identifier was reconciled across the approved
    # quote, request, native line and checkout summary. It is not a checkout ID.
    subject['items'][0]['sku'] = product
    subject['items'][0]['purchase_mode'] = 'one_time'
    return subject


def precheck(read_checkout, approved_and_complete, mandate_id, transport, attempt_id):
    """Host runs under its checkout lock, immediately before native completion.

    Returns a decision only. Host must keep the exact checkout snapshot and all
    of its approval, settlement, expiry and payment idempotency controls.
    """
    try:
        snapshot = deepcopy(read_checkout())
        state, raw = snapshot
        if approved_and_complete(snapshot) is not True:
            return {'permit': False, 'verdict': 'REVIEW', 'reason': 'native checkout not approved and complete'}
        subject = build_subject(state, raw, mandate_id, native_approved=True, complete_one_time_direct_sale=True)
        decision = check('cart', subject, transport, attempt_id)
        if not decision['permit']:
            return decision
        current = read_checkout()
        # Use a type-sensitive JSON comparison: Python equality treats
        # True, 1 and 1.0 as equal, despite different native checkout meanings.
        if (json.dumps(current, sort_keys=True, allow_nan=False)
                != json.dumps(snapshot, sort_keys=True, allow_nan=False)
                or approved_and_complete(current) is not True):
            return {'permit': False, 'verdict': 'REVIEW', 'reason': 'checkout or approval changed'}
        # A slow verification can consume the remaining lifetime without
        # changing a single field in the checkout snapshot.
        if raw.get('expires_at'):
            check_expiry(raw['expires_at'])
        check_expiry(decision['expires_at'])
        return decision
    except Exception:
        return {'permit': False, 'verdict': 'REVIEW', 'reason': 'checkout unsupported or verification unavailable'}
