import {studioSnapshot,readMedia} from "../../src/studio.mjs";
// Same access as the dashboard, read only: the state of the studio, a drawing or the preview of an episode.
const headers={"Cache-Control":"no-store"};
export async function onRequestGet({env,request}){
 if(!env.AION_VIEW_TOKEN||request?.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return Response.json({error:"Unauthorized"},{status:401,headers});
 const q=new URL(request.url).searchParams,name=q.get("name"),episode=Number(q.get("episode"));
 if(!name)return Response.json(await studioSnapshot(env.DB),{headers});
 if(!/^(?:s\d\d|preview|ref-(?:Nina|Lumo|Ospite))$/.test(name)||!Number.isInteger(episode)||episode<0)return Response.json({error:"Invalid request"},{status:400,headers});
 const data=await readMedia(env.DB,episode,name);
 if(!data)return Response.json({error:"Not found"},{status:404,headers});
 // Base64 is sent as it is stored: decoding megabytes here would use up the processor time of the free plan.
 return new Response(data,{headers:{"Content-Type":"text/plain","Cache-Control":"private, max-age=3600"}});
}
