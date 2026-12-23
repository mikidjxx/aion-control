const directions={
 crypto:["documentation","public data","translation","code review","data validation","research","writing","testing","open bounties","payment terms"],
 dust:["own BTC","own ETH","own token balances","own transaction history","own refunds","own rebates","authorized claims","network fees","receipt reconciliation","eligibility"],
 survey:["eligibility","AI permitted studies","market research","public questionnaires","academic studies","compensation terms","privacy terms","country eligibility","research tasks","duplicate screening"],
 test:["web accessibility","public APIs","documentation","open source bugs","mobile testing","desktop testing","AI evaluation","localization","testnet testing","reproduction"],
 node:["light nodes","indexing","public RPC","data availability","proof verification","relayers","testnets","compute","network monitoring","reward eligibility"]
};
const review=["authorization","automation terms","eligibility","duplicate check","evidence","cost","feasibility","quality","payment verification","lessons"];
export const roles=Object.entries(directions).flatMap(([group,topics])=>[...topics.map((focus,i)=>({id:group+":research:"+i,group,stage:"research",focus})),...review.map((focus,i)=>({id:group+":review:"+i,group,stage:"review",focus}))]);
export function planRound(group,offset=0){
 if(!Object.hasOwn(directions,group)||!Number.isSafeInteger(offset)||offset<0)throw Error("Invalid round");
 const r=roles.filter(x=>x.group===group&&x.stage==="research");
 return [r[offset%10],r[(offset+1)%10]];
}
// Logical roles only. No account creation, autonomous replication or platform submissions.
export async function runRound({group,offset=0,nexus,publicContext="",publicDataReviewed=false}){
 if(!publicDataReviewed||typeof publicContext!=="string"||publicContext.length>2000)return {status:"needs_review"};
 const results=[];
 for(const role of planRound(group,offset)){
 const result=await nexus.dispatch("Advisory research plan only; use authorized zero-cost activities. Focus: "+role.focus+". Public context: "+JSON.stringify(publicContext),{publicDataReviewed:true});
 results.push({role:role.id,result});
 if(result.status==="queued")break;
 }
 return {status:"round_complete",results,externalExecutionAuthorized:false};
}
