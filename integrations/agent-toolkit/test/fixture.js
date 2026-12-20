import assert from 'node:assert/strict';
export function fixture({verdict='MATCH',unavailable=false,badBinding=false,corrected=false,captureFailure=false}={}) {
  let checks=0,captures=0,bound=false,price=corrected?50:25;
  const seen=[];
  const items=()=>[{productId:'shirt',name:'Blue cotton shirt',quantity:1,unit_price:price}];
  const config={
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
  };
  return {config,stats:()=>({checks,captures,seen}),correct:()=>{price=25}};
}
