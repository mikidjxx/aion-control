import {localProvider} from "./providers.mjs";
import {reason} from "./reasoning.mjs";
const models=[...new Set((process.env.AION_LOCAL_MODELS||"").split(",").map(x=>x.trim()).filter(Boolean))].slice(0,3);
if(process.env.AION_LOCAL_APPROVED!=="yes"||!models.length)throw Error("Configure installed local models and explicitly approve local resource use");
const task=process.argv.slice(2).join(" ");
const providers=models.map(model=>localProvider({id:model,model,enabled:true,zeroCostVerified:true}));
console.log(JSON.stringify(await reason(task,providers),null,2));
