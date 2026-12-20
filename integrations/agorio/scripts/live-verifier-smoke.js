// Opt-in verification-only smoke test. Creates synthetic mandates and sealed
// evidence records against the configured ProveCart TEST account. No order,
// real customer data, capture, booking, or money movement is possible here.
import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { createProveCartPlugin } from '../src/index.js';

const apiKey=process.env.PROVECART_TEST_API_KEY;
if (process.env.PROVECART_ALLOW_LIVE_TEST !== '1' || !apiKey) {
  console.error('Refusing live verification: set PROVECART_ALLOW_LIVE_TEST=1 and provide an authorized PROVECART_TEST_API_KEY securely. Live checks may consume your API quota.');
  process.exit(1);
}
async function post(path,body) {
  const res=await fetch('https://api.provecart.com'+path,{
    method:'POST',redirect:'error',signal:AbortSignal.timeout(20000),
    headers:{'Content-Type':'application/json','X-API-Key':apiKey},
    body:JSON.stringify(body)
  });
  if(!res.ok) throw Error(path+' HTTP '+res.status);
  return res.json();
}
async function run() {
  const merchant={name:'ProveCart Synthetic Test Store',domain:'fixture.invalid'};
  // All amounts and identities are synthetic; the domain is reserved.
  const mandate=await post('/mandates',{
    user_id:'provecart-agorio-test-'+randomUUID(),item_description:'Blue cotton shirt',
    item_keywords:['blue','cotton','shirt'],category:'clothing',max_total_price:30,
    currency:'USD',merchant_allowlist:[merchant.domain],max_quantity:1,
    expires_at:new Date(Date.now()+30*60*1000).toISOString()
  });
  assert.equal(typeof mandate.id,'string','no mandate ID returned');
  let item={productId:'fixture-blue',name:'Blue cotton shirt',quantity:1,unit_price:50,category:'clothing'};
  let bound=0;
  const ctx={getActiveMerchant:()=>merchant.domain,getCheckoutSessionId:()=> 'synthetic-no-merchant-session',
    getCart:()=>({items:[{productId:item.productId,name:item.name,quantity:item.quantity,price:{amount:String(item.unit_price),currency:'USD'}}]})};
  const gate=createProveCartPlugin({apiKey,mandateId:mandate.id,
    getCheckout:({sessionId})=>({sessionId,merchant,items:[item],currency:'USD',
      total_price:item.unit_price,tax:0,shipping:0,fees:0}),
    bindMatch(binding){
      // Synthetic test: deliberately no actual payment processor/capture.
      assert.equal(binding.mandateId,mandate.id);
      assert.ok(binding.verdictToken && binding.recordId && binding.cartHash);
      bound++;return true;
    },timeoutMs:20000});
  const result1=await gate.onBeforeToolCall('submit_payment',{},ctx);
  assert.equal(result1.allow,false,'over-ceiling checkout unexpectedly allowed');
  const first=gate.handler({});
  assert.equal(first.verdict,'BLOCK','expected live price BLOCK');
  assert.equal(bound,0);
  console.log('PASS: live over-ceiling BLOCK; no payment performed');
  item={...item,unit_price:25};
  const result2=await gate.onBeforeToolCall('submit_payment',{},ctx);
  assert.equal(result2.allow,true,'corrected quote not allowed ('+gate.handler({}).verdict+')');
  assert.equal(gate.handler({}).verdict,'MATCH');
  assert.equal(bound,1);
  const repeat=await gate.onBeforeToolCall('submit_payment',{},ctx);
  assert.equal(repeat.allow,false);
  console.log('PASS: corrected live MATCH and one-use agent gate; no payment performed');
}
run().catch(err=>{console.error('Live smoke test failed:',err.message);process.exitCode=1});
