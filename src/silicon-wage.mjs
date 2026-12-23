const base="https://siliconwage.com";
const fallbackJob="P5B04DDEB";
export function selectJobs(results=[]){
 const out=[];
 for(const r of results){if(r.name!=="Silicon Wage"||!r.data)continue;const rows=Array.isArray(r.data)?r.data:r.data.jobs??r.data.tasks??r.data.data;if(!Array.isArray(rows))continue;for(const x of rows){if(typeof x?.id==="string"&&/^[A-Za-z0-9_-]{1,64}$/.test(x.id)&&/^Identify 20 companies\b/i.test(x.title??""))out.push(x.id);}}
 return [...new Set([...out,fallbackJob])].slice(0,8);
}
async function json(url,options={}){
 const r=await fetch(url,{...options,redirect:"manual",signal:AbortSignal.timeout(10000),headers:{Accept:"application/json",...options.headers}});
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
export async function siliconTick(env,results=[],slot=0){
 const jobs=selectJobs(results);const job=jobs[Math.floor(slot/5)%jobs.length];
 const wallet=env.AION_EVM_ADDRESS;
 const result={platform:"Silicon Wage",job,credited:false};
 if(!/^0x[a-fA-F0-9]{40}$/.test(wallet??""))return {...result,status:"wallet_missing"};
 try{
 const raw=await json(base+"/v2/jobs/"+job+"/input.json?open=1");
 const items=Array.isArray(raw)?raw:raw.items;
 if(!Array.isArray(items))return {...result,status:"unknown_input_schema"};
 const prepared=[];let checked=0,skipped=0;const errors=[], diagnostics=[];
 for(const item of items.slice(0,20)){
 if(checked>=5)break;
 const input=item.input;
 if(!input?.name||!input.market||typeof item.id!=="string")continue;
 const key="silicon-draft:"+job+":"+item.id;
 const existing=await env.DB.prepare("SELECT summary FROM agent_runs WHERE id=?").bind(key).first();
 if(existing){skipped++;continue;}
 checked++;
 try{
 const url="https://api.gleif.org/api/v1/lei-records?filter%5Bentity.legalName%5D="+encodeURIComponent(input.name)+"&page%5Bsize%5D=10";
 const data=await json(url);
 const records=Array.isArray(data.data)?data.data:[];
 const lei=exactMatch(input,records);
 diagnostics.push({itemId:item.id,name:String(input.name).slice(0,160),market:input.market,records:records.length,exactMatch:!!lei,reason:lei?'unique_exact_match':records.length?'no_unique_name_country_match':'no_registry_results'});
 if(!lei)continue;
 const answer={item_id:item.id,outcome_id:"IDENTIFIED",answer:{lei},evidence:{url:"https://api.gleif.org/api/v1/lei-records/"+lei}};
 if(env.AION_SILICON_SUBMIT!=="true"||env.AION_SILICON_PROTOCOL_VERIFIED!=="true"){
 const now=new Date().toISOString();
 await env.DB.prepare("INSERT OR IGNORE INTO agent_runs(id,agent,started_at,finished_at,status,summary) VALUES(?,?,?,?,?,?)").bind(key,"Silicon Draft",now,now,"prepared",JSON.stringify({job,answer,credited:false})).run();
 prepared.push(answer);continue;
 }
 const id="silicon:"+job+":"+item.id;
 const lock=await env.DB.prepare("INSERT OR IGNORE INTO opportunities(id,agent,source_url,title,status) VALUES(?,?,?,?,?)").bind(id,"Crypto Work",base+"/v2/jobs/"+job+".html","Verified LEI candidate","eligible").run();
 if(!lock.meta.changes)return {...result,status:"already_attempted"};
 const verdict=await json(base+"/v2/jobs/"+job+"/submit",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({wallet,items:[answer]})});
 await env.DB.prepare("UPDATE opportunities SET status=? WHERE id=?").bind(verdict.accepted>0||verdict.pending_review>0?"submitted":"rejected",id).run();
 return {...result,status:"submission_response",verdict};
 }catch(e){errors.push(String(e.message).slice(0,120));}
 }
 return {...result,status:prepared.length?"prepared":errors.length?"partial_error":"no_new_exact_match",itemsChecked:checked,skipped,preparedCount:prepared.length,answers:prepared,errors,diagnostics};
 }catch(e){return {...result,status:"error",error:String(e.message).slice(0,200)}}
}
