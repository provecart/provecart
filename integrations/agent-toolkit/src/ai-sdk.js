import { tool } from 'ai';
import { z } from 'zod';
import { createGuardedPayment } from './core.js';
export function createAISDKPaymentTool(config) {
  const execute = createGuardedPayment(config);
  return tool({description:'Submit the host-authorized checkout only after ProveCart verification. No payment arguments.',
    inputSchema:z.strictObject({}), execute});
}
