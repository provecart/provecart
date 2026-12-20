import type {tool} from 'ai';
import type {GuardedPaymentConfig} from './core.js';
export function createAISDKPaymentTool(config:GuardedPaymentConfig): ReturnType<typeof tool>;
