// Bounded in-process message exchange; no remote actions or arbitrary code.
export function createBus(agents){
 const allowed=new Set(agents),queues=new Map([...allowed].map(a=>[a,[]]));
 return {publish({from,to,topic,experienceId}){
 if(!allowed.has(from)||!allowed.has(to)||typeof topic!=="string"||typeof experienceId!=="string"||topic.length>128||experienceId.length>128)throw Error("Invalid message");
 const q=queues.get(to);if(q.length>=100)return {status:"queue_full"};
 q.push({from,to,topic,experienceId});return {status:"queued"};
 },receive(agent){if(!allowed.has(agent))throw Error("Unknown agent");return queues.get(agent).shift()??null;}};
}
