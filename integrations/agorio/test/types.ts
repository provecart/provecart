import { ShoppingAgent, type EnterprisePlugin, type LlmAdapter } from '@agorio/sdk';
import { createProveCartPlugin, type MerchantCheckout } from '@provecart/agorio-plugin-conformity';

const plugin: EnterprisePlugin = createProveCartPlugin({
  apiKey: 'synthetic-test-key',
  mandateId: 'synthetic-mandate',
  getCheckout({ merchant, sessionId }): MerchantCheckout {
    return { sessionId, merchant: { name: 'Fixture',domain: merchant },
      items: [{ productId:'sku', name:'Blue shirt', quantity:1, unit_price:20 }],
      currency:'USD', total_price:25.99, tax:0, shipping:5.99, fees:0 };
  },
  bindMatch() { return true; }, // type-only test: never invoked
});
const llm: LlmAdapter = {
  modelName:'typescript-compatibility',
  async chat() { return { content:'No tool calls', toolCalls:[], finishReason:'stop' }; }
};
const agent: ShoppingAgent = new ShoppingAgent({ llm, plugins:[plugin] });
void agent;
