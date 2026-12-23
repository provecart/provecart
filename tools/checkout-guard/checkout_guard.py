"""Public client-side checkout guard. Credentials stay with the operator.

The host authenticates its transaction, verifies native authorization, holds the
transaction lock, and retains its existing payment approval and idempotency.
This module makes no payment requests. Monitoring never grants permission.
"""
import copy
import json
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from preflight import build_checkout_subject

API = 'https://api.provecart.com'
VERIFY_ROUTES = {
    'cart': '/verify', 'booking': '/verify-booking', 'reservation': '/verify-reservation',
    'digital_service': '/verify-digital-service', 'invoice': '/verify-invoice',
}
MONITOR_ROUTES = {kind: '/monitor/' + kind.replace('_', '-') for kind in VERIFY_ROUTES}


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise HTTPError(req.full_url, code, 'redirect refused', headers, fp)


def api_transport(api_key):
    """Return an HTTPS-only transport; refuse redirects and never send the key to another origin."""
    if not isinstance(api_key, str) or not api_key.strip():
        raise ValueError('an authorized ProveCart API key is required')
    opener = build_opener(_NoRedirect())

    def request(path, body, idempotency_key=None):
        if path not in (*VERIFY_ROUTES.values(), *MONITOR_ROUTES.values(), '/verdicts/validate'):
            raise ValueError('unsupported endpoint')
        headers = {'Content-Type': 'application/json', 'X-API-Key': api_key}
        if idempotency_key is not None:
            headers['Idempotency-Key'] = idempotency_key
        with opener.open(Request(API + path, data=json.dumps(body, allow_nan=False).encode(),
                                 headers=headers, method='POST'), timeout=10) as response:
            return json.load(response)
    return request


def check(kind, subject, transport, idempotency_key, mode='enforce'):
    """Check the unchanged proposed transaction and authenticate its signed verdict.

    The idempotency key must be stable for an identical logical attempt and
    different for a corrected proposal. REVIEW, BLOCK, missing evidence, expired
    or forged tokens and any communication failure close the checkout gate.
    """
    denied = {'permit': False, 'verdict': 'REVIEW'}
    try:
        if mode not in ('enforce', 'monitor') or not isinstance(idempotency_key, str) or not idempotency_key:
            return dict(denied, reason='invalid mode or idempotency key')
        snapshot = copy.deepcopy(subject)
        route = (MONITOR_ROUTES if mode == 'monitor' else VERIFY_ROUTES)[kind]
        verification = transport(route, snapshot, idempotency_key)
        verdict = verification['verdict']
        if verdict not in ('MATCH', 'REVIEW', 'BLOCK') or verification.get('error'):
            return dict(denied, reason='verification unavailable')
        result = {'permit': False, 'verdict': verdict, 'record_id': verification.get('record_id'),
                  'corrections': verification.get('corrections', [])}
        if mode == 'monitor':
            if (verification.get('monitoring') is not True
                    or verification.get('verdict_token') is not None
                    or verification.get('would_allow') is not (verdict == 'MATCH')
                    or not isinstance(verification.get('record_id'), str)
                    or not verification['record_id']):
                return dict(denied, reason='unexpected monitoring result')
            return dict(result, monitoring=True, would_allow=verification['would_allow'])
        if verdict != 'MATCH' or verification.get('monitoring'):
            return result
        if not all(isinstance(verification.get(k), str) and verification[k] for k in ('record_id','verdict_token','cart_hash')):
            return dict(denied, reason='missing signed evidence')
        proof = transport('/verdicts/validate', {'kind': kind, 'record_id': verification['record_id'],
                                                'verdict_token': verification['verdict_token'], 'subject': snapshot})
        if proof.get('permit') is not True or proof.get('record_id') != verification['record_id'] or proof.get('cart_hash') != verification['cart_hash']:
            return dict(denied, reason='verdict validation failed')
        return dict(result, permit=True, expires_at=proof['expires_at'], cart_hash=proof['cart_hash'],
                    verdict_token=verification['verdict_token'])
    except HTTPError as error:
        status = {
            401: 'unauthorized', 402: 'payment_required', 403: 'unauthorized',
            409: 'conflict', 422: 'invalid_request', 429: 'rate_limited',
            503: 'temporary_unavailable',
        }.get(error.code, 'unavailable')
        retry_after = error.headers.get('Retry-After', '') if error.headers else ''
        delay = int(retry_after) if retry_after.isdecimal() and len(retry_after) <= 9 else None
        return dict(denied, reason='verification request failed', failure=status, retry_after=delay)
    except Exception:
        return dict(denied, reason='verification or checkout reconciliation unavailable')


def check_protocol(protocol, native, authenticated_cart, mandate_id, transport, idempotency_key, mode='enforce'):
    """Adapter entry point for a host-verified AP2/UCP/ACP/VI/VIC final checkout."""
    try:
        subject = build_checkout_subject(protocol, native, authenticated_cart, mandate_id)
    except Exception:
        return {'permit': False, 'verdict': 'REVIEW', 'reason': 'native checkout mismatch or unsupported shape'}
    return check('cart', subject, transport, idempotency_key, mode)


def guarded_commit(kind, read_subject, authorized, commit, transaction_lock, transport, idempotency_key):
    """Call a trusted host commit callback only for one unchanged, authorized proposal.

    `authorized` and `commit` are host callbacks, with native payment constraints,
    consent and settlement idempotency supplied by the host. `commit` receives the
    exact checked subject and stable idempotency key. No retry is performed here.
    Holding the host lock is necessary for the proposal/commit boundary.
    """
    with transaction_lock:
        snapshot = copy.deepcopy(read_subject())
        if not authorized(snapshot):
            return {'permit': False, 'verdict': 'REVIEW', 'reason': 'host authorization absent'}
        decision = check(kind, snapshot, transport, idempotency_key)
        if not decision['permit']:
            return decision
        if read_subject() != snapshot or not authorized(snapshot):
            return {'permit': False, 'verdict': 'REVIEW', 'reason': 'checkout or approval changed'}
        return dict(decision, outcome=commit(snapshot, idempotency_key))
