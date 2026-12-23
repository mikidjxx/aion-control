import {scheduledCycle} from "../manager/scheduled-runtime.mjs";
export default {async scheduled(controller,env,ctx){
 ctx.waitUntil(scheduledCycle(env,controller.scheduledTime).then(result=>console.log(JSON.stringify({component:"aion_scheduler",status:result.status??result.result?.status??"completed"}))));
 }};
