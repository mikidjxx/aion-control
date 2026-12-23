import {createCollective} from "./collective.mjs";
import {createBus} from "./neural-bus.mjs";
import {compareLearning} from "./meta-learning.mjs";
export async function createCollectiveRuntime(db,agents){
 const memory=await createCollective(db),bus=createBus(agents),allowed=new Set(agents);
 return {async share(entry,recipients){
 if(!allowed.has(entry.agent)||!Array.isArray(recipients)||recipients.some(a=>!allowed.has(a)))throw Error("Unknown agent");
 await memory.contribute(entry);
 return [...new Set(recipients)].filter(a=>a!==entry.agent).map(to=>({to,...bus.publish({from:entry.agent,to,topic:entry.topic,experienceId:entry.id})}));
 },receive:agent=>bus.receive(agent),recall:topic=>memory.recall(topic),compareLearning};
}
