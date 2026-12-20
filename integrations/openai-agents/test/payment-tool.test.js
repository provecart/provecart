import assert from 'node:assert/strict';
import test from 'node:test';
import { Agent, Runner, Usage, RunContext, setTracingDisabled } from '@openai/agents';
import { createProveCartPaymentTool } from '../src/index.js';
setTracingDisabled(true);

function fixture({verdict='MATCH',unavailable=false,badBinding=false,corrected=false,captureFailure=false}={}) {
  let checks=0,captures=0,bound=false,price=corrected?50:25;
  const seen=[];
  const items=()=>[{productId:'shirt',name:'Blue cotton shirt',quantity:1,unit_price:price}];
  const paymentTool=createProveCartPaymentTool({
    apiKey:'test-fixture-key',mandateId:'fixture-mandate',
    checkoutContext:{getActiveMerchant:()=> 'fixture.invalid',getCheckoutSessionId:()=> 'session',
      getCart:()=>({items:items().map(i=>({...i,price:{amount:String(i.unit_price),currency:'USD'}}))})},
    getCheckout:()=>({sessionId:'session',merchant:{name:'Fixture',domain:'fixture.invalid'},
      items:items(),currency:'USD',total_price:price,tax:0,shipping:0,fees:0}),
    bindMatch:({verdictToken,cartHash,recordId})=>{assert.ok(cartHash && recordId);assert.equal(verdictToken,'fixture-token');
      if(badBinding)return false;bound=true;return true;},
    captureBoundHold:()=>{assert.equal(bound,true);bound=false;captures++;
      if(captureFailure)throw new Error('Synthetic uncertain payment');return 'fixture-paid';},
    fetch:async (_,init)=>{
      checks++;seen.push(JSON.parse(init.body));
      if(unavailable)throw new Error('Synthetic unavailable');
      const v=corrected?(checks===1?'BLOCK':'MATCH'):verdict;
      return {ok:true,json:async()=>({verdict:v,record_id:'record-'+checks,cart_hash:'hash',verdict_token:'fixture-token',
        corrections:v==='BLOCK'?[{dimension:'price',action:'reduce_total',reason:'over ceiling',expected:30,actual:50}]:[],max_attempts:3})};
    }
  });
  return {paymentTool,stats:()=>({checks,captures,seen}),correct:()=>{price=25}};
}

function makeAgent(paymentTool,{repeat=false,args='{}'}={}) {
  let n=0;
  const scriptedModel={
    async getResponse(){
      n++;
      const output=n<=(repeat?2:1)?[{type:'function_call',name:'submit_payment',callId:'call-'+n,status:'completed',arguments:args}]
        :[{type:'message',role:'assistant',status:'completed',content:[{type:'output_text',text:'Done'}]}];
      return {usage:new Usage(),output};
    },
    async *getStreamedResponse(){throw new Error('streaming not used');},
  };
  return new Agent({name:'Synthetic shopper',model:scriptedModel,tools:[paymentTool]});
}
async function run(options={},agentOptions={}) {
  const f=fixture(options);
  const runner=new Runner({tracingDisabled:true});
  await runner.run(makeAgent(f.paymentTool,agentOptions),'Synthetic test');
  return f.stats();
}
test('MATCH in actual OpenAI Agents Runner executes one capture',async()=>{const s=await run();assert.equal(s.captures,1);assert.equal(s.checks,1)});
test('BLOCK in Runner prevents capture',async()=>{const s=await run({verdict:'BLOCK'});assert.equal(s.captures,0);assert.equal(s.checks,1)});
test('REVIEW in Runner prevents capture',async()=>{const s=await run({verdict:'REVIEW'});assert.equal(s.captures,0)});
test('unavailable API fails closed',async()=>{const s=await run({unavailable:true});assert.equal(s.captures,0)});
test('unbound hold fails closed',async()=>{const s=await run({badBinding:true});assert.equal(s.captures,0)});
test('repeated model call cannot reuse gate',async()=>{const s=await run({}, {repeat:true});assert.equal(s.captures,1);assert.equal(s.checks,1)});
test('model cannot supply payment arguments',async()=>{const s=await run({}, {args:'{"amount":1}'});assert.equal(s.captures,0);assert.equal(s.checks,0)});
test('direct tool invoke also checks gate',async()=>{const f=fixture({verdict:'BLOCK'});await f.paymentTool.invoke(new RunContext({}),'{}');assert.equal(f.stats().captures,0);assert.equal(f.stats().checks,1)});
test('linked corrected quote allows capture once',async()=>{const f=fixture({corrected:true});const c=new RunContext({});await f.paymentTool.invoke(c,'{}');assert.equal(f.stats().captures,0);f.correct();await f.paymentTool.invoke(c,'{}');assert.equal(f.stats().captures,1);assert.equal(f.stats().seen[1].previous_record_id,'record-1')});
test('uncertain capture cannot be retried',async()=>{const s=await run({captureFailure:true},{repeat:true});assert.equal(s.captures,1);assert.equal(s.checks,1)});
