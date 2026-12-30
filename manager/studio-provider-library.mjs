// Stable capability inventory, not an assertion of live availability.
// All adapters retain their account, quota, compatibility and independent QA guards.
const group=(...ids)=>Object.freeze(ids);
const text=group("groq","openrouter","cloudflare","cloudflare-oss","clod","kitani","dlnew","inferall","freeai","freeaicom","inferaft","requesty","sealion","sealion-second","kilo","zai","blockrun","ovhcloud","ai_horde","talos","freeagent","gonka","aether","modelscope");
export const STUDIO_PROVIDER_LIBRARY=Object.freeze({
 text,
 image:group("Cloudflare","Hugging Face","AI Horde","PixelSter","Sogni","Free.ai"),
 vision:group("cloudflare","requesty","kilo","talos"),
 video:group("Agnes","Hugging Face","PixelSter","ModelScope"),
 speech:group("Svara"),
 research:group("tavily","firecrawl","jina","lyrenth","browserbase_search","browserbase_fetch"),
 transcription:group("Deepgram","AssemblyAI"),
 local:group("Camera 2.5D","Workshop")
});
export const STUDIO_STAGE_CAPABILITIES=Object.freeze({
 idea:group("text","research"),script:group("text"),board:group("text"),
 sound:group("text","speech"),edit:group("text","local"),meta:group("text"),
 draw:group("image","vision"),move:group("video","local","vision"),
 render:group("local","speech"),ready:group()
});
// Inventory includes conditional and account-only routes; only the image circle currently consumes its group.
export const studioProviderInventory=()=>Object.fromEntries(Object.entries(STUDIO_PROVIDER_LIBRARY).map(([capability,ids])=>[capability,{ids:[...ids],listed:ids.length}]));
