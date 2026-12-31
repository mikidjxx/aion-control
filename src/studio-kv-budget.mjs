// Separate budgets leave 200 MB of the included KV gigabyte unused by this Studio.
// Reservations count all clips, even if a Worker stopped after requesting generation.
export const CLIP_BYTES=12*1048576,CLIP_BUDGET=200000000,FILM_BUDGET=600000000,KV_MAX=25*1048576;
const SCHEMA="CREATE TABLE IF NOT EXISTS studio_clip_storage (key TEXT PRIMARY KEY,bytes INTEGER NOT NULL,expires_at INTEGER NOT NULL)";
const TTL=60*86400;
const missing=e=>/no such table/i.test(String(e?.message));
async function films(db){
 const out=[];
 try{out.push(...(await db.prepare("SELECT version,bytes FROM studio_releases WHERE stored=1").all()).results)}catch(e){if(!missing(e))throw e}
 // I video importati dal pannello vivono nello stesso KV con la stessa forma di chiave: contano nello stesso budget.
 try{out.push(...(await db.prepare("SELECT version,bytes FROM video_imports WHERE stored=1 AND version IS NOT NULL").all()).results)}catch(e){if(!missing(e))throw e}
 return out;
}
async function inventory(env,now){
 const db=env.DB;
 if(typeof env.VIDEO?.list!=="function")throw Error("video_inventory_unavailable");
 await db.prepare(SCHEMA).run();
 const [list,clips,releases]=await Promise.all([env.VIDEO.list({limit:1000}),db.prepare("SELECT key,bytes FROM studio_clip_storage WHERE expires_at>?").bind(now).all(),films(db)]);
 if(!list.list_complete||!Array.isArray(list.keys))throw Error("video_inventory_incomplete");
 const tracked=new Set(clips.results.map(c=>c.key)),versions=new Set(releases.map(x=>x.version));
 let unknownClips=0,unknownFilms=0;
 for(const {name} of list.keys){
  if(name.startsWith("clip:")){if(!tracked.has(name))unknownClips+=KV_MAX}
  else if(!/^video\/([0-9a-f]{32})\/\d+$/.test(name)||!versions.has(name.split("/")[1]))unknownFilms+=KV_MAX;
 }
 return {unknownClips,unknownFilms,clipBytes:clips.results.reduce((n,x)=>n+x.bytes,0),filmBytes:releases.reduce((n,x)=>n+x.bytes,0)};
}
export async function videoCapacity(env,now=Date.now()){
 try{const x=await inventory(env,now);return {...x,available:true,clipLimit:CLIP_BUDGET,filmLimit:FILM_BUDGET}}catch{return {available:false,clipLimit:CLIP_BUDGET,filmLimit:FILM_BUDGET}}
}
// Under pressure reclaim only tracked clips belonging to a fully published film. Never touch
// untracked keys, in-progress episodes, the final film, or clips awaiting approval.
// Keep the reservation until each KV deletion is acknowledged.
async function prunePublishedClips(env,now){
 const db=env.DB;
 if(typeof env.VIDEO?.delete!=="function"||(db.used?.queries??0)>37)return 0;
 let rows;
 try{rows=(await db.prepare(`SELECT s.key FROM studio_clip_storage s JOIN studio_releases r
 ON (s.key GLOB 'clip:'||r.episode||':s[0-9][0-9]' OR s.key GLOB 'clip:scene:'||r.episode||':s[0-9][0-9]')
 WHERE r.state='published' AND s.expires_at>? ORDER BY r.updated_at,s.key LIMIT 2`).bind(now).all()).results}catch(e){if(missing(e))return 0;throw e}
 let removed=0;
 for(const {key} of rows){
  try{await env.VIDEO.delete(key)}catch{continue}
  await db.prepare("DELETE FROM studio_clip_storage WHERE key=?").bind(key).run();removed++;
 }
 return removed;
}
export async function reserveClipStorage(env,key,now=Date.now()){
 let x=await videoCapacity(env,now);
 if(!x.available||x.filmBytes+x.unknownFilms>FILM_BUDGET)return false;
 if(x.clipBytes+x.unknownClips+CLIP_BYTES>CLIP_BUDGET&&await prunePublishedClips(env,now))x=await videoCapacity(env,now);
 if(!x.available||x.filmBytes+x.unknownFilms>FILM_BUDGET||x.clipBytes+x.unknownClips+CLIP_BYTES>CLIP_BUDGET)return false;
 const db=env.DB;
 const r=await db.prepare("INSERT INTO studio_clip_storage(key,bytes,expires_at) SELECT ?,?,? WHERE (SELECT COALESCE(SUM(bytes),0) FROM studio_clip_storage WHERE expires_at>?)+?<=? ON CONFLICT(key) DO UPDATE SET bytes=excluded.bytes,expires_at=excluded.expires_at WHERE studio_clip_storage.expires_at<=?").bind(key,CLIP_BYTES,now+(TTL+3600)*1000,now,CLIP_BYTES,CLIP_BUDGET-x.unknownClips,now).run();
 return r.meta?.changes===1;
}
export async function abandonClip(env,key){await env.DB.prepare("DELETE FROM studio_clip_storage WHERE key=?").bind(key).run()}
export async function storeClip(env,key,film){
 if(!film||!Number.isSafeInteger(film.byteLength)||film.byteLength<1||film.byteLength>CLIP_BYTES)throw Error("clip_too_large");
 // Keep a full reservation if KV or the final accounting write is ambiguous.
 await env.VIDEO.put(key,film,{expirationTtl:TTL});
 await env.DB.prepare("UPDATE studio_clip_storage SET bytes=? WHERE key=?").bind(film.byteLength,key).run();
}
