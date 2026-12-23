import {initWorkMemory,readWorkMemory,pickWork,claimWork,finishWork} from "./work-memory.mjs";
const base="https://siliconwage.com";
const fallbackJob="P5B04DDEB";
// Prefer the documented larger identification jobs; avoid permanent fallback when a valid feed reports no work.
export function selectJobs(results=[]){
 const found=new Map();let received=false;
 for(const r of results){
  if(r.name!=="Silicon Wage"||!r.data)continue;
  const rows=Array.isArray(r.data)?r.data:r.data.jobs??r.data.tasks??r.data.data;
  if(!Array.isArray(rows))continue;received=true;
  for(const x of rows){
   if(typeof x?.id!=="string"||!/^[A-Za-z0-9_-]{1,64}$/.test(x.id))continue;
   if(/^(closed|completed|expired|cancelled|canceled|paused|filled)$/i.test(String(x.status??"")))continue;
   const title=String(x.title??"");
   if(!/^Identify (?:20|1[,. ]?000) companies\b/i.test(title))continue;
   found.set(x.id,{id:x.id,bulk:/^Identify 1[,. ]?000 companies\b/i.test(title)});
  }
 }
 if(!received)return [fallbackJob]; // Read-only probe; never submit on an unavailable market feed.
 return [...found.values()].sort((a,b)=>Number(b.bulk)-Number(a.bulk)).slice(0,8).map(x=>x.id);
}
export function chooseJob(jobs,slot){
 if(!jobs.length)return null;
 const cycle=Math.floor(slot/5);
 // Three cycles out of four on the top-ranked job; one rotates among alternatives.
 if(jobs.length===1||cycle%4!==3)return jobs[0];
 return jobs[1+Math.floor(cycle/4)%(jobs.length-1)];
}
export function executionReadiness(env){
 const missing=[];
 if(!/^0x[a-fA-F0-9]{40}$/.test(env.AION_EVM_ADDRESS??""))missing.push("payout_address_missing");
 if(env.AION_SILICON_SUBMIT!=="true")missing.push("submission_disabled");
 if(env.AION_SILICON_PROTOCOL_VERIFIED!=="true")missing.push("protocol_verification_flag_missing");
 return {enabled:missing.length===0,missing};
}
async function json(url,options={},fetcher=fetch){
 const r=await fetcher(url,{...options,redirect:"manual",signal:AbortSignal.timeout(10000),headers:{Accept:"application/json",...options.headers}});
 if(!r.ok)throw Error("HTTP "+r.status);
 const t=await r.text();if(t.length>2000000)throw Error("oversize");return JSON.parse(t);
}
const norm=s=>String(s??"").normalize("NFKC").toUpperCase().replace(/[^\p{L}\p{N}]+/gu," ").trim();
export function exactMatch(input,records){
 if(!input?.name||!input.market||norm(input.name).split(" ").length<2)return null;
 const matches=records.filter(r=>{
 const e=r.attributes?.entity;
 return /^[A-Z0-9]{20}$/.test(r.id)&&e?.legalAddress?.country===input.market&&e?.category!=="FUND"&&norm(e?.legalName?.name)===norm(input.name);
 });
 return matches.length===1?matches[0].id:null;
}
export async function siliconTick(env,results=[],slot=0,{fetcher=fetch,now=Date.now}={}){
 const jobs=selectJobs(results),job=chooseJob(jobs,slot),readiness=executionReadiness(env);
 const wallet=env.AION_EVM_ADDRESS;
 const listingConfirmed=results.some(r=>r.name==="Silicon Wage"&&Array.isArray(Array.isArray(r.data)?r.data:r.data?.jobs??r.data?.tasks??r.data?.data));
 const result={platform:"Silicon Wage",job,credited:false,executionReadiness:{...readiness,marketFeedConfirmed:listingConfirmed}};
 if(!job)return {...result,status:"no_matching_open_jobs"};
 if(!/^0x[a-fA-F0-9]{40}$/.test(wallet??""))return {...result,status:"wallet_missing"};
 try{
 await initWorkMemory(env.DB);
 const raw=await json(base+"/v2/jobs/"+job+"/input.json?open=1",{},fetcher);
 const items=Array.isArray(raw)?raw:raw.items;
 if(!Array.isArray(items))return {...result,status:"unknown_input_schema"};
 const prepared=[];let checked=0,matched=0;const errors=[], diagnostics=[];
 const memory=await readWorkMemory(env.DB,job), queue=pickWork(items,memory.history,memory.legacy,now());
 let skipped=queue.skipped;
 for(const item of queue.ready){
 if(checked>=5)break;
 const input=item.input,key="silicon-draft:"+job+":"+item.id;
 const attempt=await claimWork(env.DB,job,item.id,now());
 if(!attempt){skipped++;continue;}
 checked++;
 try{
 const url="https://api.gleif.org/api/v1/lei-records?filter%5Bentity.legalName%5D="+encodeURIComponent(input.name)+"&page%5Bsize%5D=10";
 const data=await json(url,{},fetcher);
 const records=Array.isArray(data.data)?data.data:[];
 const lei=exactMatch(input,records);
 diagnostics.push({itemId:item.id,name:String(input.name).slice(0,160),market:input.market,records:records.length,exactMatch:!!lei,reason:lei?'unique_exact_match':records.length?'no_unique_name_country_match':'no_registry_results'});
 if(!lei){await finishWork(env.DB,job,item.id,attempt,"no_match",now());continue;}
 matched++;
 const answer={item_id:item.id,outcome_id:"IDENTIFIED",answer:{lei},evidence:{url:"https://api.gleif.org/api/v1/lei-records/"+lei}};
 if(!readiness.enabled||!listingConfirmed){
 const stamp=new Date(now()).toISOString();
 await env.DB.prepare("INSERT OR IGNORE INTO agent_runs(id,agent,started_at,finished_at,status,summary) VALUES(?,?,?,?,?,?)") .bind(key,"Silicon Draft",stamp,stamp,"prepared",JSON.stringify({job,answer,credited:false})).run();
 await finishWork(env.DB,job,item.id,attempt,"prepared",now());
 prepared.push(answer);continue;
 }
 const id="silicon:"+job+":"+item.id;
 const lock=await env.DB.prepare("INSERT OR IGNORE INTO opportunities(id,agent,source_url,title,status) VALUES(?,?,?,?,?)").bind(id,"Crypto Work",base+"/v2/jobs/"+job+".html","Verified LEI candidate","eligible").run();
 if(!lock.meta.changes){await finishWork(env.DB,job,item.id,attempt,"submission_attempted",now());continue;}
 await finishWork(env.DB,job,item.id,attempt,"submission_attempted",now());
 const verdict=await json(base+"/v2/jobs/"+job+"/submit",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({wallet,items:[answer]})},fetcher);
 await env.DB.prepare("UPDATE opportunities SET status=? WHERE id=?").bind(verdict.accepted>0||verdict.pending_review>0?"submitted":"rejected",id).run();
 return {...result,status:"submission_response",verdict};
 }catch(e){errors.push(String(e.message).slice(0,120));await finishWork(env.DB,job,item.id,attempt,"error",now()).catch(()=>{});}
 }
 return {...result,status:prepared.length?"prepared":errors.length?"partial_error":"no_new_exact_match",itemsChecked:checked,exactMatches:matched,skipped,deferred:queue.deferred,considered:queue.considered,readyRemaining:Math.max(0,queue.ready.length-checked),preparedCount:prepared.length,answers:prepared,errors,diagnostics};
 }catch(e){return {...result,status:"error",error:String(e.message).slice(0,200)}}
}
