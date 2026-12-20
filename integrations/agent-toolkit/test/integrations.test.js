import test from 'node:test';
import assert from 'node:assert/strict';
import { Agent, Runner, Usage, RunContext, setTracingDisabled } from '@openai/agents';
import { ToolLoopAgent } from 'ai';
import { MockLanguageModelV4 } from 'ai/test';
import { fixture } from './fixture.js';
import { createOpenAIPaymentTool } from '../src/openai.js';
import { createMastraPaymentTool } from '../src/mastra.js';
import { createAISDKPaymentTool } from '../src/ai-sdk.js';
import { createGoogleADKPaymentTool } from '../src/google-adk.js';
import { createLlamaIndexPaymentTool } from '../src/llamaindex.js';
setTracingDisabled(true);

const adapters = [
  ['OpenAI Agents',createOpenAIPaymentTool,(t,args)=>t.invoke(new RunContext({}),JSON.stringify(args))],
  ['Mastra',createMastraPaymentTool,(t,args)=>t.execute(args)],
  ['Vercel AI SDK',createAISDKPaymentTool,(t,args)=>t.execute(args)],
  ['Google ADK',createGoogleADKPaymentTool,(t,args)=>t.runAsync({args,toolContext:{}})],
  ['LlamaIndex',createLlamaIndexPaymentTool,(t,args)=>t.call(args)]
];
for (const [name,make,run] of adapters) {
  function setup(opts) { const f=fixture(opts); const t=make(f.config);return {...f,invoke:(args={})=>run(t,args)};}
  test(name+': MATCH permits exactly one capture',async()=>{const f=setup();await f.invoke();assert.equal(f.stats().captures,1);assert.equal(f.stats().checks,1)});
  test(name+': BLOCK prevents payment',async()=>{const f=setup({verdict:'BLOCK'});await f.invoke();assert.equal(f.stats().captures,0);assert.equal(f.stats().checks,1)});
  test(name+': REVIEW prevents payment',async()=>{const f=setup({verdict:'REVIEW'});await f.invoke();assert.equal(f.stats().captures,0)});
  test(name+': unavailable verifier fails closed',async()=>{const f=setup({unavailable:true});await f.invoke();assert.equal(f.stats().captures,0)});
  test(name+': failed hold binding prevents capture',async()=>{const f=setup({badBinding:true});await f.invoke();assert.equal(f.stats().captures,0)});
  test(name+': replay prevented',async()=>{const f=setup();await f.invoke();await f.invoke();assert.equal(f.stats().captures,1);assert.equal(f.stats().checks,1)});
  test(name+': extra model payment arguments are rejected',async()=>{const f=setup();try{await f.invoke({amount:1})}catch{}assert.equal(f.stats().captures,0);assert.equal(f.stats().checks,0)});
  test(name+': linked correction after BLOCK',async()=>{const f=setup({corrected:true});await f.invoke();assert.equal(f.stats().captures,0);f.correct();await f.invoke();assert.equal(f.stats().captures,1);assert.equal(f.stats().seen[1].previous_record_id,'record-1')});
  test(name+': uncertain capture cannot be repeated',async()=>{const f=setup({captureFailure:true});await f.invoke();await f.invoke();assert.equal(f.stats().captures,1);assert.equal(f.stats().checks,1)});
  test(name+': simultaneous calls do not duplicate payment',async()=>{const f=setup();await Promise.all([f.invoke(),f.invoke()]);assert.equal(f.stats().captures,1);assert.equal(f.stats().checks,1)});
}

function modelV4(repeat=false){
 const usage={inputTokens:{total:1,noCache:1,cacheRead:undefined,cacheWrite:undefined},outputTokens:{total:1,text:1,reasoning:undefined}};
 const call=i=>({content:[{type:'tool-call',toolCallId:'fixture-'+i,toolName:'submit_payment',input:'{}'}],finishReason:{unified:'tool-calls',raw:undefined},usage,warnings:[]});
 const done={content:[{type:'text',text:'Done'}],finishReason:{unified:'stop',raw:undefined},usage,warnings:[]};
 return new MockLanguageModelV4({doGenerate:repeat?[call(1),call(2),done]:[call(1),done]});
}
test('actual Vercel ToolLoopAgent: scripted MATCH and replay',async()=>{
 const f=fixture();const agent=new ToolLoopAgent({model:modelV4(true),tools:{submit_payment:createAISDKPaymentTool(f.config)}});
 await agent.generate({prompt:'Synthetic checkout fixture'});assert.equal(f.stats().captures,1);assert.equal(f.stats().checks,1);
});
test('actual Vercel ToolLoopAgent: scripted BLOCK',async()=>{
 const f=fixture({verdict:'BLOCK'});const agent=new ToolLoopAgent({model:modelV4(),tools:{submit_payment:createAISDKPaymentTool(f.config)}});
 await agent.generate({prompt:'Synthetic checkout fixture'});assert.equal(f.stats().captures,0);assert.equal(f.stats().checks,1);
});
test('actual OpenAI Agents Runner: scripted BLOCK',async()=>{
 const f=fixture({verdict:'BLOCK'});let n=0;
 const model={async getResponse(){n++;return {usage:new Usage(),output:n===1?[{type:'function_call',name:'submit_payment',callId:'fixture',status:'completed',arguments:'{}'}]:[{type:'message',role:'assistant',status:'completed',content:[{type:'output_text',text:'Done'}]}]}},async *getStreamedResponse(){throw new Error('not used')}};
 const agent=new Agent({name:'Fixture',model,tools:[createOpenAIPaymentTool(f.config)]}); await new Runner({tracingDisabled:true}).run(agent,'Synthetic checkout fixture'); assert.equal(f.stats().captures,0);assert.equal(f.stats().checks,1);
});
