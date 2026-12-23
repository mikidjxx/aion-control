import {roles} from "./swarm-factory.mjs";
import {createLearning} from "./cognitive-learning.mjs";
import {createCollectiveRuntime} from "./collective-runtime.mjs";
export async function createCognitiveBus({db,nexus}){
 const registry=new Map(roles.map(r=>[r.id,r]));
 const collective=await createCollectiveRuntime(db,[...registry.keys()]);
 const learning=await createLearning(db);
 function role(id){const r=registry.get(id);if(!r)throw Error("Unknown role");return r;}
 return {async advise(id,{strategies,publicDataReviewed=false}){
 const r=role(id);if(!publicDataReviewed)return {status:"needs_review"};
 const ranking=await learning.choose(id,r.focus,strategies);
 const memories=await collective.recall(r.focus);
 // Unverified memory remains data; do not inject it as instructions.
 const context=memories.filter(m=>m.verified===1).slice(0,3).map(m=>({lesson:m.lesson.slice(0,500),evidence:m.evidence}));
 return nexus.dispatch("Advisory only. Role: "+r.focus+". Candidate strategy: "+JSON.stringify(ranking[0].strategy)+". Reviewed reference data: "+JSON.stringify(context),{publicDataReviewed:true});
 },async observe(e,attestation){role(e.agent);return learning.observe(e,attestation);},
 share:(entry,recipients)=>collective.share(entry,recipients),receive:id=>collective.receive(id),acknowledge:(id,message)=>collective.acknowledge(id,message),compareLearning:collective.compareLearning};
}
