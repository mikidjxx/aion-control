export const STUDIO_PROJECT_REQUEST_SCHEMA="CREATE TABLE IF NOT EXISTS studio_project_requests(request_id TEXT PRIMARY KEY,story_id INTEGER NOT NULL UNIQUE,kind TEXT NOT NULL,idea TEXT NOT NULL,total INTEGER NOT NULL,created_at INTEGER NOT NULL,committed INTEGER NOT NULL DEFAULT 0)";

// D1 batch is atomic: allocate an unused ID, insert the Studio story and commit its request together.
export async function queueStudioRequest(db,{requestId,kind,idea:text,total},now){
  const [,,,r]=await db.batch([
   db.prepare("INSERT OR IGNORE INTO studio_project_requests(request_id,story_id,kind,idea,total,created_at) SELECT ?,MAX(COALESCE((SELECT seq FROM sqlite_sequence WHERE name='studio_stories'),0),COALESCE((SELECT MAX(id) FROM studio_stories),0))+1,?,?,?,? WHERE (SELECT COUNT(*) FROM studio_stories WHERE stage='plan' OR stage='active' AND made<total)<10").bind(requestId,kind,text,total,now),
   db.prepare("INSERT INTO studio_stories(id,kind,idea,total,created_at,updated_at) SELECT story_id,kind,idea,total,created_at,created_at FROM studio_project_requests WHERE request_id=? AND committed=0").bind(requestId),
   db.prepare("UPDATE studio_project_requests SET committed=1 WHERE request_id=? AND committed=0").bind(requestId),
   db.prepare("SELECT story_id,kind,idea,total FROM studio_project_requests WHERE request_id=? AND committed=1").bind(requestId)
  ]);
  const saved=r.results?.[0];
  if(!saved)throw Error("Too many ideas");
  if(saved.idea!==text||saved.kind!==kind||saved.total!==total)throw Error("Invalid idea");
  return saved.story_id;
}
