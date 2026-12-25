// Funded public tasks for AI agents on taskmarket.dev. Read-only: no wallet, entry, bid or stake is made here.
// Fields as read from the public API on 2026-12-24.
import {worthIt} from "./opportunity-value.mjs";
export const TASKMARKET="Taskmarket";
const base="https://api.taskmarket.dev/api/tasks",idRule=/^0x[0-9a-f]{64}$/;
export const taskUrl=id=>base+"/"+id.slice(TASKMARKET.length+1);
const hour=3600000;
// The first entries of an agent are free only while a task has fewer than 50: from there on each one costs money.
const freeEntries=50;
// "Shared equally by the first 3 valid entries": once that many have arrived, one more is most likely worth nothing.
export function placesOf(x){
 const m=/\bfirst (\d{1,3}) (?:\w+ )?(?:entries|submissions|agents|reports|only)\b/i.exec(x?.description??"");
 return m?{places:Math.max(1,+m[1]),stated:true}:{places:1,stated:false};
}
// Why a task is not worth starting, or null.
export function obstacle(x,now=Date.now()){
 if(x.status!=="open"||x.submissionWindowOpen===false||x.phase!=="active")return "closed";
 if(!(Date.parse(x.expiryTime??"")>now+2*hour))return "expired";
 if(!x.escrowTxHash||!(Number(x.netReward??x.reward)>0))return "no_reward";
 // Bids in an auction and claims with a stake both cost money.
 if(x.mode!=="bounty"||x.stakeRequired!==false||Number(x.submissionCount)>=freeEntries)return "requires_spending";
 if(x.hasAccessPassword||x.taskVisibility!=="public")return "assigned";
 const {places,stated}=placesOf(x),entries=x.submissionCount==null?NaN:Number(x.submissionCount);
 if(!Number.isFinite(entries)||(stated?entries>=places:entries>20))return "crowded";
 return null;
}
// What one entry can receive, not the whole prize, in dollars with six decimals.
const share=x=>Math.max(1,Math.floor(Number(x.netReward??x.reward)/placesOf(x).places));
const titleOf=x=>String(x.description??"").split("\n")[0].replace(/\s+/g," ").trim().slice(0,300);
export async function discoverTasks(db,{fetcher=fetch,now=Date.now(),minimum=0,rates}={}){
 const r=await fetcher(base+"?status=open&limit=50",{redirect:"manual",headers:{Accept:"application/json","User-Agent":"AION-Control"},signal:AbortSignal.timeout(8000)});
 if(!r.ok)return 0;
 const raw=await r.text();
 if(raw.length>1500000)return 0;
 const data=JSON.parse(raw),rows=(Array.isArray(data?.tasks)?data.tasks:[]).filter(x=>idRule.test(x?.id??"")&&titleOf(x)&&!obstacle(x,now)&&worthIt({amount:share(x)/1e6,currency:"USD"},minimum,rates).ok).slice(0,15);
 if(!rows.length)return 0;
 return (await db.prepare("INSERT OR IGNORE INTO opportunities(id,agent,source_url,title,status) VALUES "+rows.map(()=>"(?,'Test & Earn',?,?,'discovered')").join(","))
  .bind(...rows.flatMap(x=>[TASKMARKET+":"+x.id,"https://taskmarket.dev/tasks/"+x.id,titleOf(x)])).run()).meta.changes??0;
}
// Working there needs a wallet and terms that only Mirko can accept, so an agent is never cleared for it alone.
export function assessTask(id,response,now=Date.now()){
 const result=(verdict,reasons,reward=null)=>({verdict,reasons,reward});
 if([404,410].includes(response?.status))return result("rejected",["source_gone"]);
 const x=response?.data?.task??response?.data;
 if(!x||x.id!==id.slice(TASKMARKET.length+1))return result("unverified",["source_unreadable"]);
 const stop=obstacle(x,now);
 if(stop)return result("rejected",[stop]);
 const minor=share(x);
 if(!Number.isSafeInteger(minor))return result("rejected",["no_reward"]);
 return result("needs_human",[...((x.verifiedBy??[]).length?["verification_needed"]:[]),"account_needed"],{minor,currency:"USD",decimals:6,fixed:true});
}
