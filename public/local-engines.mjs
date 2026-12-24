// Engines on the computer that shows the dashboard: Chrome's built-in model and programs that listen on localhost.
// The page takes one job at a time from AION and sends the answer back. AION never connects to this computer.
export const engines=Object.freeze({
 chrome:{name:"Chrome (Gemini Nano)"},
 ollama:{name:"Ollama",base:"http://127.0.0.1:11434"},
 lmstudio:{name:"LM Studio",base:"http://127.0.0.1:1234"},
 llamacpp:{name:"llama.cpp",base:"http://127.0.0.1:8080"}
});
const memory="aion.localEngines",pause={work:15000,idle:600000,failure:60000},maxFailures=5,answerMs=300000;
const english=[{type:"text",languages:["en"]}],chromeOptions={expectedInputs:english,expectedOutputs:english};
// Programs also list models that cannot answer, and Ollama can list models that run on its servers.
const usable=id=>typeof id==="string"&&/^[\w.:/@+ -]{1,120}$/.test(id)&&!/embed|rerank|whisper|cloud/i.test(id);
export function createLocalEngines({post,changed=()=>{},win=globalThis,wait=(ms,signal)=>new Promise(done=>{if(signal.aborted)return done();const t=setTimeout(done,ms);signal.addEventListener("abort",()=>{clearTimeout(t);done()},{once:true})})}){
 const state=Object.fromEntries(Object.keys(engines).map(id=>[id,{status:"unknown",models:[],model:null,on:false,doing:null,note:null,progress:null}]));
 const running=new Map();let queue=Promise.resolve();
 const saved=()=>{try{return JSON.parse(win.localStorage.getItem(memory))||{}}catch{return {}}};
 const save=()=>{try{win.localStorage.setItem(memory,JSON.stringify(Object.fromEntries(Object.entries(state).filter(([,s])=>s.on||s.model).map(([id,s])=>[id,{on:s.on,model:s.model}]))))}catch{}};
 const set=(id,x)=>{Object.assign(state[id],x);changed()};
 // Two engines on one computer share its memory and processor, so only one works at a time, across tabs too.
 const alone=work=>{
  const next=queue.then(()=>win.navigator?.locks?win.navigator.locks.request("aion-local-engines",work):work());
  queue=next.catch(()=>{});return next;
 };
 async function detectChrome(){
  if(!win.LanguageModel)return set("chrome",{status:"unsupported"});
  let a;try{a=await win.LanguageModel.availability(chromeOptions)}catch{a="unavailable"}
  set("chrome",{status:a,models:["gemini-nano"],model:"gemini-nano"});
 }
 async function detectServer(id){
  const url=engines[id].base+"/v1/models",preferred=state[id].model??saved()[id]?.model;
  // Chrome can ask for permission here, and the person needs time to answer.
  const options=()=>({cache:"no-store",redirect:"error",credentials:"omit",signal:AbortSignal.timeout(60000)});
  try{
   const r=await win.fetch(url,options());
   if(!r.ok)return set(id,{status:"refused",models:[]});
   const models=((await r.json()).data??[]).map(m=>m.id).filter(usable);
   set(id,{status:models.length?"available":"no_model",models,model:models.includes(preferred)?preferred:models[0]??null});
  }catch{
   // An answer that the page may not read means that the program is there but has not allowed this site.
   let there=false;try{await win.fetch(url,{...options(),mode:"no-cors",redirect:"follow"});there=true}catch{}
   set(id,{status:there?"not_allowed":"absent",models:[]});
  }
 }
 async function detect(){
  for(const id of Object.keys(engines))if(id!=="chrome"&&!state[id].on)state[id].status="checking";
  changed();
  await Promise.all(Object.keys(engines).filter(id=>!state[id].on).map(id=>id==="chrome"?detectChrome():detectServer(id)));
 }
 async function ask(id,job,signal){
  const limit=AbortSignal.any([signal,AbortSignal.timeout(answerMs)]);
  if(id==="chrome"){
   const session=await win.LanguageModel.create({...chromeOptions,signal:limit,initialPrompts:[{role:"system",content:job.system}]});
   try{return await session.prompt(job.input,{responseConstraint:job.schema,signal:limit})}finally{session.destroy()}
  }
  const body={model:state[id].model,stream:false,max_tokens:1200,temperature:0,messages:[{role:"system",content:job.system},{role:"user",content:job.input}],
   response_format:{type:"json_schema",json_schema:{name:"answer",strict:true,schema:job.schema}}};
  // Reading one page needs no long reasoning, which on a home computer takes minutes.
  if(id==="ollama")body.reasoning_effort="none";
  if(id==="llamacpp")body.chat_template_kwargs={enable_thinking:false};
  const r=await win.fetch(engines[id].base+"/v1/chat/completions",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body),cache:"no-store",redirect:"error",credentials:"omit",signal:limit});
  if(!r.ok)throw Error("HTTP "+r.status);
  return (await r.json()).choices?.[0]?.message?.content;
 }
 // Returns how long to rest before the next job.
 async function once(id,signal){
  if(signal.aborted)return 0;
  const {job,reason}=await post({action:"claim",engine:id,model:state[id].model});
  if(!job){set(id,{doing:null,note:reason});return pause.idle}
  set(id,{doing:job.kind,note:null});
  const started=Date.now();let text,error;
  try{text=await ask(id,job,signal)}catch(e){error=e?.name==="TimeoutError"?"timeout":"no_answer"}
  if(signal.aborted)return 0;
  const r=await post({action:"answer",id:job.id,engine:id,text,error,ms:Date.now()-started});
  set(id,{doing:null,note:null});
  // An answer that AION refuses counts as a failure too, or a broken model would go on forever.
  if(error||r.status==="failed")throw Error(error||r.error);
  return pause.work;
 }
 async function work(id,signal){
  let failures=0;
  while(!signal.aborted){
   let rest;
   try{rest=await alone(()=>once(id,signal));failures=0}
   catch(e){
    if(signal.aborted)break;
    if(e?.message==="401")return stop(id,"signed_out");
    if(++failures>=maxFailures)return stop(id,"too_many_failures");
    set(id,{doing:null,note:["timeout","invalid_response","unsupported_evidence"].includes(e?.message)?e.message:"no_answer"});rest=pause.failure;
   }
   await wait(rest,signal);
  }
 }
 async function start(id){
  if(!state[id]||state[id].on)return;
  const controller=new AbortController();running.set(id,controller);
  set(id,{on:true,note:null});
  if(id==="chrome"&&state.chrome.status!=="available"){
   // Chrome downloads the model once, and only after a click.
   try{
    const session=await win.LanguageModel.create({...chromeOptions,signal:controller.signal,monitor(m){m.addEventListener("downloadprogress",e=>set(id,{progress:e.loaded}))}});
    session.destroy();set(id,{status:"available",progress:null});
   }catch{if(!controller.signal.aborted)stop(id,"download_failed");return}
  }
  if(controller.signal.aborted)return;
  save();work(id,controller.signal);
 }
 function stop(id,note=null,forget=true){
  running.get(id)?.abort();running.delete(id);
  Object.assign(state[id],{on:false,doing:null,progress:null,note});if(forget)save();changed();
 }
 return {state,detect,start,stop,
  choose(id,model){if(state[id]?.models.includes(model)){set(id,{model});save()}},
  // After a new sign-in, engines that were working start again if they are still there.
  async resume(){
   const before=saved(),ids=Object.keys(engines).filter(id=>before[id]?.on);
   if(!ids.length)return detectChrome();
   await Promise.all(ids.map(id=>id==="chrome"?detectChrome():detectServer(id)));
   for(const id of ids)if(state[id].status==="available")start(id);
  },
  // Signing out stops the work and remembers what was on.
  close(){for(const id of [...running.keys()])stop(id,null,false)}};
}
