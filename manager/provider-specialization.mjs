// Initial affinities, not claims of measured capability or permission to call a provider.
// Every caller still applies its existing admission, quota, backoff and independence guards.
// A model's own measured performance for the requested role takes precedence over these priors.
const textProfiles=Object.freeze({
 groq:["reasoning","quality","synthesis"],openrouter:["reasoning","script","quality"],requesty:["reasoning","quality","synthesis","edit"],
 sealion:["script","research","board","sound"],zai:["script","reasoning","synthesis","publication"],inferaft:["script","reasoning","board"],
 kitani:["board","script","edit","sound"],clod:["board","script","synthesis"],dlnew:["board","quality","reasoning"],inferall:["board","edit","quality"],
 kilo:["quality","reasoning","synthesis"],freeaicom:["quality","research","script","publication"],blockrun:["quality","reasoning","synthesis"],
 cloudflare:["reasoning","quality","board"],"cloudflare-oss":["quality","reasoning"],"sealion-second":["quality","research"],
 ai_horde:["script","board"],freeai:["board","script"],modelscope:["board","script"],freeagent:["reasoning","synthesis"],
 talos:["research","quality"],gonka:["reasoning","script"],aether:["reasoning","synthesis"],ovhcloud:["script","research","synthesis"],
 gemini:["reasoning","board","research"],cerebras:["reasoning","quality"],sambanova:["reasoning","synthesis"],huggingface:["script","board"],
 together:["reasoning","script"],deepinfra:["reasoning","script"],fireworks:["reasoning","script"],mistral:["script","research"],
 ollama:["general"],llamacpp:["general"],vllm:["general"],lmstudio:["general"],localai:["general"],sglang:["general"]
});
const serviceProfiles=Object.freeze({tavily:["research"],firecrawl:["research"],jina:["research"],lyrenth:["research"],aisense:["utility"],pollinations:["image"],browserbase_search:["research"],browserbase_fetch:["research"]});
// Tools are not language models. Explicit operation assignments prevent sending text generation
// to a renderer, or allocating browser/compute time to a role that only needs a public web search.
export const toolProfessions=Object.freeze({
 browserbase:{roles:["ricercatore","analista","controllore"],operations:["web_search","raw_page_fetch","browser_qa"],routes:["browserbase_search","browserbase_fetch"]},
 browserbase_search:{roles:["ricercatore","analista"],operations:["web_search"]},
 browserbase_fetch:{roles:["ricercatore","analista"],operations:["raw_page_fetch"]},
 browserless:{roles:["ricercatore","controllore"],operations:["browser_qa","public_page_inspection"]},
 daytona:{roles:["sviluppatore","controllore"],operations:["sandbox_execute","sandbox_test"]},
 e2b:{roles:["sviluppatore","controllore"],operations:["sandbox_execute","sandbox_test"]},
 cohere:{roles:["ricercatore","analista"],operations:["embedding","rerank"]},
 youtube:{roles:["pubblicatore","analista"],operations:["public_metadata","channel_metrics"]},
 shotstack:{roles:["montatore"],operations:["video_render"]},
 shotstack_sandbox:{roles:["montatore","controllore"],operations:["render_test"]},
 tripo:{roles:["disegnatore","animatore"],operations:["original_3d_asset"]}
});
export function toolAssignment(name){
 const p=Object.hasOwn(toolProfessions,name)?toolProfessions[name]:null;
 return p?{roles:[...p.roles],operations:[...p.operations],routes:[...(p.routes??[])]}:null;
}
export const taskLabels=Object.freeze({
 reasoning:"Ragionamento",quality:"Controllo qualità",script:"Sceneggiatura",board:"Storyboard",research:"Ricerca e analisi",
 synthesis:"Sintesi",sound:"Pianificazione audio",edit:"Pianificazione montaggio",publication:"Testi pubblicazione",
 image:"Immagini",utility:"Strumenti",general:"Generalista"
});
export function providerSpecialization(name){
 const roles=Object.hasOwn(textProfiles,name)?textProfiles[name]:Object.hasOwn(serviceProfiles,name)?serviceProfiles[name]:["general"];
 return {primary:roles[0],secondary:roles.slice(1),basis:"initial_preference"};
}
const studioRoles={ricercatore:"research",sceneggiatore:"script",disegnatore:"board",voce:"sound",montatore:"edit",pubblicatore:"publication",controllore:"quality",analista:"reasoning"};
export const studioSpecialty=role=>studioRoles[role]??"general";
export const teamSpecialty=(role,task="reasoning")=>role==="critic"?"quality":role==="reader"?"research":role==="combiner"?"synthesis":task;
// Only a small starting preference; after six actual evaluations it disappears. No sorting into
// hard groups, no additional attempts, no change to the authoritative quota ceilings.
export function specializationWeight(name,task,{samples=0,remainingFraction=1,dailyCap=null,dailyUnlimited=false,routine=false}={}){
 const {primary,secondary}=providerSpecialization(name);
 const n=Number.isFinite(samples)?Math.max(0,samples):0;
 const prior=1+(primary===task?0.18:secondary.includes(task)?0.08:0)*Math.max(0,1-n/6);
 const left=Number.isFinite(remainingFraction)?Math.max(0,Math.min(1,remainingFraction)):1;
 // Reserve scarce finite capacity for real production and difficult checks, but retain fallback.
 const pressure=routine&&!dailyUnlimited?Math.max(0.55,(left<.25?.65+.35*left/.25:1)*(Number.isFinite(dailyCap)&&dailyCap>0&&dailyCap<=10?.8:1)):1;
 return prior*pressure;
}

