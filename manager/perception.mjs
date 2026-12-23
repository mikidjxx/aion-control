// Shared perception interface. Only trusted, configured local inference adapters.
export function createPerception({vision,audio}={}){
 async function analyze(kind,{bytes,mime,authorized=false}){
 if(!authorized)return {status:"needs_authorization"};
 const allowed=kind==="vision"?["image/jpeg","image/png","image/webp"]:["audio/wav","audio/flac","audio/mpeg"];
 if(!(bytes instanceof Uint8Array)||!bytes.length||bytes.length>20*1024*1024||!allowed.includes(mime))throw Error("Unsupported media");
 const adapter=kind==="vision"?vision:audio;
 if(!adapter||adapter.local!==true||adapter.approved!==true||typeof adapter.analyze!=="function")return {status:"unavailable"};
 const result=await adapter.analyze({bytes,mime,task:kind==="vision"?"objects_scene_text":"speech_and_sound_events"});
 return {status:"unverified_analysis",kind,result};
 }
 return {vision:input=>analyze("vision",input),audio:input=>analyze("audio",input)};
}
