"""Public API evaluation with fictional data, no purchases and no backend code."""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
import uuid
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit


def cases(run_id):
    date = (datetime.now(timezone.utc) + timedelta(days=60)).date().isoformat()
    end = (datetime.fromisoformat(date) + timedelta(days=3)).date().isoformat()
    store = {'name': 'Synthetic Shop', 'domain': 'shop.example'}
    cart = dict(merchant=store, currency='USD', total_price=50, tax=0,
                shipping=0, fees=0, charges_complete=True,
                items=[dict(name='Matte black gooseneck kettle', quantity=1,
                            unit_price=50, variant='matte black')])
    cart_auth = dict(item_description='Matte black gooseneck kettle',
                     item_keywords=['gooseneck', 'kettle'], category='kitchen',
                     max_total_price=60, currency='USD', merchant_allowlist=['shop.example'],
                     variant_constraints={'color': {'value': 'matte black', 'required': True}})
    yield 'cart', '/mandates', '/verify', cart_auth, cart, True
    yield 'cart', '/mandates', '/verify', cart_auth, dict(cart, items=[dict(cart['items'][0], name='Glossy black gooseneck kettle', variant='glossy black')]), False
    hotel_auth = dict(origin={}, destination={'city': 'Barcelona'}, departure_date=date,
                      travelers=[{'name':'Fictional Traveller'}], currency='EUR', max_total_price=690,
                      hotel={'property_name':'Example Hotel','check_in':date,'check_out':end,
                             'occupancy':2,'free_until_hours_before':48}, require_complete_charges=True)
    hotel = dict(merchant={'name':'Synthetic Hotel'}, travelers=['Fictional Traveller'],currency='EUR',
                 stays=[dict(property_name='Example Hotel',city='Barcelona',check_in=date+'T15:00',
                             check_out=end+'T11:00',occupancy=2,cancellation={'free_cancellation_hours_before':48})],
                 price={'total':604.80,'base_fare':540,'taxes':64.80,'carrier_fees':0,'ancillaries':0}, charges_complete=True)
    yield 'booking', '/booking-mandates', '/verify-booking', hotel_auth, hotel, True
    yield 'booking', '/booking-mandates', '/verify-booking', hotel_auth, dict(hotel, stays=[dict(hotel['stays'][0], cancellation={'refundability':'non_refundable','free_cancellation_hours_before':0})]), False
    dining_auth = dict(service_description='Dinner reservation',provider_name='Example Dining',date=date,time='20:30',
                       time_zone='Etc/UTC',party_size=6,name_on_reservation='Fictional Diner',max_deposit=120,
                       max_total_price=200,currency='EUR',cancellation={'free_until_hours_before':24,'max_cancellation_fee':0})
    dining = dict(service_description='Dinner reservation',merchant={'name':'Example Dining'},provider_name='Example Dining',
                  date=date,time='20:30',scheduled_at=date+'T20:30:00+00:00',party_size=6,name_on_reservation='Fictional Diner',
                  deposit_amount=90,total_amount=150,currency='EUR',cancellation={'free_cancellation_hours_before':24,'cancellation_fee':0}, charges_complete=True)
    yield 'reservation', '/reservation-mandates', '/verify-reservation', dining_auth, dining, True
    yield 'reservation', '/reservation-mandates', '/verify-reservation', dining_auth, dict(dining,party_size=4), False
    digital_auth = dict(provider_domain='billing.example',service_id='example-compute',account_ref=run_id,
                        plan_id='metered',billing_model='metered',unit='compute',max_units=1000,max_unit_price_minor=12,
                        max_total_minor=12000,exact_total_minor=12000,approved_charge_id=run_id+'-charge',currency='USD')
    charge = dict(provider_domain='billing.example',service_id='example-compute',account_ref=run_id,plan_id='metered',
                  billing_model='metered',charge_type='usage',charge_id=run_id+'-charge',unit='compute',units=1000,
                  unit_price_minor=12,tax_minor=0,fees_minor=0,total_minor=12000,currency='USD')
    yield 'digital_service', '/digital-service-mandates', '/verify-digital-service', digital_auth, charge, True
    yield 'digital_service', '/digital-service-mandates', '/verify-digital-service', dict(digital_auth, approved_charge_id=run_id+'-expected'), dict(charge,charge_id=run_id+'-changed'), False
    invoice_auth = dict(supplier_id='example-supplier',invoice_id=run_id+'-invoice',purchase_order_id='example-po',
                        payee_ref='example-payee',approved_total_minor=12000,currency='USD')
    bill = dict(supplier_id='example-supplier',invoice_id=run_id+'-invoice',purchase_order_id='example-po',
                payee_ref='example-payee',total_minor=12000,currency='USD')
    yield 'invoice', '/invoice-mandates', '/verify-invoice', invoice_auth, bill, True
    yield 'invoice', '/invoice-mandates', '/verify-invoice', dict(invoice_auth,invoice_id=run_id+'-invoice-2'), dict(bill,invoice_id=run_id+'-invoice-2',payee_ref='other-payee'), False


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def run(base, key):
    endpoint = urlsplit(base)
    if base != 'https://api.provecart.com' and not (endpoint.scheme == 'http' and endpoint.hostname == '127.0.0.1' and endpoint.port and not endpoint.path and not endpoint.query and not endpoint.fragment and not endpoint.username and not endpoint.password):
        raise ValueError('Use the official API HTTPS endpoint or a local loopback test API')
    opener = build_opener(NoRedirect)
    run_id = 'evaluation-' + uuid.uuid4().hex
    expires_at = (datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()
    results = []

    def post(path, payload, idem=None):
        headers = {'X-API-Key':key,'Content-Type':'application/json'}
        if idem:
            headers['Idempotency-Key'] = idem
        with opener.open(Request(base+path, data=json.dumps(payload).encode(), headers=headers), timeout=20) as response:
            return json.load(response)

    for i, (kind, mandate_path, verify_path, mandate, subject, expected) in enumerate(cases(run_id)):
        created = post(mandate_path, dict(mandate, user_id=run_id, expires_at=expires_at))
        proposal = dict(subject, mandate_id=created['id'])
        verdict = post(verify_path, proposal, run_id+'-'+str(i))
        proof = post('/verdicts/validate', dict(kind=kind,record_id=verdict['record_id'],
                                                verdict_token=verdict['verdict_token'],subject=proposal))
        success = (verdict['verdict'] == 'MATCH') == expected and proof.get('permit') is expected
        results.append({'category':kind,'expected_permit':expected,'verdict':verdict['verdict'],
                        'permit':proof.get('permit'),'passed':success})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', required=True, help='Explicit API base; use https://api.provecart.com or your local test API')
    args = parser.parse_args()
    key = os.environ.get('PROVECART_API_KEY')
    if not key:
        parser.error('Set PROVECART_API_KEY to an existing authorized rules-only key')
    results = run(args.base_url.rstrip('/'), key)
    print(json.dumps(results,indent=2))
    return int(not all(item['passed'] for item in results))


if __name__ == '__main__':
    raise SystemExit(main())
