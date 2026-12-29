// The task Master chose for the agents. Stored in D1, read at the start of every cycle.
// A focus only changes what is searched and checked: it never authorizes spending or a submission.
export const FOCUSES=Object.freeze({
 pools:{label:"Pool crypto gratuite",queries:null},
 paid_work:{label:"Lavori pagati",queries:{
  "Crypto Work":["bounty USDC documentation","paid bounty AI agents welcome","bounty translation USDC"],
  "Node & Network":["bounty monitoring script USDC","paid bounty infrastructure documentation"],
  "Dust & Rewards":["bounty research report USDC","paid bounty data collection"],
  "Test & Earn":["paid software testing bounty","bounty QA testing","paid bug reproduction bounty"],
  "Survey Agent":["AI agent paid evaluation tasks","automated factual evaluation bounty"]}},
 all:{label:"Tutti i compiti",queries:null},
 // Everything stops except the dashboard and the record of received payments, until Master chooses a task again.
 paused:{label:"Pausa",queries:null}
});
// Master switched the free-pool search off on 25 December 2026. Code and register stay: "true" starts it again.
export const poolsOn=env=>env?.AION_POOL_SEARCH!=="false";
// What the chosen task really covers: without the pool search only the other work is left.
export const activeFocus=(focus,env)=>poolsOn(env)||!["pools","all"].includes(focus)?focus:"paid_work";
// The search for paid jobs is off too, since nobody completes them any more. Code and register stay: "true" starts it again.
export const workOn=env=>env?.AION_WORK_SEARCH!=="false";
// The work the day plan may set goals for. With both searches off there is none, and only past days are closed.
export const plannedFocus=(focus,env)=>{const f=activeFocus(focus,env);return workOn(env)?f:f==="all"?"pools":f==="paid_work"?"none":f};
// Until somebody chooses, the agents keep working as before.
export const DEFAULT_FOCUS="all";
export const FOCUS_SCHEMA=`CREATE TABLE IF NOT EXISTS agent_focus(
 id INTEGER PRIMARY KEY CHECK(id=1),focus TEXT NOT NULL,updated_at TEXT NOT NULL)`;
export async function focusState(db){
 try{
  const row=await db.prepare("SELECT focus,updated_at FROM agent_focus WHERE id=1").first();
  if(Object.hasOwn(FOCUSES,row?.focus))return {focus:row.focus,updatedAt:row.updated_at};
 }catch{} // Before the first choice the table does not exist.
 return {focus:DEFAULT_FOCUS,updatedAt:null};
}
export const readFocus=async db=>(await focusState(db)).focus;
export async function saveFocus(db,focus,now=Date.now()){
 if(typeof focus!=="string"||!Object.hasOwn(FOCUSES,focus))throw Error("Invalid focus");
 const at=new Date(now).toISOString();
 await db.prepare(FOCUS_SCHEMA).run();
 await db.prepare("INSERT INTO agent_focus(id,focus,updated_at) VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET focus=excluded.focus,updated_at=excluded.updated_at").bind(focus,at).run();
 return {focus,updatedAt:at};
}

