import type { ProveCartConfig } from '@provecart/agorio-plugin-conformity';
export type CheckoutCart = Parameters<ProveCartConfig['getCheckout']>[0]['cart'];
export interface GuardedPaymentConfig extends ProveCartConfig {
  checkoutContext: { getActiveMerchant(): string; getCheckoutSessionId(): string; getCart(): { items: CheckoutCart } };
  captureBoundHold: () => unknown | Promise<unknown>;
}
export type PaymentResult = {allowed:true;result:unknown} | {allowed:false;reason:string;status?:unknown};
export function createGuardedPayment(config:GuardedPaymentConfig): (args: Record<string,never>)=>Promise<PaymentResult>;