// A textual storyboard is planning, not image generation. Capability checks
// are deliberately independent of affinity and observed quality.
const roleCapabilities=Object.freeze({
 ricercatore:"analysis",sceneggiatore:"planning",disegnatore:"planning",
 voce:"planning",montatore:"planning",pubblicatore:"planning",
 controllore:"review",analista:"analysis"
});
export function studioCanPerform(provider,role){
 const capability=roleCapabilities[role];
 return !!capability&&Array.isArray(provider?.capabilities)&&provider.capabilities.includes(capability);
}
// A cautious prior for untested trades. The three most recent independent
// evaluations have extra weight; an HTTP 200 alone is not a passed task.
export function studioPerformance(marks=[],start=6){
 const valid=Array.isArray(marks)?marks.filter(n=>Number.isFinite(n)&&n>=0&&n<=10).slice(-12):[];
 const latest=valid.slice(-3),average=valid.length?valid.reduce((a,b)=>a+b,0)/valid.length:null;
 const recent=latest.length?latest.reduce((a,b)=>a+b,0)/latest.length:null;
 const passes=latest.filter(n=>n>=7).length;
 const quality=(2*start+valid.reduce((a,b)=>a+b,0)+2*latest.reduce((a,b)=>a+b,0))/(2+valid.length+2*latest.length);
 // Recent failures matter even for an historically excellent engine. This
 // never makes a compatible eligible route impossible as a fallback.
 const factor=latest.length?(passes+1)/(latest.length+1):1;
 return {samples:valid.length,average,recent,passes,recentCount:latest.length,score:quality*(.4+.6*factor)};
}
export function studioRankScore(row,role,marks=[],start=6,{training=false}={}){
 const performance=studioPerformance(marks,start);
 const ok=Math.max(0,Number(row.ok)||0),failed=Math.max(0,Number(row.failed)||0);
 const left=Math.max(0,Math.min(1,(Number(row.remaining)||0)/Math.max(1,Number(row.cap)||1)));
 return performance.score*(ok+2)/(ok+failed+3)*(.5+.5*left)*
  specializationWeight(row.provider,studioSpecialty(role),{samples:performance.samples,remainingFraction:left,dailyCap:row.cap,dailyUnlimited:row.daily_unlimited,routine:training});
}
