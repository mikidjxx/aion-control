import {benchmarkFixtures} from "./benchmark-fixtures.mjs";
import {recordBenchmark} from "./benchmark-memory.mjs";
// Caller must supply the existing quota-accounted, free-only execution path.
// No scheduler or provider activation occurs here.
export async function runBenchmark({db,id,provider,model,fixture,reserve,complete,now=Date.now}){
 const f=benchmarkFixtures.find(x=>x.id===fixture);
 if(!f||![id,provider,model].every(x=>typeof x==="string"&&x.length>0&&x.length<=200)||typeof reserve!=="function"||typeof complete!=="function")throw Error("invalid benchmark request");
 if(await reserve({provider,model,id})!==true)return {status:"quota_blocked"};
 const start=now();
 const result=await complete({provider,model,prompt:f.prompt,signal:AbortSignal.timeout(15000)});
 if(typeof result?.answer!=="string"||result.answer.length>4096)throw Error("invalid benchmark response");
 await recordBenchmark(db,{id,provider,model,fixture,answer:result.answer,latencyMs:Math.max(0,now()-start),tokens:result.tokens??null,observedAt:now()});
 return {status:"recorded"};
}
