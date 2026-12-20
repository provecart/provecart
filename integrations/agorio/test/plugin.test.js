import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createProveCartPlugin } from '../src/index.js';
const correction = {dimension:'price', action:'reduce_total', reason:'Over ceiling', expected:20, actual:25};
const match = {verdict:'MATCH', record_id:'r2', verdict_token:'signed2', cart_hash:'hash2'};
const block = {verdict:'BLOCK', record_id:'r1', verdict_token:'signed1', cart_hash:'hash1', corrections:[correction], max_attempts:3};
function fixture(overrides={}) {
  const base = { cart:[{productId:'sku',name:'Item',quantity:1,price:{amount:'20.00',currency:'USD'}}],
    quote:{sessionId:'session',merchant:{domain:'shop.example',name:'Shop'},items:[{productId:'sku',name:'Item',quantity:1,unit_price:20,variant:'blue'}],currency:'USD',total_price:25,tax:2,shipping:3,fees:0},
    requests:[], binds:[], responses:[match], merchant:'shop.example', session:'session' };
  const ctx = {getCart:()=>({items:base.cart,subtotal:{amount:'20.00',currency:'USD'},itemCount:1}),getActiveMerchant:()=>base.merchant,getCheckoutSessionId:()=>base.session};
  const config = { apiKey:'secret-key',mandateId:'buyer-mandate',
    getCheckout:()=>base.quote,
    bindMatch:async b=>{base.binds.push(b); return true;},
    fetch:async(url,opts)=>{base.requests.push({url,opts,body:JSON.parse(opts.body)});const out=base.responses.shift();return {ok:true,json:async()=>out};},
    ...overrides };
  const plugin = createProveCartPlugin(config);
  return Object.assign(base,{plugin,ctx,pay:()=>plugin.onBeforeToolCall('submit_payment',{paymentToken:'private-payment-token'},ctx)});
}
test('non-payment tools never call verifier',async()=>{
 const f=fixture(); assert.deepEqual(await f.plugin.onBeforeToolCall('view_cart',{},f.ctx),{allow:true});assert.equal(f.requests.length,0);
});
test('MATCH sends final amount and private hold binding; cannot reuse',async()=>{
 const f=fixture(); assert.equal((await f.pay()).allow,true);
 assert.equal(f.requests[0].url,'https://api.provecart.com/verify');
 assert.equal(f.requests[0].opts.headers['X-API-Key'],'secret-key');
 assert.equal(f.requests[0].opts.redirect,'error');
 assert.equal(f.requests[0].body.total_price,25);assert.equal(f.requests[0].body.shipping,3);
 assert.equal(f.requests[0].body.items[0].variant,'blue');
 assert.ok(!f.requests[0].opts.body.includes('private-payment-token'));
 assert.equal(f.binds[0].verdictToken,'signed2');assert.equal(f.binds[0].cartHash,'hash2');
 assert.ok(!JSON.stringify(f.plugin.handler()).includes('signed2'));
 assert.equal((await f.pay()).allow,false);assert.equal(f.requests.length,1);
});
test('BLOCK exposes correction but not token; retry only changed cart, linked',async()=>{
 const f=fixture();f.responses=[block,match];
 assert.equal((await f.pay()).allow,false);assert.equal(f.binds.length,0);
 assert.deepEqual(f.plugin.handler().corrections,[correction]);
 assert.equal((await f.pay()).allow,false);assert.equal(f.requests.length,1);
 f.quote.items[0].unit_price=15;f.quote.total_price=20;
 assert.equal((await f.pay()).allow,true);
 assert.equal(f.requests[1].body.previous_record_id,'r1');
 assert.equal(f.requests[1].body.cart_changed,true);
 assert.equal(f.requests[1].body.mandate_id,'buyer-mandate');
});
test('REVIEW stops permanently',async()=>{
 const f=fixture();f.responses=[{...match,verdict:'REVIEW'}];
 assert.equal((await f.pay()).allow,false);assert.equal((await f.pay()).allow,false);
 assert.equal(f.binds.length,0);
});
test('unknown/malformed response blocks',async()=>{
 for(const response of [{verdict:'MATCH'}, {...match,verdict:'OTHER'}, {...match,corrections:[correction]}]){
  const f=fixture();f.responses=[response];assert.equal((await f.pay()).allow,false);assert.equal(f.binds.length,0);
 }
});
test('HTTP errors and exceptions fail closed',async()=>{
 for(const fetch of [async()=>({ok:false,status:503}),async()=>{throw Error('secret')}]){
  const f=fixture({fetch});assert.equal((await f.pay()).allow,false);
  assert.equal(f.binds.length,0);assert.ok(!JSON.stringify(f.plugin.handler()).includes('secret'));
 }
});
test('requires trusted checkout and hold binding',()=>{
 assert.throws(()=>createProveCartPlugin({apiKey:'key',mandateId:'mandate'}),TypeError);
});
test('wrong merchant, session, cart, currency, or unreconciled total blocks',async()=>{
 for(const alter of [q=>q.merchant.domain='wrong',q=>q.sessionId='wrong',q=>q.items[0].productId='wrong',q=>q.items[0].quantity=2,q=>q.currency='EUR',q=>q.total_price=20,q=>delete q.tax]){
  const f=fixture();alter(f.quote);assert.equal((await f.pay()).allow,false);assert.equal(f.requests.length,0);
 }
});
test('hold binding failure blocks MATCH',async()=>{
 const f=fixture({bindMatch:()=>false});assert.equal((await f.pay()).allow,false);
});
test('cart change while checking blocks MATCH',async()=>{
 let f;f=fixture({fetch:async()=>{f.cart[0].quantity=2;return {ok:true,json:async()=>match};}});
 assert.equal((await f.pay()).allow,false);assert.equal(f.binds.length,0);
});
test('unknown or buyer-approval correction cannot be retried',async()=>{
 for(const c of [{...correction,action:'unknown'}, {...correction,requires_buyer_approval:true}]){
  const f=fixture();f.responses=[{...block,corrections:[c]}];assert.equal((await f.pay()).allow,false);
  f.quote.items[0].unit_price=15;f.quote.total_price=20;
  assert.equal((await f.pay()).allow,false);assert.equal(f.requests.length,1);
 }
});
test('server retry budget caps new checks',async()=>{
 const f=fixture();f.responses=[{...block,max_attempts:1},match];assert.equal((await f.pay()).allow,false);
 f.quote.items[0].unit_price=15;f.quote.total_price=20;
 assert.equal((await f.pay()).allow,false);assert.equal(f.requests.length,1);
});
test('simultaneous payment attempts cannot both pass',async()=>{
 let release;const wait = new Promise(r=>{release=r;});
 const f=fixture({fetch:async()=>{await wait;return {ok:true,json:async()=>match};}});
 const first=f.pay();assert.equal((await f.pay()).allow,false);release();
 assert.equal((await first).allow,true);assert.equal(f.binds.length,1);
});
