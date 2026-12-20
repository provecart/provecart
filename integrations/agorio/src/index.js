const ENDPOINT = 'https://api.provecart.com/verify';
const ACTIONS = new Set(['remove_item', 'replace_item', 'change_variant',
  'reduce_quantity', 'reduce_total', 'change_currency']);
const text = v => typeof v === 'string' && v.trim().length > 0;
const money = v => typeof v === 'number' && Number.isFinite(v) &&
  v >= 0 && Number.isSafeInteger(Math.round(v * 100)) &&
  Math.abs(v * 100 - Math.round(v * 100)) < 1e-7;
const cents = v => Math.round(v * 100);
const quantity = v => Number.isSafeInteger(v) && v > 0;
const stopped = reason => ({ allow: false, reason: 'ProveCart: ' + reason });
function cartKey(items) {
  if (!Array.isArray(items) || !items.length) throw Error('empty cart');
  const totals = new Map();
  for (const i of items) {
    if (!text(i.productId) || !quantity(i.quantity)) throw Error('invalid cart');
    const n = (totals.get(i.productId) ?? 0) + i.quantity;
    if (!quantity(n)) throw Error('invalid quantity');
    totals.set(i.productId, n);
  }
  return JSON.stringify([...totals.entries()].sort((a,b) => a[0].localeCompare(b[0])));
}
function agentCartKey(items) {
  // Include prices/names/currency so a changed local cart cannot use an old check.
  return JSON.stringify(items.map(i => [i.productId, i.name, i.quantity,
    i.price?.amount, i.price?.currency]));
}
function makeBody(quote, merchant, sessionId, cart, mandateId) {
  if (!quote || quote.sessionId !== sessionId || quote.merchant?.domain !== merchant ||
      !text(quote.merchant?.name) || quote.currency !== 'USD' ||
      !money(quote.total_price) || !money(quote.tax) ||
      !money(quote.shipping) || !money(quote.fees) ||
      cartKey(quote.items) !== cartKey(cart)) throw Error('invalid checkout quote');
  const items = quote.items.map(item => {
    if (!text(item.name) || !money(item.unit_price)) throw Error('invalid line item');
    const out = { name: item.name, quantity: item.quantity, unit_price: item.unit_price };
    for (const key of ['variant','category','brand']) {
      if (item[key] != null) {
        if (!text(item[key])) throw Error('invalid item attribute');
        out[key] = item[key];
      }
    }
    return out;
  });
  const total = items.reduce((n, i) => n + cents(i.unit_price) * i.quantity, 0)
    + cents(quote.tax) + cents(quote.shipping) + cents(quote.fees);
  if (!Number.isSafeInteger(total) || total !== cents(quote.total_price))
    throw Error('quote total does not reconcile');
  return { mandate_id: mandateId, merchant: { name: quote.merchant.name, domain: merchant },
    items, currency: 'USD', total_price: quote.total_price, tax: quote.tax,
    shipping: quote.shipping, fees: quote.fees };
}
function normalizeCorrection(c) {
  // Allow-list the documented fields; do not expose token or raw response.
  return { dimension: c.dimension, action: c.action, reason: c.reason,
    expected: c.expected, actual: c.actual, ...(text(c.item) ? {item:c.item} : {}),
    ...(text(c.field) ? {field:c.field} : {}) };
}

/**
 * One instance per buyer-approved purchase. A host must supply both the
 * authoritative checkout quote and a payment-provider hold binding.
 */
