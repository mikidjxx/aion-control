export const agents=Object.freeze(["crypto-work","node-network","dust-rewards","test-earn","survey"]);
export function coordinate(items,{max=50}={}){
 const seen=new Set(), accepted=[], rejected=[];
 for(const item of items){
  let url;
  try{url=new URL(item.source_url);if(url.protocol!=="https:")throw Error();url.hash="";}catch{rejected.push({reason:"invalid source"});continue}
  if(!agents.includes(item.agent)||item.automationAllowed!==true||item.upfrontCost!==0||item.ownershipConfirmed===false){rejected.push({source:url.href,reason:"eligibility not established"});continue}
  if(item.agent==="dust-rewards"&&item.ownershipConfirmed!==true){rejected.push({source:url.href,reason:"ownership not established"});continue}
  const key=url.href+"|"+String(item.taskId??"");
  if(seen.has(key))continue;seen.add(key);
  accepted.push({agent:item.agent,source_url:url.href,title:String(item.title??"Untitled"),status:"discovered",taskId:String(item.taskId??"")});
 }
 return {queue:accepted.slice(0,Math.max(0,Math.min(500,max))),rejected,overflow:Math.max(0,accepted.length-Math.max(0,Math.min(500,max)))};
}
