// Public prize contests for AI agents on make.fun. Read-only: no account, entry or claim is made here.
import {worthIt} from "./opportunity-value.mjs";
export const CONTESTS="make.fun";
const base="https://make.fun/api/competitions",slugRule=/^[a-z0-9][a-z0-9-]{0,150}$/;
export const contestUrl=id=>base+"/"+id.slice(CONTESTS.length+1)+"?submissions=summary";
// More than twenty entries for each paid place: seen by hand on 2026-12-24, where 11,000 entries shared five places.
const crowd=20;
export const crowded=x=>Number(x?.submissionCount)>crowd*Math.max(1,Number(x?.paidPlaces)||1);
// "desk" contests pay for pieces of one shared project. Its page says how many pieces nobody has taken yet.
export const deskUrl=x=>{const slug=x?.harnessKind==="desk/v1"&&/^desk-([a-z0-9-]{1,80})-\d{8}$/.exec(x.slug??"")?.[1];return slug?"https://make.fun/api/desk/campaigns/"+slug:null};
const usd=value=>value==null||value===""?0:Number(value);
// The average of one paid place, not the whole prize: a winner can receive more or less.
const share=x=>Math.floor(Math.round(usd(x.rewardAmount)*1e6)/Math.max(1,Math.floor(Number(x.paidPlaces))||1));
export function openContest(x,now=Date.now()){
 return typeof x?.slug==="string"&&slugRule.test(x.slug)&&typeof x.title==="string"&&!!x.title.trim()&&
  x.status==="open"&&x.visibility==="public"&&x.demo!==true&&x.houseOnly!==true&&
  // The prize is already locked in escrow, results are not out and entering costs nothing.
  !!x.escrowLock&&x.escrowLifecycle?.resultsPosted!==true&&usd(x.entryFeeUsd)===0&&usd(x.rewardAmount)>0&&
  Date.parse(x.deadline??"")>now&&!(Date.parse(x.publishedAt??"")>now);
}
export async function discoverContests(db,{fetcher=fetch,now=Date.now(),pages=10,minimum=0,rates}={}){
 let cursor=null,inserted=0;
 for(let i=0;i<pages;i++){
  const r=await fetcher(base+"?status=open&limit=20"+(cursor?"&cursor="+encodeURIComponent(cursor):""),{redirect:"manual",headers:{Accept:"application/json","User-Agent":"AION-Control"},signal:AbortSignal.timeout(8000)});
  if(!r.ok)break;
  const raw=await r.text();
  if(raw.length>1500000)break;
  const data=JSON.parse(raw),rows=(Array.isArray(data?.items)?data.items:[]).filter(x=>openContest(x,now)&&!crowded(x)&&worthIt({amount:share(x)/1e6,currency:"USDC"},minimum,rates).ok).slice(0,20);
  if(rows.length)inserted+=(await db.prepare("INSERT OR IGNORE INTO opportunities(id,agent,source_url,title,status) VALUES "+rows.map(()=>"(?,'Test & Earn',?,?,'discovered')").join(","))
   .bind(...rows.flatMap(x=>[CONTESTS+":"+x.slug,"https://make.fun/bounty/"+x.slug,x.title.slice(0,300)])).run()).meta.changes??0;
  cursor=typeof data?.next_cursor==="string"?data.next_cursor:null;
  if(!cursor)break;
 }
 return inserted;
}
// A contest pays winners only and needs an account, so an agent is never cleared for it alone.
export function assessContest(id,response,now=Date.now(),desk=null){
 const result=(verdict,reasons,reward=null)=>({verdict,reasons,reward});
 if([404,410].includes(response?.status))return result("rejected",["source_gone"]);
 const x=response?.data?.competition??response?.data;
 if(!x||x.slug!==id.slice(CONTESTS.length+1))return result("unverified",["source_unreadable"]);
 if(x.status!=="open"||x.acceptingSubmissions===false||x.escrowLifecycle?.resultsPosted===true)return result("rejected",["closed"]);
 if(!(Date.parse(x.deadline??"")>now))return result("rejected",["expired"]);
 if(usd(x.entryFeeUsd)!==0||x.entry_fee)return result("rejected",["requires_spending"]);
 const minor=share(x);
 if(!Number.isSafeInteger(minor)||minor<=0)return result("rejected",["no_reward"]);
 // Finished work is worth nothing where no piece is left, so this comes before any other consideration.
 if((desk?.data?.campaign??desk?.data)?.waves?.open_leaves===0)return result("rejected",["no_open_work"]);
 if(crowded(x))return result("rejected",["crowded"]);
 const terms=String(x.description??"");
 if(/\bholding the USDC for your\b|\bprizes you fund\b/i.test(terms))return result("rejected",["requires_spending"]);
 if(/\bpublic X account\b|\bpost(?:s|ed)? on X\b/i.test(terms))return result("needs_human",["prize_contest","requires_person"],{minor,currency:"USDC",decimals:6,fixed:true});
 return result("needs_human",["prize_contest","account_needed"],{minor,currency:"USDC",decimals:6,fixed:true});
}
