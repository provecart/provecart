import type { ProveCartConfig } from '@provecart/agorio-plugin-conformity';
import type { createMiddleware } from 'langchain';
type CartSnapshot = Parameters<ProveCartConfig['getCheckout']>[0]['cart'];
export interface CheckoutContext {
  getActiveMerchant(): string;
  getCheckoutSessionId(): string;
  getCart(): { items: CartSnapshot };
}
export interface ProveCartMiddlewareConfig extends ProveCartConfig {
  checkoutContext: CheckoutContext;
  paymentToolNames?: string[];
}
export function createProveCartMiddleware(config: ProveCartMiddlewareConfig): ReturnType<typeof createMiddleware>;
