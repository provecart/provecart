import { createAgent } from 'langchain';
import { createProveCartMiddleware } from '../src/index.js';
const middleware = createProveCartMiddleware({
  apiKey: 'fixture',
  mandateId: 'fixture',
  checkoutContext: {
    getActiveMerchant: () => 'fixture.invalid',
    getCheckoutSessionId: () => 's',
    getCart: () => ({items: []}),
  },
  getCheckout: () => ({sessionId:'s',merchant:{domain:'fixture.invalid',name:'fixture'},items:[],currency:'USD',total_price:0,tax:0,shipping:0,fees:0}),
  bindMatch: () => false
});
createAgent({ model: 'openai:fake-model', middleware: [middleware], tools: [] });
