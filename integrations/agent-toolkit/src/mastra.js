import { createTool } from '@mastra/core/tools';
import { z } from 'zod';
import { createGuardedPayment } from './core.js';
export function createMastraPaymentTool(config) {
  const execute = createGuardedPayment(config);
  return createTool({id:'submit_payment',description:'Submit the host-authorized checkout only after ProveCart verification. No payment arguments.',
    inputSchema:z.strictObject({}),execute});
}
