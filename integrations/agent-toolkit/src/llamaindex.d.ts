import type {tool} from 'llamaindex';
import type {GuardedPaymentConfig} from './core.js';
export function createLlamaIndexPaymentTool(config:GuardedPaymentConfig): ReturnType<typeof tool>;
