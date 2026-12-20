// A reference adapter, not a standalone gateway. The payment tool must consume
// the exact authorized hold, not reconstruct a payment from model arguments.
import { createMiddleware } from 'langchain';
import { ToolMessage } from '@langchain/core/messages';
import { createProveCartPlugin } from '@provecart/agorio-plugin-conformity';

export function createProveCartMiddleware({ checkoutContext, paymentToolNames = ['submit_payment'], ...config }) {
  if (!checkoutContext || typeof checkoutContext.getActiveMerchant !== 'function' ||
      typeof checkoutContext.getCheckoutSessionId !== 'function' ||
      typeof checkoutContext.getCart !== 'function' ||
      !Array.isArray(paymentToolNames) || !paymentToolNames.length ||
      paymentToolNames.some(n => typeof n !== 'string' || !n.trim())) {
    throw new TypeError('Trusted checkout context and payment tool names are required');
  }
  // Single use per trusted buyer mandate. Do not share across sessions or runs.
  const gate = createProveCartPlugin(config);
  const paymentNames = new Set(paymentToolNames);
  return createMiddleware({
    name: 'ProveCartConformity',
    async wrapToolCall(request, handler) {
      const call = request.toolCall;
      if (!paymentNames.has(call.name)) return handler(request);
      const blocked = (reason) => new ToolMessage({
        content: JSON.stringify({allowed:false, reason, status:gate.handler({})}),
        tool_call_id: call.id, name: call.name, status:'error',
      });
      // No user/model payment coordinates are accepted at this boundary.
      if (!call.id || !call.args || Object.keys(call.args).length) {
        return blocked('Payment tool must be zero-argument and consume the host-authorized hold.');
      }
      const result = await gate.onBeforeToolCall('submit_payment', {}, checkoutContext);
      if (result.allow !== true) return blocked(result.reason);
      return handler(request);
    },
  });
}
