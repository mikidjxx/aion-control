// AI Horde: volunteers run the models, so a queue decides the wait and whoever runs the model can read the text.
// It only gets public text. The anonymous key works; a free registered one (HORDE_API_KEY) waits less.
const base="https://oai.aihorde.net/v1";
// Models come and go. Role-play and unfiltered versions, and the smallest ones, do not follow a format well.
const unfit=/uncensored|heretic|abliterat|ablit|\bRP|lumimaid|stheno|magnum|meromero|lunaris|nova|betta|nocturne|debug|bizkit|(?<![\d.])(?:0\.\d+|1(?:\.\d+)?|2)B\b/i;
const wanted=[/qwen(?:4|3\.\d)-(?:35b|flash)/i,/gemma-4-(?:26b|31b)/i,/apertus|devstral|mistral/i,/gemma-4|qwen3\.\d-\d+b|llama-3/i];
export function pickHordeModel(ids){
 const good=ids.filter(id=>typeof id==="string"&&!unfit.test(id));
 for(const re of wanted){const id=good.find(x=>re.test(x));if(id)return id;}
 return good[0]??null;
}
export function hordeProvider({key,fetchImpl=fetch}={}){
 let used=false;
 return {id:"ai_horde:volunteers",enabled:true,zeroCostVerified:true,capabilities:["analysis"],async complete({role,input,signal,maxTokens,measure}){
  if(used)throw Error("Provider unavailable");
  used=true;
  const list=await fetchImpl(base+"/models",{redirect:"manual",signal});
  if(!list.ok)throw Error("Provider unavailable: "+list.status);
  const model=pickHordeModel(((await list.json()).data??[]).map(x=>x?.id));
  if(!model)throw Error("empty_response");
  const r=await fetchImpl(base+"/chat/completions",{method:"POST",redirect:"manual",signal,headers:{Authorization:"Bearer "+(key||"0000000000"),"Content-Type":"application/json"},
   body:JSON.stringify({model,max_tokens:Math.min(maxTokens||512,768),temperature:0.3,messages:[{role:"system",content:"Advisory text only. Role: "+role},{role:"user",content:input}]})});
  if(!r.ok)throw Error("Provider unavailable: "+r.status);
  const data=await r.json();measure?.(data.usage);
  const output=String(data.choices?.[0]?.message?.content??"").replace(/^[\s\S]*<\/think>/,"").trim();
  if(!output)throw Error("empty_response");
  return output;
 }};
}
