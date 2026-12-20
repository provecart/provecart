import type { EnterprisePlugin, CartItem } from '@agorio/sdk';
export interface VerifiedLineItem {
  productId: string;
  name: string;
  quantity: number;
  unit_price: number;
  variant?: string;
  category?: string;
  brand?: string;
}
export interface MerchantCheckout {
  sessionId: string;
  merchant: {name: string; domain: string};
  items: VerifiedLineItem[];
  currency: 'USD';
  total_price: number;
  tax: number;
  shipping: number;
  fees: number;
}
export interface ProveCartConfig {
  apiKey: string;
  mandateId: string;
  getCheckout(input: {merchant:string; sessionId:string; cart:CartItem[]}):
    MerchantCheckout | Promise<MerchantCheckout>;
  bindMatch(input: {sessionId:string; quote:MerchantCheckout; recordId:string;
    mandateId:string; cartHash:string; verdictToken:string}): boolean | Promise<boolean>;
  fetch?: typeof globalThis.fetch;
  timeoutMs?: number;
  maxAttempts?: number;
}
export function createProveCartPlugin(config: ProveCartConfig): EnterprisePlugin;
