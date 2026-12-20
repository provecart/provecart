import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createServer } from 'node:http';
import { ShoppingAgent, MockMerchant, MockAcpMerchant, isEnterprisePlugin } from '@agorio/sdk';
import { createProveCartPlugin } from '../src/index.js';

const products = [
  {id:'blue-shirt', name:'Blue cotton shirt', description:'Blue cotton shirt', category:'clothing',
    price:{amount:'20.00',currency:'USD'}, inStock:true},
  {id:'red-shirt', name:'Red cotton shirt', description:'Red cotton shirt', category:'clothing',
    price:{amount:'20.00',currency:'USD'}, inStock:true}
];
const shipping = {name:'Test Buyer',line1:'1 Fictional St',city:'Test City',
  state:'CA',postalCode:'00000',country:'US'};
class ScriptedLlm {
  modelName = 'offline-test';
  constructor(calls) { this.calls = [...calls]; this.i=0; }
  async chat(_messages, tools) {
    assert.ok(tools.some(t=>t.name==='provecart_status'));
    const next = this.calls.shift();
    if (!next) return {content:'Test complete', toolCalls:[], finishReason:'stop'};
    const [name,args={}] = next;
    return {content:'', toolCalls:[{id:'call-'+(++this.i),name,arguments:args}],finishReason:'tool_calls'};
  }
}
const start = (merchant, product='blue-shirt') => [
  ['discover_merchant',{domain:merchant.baseUrl}],
  ['add_to_cart',{productId:product,quantity:1}], ['initiate_checkout'], ['submit_shipping',shipping],
  ['submit_payment',{paymentMethod:'stripe_shared_payment_token',paymentToken:'tok_mock_success'}]
];
const pay = ['submit_payment',{paymentMethod:'stripe_shared_payment_token',paymentToken:'tok_mock_success'}];

async function fixture(t, {protocol='ucp', decision='MATCH', failBind=false, missingQuote=false}={}) {
  const merchant = protocol==='acp' ? new MockAcpMerchant({products}) : new MockMerchant({products});
  await merchant.start();
  t.after(()=>merchant.stop());
  const requests=[], bindings=[], captures=[];
  let armed=null;
  const verifier = createServer(async (req,res)=>{
    try {
      assert.equal(req.url,'/verify'); assert.equal(req.method,'POST');
      assert.equal(req.headers['x-api-key'],'test-integrator-key');
      const chunks=[]; for await (const c of req) chunks.push(c);
      const raw=Buffer.concat(chunks).toString();
      assert.ok(!raw.includes('tok_mock_success'));
      const body=JSON.parse(raw); requests.push(body);
      if(decision==='ERROR'){res.writeHead(503).end();return;}
      const verdict=decision==='BY_COLOR'
        ? (body.items[0].name.startsWith('Blue')?'MATCH':'BLOCK') : decision;
      const id=String(requests.length);
      const response={verdict,record_id:'record-'+id,verdict_token:'signed-'+id,cart_hash:'hash-'+id};
      if(verdict==='BLOCK') Object.assign(response,{results:[],max_attempts:3,corrections:[
        {dimension:'variant',action:'replace_item',reason:'Wrong color',expected:'Blue cotton shirt',actual:'Red cotton shirt'}]});
      res.writeHead(200,{'Content-Type':'application/json'}).end(JSON.stringify(response));
    } catch(err) { res.writeHead(500).end(); }
  });
  await new Promise((resolve,reject)=>{verifier.once('error',reject);verifier.listen(0,'127.0.0.1',resolve)});
  t.after(()=>new Promise(resolve=>verifier.close(resolve)));
  const verifierURL='http://127.0.0.1:'+verifier.address().port+'/verify';

  // Test-only authoritative quote reader, referencing the mock server state.
  // No values are guessed from the agent's subtotal. The UCP mock always
  // charges 5.99 shipping on completion (its fixed test fixture).
  function quote({merchant:domain,sessionId}) {
    if(missingQuote) throw Error('unavailable');
    let items, shippingCost, tax, total;
    if(protocol==='acp') {
      const s=merchant.getSessions().find(s=>s.id===sessionId);
      assert.equal(s.status,'ready_for_payment');
      items=s.line_items.map(li=>({productId:products.find(p=>p.name===li.name).id,name:li.name,
        quantity:li.quantity,unit_price:li.unit_price.amount/100,category:'clothing'}));
      shippingCost=s.totals.shipping.amount/100; tax=(s.totals.tax?.amount??0)/100;
      total=s.totals.total.amount/100;
    } else {
      // Access the mock's server-side session Map for the fixture only.
      const s=merchant.checkoutSessions.get(sessionId);
      assert.ok(s);
      items=s.items.map(i=>({productId:i.productId,name:i.name,quantity:i.quantity,
        unit_price:Number(i.price.amount),category:'clothing'}));
      shippingCost=5.99;tax=0;
      total=Math.round((items.reduce((n,i)=>n+i.quantity*i.unit_price,0)+shippingCost)*100)/100;
    }
    return {sessionId,merchant:{name:'Fixture Shop',domain},items,currency:'USD',
      total_price:total,tax,shipping:shippingCost,fees:0};
  }
  const plugin=createProveCartPlugin({
    apiKey:'test-integrator-key',mandateId:'synthetic-mandate',
    getCheckout:quote,
    bindMatch(binding){
      const latest=requests.at(-1);
      assert.equal(binding.mandateId,'synthetic-mandate');
      assert.equal(binding.verdictToken,'signed-'+requests.length);
      assert.equal(binding.cartHash,'hash-'+requests.length);
      assert.equal(binding.recordId,'record-'+requests.length);
      assert.equal(binding.quote.total_price,latest.total_price);
      if(failBind) return false;
      bindings.push(binding);
      armed={...binding,consumed:false};return true;
    },
    fetch(url,options){
      assert.equal(url,'https://api.provecart.com/verify');
      return globalThis.fetch(verifierURL,options);
    }
  });
  assert.equal(isEnterprisePlugin(plugin),true);

  // Test-only mock processor boundary: the real Agorio client's payment
  // request must pass the simulated hold/token gate before reaching the
  // mock merchant. This is not a production processor implementation.
  async function merchantFetch(input,options) {
    const url=new URL(typeof input==='string'?input:input.url??input.href);
    assert.equal(url.origin,new URL(merchant.baseUrl).origin);
    if(url.pathname.endsWith('/complete')){
      assert.ok(armed && !armed.consumed,'no valid bound hold');
      const sessionId = protocol==='acp' ? url.pathname.split('/')[2] : JSON.parse(options.body).sessionId;
      assert.equal(armed.sessionId,sessionId);
      const fresh=quote({merchant:armed.quote.merchant.domain,sessionId});
      assert.deepEqual(fresh,armed.quote,'hold quote changed');
      armed.consumed=true;captures.push(sessionId);
    }
    return globalThis.fetch(input,options);
  }
  async function run(calls) {
    const llm=new ScriptedLlm(calls);
    const agent=new ShoppingAgent({llm,plugins:[plugin],
      clientOptions:{fetch:merchantFetch},
      ...(protocol==='acp'?{acpOptions:{endpoint:merchant.acpEndpoint,apiKey:merchant.requiredApiKey,fetch:merchantFetch}}:{})});
    return agent.run('Synthetic checkout with no money or customer data.');
  }
  const paid=()=>protocol==='acp'?merchant.getSessions().filter(s=>s.status==='completed').length:merchant.getOrders().length;
  return {merchant,plugin,requests,bindings,captures,run,paid};
}
const paymentResults=result=>result.steps.filter(s=>s.type==='tool_result' && s.toolName==='submit_payment').map(s=>s.toolOutput);

