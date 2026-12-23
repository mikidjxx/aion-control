import {createServices} from "./production-services.mjs";
import {maintain} from "./guardian-maintenance.mjs";
import {boot} from "./os.mjs";
import {createCognitiveTeam} from "./cognitive-team.mjs";
import {createGuardianRuntime} from "./guardian-runtime.mjs";
import {createNexus} from "./nexus.mjs";
import {planSustainability} from "./energy-funding.mjs";
const groups=["crypto","dust","survey","test","node"];
export async function createProductionBridge({db,providers=[]}){
 const services=await createServices(db);
 const os=await boot({db,providers,maxCalls:20});
 const guardian=await createGuardianRuntime(db);
 const nexus=createNexus(providers,{maxCalls:20});
 const team=await createCognitiveTeam({db,nexus});
 await db.prepare("CREATE TABLE IF NOT EXISTS bridge_cycles (slot INTEGER PRIMARY KEY, category TEXT NOT NULL, status TEXT NOT NULL, created INTEGER NOT NULL)").run();
 return {services,runJob:job=>os.run(job),share:team.share,receive:team.receive,acknowledge:team.acknowledge,observe:team.observe,plan:team.plan,async tick({strategies=["review public documentation","compare authorized opportunities"],now=Date.now(),publicDataReviewed=false}={}){
 if(!publicDataReviewed)return {status:"needs_review"};
 const slot=Math.floor(now/300000),group=groups[slot%groups.length];
 await maintain(db);
 const claim=await db.prepare("INSERT OR IGNORE INTO bridge_cycles VALUES(?,?,?,?)").bind(slot,group,"running",Date.now()).run();
 if(claim.meta?.changes!==1)return {status:"duplicate_slot"};
 try{
 const result=await team.run(group,{strategies,publicDataReviewed:true});
 await db.prepare("UPDATE bridge_cycles SET status=? WHERE slot=? AND status='running'").bind(result.status,slot).run();
 return {slot,group,result};
 }catch(e){
 await db.prepare("UPDATE bridge_cycles SET status='failed' WHERE slot=? AND status='running'").bind(slot).run();
 await guardian.ingest({id:"bridge:"+slot,agent:group,kind:"provider_failure"},{hostVerified:true});
 return {status:"failed",slot};
 }
 },async status(){const r=await db.prepare("SELECT slot,category,status,created FROM bridge_cycles ORDER BY slot DESC LIMIT 20").all();return {cycles:r.results,incidents:await guardian.summary(),execution:await os.status(),services:await services.status(),configuredProviders:providers.length,mode:"advisory"};},sustainability:planSustainability};
}
