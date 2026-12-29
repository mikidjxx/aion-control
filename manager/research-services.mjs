// Fixed, public-only research APIs. No model or endpoint discovered by an agent may override these.
const entries={
 // Anonymous basic Reader has no payment credentials; 20 RPM per IP in official pricing.
 jina:{model:"reader-public-markdown",source:"https://jina.ai/pricing/",official:{minute:20,day:null},day:20,minute:1,keyless:true},
 lyrenth:{model:"aidocument-v2-cache-first",source:"https://www.lyrenth.com/pricing",official:{creditsMonth:2000},day:61,minute:1},
 tavily:{model:"basic-search",source:"https://www.tavily.com/pricing",official:{creditsMonth:1000},day:20,minute:1},
 firecrawl:{model:"markdown-scrape",source:"https://www.firecrawl.dev/pricing",official:{creditsMonth:1000},day:20,minute:1},
 // Free project: distinct monthly pools for ordinary search and raw fetch. No agent/model spend.
 browserbase_search:{model:"parallel-fast",source:"https://docs.browserbase.com/account/billing/plans",official:{requestsMonth:1000,minute:120},day:29,minute:1,checked:"2026-12-29",credentialNames:["BROWSERBASE_API_KEY","AION_BROWSERBASE_KEY"],confirmationName:"AION_BROWSERBASE_ZERO_SPEND"},
 browserbase_fetch:{model:"raw-fetch",source:"https://docs.browserbase.com/account/billing/plans",official:{requestsMonth:1000,minute:300},day:29,minute:1,checked:"2026-12-29",credentialNames:["BROWSERBASE_API_KEY","AION_BROWSERBASE_KEY"],confirmationName:"AION_BROWSERBASE_ZERO_SPEND"},
 pollinations:{model:"community/YoannDev90/vercel-nemotron-3.5-lightning:free",source:"https://gen.pollinations.ai/docs/tag/models",official:{day:2000,minute:20},day:1,minute:1,diagnosticOnly:true}
};
export const researchServices=Object.freeze(Object.fromEntries(Object.entries(entries).map(([k,v])=>[k,Object.freeze(v)])));
export const researchNames=Object.freeze(Object.keys(researchServices));
export const isResearchService=name=>Object.hasOwn(researchServices,name);
const keyName=name=>"AION_"+name.toUpperCase()+"_KEY";
const validKey=k=>typeof k==="string"&&k.trim()===k&&k.length>0&&k.length<=2048&&!/[\s\x00-\x1f\x7f]/.test(k);
// Accept the provider's standard secret name as well as AION's canonical one. Conflicts fail closed.
function credential(env,name){
 const names=researchServices[name]?.keyless?[]:researchServices[name]?.credentialNames??[keyName(name),name.toUpperCase()+"_API_KEY"];
 const confirmationName=researchServices[name]?.confirmationName??"AION_"+name.toUpperCase()+"_ZERO_SPEND";
 const keys=[...new Set(names.map(n=>env[n]).filter(validKey))];
 return {names,keys,confirmationName,confirmed:env[confirmationName]==="confirmed"};
}
export function researchCredentialState(env,name){
 const {names,keys,confirmed,confirmationName}=credential(env,name),anonymous=researchServices[name]?.keyless===true;
 return {credentialNames:names,confirmationName,keyPresent:anonymous?null:keys.length>0,aliasConflict:keys.length>1,freeConfirmed:confirmed&&(anonymous||keys.length===1)};
}
export function researchKey(env,name){
 if(!isResearchService(name)||env.AION_PAUSED==="true"||env.AION_D1_ROUTING!=="yes"||env.AION_GLOBAL_QUOTA_REVIEWED!=="yes")return null;
 const {keys,confirmed}=credential(env,name);
 if(!confirmed)return null;
 // A marker, never a credential: the anonymous Reader adapter never sends Authorization.
 if(researchServices[name].keyless)return "anonymous";
 return keys.length===1?keys[0]:null;
}
export function serviceDiagnosticVerified(p){
 return isResearchService(p.provider)&&(p.diagnostic?.status??p.diagnostic_status)==="verified"&&(p.diagnostic?.model??p.diagnostic_model)===researchServices[p.provider].model;
}
async function json(fetcher,url,key,body,signal){
 const r=await fetcher(url,{method:"POST",redirect:"error",signal,headers:{Authorization:"Bearer "+key,"Content-Type":"application/json"},body:JSON.stringify(body)});
 if(!r.ok){await r.body?.cancel();throw Error("Provider unavailable: "+r.status)}
 return r.json();
}
// Only a short public web research query, no API key or arbitrary URL inside the request body.
export async function tavilySearch(env,query,fetcher=fetch,signal=AbortSignal.timeout(8000)){
 const key=researchKey(env,"tavily");
 if(!key||typeof query!=="string"||!/^[\p{L}\p{N}][\p{L}\p{M}\p{N} .'-]{7,99}$/u.test(query))throw Error("invalid_response");
 const data=await json(fetcher,"https://api.tavily.com/search",key,{query,search_depth:"basic",auto_parameters:false,max_results:3,include_answer:false,include_raw_content:false,include_images:false},signal);
 if(!Array.isArray(data.results))throw Error("invalid_response");
 return data.results.slice(0,3).filter(x=>typeof x?.url==="string"&&typeof x.title==="string").map(x=>({url:x.url,title:x.title.slice(0,120)}));
}
function safeSite(value){
 try{const u=new URL(value);const h=u.hostname.toLowerCase();
  if(u.protocol!=="https:"||u.username||u.password||u.port||!h.includes(".")||/^[\d.]+$/.test(h)||h.includes(":")||/\.(?:local|internal|localhost|test|invalid)$/.test(h))return null;
  u.hash="";return u.href.length<=2048?u.href:null
 }catch{return null}
}
// Browserbase Free: only fixed Parallel Fast and raw Fetch. No browser/agent sessions,
 // proxies, extraction, redirects, cookies, or separately billed models.
async function browserbaseJSON(fetcher,path,key,body,signal){
 const r=await fetcher("https://api.browserbase.com/v1/"+path,{method:"POST",redirect:"error",signal,headers:{"x-bb-api-key":key,"Content-Type":"application/json"},body:JSON.stringify(body)});
 if(!r.ok){await r.body?.cancel();throw Error("Provider unavailable: "+r.status)}
 if(!r.body||!/application\/json/i.test(r.headers.get("content-type")??"")){await r.body?.cancel();throw Error("invalid_response")}
 const reader=r.body.getReader(),decoder=new TextDecoder();let raw="",size=0;
 try{for(;;){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>512000)throw Error("invalid_response");raw+=decoder.decode(value,{stream:true})}raw+=decoder.decode()}
 finally{await reader.cancel().catch(()=>{})}
 try{return JSON.parse(raw)}catch{throw Error("invalid_response")}
}
export async function browserbaseSearch(env,query,fetcher=fetch,signal=AbortSignal.timeout(8000)){
 const key=researchKey(env,"browserbase_search");
 if(!key||typeof query!=="string"||! /^[\p{L}\p{N}][\p{L}\p{M}\p{N} .'-]{7,99}$/u.test(query))throw Error("invalid_response");
 const data=await browserbaseJSON(fetcher,"search",key,{query,provider:"parallel",mode:"fast",numResults:3},signal);
 if(data?.provider!=="parallel"||data.mode!=="fast"||!Array.isArray(data.results))throw Error("invalid_response");
 return data.results.slice(0,3).flatMap(x=>{const url=safeSite(x?.url);return url&&typeof x.title==="string"?[{url,title:x.title.slice(0,120)}]:[]});
}
export async function browserbaseFetch(env,value,fetcher=fetch,signal=AbortSignal.timeout(12000)){
 const key=researchKey(env,"browserbase_fetch"),site=safeSite(value);
 if(!key||!site)throw Error("invalid_response");
 const target=new URL(site);target.search="";
 // Only public DNS names, no query strings, saved sessions or TLS bypass.
 if(!/^[a-z0-9.-]+\.[a-z]{2,}$/i.test(target.hostname))throw Error("invalid_response");
 const data=await browserbaseJSON(fetcher,"fetch",key,{url:target.href,format:"raw",proxies:false,allowRedirects:false,allowInsecureSsl:false,allowedDomains:[target.hostname]},signal);
 if(data?.statusCode!==200||data.encoding!=="utf-8"||!/^text\/(?:html|plain)(?:;|$)/i.test(data.contentType??"")||typeof data.content!=="string"||data.content.length<30)throw Error("invalid_response");
 return data.content.slice(0,80000);
}
// Public basic Reader only, no authenticated tokens, paid features, cookies or query-string secrets.
export async function jinaReaderPage(env,value,fetcher=fetch,signal=AbortSignal.timeout(12000)){
 const url=safeSite(value);
 if(!researchKey(env,"jina")||!url)throw Error("invalid_response");
 const target=new URL(url);target.search="";
 const r=await fetcher("https://r.jina.ai/"+target.href,{method:"GET",redirect:"error",signal,headers:{Accept:"text/plain","X-Return-Format":"markdown"}});
 if(!r.ok){await r.body?.cancel();throw Error("Provider unavailable: "+r.status)}
 if(!r.body||!/text\/(?:plain|markdown)/i.test(r.headers.get("content-type")??"")){await r.body?.cancel();throw Error("invalid_response")}
 const reader=r.body.getReader(),decoder=new TextDecoder();let raw="",size=0;
 try{while(size<48000){const {done,value}=await reader.read();if(done)break;const chunk=value.subarray(0,48000-size);size+=chunk.length;raw+=decoder.decode(chunk,{stream:true})}raw+=decoder.decode()}
 finally{await reader.cancel().catch(()=>{})}
 const marker="Markdown Content:",at=raw.indexOf(marker);
 const body=(at>=0?raw.slice(at+marker.length):raw).replace(/\s+/g," ").trim().slice(0,12000);
 if(body.length<30||/^warning:|^error:/i.test(body))throw Error("invalid_response");
 return body;
}
// A standard one-page scrape only: no crawl, enhanced proxy, screenshots, LLM extraction or other add-ons.
export async function firecrawlPage(env,value,fetcher=fetch,signal=AbortSignal.timeout(12000)){
 const key=researchKey(env,"firecrawl"),url=safeSite(value);
 if(!key||!url)throw Error("invalid_response");
 const data=await json(fetcher,"https://api.firecrawl.dev/v2/scrape",key,{url,formats:["markdown"],onlyMainContent:true,proxy:"basic"},signal);
 const body=data?.data?.markdown;
 if(data?.success!==true||typeof body!=="string"||!body.trim())throw Error("invalid_response");
 return body.replace(/\s+/g," ").trim().slice(0,12000);
}
// Read only public, openly licensed reference articles; never forward URL query strings, credentials or arbitrary hosts.
export function lyrenthTarget(value){
 const site=safeSite(value);if(!site)return null;const u=new URL(site);u.search="";
 if(u.hostname==="example.com"&&u.pathname==="/")return u.href;
 if(["en.wikipedia.org","it.wikipedia.org"].includes(u.hostname)&&/^\/wiki\/[^/]+$/.test(u.pathname)){try{if(!decodeURIComponent(u.pathname).includes(":"))return u.href}catch{return null}}
 if(u.hostname==="developer.mozilla.org"&&/^\/(?:en-US|it)\/docs\/[A-Za-z0-9_/-]+$/.test(u.pathname))return u.href;
 return null;
}
async function lyrenthJSON(fetcher,url,key,signal,body){
 const r=await fetcher("https://api.lyrenth.com"+url,{method:body?"POST":"GET",redirect:"error",signal,headers:{Authorization:"Bearer "+key,Accept:"application/json",...(body?{"Content-Type":"application/json"}:{})},...(body?{body:JSON.stringify(body)}:{})});
 if(r.status!==200){await r.body?.cancel();throw Error("Provider unavailable: "+r.status)}
 if(!r.body||!/application\/json/i.test(r.headers.get("content-type")??"")){await r.body?.cancel();throw Error("invalid_response")}
 const reader=r.body.getReader(),decoder=new TextDecoder();let raw="",bytes=0;
 try{for(;;){const {done,value}=await reader.read();if(done)break;bytes+=value.length;if(bytes>512000)throw Error("invalid_response");raw+=decoder.decode(value,{stream:true})}raw+=decoder.decode()}
 finally{await reader.cancel().catch(()=>{})}
 try{return JSON.parse(raw)}catch{throw Error("invalid_response")}
}
export async function lyrenthPage(env,value,fetcher=fetch,signal=AbortSignal.timeout(18000),clock=Date.now){
 let target;try{target=lyrenthTarget(value)}catch{throw Error("invalid_response")}
 const key=researchKey(env,"lyrenth");
 if(!key||!key.startsWith("aiwk_")||!target)throw Error("invalid_response");
 // Read the account-wide, current paid/free status and balance BEFORE every single cached read.
 const q=await lyrenthJSON(fetcher,"/v1/quota",key,signal),now=clock();
 const valid=n=>Number.isSafeInteger(n)&&n>=0;
 if(q?.tier!=="free"||q.unlimited!==false||q.limit!==2000||!valid(q.used)||!valid(q.remaining)||q.used+q.remaining!==2000||q.used>=1900||q.remaining<=100||
    !Number.isFinite(Date.parse(q.period_start))||!Number.isFinite(Date.parse(q.resets_at))||Date.parse(q.period_start)>now||Date.parse(q.resets_at)<=now||
    Date.parse(q.resets_at)-Date.parse(q.period_start)>32*86400000)throw Error("lyrenth_free_quota_unavailable");
 const data=await lyrenthJSON(fetcher,"/v1/aidocument",key,signal,{url:target,freshness_policy:"cache_first",max_tokens:2000});
 const markdown=data?.content?.markdown;
 if(typeof markdown!=="string"||markdown.trim().length<30)throw Error("invalid_response");
 return markdown.replace(/\s+/g," ").trim().slice(0,12000);
}
// Community models are tested ONLY with a fixed, public arithmetic question, never with agent or customer data.
// Before every test, re-read the zero-price catalog (not the generic model list). No paid fallback.
export async function pollinationsDiagnostic(env,fetcher=fetch,signal=AbortSignal.timeout(20000)){
 const key=researchKey(env,"pollinations"),model=researchServices.pollinations.model;
 if(!key)throw Error("invalid_response");
 const r=await fetcher("https://gen.pollinations.ai/models?free=true",{redirect:"error",signal});
 if(!r.ok){await r.body?.cancel();throw Error("Provider unavailable: "+r.status)}
 const list=await r.json(),entry=Array.isArray(list)?list.find(e=>e?.name===model):null;
 if(!entry||entry.paid_only!==false||entry.required_safety?.length||!entry.supported_endpoints?.includes("/v1/chat/completions")||!entry.pricing||Object.values(entry.pricing).some(x=>typeof x==="number"&&x!==0))throw Error("invalid_response");
 const out=await json(fetcher,"https://gen.pollinations.ai/v1/chat/completions",key,{model,messages:[{role:"user",content:'Calcola 19 + 23. Rispondi con il solo oggetto JSON con chiave answer e valore numerico.'}],max_tokens:128,stream:false},signal);
 const answer=out?.choices?.[0]?.message?.content;
 if(typeof answer!=="string"||!answer.trim())throw Error("invalid_response");
 return answer;
}
// Only diagnostic calls get a synthetic success response; normal search returns the actual sources.
export function researchDiagnosticProviders(env,fetcher=fetch){
 return researchNames.filter(n=>!!researchKey(env,n)).map(name=>({
   id:name+":"+researchServices[name].model,
   async complete({signal}){
    if(name==="pollinations")return pollinationsDiagnostic(env,fetcher,signal);
    if(name==="browserbase_search"){const results=await browserbaseSearch(env,"Wikipedia public encyclopedia",fetcher,signal);if(!results.length)throw Error("invalid_response")}
    if(name==="browserbase_fetch"){const body=await browserbaseFetch(env,"https://example.com/",fetcher,signal);if(!/example domain/i.test(body))throw Error("invalid_response")}
    if(name==="tavily"){const results=await tavilySearch(env,"Wikipedia public encyclopedia",fetcher,signal);if(!results.length)throw Error("invalid_response")}
    if(name==="jina"){const body=await jinaReaderPage(env,"https://example.com/",fetcher,signal);if(!/example domain/i.test(body))throw Error("invalid_response")}
    if(name==="lyrenth"){const body=await lyrenthPage(env,"https://example.com/",fetcher,signal);if(!/example domain/i.test(body))throw Error("invalid_response")}
    if(name==="firecrawl"){const body=await firecrawlPage(env,"https://example.com/",fetcher,signal);if(body.length<30)throw Error("invalid_response")}
    return '{"answer":42}';
   }
 }));
}
