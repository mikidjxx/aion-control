import {RELEASE_SCHEMA} from "./studio-release.mjs";

// All studio lanes use the same durable queue. A successful render is not a
// delivered video; only a complete upload (or an explicit release decision) ends work.
// Historic rows without a production report are left alone, except presentations.
export async function productionFocus(db,{initialize=false}={}){
 if(initialize)await db.prepare(RELEASE_SCHEMA[0]).run();
 try{return await db.prepare(`WITH unfinished AS (
  SELECT e.id episode,e.title,e.stage,e.next_at,e.error,e.created_at,
   json_extract(e.body,'$.storia') story,COALESCE(json_extract(e.body,'$.presentazione'),0) presentation,
   r.state release_state,r.updated_at release_updated
  FROM studio_episodes e LEFT JOIN studio_releases r ON r.episode=e.id
  WHERE e.stage NOT IN ('ready','stopped') OR
   (e.stage='ready' AND (json_type(e.body,'$.montato') IS NOT NULL OR json_extract(e.body,'$.presentazione')=1 OR r.state='loading')
    AND NOT (COALESCE(r.state IN ('published','rejected'),0) OR COALESCE(r.stored=1 AND r.state<>'loading',0)))
 ), candidates AS (
  SELECT u.*,COALESCE(s.created_at,u.created_at) begun,CASE WHEN u.presentation=1 THEN 0 ELSE 1 END priority
  FROM unfinished u LEFT JOIN studio_stories s ON s.id=u.story
  UNION ALL
  SELECT NULL,s.idea,CASE WHEN s.stage='plan' THEN 'plan' ELSE 'between_episodes' END,s.next_at,s.error,s.created_at,
   s.id,0,NULL,NULL,s.created_at,CASE WHEN s.stage='active' THEN 1 ELSE 2 END
  FROM studio_stories s WHERE (s.stage='plan' OR (s.stage='active' AND s.made<s.total))
   AND NOT EXISTS(SELECT 1 FROM unfinished u WHERE u.story=s.id)
 ) SELECT episode,title,stage,next_at,error,story,presentation,release_state,release_updated,
 (SELECT busy_until FROM studio_state WHERE id=1) busy_until
 FROM candidates ORDER BY priority,begun,episode IS NULL,episode,story LIMIT 1`).first()}
 catch(e){if(/no such table: (studio_episodes|studio_stories|studio_releases)/i.test(String(e?.message)))return null;throw e}
}

// Reuse an existing minute invocation for a due step of the same project.
// Media and delivery stay on their lanes; no model is called before its retry time.
// Creative retries use the first available minute, while one minute stays dedicated to media.
const creative=new Set(["plan","between_episodes","idea","script","board","sound","edit","meta"]);
const studioWork=new Set([...creative,"draw","move"]);
export function studioTurn(project,minute,now,accelerate=true){
 const legacyHorde=project?.stage==="draw"&&/^horde_403.*Timeout/i.test(project.error??"");
 if(!project||!studioWork.has(project.stage)||!Number.isFinite(project.next_at)||(!legacyHorde&&project.next_at>now)||project.busy_until>now)return false;
 return minute%5===2||accelerate&&minute%5!==1&&minute%5!==4&&(creative.has(project.stage)||project.stage==="draw"||minute%5===0&&project.stage==="move");
}

// An unfinished creative stage may re-enter the scheduler on the next minute.
// Provider reservations, backoffs and the independent review remain authoritative.
export const creativeRetryAt=now=>(Math.floor(now/60000)+1)*60000;

// Only already-started shorts may use spare creative turns while the primary
// project waits. Delivery focus and the primary queue remain unchanged.
// Preserve fresh deliveries. Only a stalled upload may lend a creative turn.
const deliveryBusy=(p,now)=>p?.stage==="ready"&&!(p.release_state==="loading"&&Number.isFinite(p.release_updated)&&now-p.release_updated>=15*60000);
export function spareCreativeEpisode(episodes,stories,primary,now,trained=()=>true){
 if(!primary||deliveryBusy(primary,now)||!["draw","move","render","ready","idea","script","board","sound","edit","meta"].includes(primary.stage))return null;
 const active=episodes.filter(e=>!["ready","stopped"].includes(e.stage));
 const shorts=stories.filter(s=>s.kind==="short"&&active.some(e=>e.body?.storia===s.id)).sort((a,b)=>a.id-b.id).slice(0,2);
 const allowed=new Set(shorts.map(s=>s.id));
 return active.filter(e=>e.id!==primary.episode&&allowed.has(e.body?.storia)&&["idea","script","board","sound","edit","meta"].includes(e.stage)&&e.next_at<=now&&trained(e)).sort((a,b)=>a.id-b.id)[0]??null;
}

// The coordinator can wake an already-started short while a primary phase rests.
// Read only the first two active short stories; studioTick still owns the durable lease
// and revalidates the selected episode and its prerequisites before doing any work.
export async function spareCreativeDue(db,primary,now){
 if(!primary||deliveryBusy(primary,now)||!["draw","move","render","ready","idea","script","board","sound","edit","meta"].includes(primary.stage)||primary.busy_until>now)return false;
 try{return !!await db.prepare(`WITH shorts AS (
 SELECT s.id FROM studio_stories s WHERE s.kind='short' AND s.stage='active'
 AND EXISTS(SELECT 1 FROM studio_episodes e WHERE json_extract(e.body,'$.storia')=s.id AND e.stage NOT IN ('ready','stopped'))
 ORDER BY s.id LIMIT 2
 ) SELECT 1 FROM studio_episodes e JOIN shorts s ON json_extract(e.body,'$.storia')=s.id
 WHERE e.id<>? AND e.stage IN ('idea','script','board','sound','edit','meta') AND e.next_at<=? LIMIT 1`).bind(primary.episode??-1,now).first()}catch{return false}
}


// One production minute: drawing has priority over the workshop. An outstanding
// Modal callback owns only its lane, never the independent generators.
export async function productionMediaTurn(project,due,{studio,clip,modal}){
 if(due&&project.stage==="draw"&&(await studio()).did!=="nothing")return true;
 if(["move","render","ready"].includes(project.stage)&&(await clip()).did!=="nothing")return true;
 if(["draw","render","ready"].includes(project.stage)||!due){
  const step=await modal();
  if(step.did!=="nothing"||step.why==="running"&&["render","ready"].includes(project.stage))return true;
 }
 return false;
}
