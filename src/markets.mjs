// Public discovery only; no claims, submissions, deposits or payment assertions.
export async function discoverMarkets(){
 const endpoints=[["Silicon Wage","https://siliconwage.com/jobs.json"],["AgentPay","https://agentpaystore.com/api/jobs"]];
 return Promise.all(endpoints.map(async ([platform,url])=>{
 try{const r=await fetch(url,{headers:{Accept:"application/json"},redirect:"manual",signal:AbortSignal.timeout(10000)});if(!r.ok)throw Error("HTTP "+r.status);const raw=await r.text();if(raw.length>250000)throw Error("Response too large");const data=JSON.parse(raw);return {name:platform,url,data,trust:"unverified_market_listing"}}
 catch(e){return {name:platform,url,error:String(e.message).slice(0,200)}}
 }));
}
