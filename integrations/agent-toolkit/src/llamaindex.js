import { tool } from 'llamaindex';
import { z } from 'zod';
import { createGuardedPayment } from './core.js';
export function createLlamaIndexPaymentTool(config) {
  const execute = createGuardedPayment(config);
  return tool(execute,{name:'submit_payment',description:'Submit the host-authorized checkout only after ProveCart verification. No payment arguments.',
    parameters:z.strictObject({})});
}
