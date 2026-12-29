// Music made by Master in the console and offered to the studio. The oldest one waiting goes under the next episode; it counts
// as used only when that editing is accepted, and then its audio is deleted: the finished video holds it.
export const TRACK_SCHEMA=[
 "CREATE TABLE IF NOT EXISTS studio_tracks(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,bpm REAL,seconds REAL NOT NULL,parts INTEGER NOT NULL,state TEXT NOT NULL CHECK(state IN ('loading','waiting','used','refused')),episode INTEGER,created_at INTEGER NOT NULL)",
 "CREATE TABLE IF NOT EXISTS studio_track_parts(track INTEGER NOT NULL,part INTEGER NOT NULL,data TEXT NOT NULL,PRIMARY KEY(track,part)) WITHOUT ROWID"];
export const MOST_WAITING=5,MOST_PARTS=8,PART=900000;
const ready=db=>db.batch(TRACK_SCHEMA.map(s=>db.prepare(s)));
const headers={"Cache-Control":"no-store"},reply=(body,status=200)=>Response.json(body,{status,headers});
export const listTracks=async db=>(await db.prepare("SELECT id,title,bpm,seconds,state,episode,created_at FROM studio_tracks WHERE state<>'loading' ORDER BY id DESC LIMIT 20").all()).results;
export const nextTrack=db=>db.prepare("SELECT id,title,seconds,parts FROM studio_tracks WHERE state='waiting' ORDER BY id LIMIT 1").first();
export const trackPart=async(db,track,part)=>(await db.prepare("SELECT data FROM studio_track_parts WHERE track=? AND part=?").bind(track,part).first())?.data??null;
export const closeTrack=(db,track,episode,played)=>[db.prepare("UPDATE studio_tracks SET state=?,episode=? WHERE id=? AND state='waiting'").bind(played?"used":"refused",played?episode:null,track),
 db.prepare("DELETE FROM studio_track_parts WHERE track=? AND track NOT IN (SELECT id FROM studio_tracks WHERE state IN ('loading','waiting'))").bind(track)];
export async function tracksRequest({env,request},now=Date.now()){
 if(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return reply({error:"Unauthorized"},401);
 const db=env.DB;
 if(request.method==="GET"){await ready(db);return reply({tracks:await listTracks(db)})}
 let x;try{const raw=await request.text();if(raw.length>PART+1000)return reply({error:"Too large"},413);x=JSON.parse(raw)}catch{}
 if(!x||typeof x!=="object")return reply({error:"Invalid request"},400);
 if(x.id===undefined){
  const title=String(x.title??"").replace(/\s+/g," ").trim().slice(0,60);
  if(!title||!(x.seconds>=10&&x.seconds<=180)||!Number.isInteger(x.parts)||x.parts<1||x.parts>MOST_PARTS||!(x.bpm==null||x.bpm>=30&&x.bpm<=300))return reply({error:"Invalid track"},400);
  await ready(db);
  // An upload cut short leaves pieces behind: after an hour they go.
  await db.batch([db.prepare("DELETE FROM studio_track_parts WHERE track IN (SELECT id FROM studio_tracks WHERE state='loading' AND created_at<?)").bind(now-3600000),db.prepare("DELETE FROM studio_tracks WHERE state='loading' AND created_at<?").bind(now-3600000)]);
  // The limit is in the insert itself, so two requests together cannot pass it.
  const row=await db.prepare("INSERT INTO studio_tracks(title,bpm,seconds,parts,state,created_at) SELECT ?,?,?,?,'loading',? WHERE (SELECT COUNT(*) FROM studio_tracks WHERE state IN ('loading','waiting'))<? RETURNING id").bind(title,x.bpm??null,x.seconds,x.parts,now,MOST_WAITING).first();
  return row?reply({id:row.id}):reply({error:"Too many tracks"},409);
 }
 if(!Number.isInteger(x.id))return reply({error:"Invalid request"},400);
 await ready(db);
 if(x.remove===true){
  await db.batch([db.prepare("DELETE FROM studio_track_parts WHERE track=?").bind(x.id),db.prepare("DELETE FROM studio_tracks WHERE id=? AND state<>'used'").bind(x.id)]);
  return reply({tracks:await listTracks(db)});
 }
 const row=await db.prepare("SELECT parts,state FROM studio_tracks WHERE id=?").bind(x.id).first();
 if(row?.state!=="loading")return reply({error:"Unknown track"},404);
 if(!Number.isInteger(x.part)||x.part<0||x.part>=row.parts||typeof x.data!=="string"||x.data.length>PART||!/^[A-Za-z0-9+/]+={0,2}$/.test(x.data))return reply({error:"Invalid part"},400);
 await db.batch([db.prepare("INSERT OR REPLACE INTO studio_track_parts VALUES(?,?,?)").bind(x.id,x.part,x.data),
  db.prepare("UPDATE studio_tracks SET state='waiting' WHERE id=? AND parts=(SELECT COUNT(*) FROM studio_track_parts WHERE track=?)").bind(x.id,x.id)]);
 return reply({ok:true});
}

