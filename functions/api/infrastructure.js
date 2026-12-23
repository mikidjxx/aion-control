// Read-only inventory. Never returns credentials or activates providers.
export async function onRequestGet({env,request}) {
 const headers={"Cache-Control":"no-store"};
 const reply=(body,status=200)=>Response.json(body,{status,headers});
 if(!env.AION_VIEW_TOKEN || request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN) return reply({error:"Unauthorized"},401);
 const db=env.AION_DB||env.DB;
 if(!db)return reply({error:"Database unavailable"},503);
 try{
 const day=new Date().toISOString().slice(0,10);
 const {results}=await db.prepare(`SELECT i.provider,i.infrastructure_type,i.enabled,i.status,i.zero_cost_verified,i.successful_calls,i.failed_calls,i.last_check_at,l.daily_limit,l.minute_limit,l.reviewed,q.used FROM ai_infrastructure i LEFT JOIN ai_provider_limits l ON l.provider=i.provider LEFT JOIN provider_quota q ON q.provider=i.provider AND q.day=? ORDER BY i.priority,i.provider`).bind(day).all();
 const providers=(results||[]).map(p=>({...p,remaining:p.reviewed===1&&p.daily_limit!=null&&p.used!=null?Math.max(0,p.daily_limit-p.used):null,eligible:p.enabled===1&&p.zero_cost_verified===1&&p.reviewed===1}));
 return reply({asOf:new Date().toISOString(),catalogued:providers.length,eligible:providers.filter(p=>p.eligible).length,providers,verification:"Eligibility is configuration evidence, not live inference verification."});
 }catch{return reply({error:"Infrastructure inventory unavailable"},503);}
}
