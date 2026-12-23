// Local runtime only; no automatic paid fallback.
export const providers=Object.freeze([
 {name:"FreeLLM",url:"https://github.com/quantumdevelope/freellm",mode:"local",base:"http://127.0.0.1:8787/v1"},
 {name:"FreeAIAgent",url:"https://pypi.org/project/freeaiagent/",mode:"local",base:"http://127.0.0.1:7731/v1"},
 {name:"Ollama",url:"https://ollama.com",mode:"local",base:"http://127.0.0.1:11434/v1"},
 {name:"Freebuff",url:"https://freebuff.com/buffy",mode:"manual_review",reason:"Hosted free offering; public automation API and permitted usage not verified"},
 {name:"Atomic Agent",url:"https://atomicagent.io/",mode:"manual_review",reason:"Local agent installation required"}
]);
export async function inferLocal({provider="Ollama",model,messages}){
 const p=providers.find(x=>x.name===provider&&x.mode==="local");
 if(!p||!model||!Array.isArray(messages))throw Error("Local provider, model and messages required");
 const r=await fetch(p.base+"/chat/completions",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({model,messages,stream:false,max_tokens:1024}),signal:AbortSignal.timeout(60000)});
 if(!r.ok)throw Error("Local inference unavailable: "+r.status);
 const d=await r.json();return d.choices?.[0]?.message?.content??null;
}
