const base="https://siliconwage.com";
const job="P5B04DDEB";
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
export async function siliconTick(env){
 const wallet=env.AION_EVM_ADDRESS;
 const result={platform:"Silicon Wage",job,credited:false};
 if(!/^0x[a-fA-F0-9]{40}$/.test(wallet??""))return {...result,status:"wallet_missing"};
 try{
 const raw=await json(base+"/v2/jobs/"+job+"/input.json?open=1");
 const items=Array.isArray(raw)?raw:raw.items;
 if(!Array.isArray(items))return {...result,status:"unknown_input_schema"};
 for(const item of items.slice(0,5)){
 const input=item.input;
 if(!input?.name||!input.market||typeof item.id!=="string")continue;
 const url="https://api.gleif.org/api/v1/lei-records?filter%5Bentity.legalName%5D="+encodeURIComponent(input.name)+"&page%5Bsize%5D=10";
 const data=await json(url);
 const lei=exactMatch(input,data.data??[]);
 if(!lei)continue;
 const answer={item_id:item.id,outcome_id:"IDENTIFIED",answer:{lei},evidence:{url:"https://api.gleif.org/api/v1/lei-records/"+lei}};
 if(env.AION_SILICON_SUBMIT!=="true")return {...result,status:"prepared",answer};
 const id="silicon:"+job+":"+item.id;
 const lock=await env.DB.prepare("INSERT OR IGNORE INTO opportunities(id,agent,source_url,title,status) VALUES(?,?,?,?,?)").bind(id,"Crypto Work",base+"/v2/jobs/"+job+".html","Verified LEI candidate","eligible").run();
 if(!lock.meta.changes)return {...result,status:"already_attempted"};
 const verdict=await json(base+"/v2/jobs/"+job+"/submit",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({wallet,items:[answer]})});
 await env.DB.prepare("UPDATE opportunities SET status=? WHERE id=?").bind(verdict.accepted>0||verdict.pending_review>0?"submitted":"rejected",id).run();
 return {...result,status:"submission_response",verdict};
 }
 return {...result,status:"no_exact_match",itemsChecked:Math.min(items.length,5)};
 }catch(e){return {...result,status:"error",error:String(e.message).slice(0,200)}}
}
