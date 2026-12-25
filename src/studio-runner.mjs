import {readFocus} from "./focus.mjs";
import {studioTick,studioSnapshot,readMedia,writeMedia,STUDIO_SCHEMA} from "./studio.mjs";
// The workshop that voices and edits runs on GitHub, without any key: GitHub signs a short-lived token that says which
// repository, branch and workflow is running, and only .github/workflows/studio.yml on main is let in.
export const RUNNER_PATH="/api/studio/runner",AUDIENCE="aion-studio";
const ISSUER="https://token.actions.githubusercontent.com",REPO="mikidjxx/aion-control",WORKFLOW=REPO+"/.github/workflows/studio.yml@refs/heads/main";
const plain=s=>Uint8Array.from(atob(s.replace(/-/g,"+").replace(/_/g,"/")),c=>c.charCodeAt(0));
const part=s=>JSON.parse(new TextDecoder().decode(plain(s)));
export async function fromWorkshop(request,{fetcher=fetch,now=Date.now()}={}){
 try{
  const token=/^Bearer ([\w-]+\.[\w-]+\.[\w-]+)$/.exec(request.headers.get("Authorization")??"")?.[1];
  if(!token||token.length>6000)return false;
  const [h,p,s]=token.split("."),head=part(h),c=part(p);
  if(head.alg!=="RS256"||c.iss!==ISSUER||c.aud!==AUDIENCE||c.repository!==REPO||c.workflow_ref!==WORKFLOW||c.ref!=="refs/heads/main"||!["schedule","workflow_dispatch"].includes(c.event_name)||!(c.exp*1000>now)||!((c.nbf??0)*1000<=now+60000))return false;
  const r=await fetcher(ISSUER+"/.well-known/jwks",{redirect:"error",signal:AbortSignal.timeout(8000)});
  const jwk=r.ok&&(await r.json()).keys?.find(k=>k.kid===head.kid&&k.kty==="RSA");
  if(!jwk)return false;
  const key=await crypto.subtle.importKey("jwk",{kty:"RSA",n:jwk.n,e:jwk.e},{name:"RSASSA-PKCS1-v1_5",hash:"SHA-256"},false,["verify"]);
  return await crypto.subtle.verify("RSASSA-PKCS1-v1_5",key,plain(s),new TextEncoder().encode(h+"."+p));
 }catch{return false}
}
const reply=(body,status=200)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
const word=(v,n)=>String(v??"").replace(/\s+/g," ").trim().slice(0,n);
const num=v=>typeof v==="number"&&Number.isFinite(v)?Math.round(v*100)/100:null;
// The last check of the Controllore, on the finished file. Each line says what is wrong.
export function finalCheck(r){
 const out=[];
 if(!(r.seconds>=61&&r.seconds<=120))out.push("Durata "+r.seconds+" s: serve oltre un minuto");
 if(r.width!==1080||r.height!==1920)out.push("Formato "+r.width+"x"+r.height+" invece di 1080x1920");
 if(!(r.loudness>=-17&&r.loudness<=-12))out.push("Volume "+r.loudness+" LUFS fuori misura");
 if(!(r.peak<=-0.5))out.push("Picchi audio troppo alti");
 if(!(r.black<=1.5))out.push("Schermo nero per "+r.black+" s");
 if(!(r.silence<=3))out.push("Silenzio per "+r.silence+" s");
 return out;
}
export async function runnerRequest({env,request},options={}){
 if(!await fromWorkshop(request,options))return reply({error:"Unauthorized"},401);
 const db=env.DB,now=options.now??Date.now();let x;
 try{const raw=await request.text();if(raw.length>1500000)return reply({error:"Too large"},413);x=JSON.parse(raw)}catch{return reply({error:"Invalid request"},400)}
 // The pause chosen in the dashboard stops the workshop too, not only the clocks.
 if(await readFocus(db)==="paused")env={...env,AION_PAUSED:"true"};
 if(x.action==="step")return reply(await studioTick(env,{idle:x.idle===true,startNow:x.start===true,...(options.fetcher?{fetcher:options.fetcher}:{})}));
 await db.batch(STUDIO_SCHEMA.map(s=>db.prepare(s)));
 if(x.action==="job"){
  const e=await db.prepare("SELECT id,title,body FROM studio_episodes WHERE stage='render' AND next_at<=? ORDER BY id LIMIT 1").bind(now).first();
  if(!e||env.AION_PAUSED==="true"||env.AION_STUDIO!=="true")return reply({job:null});
  const b=JSON.parse(e.body);
  return reply({job:{episode:e.id,title:e.title,idea:b.idea,lines:b.copione.battute,scenes:b.tavole.scene,sound:b.suono,edit:b.montaggio,release:b.uscita}});
 }
 const episode=Number.isInteger(x.episode)?x.episode:-1,row=await db.prepare("SELECT id,stage,body,tries FROM studio_episodes WHERE id=?").bind(episode).first();
 if(!row)return reply({error:"Unknown episode"},404);
 if(x.action==="picture"&&/^s\d\d$/.test(x.name??"")){const data=await readMedia(db,episode,x.name);return data?reply({data}):reply({error:"No picture"},404)}
 // The rest writes: only while this episode waits for its editing.
 if(row.stage!=="render")return reply({error:"Not waiting for editing"},409);
 if(x.action==="preview"&&Number.isInteger(x.part)&&x.part>=0&&x.part<16&&typeof x.data==="string"&&/^[A-Za-z0-9+/=]{1,900000}$/.test(x.data)){
  await db.batch([...(x.part===0?[db.prepare("DELETE FROM studio_media WHERE episode=? AND name='preview'").bind(episode)]:[]),db.prepare("INSERT OR REPLACE INTO studio_media VALUES(?,?,?,?)").bind(episode,"preview",x.part,x.data)]);
  return reply({ok:true});
 }
 if(x.action==="result"){
  const b=JSON.parse(row.body),r=x.report??{},report=x.error?null:{seconds:num(r.seconds),width:num(r.width),height:num(r.height),loudness:num(r.loudness),peak:num(r.peak),black:num(r.black),silence:num(r.silence),megabytes:num(r.megabytes),run:/^\d{1,15}$/.test(String(r.run))?String(r.run):null};
  const wrong=report?finalCheck(report):[word(x.error,200)||"Montaggio fallito"],tries=row.tries+1;
  if(report)b.montato={...report,difetti:wrong,at:now};
  const stage=!wrong.length?"ready":tries>=4?"stopped":"render";
  await db.batch([db.prepare("UPDATE studio_episodes SET stage=?,body=?,tries=?,next_at=?,error=?,updated_at=? WHERE id=?").bind(stage,JSON.stringify(b),stage==="ready"?0:tries,now+(wrong.length?1800000:0),wrong[0]??null,now,episode),
   // Pictures of the three latest episodes and ten previews are kept: the finished videos stay on GitHub for ninety days.
   db.prepare("DELETE FROM studio_media WHERE episode>0 AND (episode<=?-3 AND name<>'preview' OR episode<=?-10)").bind(episode,episode)]);
  return reply({stage,wrong});
 }
 return reply({error:"Invalid request"},400);
}
