import {identity,identities} from "./identity.mjs";
import {initializeKnowledge,addAssertion,related} from "./knowledge.mjs";
import {createTreasury} from "./treasury.mjs";
import {compareLearning} from "./meta-learning.mjs";
import {proposal} from "./evolution.mjs";
export async function createServices(db){
 await initializeKnowledge(db);
 const treasury=await createTreasury(db);
 return {identity,identities,knowledge:{add:async a=>{if(!identity(a.agent))throw Error("Unknown agent");return addAssertion(db,a);},related:s=>related(db,s)},treasury,benchmark:compareLearning,evolution:proposal,async status(){return {registeredRoles:identities().length,treasury:await treasury.summary(),benchmark:"requires reviewed fixtures",evolution:"review required"};}};
}
