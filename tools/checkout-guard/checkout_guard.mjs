/** Public JS client for a trusted server-side payment gate (Node 20+).
 *  The host authenticates checkout, obtains buyer consent, retains its lock and
 *  passes the exact proposal to its own idempotent payment flow.
 */
import { isDeepStrictEqual } from 'node:util';
const api = 'https://api.provecart.com';
const checks = {
  cart: '/verify', booking: '/verify-booking', reservation: '/verify-reservation',
  digital_service: '/verify-digital-service', invoice: '/verify-invoice',
};

export function createCheckoutGuard(apiKey, transport = undefined) {
  if (typeof apiKey !== 'string' || !apiKey.trim()) throw new Error('Authorized ProveCart key required');
  const send = transport ?? (async (path, body, attemptId) => {
    const headers = { 'Content-Type': 'application/json', 'X-API-Key': apiKey };
    if (attemptId) headers['Idempotency-Key'] = attemptId;
    const response = await fetch(api + path, {
      method: 'POST', headers, body: JSON.stringify(body), redirect: 'error',
      signal: AbortSignal.timeout(10000),
    });
    if (!response.ok) throw new Error('Verification unavailable');
    return response.json();
  });
  return async function check(kind, subject, attemptId, mode = 'enforce') {
    const denied = { permit: false, verdict: 'REVIEW' };
    try {
      if (!Object.hasOwn(checks, kind) || typeof attemptId !== 'string' || !attemptId ||
          !['enforce', 'monitor'].includes(mode)) return denied;
      const snapshot = structuredClone(subject);
      const path = mode === 'monitor' ? '/monitor/' + kind.replace('_', '-') : checks[kind];
      const verification = await send(path, snapshot, attemptId);
      if (verification.error || !['MATCH', 'REVIEW', 'BLOCK'].includes(verification.verdict)) return denied;
      const result = { permit: false, verdict: verification.verdict, record_id: verification.record_id,
                       corrections: verification.corrections ?? [] };
      if (mode === 'monitor') {
        if (verification.monitoring !== true || verification.verdict_token !== null) return denied;
        return { ...result, monitoring: true, would_allow: verification.would_allow === true };
      }
      if (verification.monitoring || verification.verdict !== 'MATCH') return result;
      if (!['record_id', 'verdict_token', 'cart_hash'].every(k => typeof verification[k] === 'string' && verification[k])) return denied;
      const proof = await send('/verdicts/validate', {
        kind, record_id: verification.record_id, verdict_token: verification.verdict_token, subject: snapshot,
      });
      if (proof.permit !== true || proof.record_id !== verification.record_id || proof.cart_hash !== verification.cart_hash) return denied;
      return { ...result, permit: true, cart_hash: proof.cart_hash, expires_at: proof.expires_at,
               verdict_token: verification.verdict_token };
    } catch {
      return denied;
    }
  };
}

/** Hosts use their existing transaction lock and idempotent payment callback.
 * The verifier and payment receive the exact same unchanged checkout snapshot.
 * Exceptions from commit are deliberately surfaced for host reconciliation.
 */
export async function guardedCommit({ check, kind, readSubject, authorized, commit, withLock, attemptId }) {
  const denied = { permit: false, verdict: 'REVIEW' };
  return withLock(async () => {
    let snapshot, decision;
    try {
      if (typeof attemptId !== 'string' || !attemptId) return denied;
      snapshot = structuredClone(await readSubject());
      if (!await authorized(structuredClone(snapshot))) return { ...denied, reason: 'host authorization absent' };
      decision = await check(kind, structuredClone(snapshot), attemptId, 'enforce');
      if (decision?.permit !== true || decision.verdict !== 'MATCH') return { ...denied, ...decision, permit: false };
      if (!isDeepStrictEqual(await readSubject(), snapshot) || !await authorized(structuredClone(snapshot))) {
        return { ...denied, reason: 'checkout or approval changed' };
      }
      if (!Number.isFinite(Date.parse(decision.expires_at)) || Date.parse(decision.expires_at) <= Date.now()) {
        return { ...denied, reason: 'verification expired' };
      }
    } catch {
      return denied;
    }
    return { ...decision, outcome: await commit(snapshot, attemptId) };
  });
}
