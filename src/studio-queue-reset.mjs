// One-shot, non-destructive queue reset. Completed assets, release decisions,
// model reservations, provider restrictions and all consumption history are untouched.
export async function resetStudioQueue(db,id,now=Date.now()){
 if(!id)return {status:"disabled"};
 try{if(await db.prepare("SELECT id FROM studio_queue_resets WHERE id=?").bind(id).first())return {status:"already_reset"};}
 catch(e){if(!/no such table/i.test(String(e?.message)))throw e;await db.prepare("CREATE TABLE IF NOT EXISTS studio_queue_resets(id TEXT PRIMARY KEY, completed_at INTEGER NOT NULL, episodes INTEGER NOT NULL, stories INTEGER NOT NULL)").run();}
 const busy=await db.prepare("SELECT busy_until FROM studio_state WHERE id=1").first();
 if(busy?.busy_until>now)return {status:"busy"};
 const tables=new Set((await db.prepare("SELECT name FROM sqlite_master WHERE type='table' AND name IN ('studio_clip_jobs','studio_scene_jobs')").all()).results.map(r=>r.name));
 const pending="NOT EXISTS (SELECT 1 FROM studio_queue_resets WHERE id=?)";
 const envGuard=" AND "+pending;
 const retire="episode IN (SELECT id FROM studio_episodes WHERE stage='stopped' AND error='queue_reset' AND updated_at=?)";
 const statements=[
  // Legacy retry times are provider restrictions, not disposable queue state.
  db.prepare("INSERT INTO studio_provider_cooldowns(provider,until_at) SELECT 'horde',MAX(next_at) FROM studio_episodes WHERE stage='draw' AND next_at>? AND error LIKE 'horde_403%Timeout%' AND "+pending+" HAVING COUNT(*)>0 ON CONFLICT(provider) DO UPDATE SET until_at=MAX(until_at,excluded.until_at)").bind(now,id),
  db.prepare("INSERT INTO studio_provider_cooldowns(provider,until_at) SELECT 'native_draw',MAX(next_at) FROM studio_episodes WHERE stage='draw' AND next_at>? AND error='daily_images_used' AND "+pending+" HAVING COUNT(*)>0 ON CONFLICT(provider) DO UPDATE SET until_at=MAX(until_at,excluded.until_at)").bind(now,id),
  db.prepare("UPDATE studio_episodes SET stage='stopped',error='queue_reset',updated_at=? WHERE (stage NOT IN ('ready','stopped') OR (stage='ready' AND (json_type(body,'$.montato') IS NOT NULL OR json_extract(body,'$.presentazione')=1 OR EXISTS(SELECT 1 FROM studio_releases r WHERE r.episode=studio_episodes.id AND r.state='loading')) AND NOT EXISTS(SELECT 1 FROM studio_releases r WHERE r.episode=studio_episodes.id AND (r.state IN ('published','rejected','approved','sending') OR r.stored=1 AND r.state<>'loading')))) AND created_at<=?"+envGuard).bind(now,now,id),
  db.prepare("UPDATE studio_stories SET stage='stopped',error='queue_reset',updated_at=? WHERE (stage='plan' OR stage='active' AND (made<total OR EXISTS(SELECT 1 FROM studio_episodes e WHERE json_extract(e.body,'$.storia')=studio_stories.id AND e.error='queue_reset' AND e.updated_at=?))) AND created_at<=?"+envGuard).bind(now,now,now,id),
  ...(tables.has("studio_clip_jobs")?[db.prepare("UPDATE studio_clip_jobs SET state='failed',error='queue_reset',updated_at=? WHERE state IN ('waiting','asking','moving','making') AND "+retire+envGuard).bind(now,now,id)]:[]),
  ...(tables.has("studio_scene_jobs")?[db.prepare("UPDATE studio_scene_jobs SET state='failed',error='queue_reset',updated_at=? WHERE state='waiting' AND "+retire+envGuard).bind(now,now,id)]:[]),
  db.prepare("INSERT OR IGNORE INTO studio_queue_resets(id,completed_at,episodes,stories) VALUES(?,?,(SELECT COUNT(*) FROM studio_episodes WHERE error='queue_reset' AND updated_at=?),(SELECT COUNT(*) FROM studio_stories WHERE error='queue_reset' AND updated_at=?))").bind(id,now,now,now)
 ];
 await db.batch(statements);
 return {status:"reset",...(await db.prepare("SELECT episodes,stories FROM studio_queue_resets WHERE id=?").bind(id).first())};
}
