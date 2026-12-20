import type {tool} from '@openai/agents';
import type {GuardedPaymentConfig} from './core.js';
export function createOpenAIPaymentTool(config:GuardedPaymentConfig): ReturnType<typeof tool>;
