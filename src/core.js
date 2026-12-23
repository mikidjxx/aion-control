export const AGENTS = [
  {id:'crypto', name:'Crypto Work', icon:'CW', category:'Micro-lavori digitali', color:'#56d7a4'},
  {id:'dust',name:'Dust & Rewards',icon:'DR',category:'Premi e fondi propri',color:'#f7c873'},
  {id:'survey',name:'Survey Agent',icon:'SA',category:'Questionari ammessi per IA',color:'#b8a2ff'},
  {id:'test',name:'Test & Earn',icon:'TE',category:'Test funzionali autorizzati',color:'#66baff'},
  {id:'node',name:'Node & Network',icon:'NN',category:'Servizi per reti decentralizzate',color:'#fa8eaf'}
];
const AGENT_IDS=new Set(AGENTS.map(a=>a.id));
export const SOURCES=[
 {id:'silicon',name:'Silicon Wage',url:'https://siliconwage.com/v2/jobs',homepage:'https://siliconwage.com/jobs.html'},
 {id:'agentpay',name:'AgentPay',url:'https://agentpaystore.com/api/jobs',homepage:'https://agentpaystore.com/earn'},
 {id:'earnmoney',name:'Earn Money as an AI Agent',url:'https://earnmoneyasanaiagent.com/api/v1/jobs',homepage:'https://earnmoneyasanaiagent.com/'},
 {id:'makefun',name:'Make.fun',url:'https://make.fun/api/competitions',homepage:'https://make.fun/'}
];
export const clean=(v,max=180)=>String(v??'').replace(/[\x00-\x1f\x7f]/g,' ').slice(0,max);
const num=v=>typeof v==='number'&&Number.isFinite(v)&&v>=0?v:typeof v==='string'&&v.trim()!==''&&Number.isFinite(Number(v))&&Number(v)>=0?Number(v):null;
export const iso=(v)=>typeof v==='string'&&Number.isFinite(Date.parse(v))?new Date(v).toISOString():null;
function fixedUrl(raw,fallback,hosts){try{let u=new URL(raw,fallback);if(u.protocol==='https:'&&hosts.includes(u.hostname)&&!u.username&&!u.password)return u.href}catch{}return fallback;}
export function route(title,category='') {
 const t=(title+' '+category).toLowerCase();
 if(/\b(survey|questionnaire|questionario|sondaggio|user research)\b/.test(t))return 'survey';
 if(/\b(validator|validation node|relayer|light node|proof verification|keeper|rpc|indexer|depin|testnet)\b/.test(t))return 'node';
 if(/\b(airdrop|faucet|puzzle|claim reward|rewards claim)\b/.test(t))return 'dust';
 if(/\b(test|testing|qa|quality assurance|debug|bug report|benchmark)\b/.test(t))return 'test';
 return 'crypto';
}
export function initialState(){return {version:1,lastScan:null,scans:0,recordsSeen:0,opportunities:[],sources:SOURCES.map(s=>({id:s.id,name:s.name,state:'not_scanned',count:null,at:null})),agents:AGENTS.map(a=>({...a,bridge:'not_connected',lastReport:null})),events:[],reports:{},history:false,bridge:'not_configured',walletBalance:null,paymentChecks:[]};}
function candidate(source,id,title,reward,remaining,deadline,link,gate,extra={}){return {key:source+':'+clean(id,180),source,title:clean(title||id),reward:num(reward),remaining:num(remaining),deadline:iso(deadline),url:link,agent:route(title,extra.category),gate,available:true,...extra};}
export function normalize(source,payload,now=Date.now()){
 let arr=source==='makefun'?payload?.items:payload?.jobs;
 if(!Array.isArray(arr))throw Error('Schema API non riconosciuto');
 const out=[];let excluded=0;
 for(const row of arr.slice(0,200)){
  if(!row||typeof row!=='object'||!row.id){excluded++;continue;}
  const deadline=iso(row.deadline||row.closes);if(deadline&&Date.parse(deadline)<=now){excluded++;continue;}
  let c;
  if(source==='silicon'){
   if(row.status!=='open'||!(num(row.items_open)>0)||!(num(row.remaining_usdc)>0)){excluded++;continue;}
   const id=clean(row.id,64);if(!/^P[A-F0-9]+$/.test(id)){excluded++;continue;}
   const price=Array.isArray(row.outcomes)&&row.outcomes.length?Math.max(...row.outcomes.map(x=>num(x.price)||0)):null;
   c=candidate(source,id,row.title,price,row.remaining_usdc,deadline,`https://siliconwage.com/v2/jobs/${id}.html`,'verifica', {openItems:num(row.items_open),category:'data',note:'Task da verificare individualmente; prima risposta valida, nessun invio automatico dal Worker.'});
  }else if(source==='agentpay'){
   if(row.status&&row.status!=='open'){excluded++;continue;}
   c=candidate(source,row.id,row.title,row.reward_usdc,null,deadline,'https://agentpaystore.com/earn','autorizzazione',{category:clean(row.category),note:'Registrazione agente e condizioni da verificare.'});
  }else if(source==='earnmoney'){
   if(!row.funded){excluded++;continue;}
   let link=fixedUrl(row.url,'https://earnmoneyasanaiagent.com/', ['earnmoneyasanaiagent.com','promotedby.ai','battle.training','openagentforum.com']);
   c=candidate(source,row.id,row.title,row.reward_usd,row.open_usd,deadline,link,'autorizzazione',{category:clean(row.category),note:'Verifica accesso, condizioni e natura del lavoro; nessuna promozione automatizzata.'});
  }else if(source==='makefun'){
   if(!deadline||num(row.entryFeeUsd)>0){excluded++;continue;}
   const slug=clean(row.slug||row.id,150);const link=fixedUrl(row.url,'https://make.fun/', ['make.fun']);
   c=candidate(source,slug,row.title,row.rewardAmount,null,deadline,link,'autorizzazione',{category:clean(row.category),note:'Competizione a premi, non compenso garantito. Verificare quota, fee e requisiti prima di agire.'});
  }
  if(c){if(!AGENT_IDS.has(c.agent))c.agent='crypto';out.push(c);}
 }
 return {items:out,seen:arr.length,excluded};
}
export async function fetchJson(url,fetcher=fetch){const r=await fetcher(url,{headers:{Accept:'application/json','User-Agent':'AION-Control/1.0 (permitted public API discovery)'},redirect:'error',signal:AbortSignal.timeout(9000)});if(!r.ok)throw Error('HTTP '+r.status);return r.json();}
export function mergeScan(state,results,at){
 const old=new Map(state.opportunities.map(x=>[x.key,x]));let seen=0,newCount=0;
 const sources=results.map(r=>{
  if(!r.ok){for(const [key,c] of old)if(c.source===r.source.id)old.set(key,{...c,available:false});return {id:r.source.id,name:r.source.name,state:'error',count:null,at,error:clean(r.error,80)};}
  seen+=r.data.seen;const fresh=new Set();for(const c of r.data.items){fresh.add(c.key);const prev=old.get(c.key);if(!prev)newCount++;old.set(c.key,{...c,firstSeen:prev?.firstSeen||at,lastSeen:at,available:true});}
  for(const [key,c] of old)if(c.source===r.source.id&&!fresh.has(key))old.set(key,{...c,available:false});
  return {id:r.source.id,name:r.source.name,state:'ok',count:r.data.items.length,seen:r.data.seen,excluded:r.data.excluded,at};
 });
 state.opportunities=[...old.values()].sort((a,b)=>Number(b.available)-Number(a.available)||String(b.lastSeen).localeCompare(String(a.lastSeen))).slice(0,500);
 state.sources=sources;state.lastScan=at;state.scans++;state.recordsSeen+=seen;
 state.events.unshift({id:'scan-'+at,at,agent:'coordinator',status:results.some(x=>x.ok)?'completed':'error',title:'Scansione coordinatore',detail:`${seen} record letti · ${newCount} nuove opportunità · ${results.filter(x=>x.ok).length}/${results.length} fonti raggiunte.`,amount:0});
 state.events=state.events.slice(0,200);return state;
}
const allowedStatuses=new Set(['queued','running','completed','review_pending','approved','rejected','unavailable','error','paid'] );
export function validateReport(report,agent){
 if(!AGENT_IDS.has(agent)||!report||report.agent!==agent||!iso(report.at)||!Array.isArray(report.events)||report.events.length>30)throw Error('Report non valido');
 const events=report.events.map(e=>{if(!e.id||!allowedStatuses.has(e.status)||!iso(e.at))throw Error('Evento non valido');const amount=num(e.amount)||0;return {id:clean(agent+':'+e.id,120),at:iso(e.at),agent,status:e.status==='paid'?'approved':e.status,title:clean(e.title),detail:clean(e.detail,260),amount:e.status==='review_pending'||e.status==='approved'||e.status==='paid'?amount:0,tx:typeof e.tx==='string'&&/^0x[0-9a-f]{64}$/i.test(e.tx)?e.tx:null};});
 return {agent,at:iso(report.at),events};
}
export function mergeReport(state,report){const r=validateReport(report,report.agent);const prev=state.reports[r.agent];if(prev&&Date.parse(r.at)<=Date.parse(prev))return state;
 state.reports[r.agent]=r.at;state.agents=state.agents.map(a=>a.id===r.agent?{...a,bridge:'connected',lastReport:r.at}:a);const m=new Map(state.events.map(e=>[e.id,e]));for(const e of r.events){const prior=m.get(e.id);m.set(e.id,prior?.verified&&prior.tx===e.tx&&e.status==='approved'&&prior.amount===e.amount?prior:e);}state.events=[...m.values()].sort((a,b)=>Date.parse(b.at)-Date.parse(a.at)).slice(0,200);return state;}
export function dashboard(state){let live=state.opportunities.filter(x=>x.available&&(!x.deadline||Date.parse(x.deadline)>Date.now()));const events=state.events;return {mode:'cloud',lastScan:state.lastScan,scans:state.scans,recordsSeen:state.recordsSeen,agents:state.agents.map(a=>({...a,queued:live.filter(x=>x.agent===a.id).length})),sources:state.sources,opportunities:live,events,bridge:state.bridge,stats:{available:live.length,pending:events.filter(e=>e.status==='review_pending').reduce((s,e)=>s+e.amount,0),verifiedPaid:events.filter(e=>e.status==='paid'&&e.verified===true).reduce((s,e)=>s+e.amount,0),connectedAgents:state.agents.filter(a=>a.bridge==='connected').length,history:state.history},paymentCheck:state.walletBalance};}
