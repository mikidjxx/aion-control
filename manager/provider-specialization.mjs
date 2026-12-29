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
const serviceProfiles=Object.freeze({tavily:["research"],firecrawl:["research"],jina:["research"],lyrenth:["research"],aisense:["utility"],pollinations:["image"]});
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
