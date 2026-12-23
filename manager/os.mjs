import {createExecutor} from "./executor.mjs";
import {createPerception} from "./perception.mjs";
import {createObserver} from "./observer.mjs";
import {initializeMemory} from "./memory-pro.mjs";
import {initializeLexicon} from "./polyglot.mjs";
import {optimize} from "./quantum-logic.mjs";
import {worldSnapshot} from "./world-model.mjs";
import {economics} from "./economy.mjs";
// Host-owned dependencies only. No shell, arbitrary plugins, or external actions.
export async function boot({db,providers=[],vision,audio,maxCalls=60}){
 if(!db)throw Error("Persistent storage required");
 await initializeMemory(db);await initializeLexicon(db);
 const observer=await createObserver(db);
 const executor=createExecutor(providers,{observer,maxCalls});
 return {run:job=>executor.run(job),perception:createPerception({vision,audio}),optimize,worldSnapshot,economics,status:()=>observer.summary()};
}
