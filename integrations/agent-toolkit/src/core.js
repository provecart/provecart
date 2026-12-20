import { createProveCartPlugin } from '@provecart/agorio-plugin-conformity';

// One instance per buyer-authorized order, never shared across tenants or mandates.
// The HOST must atomically enforce the signed exact one-use payment hold.
export function createGuardedPayment({ checkoutContext, captureBoundHold, ...config }) {
  if (!checkoutContext || typeof checkoutContext.getActiveMerchant !== 'function' ||
      typeof checkoutContext.getCheckoutSessionId !== 'function' ||
      typeof checkoutContext.getCart !== 'function' ||
      typeof captureBoundHold !== 'function') throw new TypeError('Trusted checkout context and capture callback required');
  const gate = createProveCartPlugin(config);
  return async function execute(args) {
    if (!args || typeof args !== 'object' || Array.isArray(args) ||
        Reflect.ownKeys(args).length !== 0)
      return { allowed:false, reason:'Unexpected payment arguments; do not pay.' };
    const result = await gate.onBeforeToolCall('submit_payment', {}, checkoutContext);
    if (result.allow !== true)
      return { allowed:false, reason:result.reason, status:gate.handler({}) };
    try {
      // A host must supply a sanitized result, not credentials, tokens or raw payment data.
      return { allowed:true, result: await captureBoundHold() };
    } catch {
      return { allowed:false, reason:'Payment state uncertain; reconcile with the payment provider. Do not retry.' };
    }
  };
}
