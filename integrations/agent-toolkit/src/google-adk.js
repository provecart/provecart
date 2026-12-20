import { FunctionTool } from '@google/adk';
import { z } from 'zod';
import { createGuardedPayment } from './core.js';
export function createGoogleADKPaymentTool(config) {
  const execute = createGuardedPayment(config);
  return new FunctionTool({name:'submit_payment',description:'Submit the host-authorized checkout only after ProveCart verification. No payment arguments.',
    parameters:z.strictObject({}), execute});
}
