import {createCollective} from "./collective.mjs";
import {createDistributedBus} from "./distributed-bus.mjs";
import {compareLearning} from "./meta-learning.mjs";
export async function createCollectiveRuntime(db,agents){
 const memory=await createCollective(db),bus=await createDistributedBus(db,agents),allowed=new Set(agents);
 return {async share(entry,recipients){
 if(!allowed.has(entry.agent)||!Array.isArray(recipients)||recipients.some(a=>!allowed.has(a)))throw Error("Unknown agent");
 await memory.contribute(entry);
 return Promise.all([...new Set(recipients)].filter(a=>a!==entry.agent).map(async to=>({to,...await bus.publish({from:entry.agent,to,topic:entry.topic,experienceId:entry.id})})));
 },receive:agent=>bus.receive(agent),acknowledge:(agent,message)=>bus.acknowledge(agent,message),recall:topic=>memory.recall(topic),compareLearning};
}
