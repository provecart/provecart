import { tool } from '@openai/agents';
import { z } from 'zod';
import { createProveCartPlugin } from '@provecart/agorio-plugin-conformity';

/** One guarded function tool per buyer-authorized checkout. The host owns and
 * enforces the atomic one-use hold; never expose an unguarded payment tool. */
export function createProveCartPaymentTool({checkoutContext, captureBoundHold, ...config}) {
  if (!checkoutContext || typeof checkoutContext.getActiveMerchant !== 'function' ||
      typeof checkoutContext.getCheckoutSessionId !== 'function' ||
      typeof checkoutContext.getCart !== 'function' ||
      typeof captureBoundHold !== 'function') throw new TypeError('Trusted context and capture callback required');
  const gate=createProveCartPlugin(config);
  return tool({
    name:'submit_payment',
    description:'Submit only the host-authorized checkout after ProveCart verifies conformity. No arguments are accepted.',
    parameters:z.strictObject({}),
    async execute(args) {
      if (!args || Object.keys(args).length !== 0) return JSON.stringify({allowed:false,reason:'Unexpected payment arguments.'});
      const result=await gate.onBeforeToolCall('submit_payment',{},checkoutContext);
      if (result.allow!==true) return JSON.stringify({allowed:false,reason:result.reason,status:gate.handler({})});
      // Binding has already been checked; gateway must validate and consume exact hold.
      // Capture receives no model-supplied arguments and must be idempotent.
      return await captureBoundHold();
    },
  });
}
