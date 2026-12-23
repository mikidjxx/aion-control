import {CATALOG,intel} from './intel.js';
import {AGENTS,SOURCES,initialState,normalize,fetchJson,mergeScan,mergeReport,dashboard,clean} from './core.js';
const json=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'}});
const authorized=(req,env)=>typeof env.ADMIN_TOKEN==='string'&&env.ADMIN_TOKEN.length>=24&&req.headers.get('Authorization')==='Bearer '+env.ADMIN_TOKEN;
const publicHeaders={'Content-Security-Policy':"default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Permissions-Policy':'camera=(), microphone=(), geolocation=()'};
const stub=env=>env.CONTROL.get(env.CONTROL.idFromName('aion-global-v1'));
export default {
 async fetch(req,env){const u=new URL(req.url);const p=u.pathname;
  if(p==='/api/catalog'&&req.method==='GET')return json({apis:CATALOG});
  if(p==='/api/intel'&&req.method==='POST'){if(!authorized(req,env))return json({error:'Autorizzazione richiesta'},401);try{const b=await req.json();return json(await intel(b.kind,b.query,env));}catch(e){return json({error:clean(e.message)},400);}}
  if(p==='/api/health'&&req.method==='GET')return json({ok:true,service:'AION Control',mode:'read-only discovery'});
  if(p==='/api/dashboard'&&req.method==='GET')return stub(env).fetch('https://internal/dashboard');
  if(p==='/api/queue'&&req.method==='GET'){const a=u.searchParams.get('agent');if(!AGENTS.some(x=>x.id===a))return json({error:'agent non valido'},400);return stub(env).fetch('https://internal/queue?agent='+a);}
  if((p==='/api/run'||p==='/api/report')&&req.method==='POST'){
   if(!authorized(req,env))return json({error:'Autorizzazione richiesta'},401);
   if(p==='/api/run')return stub(env).fetch('https://internal/scan',{method:'POST'});
   const body=await req.text();if(body.length>35000)return json({error:'Report troppo grande'},413);
   return stub(env).fetch('https://internal/report',{method:'POST',body,headers:{'Content-Type':'application/json'}});
  }
  if(p.startsWith('/api/'))return json({error:'Endpoint non disponibile'},404);
  if(!['GET','HEAD'].includes(req.method))return json({error:'Metodo non consentito'},405);
  const res=await env.ASSETS.fetch(req);const headers=new Headers(res.headers);for(const [k,v] of Object.entries(publicHeaders))headers.set(k,v);return new Response(res.body,{status:res.status,headers});
 },
 async scheduled(_event,env,ctx){ctx.waitUntil(stub(env).fetch('https://internal/scan',{method:'POST'}));}
};
const BASE_RPC='https://base-rpc.publicnode.com';
const USDC='0x833589fcd6edb6e08f4c7c32d4f71b54bda02913';
const TRANSFER='0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef';
async function rpc(method,params){const r=await fetch(BASE_RPC,{method:'POST',headers:{'Content-Type':'application/json','User-Agent':'AION-Control/1.0'},body:JSON.stringify({jsonrpc:'2.0',id:1,method,params}),signal:AbortSignal.timeout(9000),redirect:'error'});if(!r.ok)throw Error('RPC HTTP '+r.status);const d=await r.json();if(d.error||!Object.hasOwn(d,'result'))throw Error('RPC non disponibile');return d.result;}
const validWallet=x=>typeof x==='string'&&/^0x[0-9a-f]{40}$/i.test(x);
async function walletStatus(env){if(!validWallet(env.PAYOUT_BASE_ADDRESS))return null;const addr=env.PAYOUT_BASE_ADDRESS.toLowerCase();try{const v=await rpc('eth_call',[{to:USDC,data:'0x70a08231'+addr.slice(2).padStart(64,'0')},'latest']);return {at:new Date().toISOString(),balance:Number(BigInt(v))/1e6,status:'ok'};}catch{return {at:new Date().toISOString(),balance:null,status:'error'};}}
async function confirmedPayment(tx,wallet){if(!validWallet(wallet)||!/^0x[0-9a-f]{64}$/i.test(tx))return null;try{const r=await rpc('eth_getTransactionReceipt',[tx]);if(!r||r.status!=='0x1'||!r.blockNumber||!Array.isArray(r.logs))return null;let amount=0n;const target='0x'+wallet.toLowerCase().slice(2).padStart(64,'0');for(const log of r.logs){if(log.address?.toLowerCase()===USDC&&log.topics?.[0]?.toLowerCase()===TRANSFER&&log.topics?.[2]?.toLowerCase()===target&&!log.removed)amount+=BigInt(log.data);}return amount>0n?Number(amount)/1e6:null;}catch{return null;}}
async function collectReports(env){const repo=env.GITHUB_REPOSITORY,token=env.GITHUB_READ_TOKEN,branch=env.GITHUB_TELEMETRY_BRANCH||'aion-telemetry';if(!/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repo||'')||!token)return {status:'not_configured',reports:[]};let failed=0;const rs=await Promise.all(AGENTS.map(async a=>{try{const url=`https://api.github.com/repos/${repo}/contents/telemetry/${a.id}.json?ref=${encodeURIComponent(branch)}`;let r=await fetch(url,{headers:{Authorization:'Bearer '+token,Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'AION-Control/1.0'},redirect:'error',signal:AbortSignal.timeout(9000)});if(r.status===404)return null;if(!r.ok)throw Error('HTTP '+r.status);let d=await r.json();if(d.encoding!=='base64'||d.size>35000)throw Error('Report non valido');const text=new TextDecoder().decode(Uint8Array.from(atob(d.content.replace(/\s/g,'')),c=>c.charCodeAt(0)));let report=JSON.parse(text);if(report.agent!==a.id)throw Error('Identità report non valida');return report;}catch{failed++;return null;}}));return {status:failed?'partial':'connected',reports:rs.filter(Boolean)};}
export class AionControl {
 constructor(ctx,env){this.ctx=ctx;this.env=env;this.running=false;}
 async read(){return (await this.ctx.storage.get('state'))||initialState();}
 async mutate(fn){return this.ctx.storage.transaction(async tx=>{let state=await tx.get('state')||initialState();state=fn(state);await tx.put('state',state);return state;});}
 async fetch(req){let u=new URL(req.url);
  if(u.pathname==='/dashboard')return json(dashboard(await this.read()));
  if(u.pathname==='/queue'){let a=u.searchParams.get('agent');let d=dashboard(await this.read());return json({agent:a,updatedAt:d.lastScan,opportunities:d.opportunities.filter(x=>x.agent===a&&x.gate==='verifica'),manualReview:d.opportunities.filter(x=>x.agent===a&&x.gate!=='verifica').length,notice:'Ogni opportunità richiede verifica del regolamento e dello stato corrente prima di ogni invio. Non inviare più volte lo stesso item.'});}
  if(u.pathname==='/report'&&req.method==='POST'){try{let report=await req.json();let state=await this.mutate(s=>mergeReport(s,report));return json({ok:true,agent:report.agent,lastReport:state.reports[report.agent]||null});}catch(e){return json({error:clean(e.message)},400);}}
  if(u.pathname==='/scan'&&req.method==='POST'){
   if(this.running)return json({ok:false,reason:'Scansione già in corso'},409);
   this.running=true;
   try{
    const at=new Date().toISOString();const old=await this.read();if(old.lastScan&&Date.now()-Date.parse(old.lastScan)<60000)return json({ok:true,skipped:'Ultima scansione meno di 60 secondi fa'});
    const results=await Promise.all(SOURCES.map(async source=>{try{const data=normalize(source.id,await fetchJson(source.url));return {source,ok:true,data};}catch(e){return {source,ok:false,error:String(e.message||e)};}}));
    const [bridge,balance]=await Promise.all([collectReports(this.env),walletStatus(this.env)]);
    let state=await this.mutate(s=>{s=mergeScan(s,results,at);s.bridge=bridge.status;if(balance)s.walletBalance=balance;for(const report of bridge.reports){try{s=mergeReport(s,report);}catch{ s.bridge='partial'; }}return s;});
    const candidates=state.events.filter(e=>e.tx&&e.status==='approved').slice(0,5);const seen=new Set(state.events.filter(e=>e.status==='paid'&&e.verified).map(e=>e.tx));const updates=[];
    for(const e of candidates){if(seen.has(e.tx))continue;const amount=await confirmedPayment(e.tx,this.env.PAYOUT_BASE_ADDRESS);if(amount&&Math.abs(amount-e.amount)<0.000001){updates.push({id:e.id,tx:e.tx,amount});seen.add(e.tx);}}
    if(updates.length)state=await this.mutate(s=>{s.events=s.events.map(e=>{let p=updates.find(x=>x.id===e.id&&x.tx===e.tx);return p?{...e,status:'paid',verified:true,amount:p.amount}:e;});return s;});
    return json({ok:true,at,stats:dashboard(state).stats});
   }catch(e){return json({error:clean(e.message)},500);}finally{this.running=false;}
  }
  return json({error:'Not found'},404);
 }
}
