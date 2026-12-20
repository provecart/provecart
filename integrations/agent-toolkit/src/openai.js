import { tool } from '@openai/agents';
import { z } from 'zod';
import { createGuardedPayment } from './core.js';
export function createOpenAIPaymentTool(config) {
  const execute = createGuardedPayment(config);
  return tool({name:'submit_payment',description:'Submit the host-authorized checkout only after ProveCart verification. No payment arguments.',
    parameters:z.strictObject({}), execute});
}
