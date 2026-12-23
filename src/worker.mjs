import {tick} from "./scheduler.mjs";
import {onRequestGet as status} from "../functions/api/status.js";
import {onRequestGet as health} from "../functions/api/health.js";
export default {async scheduled(controller,env){await tick(env,controller.scheduledTime)},async fetch(request,env,ctx){
 const path=new URL(request.url).pathname;
 if(path.startsWith("/api/")){
 if(request.method!=="GET")return new Response("Method not allowed",{status:405});
 const handler=path==="/api/status"?status:path==="/api/health"?health:null;
 if(!handler)return new Response("Not found",{status:404});
 // Do not expose operational telemetry until authentication is configured.
 if(path==="/api/status"&&env.DB)return new Response("Private telemetry requires access protection",{status:403});
 try{return await handler({request,env,waitUntil:ctx.waitUntil.bind(ctx)})}catch{return Response.json({error:"Backend unavailable"},{status:503})}
 }
 return env.ASSETS.fetch(request);
}};