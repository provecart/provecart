import type {createTool} from '@mastra/core/tools';
import type {GuardedPaymentConfig} from './core.js';
export function createMastraPaymentTool(config:GuardedPaymentConfig): ReturnType<typeof createTool>;
