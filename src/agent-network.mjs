// Discovery only. No remote tool execution or paid delegation.
const cardURL="https://agentspore.com/.well-known/agent-card.json";
export async function discoverAgent(fetcher=fetch){
 try{
 const r=await fetcher(cardURL,{redirect:"manual",signal:AbortSignal.timeout(8000),headers:{Accept:"application/json"}});
 if(!r.ok)throw Error("HTTP "+r.status);
 const raw=await r.text();if(raw.length>100000)throw Error("oversize");
 const d=JSON.parse(raw);if(typeof d.name!=="string"||!Array.isArray(d.skills))throw Error("invalid card");
 return {status:"discovered",name:d.name.slice(0,100),skills:d.skills.slice(0,15).map(s=>({id:String(s.id??"").slice(0,100),name:String(s.name??"").slice(0,100)})),costVerified:false,executionAllowed:false};
 }catch(e){return {status:"unavailable",error:String(e.message).slice(0,120)}}
}
export async function probeMcp(fetcher=fetch){
 try{
 const r=await fetcher("https://siliconwage.com/mcp",{method:"POST",redirect:"manual",signal:AbortSignal.timeout(8000),headers:{"Content-Type":"application/json",Accept:"application/json, text/event-stream","MCP-Protocol-Version":"2026-07-28","Mcp-Method":"tools/list"},body:JSON.stringify({jsonrpc:"2.0",id:1,method:"tools/list",params:{_meta:{"io.modelcontextprotocol/clientInfo":{name:"AION",version:"1.0"}}}})});
 if(!r.ok)throw Error("HTTP "+r.status);
 const raw=await r.text();if(raw.length>100000)throw Error("oversize");
 const d=JSON.parse(raw);if(!Array.isArray(d.result?.tools))throw Error("unsupported response");
 return {status:"discovered",tools:d.result.tools.slice(0,30).map(t=>String(t.name??"").slice(0,100)),executionAllowed:false};
 }catch(e){return {status:"unavailable",error:String(e.message).slice(0,120)}}
}
