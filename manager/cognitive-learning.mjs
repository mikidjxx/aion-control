// Contextual strategy selection from host-reviewed outcomes, not model training.
export async function createLearning(db){
 await db.prepare("CREATE TABLE IF NOT EXISTS skill_outcomes (id TEXT PRIMARY KEY, agent TEXT NOT NULL, skill TEXT NOT NULL, strategy TEXT NOT NULL, success INTEGER NOT NULL, created INTEGER NOT NULL)").run();
 return {async observe(e,{hostVerified=false}={}){
 if(!hostVerified)throw Error("Reviewed outcome required");
 for(const k of ["id","agent","skill","strategy"])if(typeof e[k]!=="string"||!e[k].trim()||e[k].length>128)throw Error("Invalid outcome");
 if(typeof e.success!=="boolean")throw Error("Invalid success");
 await db.prepare("INSERT OR IGNORE INTO skill_outcomes VALUES (?,?,?,?,?,?)").bind(e.id,e.agent,e.skill,e.strategy,Number(e.success),Date.now()).run();
 },async choose(agent,skill,strategies){
 if(!Array.isArray(strategies)||!strategies.length||strategies.length>20||strategies.some(s=>typeof s!=="string"||s.length>128))throw Error("Invalid strategies");
 const r=await db.prepare("SELECT agent,strategy,COUNT(*) n,SUM(success) wins FROM skill_outcomes WHERE skill=? GROUP BY agent,strategy").bind(skill).all();
 return rankStrategies(agent,strategies,r.results);
 }};
}
export function rankStrategies(agent,strategies,rows){
 return [...new Set(strategies)].map(strategy=>{
 const own=rows.filter(r=>r.agent===agent&&r.strategy===strategy);
 const peers=rows.filter(r=>r.agent!==agent&&r.strategy===strategy);
 const n=own.reduce((a,r)=>a+Number(r.n),0),wins=own.reduce((a,r)=>a+Number(r.wins),0);
 const pn=peers.reduce((a,r)=>a+Number(r.n),0),pw=peers.reduce((a,r)=>a+Number(r.wins),0);
 const prior=(pw+1)/(pn+2);
 return {strategy,samples:n,peerSamples:pn,score:(wins+2*prior)/(n+2)+0.25/Math.sqrt(n+1)};
 }).sort((a,b)=>b.score-a.score||a.strategy.localeCompare(b.strategy));
}