export function createProveCartPlugin(config) {
  if (!config || !text(config.apiKey) || !text(config.mandateId) ||
      typeof config.getCheckout !== 'function' || typeof config.bindMatch !== 'function')
    throw new TypeError('apiKey, mandateId, getCheckout and bindMatch are required');
  const {apiKey, mandateId, getCheckout, bindMatch} = config;
  const request = config.fetch ?? globalThis.fetch;
  const timeoutMs = config.timeoutMs ?? 10000;
  const localLimit = config.maxAttempts ?? 3;
  if (typeof request !== 'function' || !Number.isSafeInteger(timeoutMs) ||
      timeoutMs < 1 || timeoutMs > 60000 || !Number.isSafeInteger(localLimit) ||
      localLimit < 1 || localLimit > 3) throw new TypeError('invalid configuration');
  let status = { verdict: 'UNCHECKED' };
  let attempts = 0, limit = localLimit, prior, lastBody, closed = false, busy = false;
  function halt(verdict, reason) {
    closed = true;
    status = { ...status, verdict, reason };
    return stopped(reason);
  }
  return {
    name: 'provecart_status',
    description: 'Read the last checkout conformity verdict and any corrections. This tool cannot approve or change buyer authorization.',
    parameters: { type: 'object', properties: {}, additionalProperties: false },
    handler() { return structuredClone(status); },
    async onBeforeToolCall(toolName, _args, ctx) {
      if (toolName !== 'submit_payment') return { allow: true };
      if (closed) return stopped('purchase gate is closed; ask buyer or reconcile previous capture.');
      if (busy) return stopped('another verification is in progress.');
      busy = true;
      try {
        const merchant = ctx.getActiveMerchant(), sessionId = ctx.getCheckoutSessionId();
        const cart = structuredClone(ctx.getCart().items);
        if (!text(merchant) || !text(sessionId)) return halt('REVIEW','missing active checkout.');
        const current = () => ctx.getActiveMerchant() === merchant &&
          ctx.getCheckoutSessionId() === sessionId &&
          agentCartKey(ctx.getCart().items) === agentCartKey(cart);
        const quote = structuredClone(await getCheckout({ merchant, sessionId, cart }));
        const body = makeBody(quote, merchant, sessionId, cart, mandateId);
        if (!current()) return halt('REVIEW','checkout changed while reading quote.');
        const fingerprint = JSON.stringify(body);
        if (fingerprint === lastBody) return stopped('cart unchanged; read provecart_status and correct only within the signed mandate.');
        if (attempts >= limit) return halt('REVIEW','retry budget exhausted; ask the buyer.');
        attempts++;
        if (prior) { body.previous_record_id = prior; body.cart_changed = true; }
        const response = await request(ENDPOINT, {
          method: 'POST', redirect: 'error', signal: AbortSignal.timeout(timeoutMs),
          headers: {'Content-Type':'application/json','X-API-Key':apiKey},
          body: JSON.stringify(body),
        });
        if (!response.ok) return halt('REVIEW','verification unavailable; do not pay.');
        const verdict = await response.json();
        if (!verdict || !text(verdict.record_id) || !text(verdict.verdict_token) ||
            !text(verdict.cart_hash) || !['MATCH','BLOCK','REVIEW'].includes(verdict.verdict))
          return halt('REVIEW','unrecognized verification response; do not pay.');
        prior = verdict.record_id; lastBody = fingerprint;
        status = {verdict:verdict.verdict, record_id:prior, attempts};
        if (!current()) return halt('REVIEW','checkout changed after verification.');
        if (verdict.verdict === 'MATCH') {
          if (verdict.corrections != null &&
              (!Array.isArray(verdict.corrections) || verdict.corrections.length))
            return halt('REVIEW','inconsistent MATCH response.');
          // bindMatch is a trusted host callback, NOT an LLM tool. The
          // payment gateway must verify and consume the token against the hold.
          const bound = await bindMatch({ sessionId, quote, recordId:prior,
            mandateId, cartHash:verdict.cart_hash, verdictToken:verdict.verdict_token });
          if (bound !== true || !current()) return halt('REVIEW','payment hold was not bound to this exact verdict.');
          closed = true; // never reuse a MATCH, even after uncertain completion
          return {allow:true};
        }
        if (verdict.verdict === 'REVIEW')
          return halt('REVIEW','buyer review required; do not pay.');
        const c = verdict.corrections;
        const correctable = Array.isArray(c) && c.length > 0 && c.every(x =>
          x && ACTIONS.has(x.action) && text(x.dimension) && text(x.reason) &&
          'expected' in x && 'actual' in x && x.requires_buyer_approval !== true);
        const results = verdict.results;
        if (!correctable || (Array.isArray(results) &&
            results.some(x => x?.correctable === false)) ||
            !Number.isSafeInteger(verdict.max_attempts) || verdict.max_attempts < 1)
          return halt('BLOCK','not safely correctable; ask the buyer.');
        limit = Math.min(limit, verdict.max_attempts);
        status = {...status, corrections:c.map(normalizeCorrection), max_attempts:limit};
        if (attempts >= limit) return halt('BLOCK','retry budget exhausted; ask the buyer.');
        return stopped('BLOCK; read provecart_status, repair only within the signed mandate and resubmit the changed checkout.');
      } catch {
        return halt('REVIEW','verification or checkout binding failed; do not pay.');
      } finally { busy = false; }
    },
  };
}
