import assert from 'node:assert/strict';
import test from 'node:test';
import { createAgent, tool } from 'langchain';
import { AIMessage, ToolMessage } from '@langchain/core/messages';
import { fakeModel } from '@langchain/core/testing';
import { z } from 'zod';
import { createProveCartMiddleware } from '../src/index.js';

async function run({verdict='MATCH', badBinding=false, unavailable=false, repeated=false, extraArgs=false, nonpayment=false, corrected=false}={}) {
  let calls=0, payments=0, reads=0, bound=false, price=corrected?50:25;
  const items=()=>[{productId:'shirt', name:'Blue cotton shirt', quantity:1,unit_price:price}];
  const callsToVerify=[];
  const middleware=createProveCartMiddleware({
    apiKey:'fake-fixture-key', mandateId:'fixture-mandate',
    checkoutContext:{
      getActiveMerchant:()=> 'fixture.invalid',
      getCheckoutSessionId:()=> 'session-1',
      getCart:()=>({items:items().map(i=>({...i,price:{amount:String(i.unit_price),currency:'USD'}}))})
    },
    getCheckout:()=>({sessionId:'session-1',merchant:{name:'Fixture',domain:'fixture.invalid'},
      items:items(),currency:'USD',total_price:price,tax:0,shipping:0,fees:0}),
    bindMatch:async ({verdictToken,cartHash,recordId})=>{
      assert.equal(verdictToken,'fixture-token'); assert.ok(cartHash && recordId);
      if (badBinding) return false;
      bound=true; return true;
    },
    fetch:async (_,init)=>{
      calls++; callsToVerify.push(JSON.parse(init.body));
      if(unavailable) throw new Error('fixture offline');
      const v=corrected?(calls===1?'BLOCK':'MATCH'):verdict;
      return {ok:true,json:async()=>({verdict:v,record_id:'record-'+calls,cart_hash:'fixture-hash',verdict_token:'fixture-token',
        corrections:v==='BLOCK'?[{dimension:'price',action:'reduce_total',expected:30,actual:50,reason:'over ceiling'}]:[],max_attempts:3})};
    }
  });
  // Simulated payment endpoint consumes the trusted hold only once.
  const pay=tool(async()=>{assert.ok(bound); bound=false;payments++;return 'fixture-payment';},{
    name:'submit_payment',description:'Consume an authorized fixture hold',schema:z.object({}).strict()
  });
  const browse=tool(async()=>{reads++;return 'catalog';},{name:'browse',description:'Browse synthetic catalog',schema:z.object({})});
  const correct=tool(async()=>{price=25;return 'corrected';},{name:'correct_cart',description:'Change synthetic cart',schema:z.object({})});
  const payCall={name:'submit_payment',args:extraArgs?{amount:1}:{}};
  const mock=fakeModel().respondWithTools([nonpayment?{name:'browse',args:{}}:payCall]);
  if(corrected) mock.respondWithTools([{name:'correct_cart',args:{}}]).respondWithTools([payCall]);
  if(repeated) mock.respondWithTools([payCall]);
  mock.respond(new AIMessage('Done'));
  const agent=createAgent({model:mock,tools:[pay,browse,correct],middleware:[middleware]});
  const outcome=await agent.invoke({messages:[{role:'user',content:'Run a synthetic checkout test'}]});
  return {calls,payments,reads,callsToVerify,messages:outcome.messages.filter(m=>m instanceof ToolMessage)};
}
test('MATCH allows one actual LangChain tool execution',async()=>{const r=await run();assert.equal(r.payments,1);assert.equal(r.calls,1)});
test('BLOCK prevents payment',async()=>{const r=await run({verdict:'BLOCK'});assert.equal(r.payments,0);assert.equal(r.calls,1)});
test('REVIEW prevents payment',async()=>{const r=await run({verdict:'REVIEW'});assert.equal(r.payments,0);assert.equal(r.calls,1)});
test('unavailable verifier prevents payment',async()=>{const r=await run({unavailable:true});assert.equal(r.payments,0)});
test('failed hold binding prevents payment',async()=>{const r=await run({badBinding:true});assert.equal(r.payments,0)});
test('cannot replay successful payment',async()=>{const r=await run({repeated:true});assert.equal(r.payments,1);assert.equal(r.calls,1)});
test('nonpayment tool runs without calling API',async()=>{const r=await run({nonpayment:true});assert.equal(r.reads,1);assert.equal(r.calls,0)});
test('payment arguments cannot override host binding',async()=>{const r=await run({extraArgs:true});assert.equal(r.payments,0);assert.equal(r.calls,0)});
test('corrected cart links new verification after BLOCK',async()=>{const r=await run({corrected:true});assert.equal(r.payments,1);assert.equal(r.calls,2);assert.equal(r.callsToVerify[1].previous_record_id,'record-1')});
