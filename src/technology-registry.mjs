// Public discovery only; servers are untrusted metadata until independently reviewed.
const mcpBase="https://registry.modelcontextprotocol.io/v0.1/servers";
export async function discoverTools(hour,fetcher=fetch){
 const terms=["search","research","github","data","reasoning","agents"];
 const term=terms[Math.abs(hour)%terms.length];
 const url=mcpBase+"?limit=5&search="+encodeURIComponent(term);
 try{
  const r=await fetcher(url,{headers:{Accept:"application/json"},redirect:"manual",signal:AbortSignal.timeout(7000)});
  if(!r.ok)throw Error("HTTP "+r.status);
  const reader=r.body.getReader(), chunks=[];let size=0;
  for(;;){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>200000){await reader.cancel();throw Error("Response too large")}chunks.push(value)}
  const data=new Uint8Array(size);let offset=0;for(const c of chunks){data.set(c,offset);offset+=c.length}
  const parsed=JSON.parse(new TextDecoder().decode(data));
  if(!Array.isArray(parsed.servers))throw Error("Invalid registry response");
  const servers=parsed.servers.slice(0,5).flatMap(x=>{
   const s=x?.server,meta=x?._meta?.["io.modelcontextprotocol.registry/official"];
   if(!s||typeof s.name!=="string"||meta?.status!=="active")return [];
   return [{name:s.name.slice(0,180),description:String(s.description??"").slice(0,220),remote:!!s.remotes?.length,costVerified:false,executionAllowed:false}];
  });
  return {name:"MCP Registry",status:"discovered",term,source:url,servers,executionAllowed:false};
 }catch(e){return {name:"MCP Registry",status:"unavailable",term,error:String(e.message??e).slice(0,120),executionAllowed:false}}
}
// Exact two-qubit statevector simulation: H on q0, then CX(q0,q1).
// This is an experimental local diagnostic, not remote quantum computing.
export function quantumDiagnostic(){
 const state=[1,0,0,0],h=Math.SQRT1_2;
 for (let i=0;i<4;i+=2){const a=state[i],b=state[i+1];state[i]=(a+b)*h;state[i+1]=(a-b)*h;}
 [state[1],state[3]]=[state[3],state[1]];
 const probabilities=state.map(x=>Number((x*x).toFixed(12)));
 return {name:"Quantum lab",status:probabilities[0]===.5&&probabilities[3]===.5?"simulated":"test_failed",method:"local classical statevector",probabilities,labels:["00","01","10","11"],qasm:"OPENQASM 2.0;\ninclude \"qelib1.inc\";\nqreg q[2]; creg c[2];\nh q[0]; cx q[0],q[1];\nmeasure q -> c;",hardwareUsed:false,performanceAdvantage:false};
}
export const technologyRoadmap=[
 {name:"A2A",status:"protocol_discovery_only",source:"https://github.com/a2aproject/A2A"},
 {name:"LangGraph",status:"open_source_requires_compatible_host",source:"https://docs.langchain.com/oss/python/langgraph/overview"},
 {name:"IBM Quantum Open Plan",status:"account_and_quota_required",source:"https://quantum.cloud.ibm.com/docs/en/ibm-quantum-platform/plans-overview"},
 {name:"Qiskit Aer",status:"open_source_simulator_requires_python_host",source:"https://qiskit.github.io/qiskit-aer/"},
 {name:"ANU QRNG",status:"randomness_only_optional_key"}
];
