import {configuredProviders} from "../manager/scheduled-runtime.mjs";
const vendors=["GROQ","OPENROUTER","GEMINI","CEREBRAS","SAMBANOVA","HUGGINGFACE","TOGETHER","DEEPINFRA","FIREWORKS","MISTRAL","ZAI","OVHCLOUD","REQUESTY","SEALION","KILO","BLOCKRUN"];
const configured=configuredProviders(process.env);
const results=vendors.map(v=>{
 const p="AION_"+v;
 const missing=[];
 if(!["OVHCLOUD","KILO","BLOCKRUN"].includes(v)&&!process.env[p+"_KEY"])missing.push("key");
 if(!process.env[p+"_MODEL"])missing.push("model");
 if(process.env[p+"_ZERO_SPEND"]!=="confirmed")missing.push("zero_spend_review");
 if(!["GROQ","OPENROUTER","GEMINI","ZAI","OVHCLOUD","REQUESTY","SEALION","KILO","BLOCKRUN"].includes(v)&&process.env[p+"_COMPATIBILITY"]!=="confirmed")missing.push("compatibility_review");
 return {provider:v,status:missing.length?"blocked":"configuration_present",missing};
});
console.log(JSON.stringify({results,configuredCount:configured.length,liveCalls:0,cloudflare:"requires deployed Workers AI binding",note:"Configuration readiness only; no live inference or billing verification."},null,2));