for (const protocol of ['ucp','acp']) {
  test(protocol+': real SDK MATCH completes one mock order with final shipping total',async t=>{
    const f=await fixture(t,{protocol}); const r=await f.run([...start(f.merchant),pay]);
    assert.equal(f.paid(),1,JSON.stringify(r.steps));
    assert.equal(f.captures.length,1);assert.equal(f.bindings.length,1);
    assert.equal(f.requests.length,1);assert.equal(f.requests[0].total_price,25.99);
    assert.equal(f.requests[0].shipping,5.99);
    assert.equal(paymentResults(r)[0].success,true);
    assert.equal(paymentResults(r)[1].blocked,true);
  });
  for (const decision of ['BLOCK','REVIEW','ERROR']) {
    test(protocol+': '+decision+' prevents actual mock checkout completion',async t=>{
      const f=await fixture(t,{protocol,decision});const r=await f.run(start(f.merchant));
      assert.equal(f.paid(),0);assert.equal(f.captures.length,0);assert.equal(f.bindings.length,0);
      assert.equal(f.requests.length,1,JSON.stringify(r.steps));
      assert.equal(paymentResults(r)[0].blocked,true);
    });
  }
  test(protocol+': missing authoritative merchant quote stops order before API call',async t=>{
    const f=await fixture(t,{protocol,missingQuote:true});const r=await f.run(start(f.merchant));
    assert.equal(f.requests.length,0);assert.equal(f.paid(),0);
    assert.equal(paymentResults(r)[0].blocked,true);
  });
  test(protocol+': failed hold binding stops MATCH',async t=>{
    const f=await fixture(t,{protocol,failBind:true});const r=await f.run(start(f.merchant));
    assert.equal(f.requests.length,1,JSON.stringify(r.steps));assert.equal(f.paid(),0);
    assert.equal(paymentResults(r)[0].blocked,true);
  });
  test(protocol+': BLOCK then corrected checkout links new check and completes once',async t=>{
    const f=await fixture(t,{protocol,decision:'BY_COLOR'});
    const r=await f.run([...start(f.merchant,'red-shirt'),['provecart_status'],
      ['remove_from_cart',{productId:'red-shirt'}],['add_to_cart',{productId:'blue-shirt',quantity:1}],
      ['initiate_checkout'],['submit_shipping',shipping],pay]);
    assert.equal(f.requests.length,2,JSON.stringify(r.steps));
    assert.equal(f.requests[1].previous_record_id,'record-1');
    assert.equal(f.requests[1].cart_changed,true);
    assert.equal(f.requests[0].mandate_id,f.requests[1].mandate_id);
    assert.equal(paymentResults(r)[0].blocked,true);
    assert.equal(paymentResults(r)[1].success,true);
    assert.equal(f.paid(),1);assert.equal(f.captures.length,1);
  });
}
