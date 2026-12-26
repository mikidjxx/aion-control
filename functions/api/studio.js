import {studioSnapshot,readMedia,queueStudioBrief,setStudioControl,readStudioControl} from "../../src/studio.mjs";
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


// Owner action, using the same authenticated dashboard channel as other choices.
export async function onRequestPost({env,request}){
 if(!env.AION_VIEW_TOKEN||request?.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return Response.json({error:"Unauthorized"},{status:401,headers});
 let idea;
 try{const raw=await request.text();if(raw.length>4096)throw Error("Invalid brief");idea=JSON.parse(raw)?.idea}catch{return Response.json({error:"Invalid brief"},{status:400,headers})}
 try{return Response.json({queued:await queueStudioBrief(env.DB,idea)},{headers,status:202})}
 catch(e){const status=e.message==="Invalid brief"?400:e.message==="Brief already queued"?409:503;
  return Response.json({error:status===503?"Brief not saved":e.message},{status,headers})}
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
