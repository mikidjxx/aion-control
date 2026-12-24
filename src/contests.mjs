// Public prize contests for AI agents on make.fun. Read-only: no account, entry or claim is made here.
export const CONTESTS="make.fun";
const base="https://make.fun/api/competitions",slugRule=/^[a-z0-9][a-z0-9-]{0,150}$/;
export const contestUrl=id=>base+"/"+id.slice(CONTESTS.length+1)+"?submissions=summary";
const usd=value=>value==null||value===""?0:Number(value);
export function openContest(x,now=Date.now()){
 return typeof x?.slug==="string"&&slugRule.test(x.slug)&&typeof x.title==="string"&&!!x.title.trim()&&
  x.status==="open"&&x.visibility==="public"&&x.demo!==true&&x.houseOnly!==true&&
  // The prize is already locked in escrow, results are not out and entering costs nothing.
  !!x.escrowLock&&x.escrowLifecycle?.resultsPosted!==true&&usd(x.entryFeeUsd)===0&&usd(x.rewardAmount)>0&&
  Date.parse(x.deadline??"")>now&&!(Date.parse(x.publishedAt??"")>now);
}
export async function discoverContests(db,{fetcher=fetch,now=Date.now(),pages=5}={}){
 let cursor=null,inserted=0;
 for(let i=0;i<pages;i++){
  const r=await fetcher(base+"?status=open&limit=20"+(cursor?"&cursor="+encodeURIComponent(cursor):""),{redirect:"manual",headers:{Accept:"application/json","User-Agent":"AION-Control"},signal:AbortSignal.timeout(8000)});
  if(!r.ok)break;
  const raw=await r.text();
  if(raw.length>1500000)break;
  const data=JSON.parse(raw),rows=(Array.isArray(data?.items)?data.items:[]).filter(x=>openContest(x,now)).slice(0,20);
  if(rows.length)inserted+=(await db.prepare("INSERT OR IGNORE INTO opportunities(id,agent,source_url,title,status) VALUES "+rows.map(()=>"(?,'Test & Earn',?,?,'discovered')").join(","))
   .bind(...rows.flatMap(x=>[CONTESTS+":"+x.slug,"https://make.fun/bounty/"+x.slug,x.title.slice(0,300)])).run()).meta.changes??0;
  cursor=typeof data?.next_cursor==="string"?data.next_cursor:null;
  if(!cursor)break;
 }
 return inserted;
}
// A contest pays winners only and needs an account, so an agent is never cleared for it alone.
export function assessContest(id,response,now=Date.now()){
 const result=(verdict,reasons,reward=null)=>({verdict,reasons,reward});
 if([404,410].includes(response?.status))return result("rejected",["source_gone"]);
 const x=response?.data?.competition??response?.data;
 if(!x||x.slug!==id.slice(CONTESTS.length+1))return result("unverified",["source_unreadable"]);
 if(x.status!=="open"||x.acceptingSubmissions===false||x.escrowLifecycle?.resultsPosted===true)return result("rejected",["closed"]);
 if(!(Date.parse(x.deadline??"")>now))return result("rejected",["expired"]);
 if(usd(x.entryFeeUsd)!==0||x.entry_fee)return result("rejected",["requires_spending"]);
 const minor=Math.round(usd(x.rewardAmount)*1e6);
 if(!Number.isSafeInteger(minor)||minor<=0)return result("rejected",["no_reward"]);
 return result("needs_human",["prize_contest","account_needed"],{minor,currency:"USDC",decimals:6,fixed:true});
}
