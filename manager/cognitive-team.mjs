import {createCognitiveBus} from "./cognitive-bus.mjs";
import {profiles,selectTeam,curriculum} from "./cognitive-genome.mjs";
export async function createCognitiveTeam({db,nexus}){
 const bus=await createCognitiveBus({db,nexus});
 return {async plan(group){const p=await profiles(db);return {team:selectTeam(p,group),curriculum:curriculum(p).filter(x=>x.agent.startsWith(group+":"))};},
 async run(group,{strategies,publicDataReviewed=false}={}){
 if(!publicDataReviewed)return {status:"needs_review"};
 const team=selectTeam(await profiles(db),group,{limit:2}),results=[];
 for(const role of team){const result=await bus.advise(role.id,{strategies,publicDataReviewed:true});results.push({role:role.id,result});if(result.status==="queued")break;}
 return {status:"advisory_round",results,externalExecutionAuthorized:false};
 },observe:bus.observe,share:bus.share,receive:bus.receive,acknowledge:bus.acknowledge};
}
