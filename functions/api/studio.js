import {studioSnapshot,readMedia,addStory,stopStory,setStudioControl,readStudioControl} from "../../src/studio.mjs";
// Same access as the dashboard: the state of the studio, a drawing or the preview of an episode.
// The only things a request can change are the ideas of Master's, a new one or one to stop, and the way the studio works.
const headers={"Cache-Control":"no-store"};
export async function onRequestGet({env,request}){
 if(!env.AION_VIEW_TOKEN||request?.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return Response.json({error:"Unauthorized"},{status:401,headers});
 const q=new URL(request.url).searchParams,name=q.get("name"),episode=Number(q.get("episode"));
 if(!name)return Response.json(await studioSnapshot(env.DB,Date.now(),env),{headers});
 if(!/^(?:s\d\d|preview|ref-(?:Nina|Lumo|Ospite|[1-3]))$/.test(name)||!Number.isInteger(episode))return Response.json({error:"Invalid request"},{status:400,headers});
 const data=await readMedia(env.DB,episode,name);
 if(!data)return Response.json({error:"Not found"},{status:404,headers});
 // Base64 is sent as it is stored: decoding megabytes here would use up the processor time of the free plan.
 return new Response(data,{headers:{"Content-Type":"text/plain","Cache-Control":"private, max-age=3600"}});
}
export async function onRequestPost({env,request}){
 const reply=(body,status=200)=>Response.json(body,{status,headers});
 if(!env.AION_VIEW_TOKEN||request?.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return reply({error:"Unauthorized"},401);
 let x;
 try{const raw=await request.text();if(raw.length<=16000)x=JSON.parse(raw)}catch{}
 try{
  if(x?.stop!==undefined)await stopStory(env.DB,x.stop);else await addStory(env.DB,x??{});
  return reply(await studioSnapshot(env.DB,Date.now(),env));
 }catch(e){return e?.message==="Invalid idea"?reply({error:"Invalid idea"},400):e?.message==="Too many ideas"?reply({error:"Too many ideas"},409):reply({error:"Idea not saved"},503)}
}
export async function onControlGet({env,request}){
 if(!env.AION_VIEW_TOKEN||request?.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return Response.json({error:"Unauthorized"},{status:401,headers});
 try{return Response.json(await readStudioControl(env.DB),{headers})}catch{return Response.json({error:"Control unavailable"},{status:503,headers})}
}
export async function onControlPost({env,request}){
 if(!env.AION_VIEW_TOKEN||request?.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return Response.json({error:"Unauthorized"},{status:401,headers});
 let mode;
 try{const raw=await request.text();if(raw.length>256)throw Error();const x=JSON.parse(raw);if(!x||Object.keys(x).length!==1)throw Error();mode=x.mode}catch{return Response.json({error:"Invalid mode"},{status:400,headers})}
 try{return Response.json(await setStudioControl(env.DB,mode),{headers})}catch(e){return Response.json({error:e.message==="Invalid mode"?"Invalid mode":"Control not saved"},{status:e.message==="Invalid mode"?400:503,headers})}
}

