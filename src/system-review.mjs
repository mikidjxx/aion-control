import {collaborate,parseObject} from "../manager/complementary.mjs";
import {roleScores} from "../manager/team-eval.mjs";
import {readyEngines} from "../manager/scheduled-runtime.mjs";
import {today} from "./usage-meter.mjs";
import {systemFacts} from "./system-facts.mjs";
import {techSnapshot} from "./tech-scout.mjs";
import {KNOBS,trialChoices,saveWish} from "./self-tuning.mjs";
// Once a day the best measured engine reads AION's own numbers and proposes improvements; a second engine checks them.
// A proposal must quote a real measurement, or it is dropped. Proposals are advice: nothing here changes code or settings.
// The review also picks which listed setting AION tries next. The trial itself is measured and judged by self-tuning.mjs.
// On the following days the same measurement shows whether things improved.
export const REVIEW_TABLE=`CREATE TABLE IF NOT EXISTS system_reviews(
 day TEXT PRIMARY KEY,status TEXT NOT NULL,metrics TEXT NOT NULL,proposals TEXT NOT NULL DEFAULT '[]',dropped INTEGER NOT NULL DEFAULT 0,
 engines TEXT NOT NULL DEFAULT '[]',attempts INTEGER NOT NULL DEFAULT 1,created_at INTEGER NOT NULL)`;
const share=(a,b)=>b?Math.round(1000*a/b)/10:null;
export const MEASURES={cicli_24h:"Cicli in 24 ore",cicli_riusciti_percento:"Cicli riusciti (%)",cicli_falliti_24h:"Cicli falliti in 24 ore",motori_funzionanti:"Motori che hanno risposto",
 risposte_motori_percento:"Risposte riuscite dei motori (%)",opportunita_trovate:"Opportunità trovate",opportunita_idonee:"Opportunità idonee",opportunita_scartate_percento:"Opportunità scartate (%)",
 lavori_controllati:"Voci di lavoro controllate",lavori_consegnati:"Voci consegnate",pagamenti_verificati:"Pagamenti verificati",pool_trovate:"Pool trovate",pool_valide:"Pool valide",
 righe_lette_percento_limite:"Letture del database (% del limite)",interrogazioni_massime:"Interrogazioni massime per avvio (limite 50)",competenze_attive:"Competenze attive",obiettivi_raggiunti_percento:"Obiettivi dei giorni scorsi raggiunti (%)"};
export function measures(f){
 const all={cicli_24h:f.runs?.cycles,cicli_riusciti_percento:share(f.runs?.completed,f.runs?.cycles),cicli_falliti_24h:f.runs?.failed,motori_funzionanti:f.engines?.working,
  risposte_motori_percento:share(f.engines?.ok,(f.engines?.ok??0)+(f.engines?.failed??0)),opportunita_trovate:f.offers?.found,opportunita_idonee:f.offers?.eligible,
  opportunita_scartate_percento:share(f.offers?.rejected,f.offers?.found),lavori_controllati:f.orders?.checked,lavori_consegnati:f.orders?.submitted,pagamenti_verificati:f.paid?.n,
  pool_trovate:f.pools?.found,pool_valide:f.pools?.valid,righe_lette_percento_limite:f.usage.today?share(f.usage.today.rows_read,f.usage.limits.rows_read):null,
  interrogazioni_massime:f.usage.today?.max_queries,competenze_attive:f.skills.filter(s=>s.status==="active").length,obiettivi_raggiunti_percento:share(f.plan.past.met,f.plan.past.goals)};
 return Object.fromEntries(Object.entries(all).filter(([,v])=>Number.isFinite(v)));
}
const text=(v,n)=>typeof v==="string"?v.replace(/\s+/g," ").trim().slice(0,n):"";
// Master's rules hold for advice too.
const forbidden=/\b(?:acquist\w+|compra\w*|a pagamento|abbonament\w+|deposit\w+|invest\w+|captcha|kyc|aggira\w*|identit[àa] fals\w+|chiav\w+ privat\w+|seed phrase)\b/i;
export function acceptProposals(answer,metrics){
 const given=Array.isArray(answer?.proposte)?answer.proposte.slice(0,5):[],kept=[];
 for(const p of given){
  const x={measure:text(p?.misura,60),problem:text(p?.problema,300),action:text(p?.azione,400),check:text(p?.verifica,300),wants:p?.direzione==="giu"?"down":"up"};
  if(!Object.hasOwn(metrics,x.measure)||p.valore===null||p.valore===""||Math.abs(Number(p.valore)-metrics[x.measure])>0.051)continue;
  if(!x.problem||!x.action||!x.check||forbidden.test(x.problem+" "+x.action)||kept.some(k=>k.measure===x.measure))continue;
  kept.push({...x,value:metrics[x.measure]});
 }
 return {kept:kept.slice(0,3),dropped:given.length-Math.min(3,kept.length)};
}
// Only a trial from the given list can be chosen, whatever the engine writes.
export function acceptTrial(answer,open){
 const p=answer?.prossima_prova,why=text(p?.perche,300),x=open.find(o=>o.knob===p?.regolazione&&String(o.value)===String(p?.valore));
 return x&&why&&!forbidden.test(why)?{...x,why}:null;
}
// With one engine left, the manager lets it check its own answer. That is not a second opinion.
export function secondOpinion(r){
 const ok=(r?.trace??[]).filter(x=>x.status==="ok"),author=ok.find(x=>x.role==="solver")?.provider;
 return r?.status==="reviewed_proposal"&&!!author&&ok.some(x=>x.role==="critic"&&x.provider!==author);
}
const outcomes={adopted:"adottata",kept:"nessun miglioramento",stopped:"peggiora"};
export async function dailyReview(env,now=Date.now(),{engines=readyEngines,work=collaborate}={}){
 const db=env.DB,day=today(now);
 if(env.AION_PAUSED==="true"||new Date(now).getUTCHours()<4)return {status:"later"};
 await db.prepare(REVIEW_TABLE).run();
 const past=(await db.prepare("SELECT day,status,attempts,proposals FROM system_reviews ORDER BY day DESC LIMIT 4").all()).results,mine=past.find(r=>r.day===day);
 if(mine&&(mine.status==="done"||mine.attempts>=3))return {status:"already_done"};
 const ready=await engines(env);
 if(ready.status!=="ready")return {status:ready.status};
 const metrics=measures(await systemFacts(db,now));
 await db.prepare("INSERT INTO system_reviews(day,status,metrics,created_at) VALUES(?,'running',?,?) ON CONFLICT(day) DO UPDATE SET status='running',metrics=excluded.metrics,attempts=attempts+1")
  .bind(day,JSON.stringify(metrics),now).run();
 const before=past.filter(r=>r.day!==day).flatMap(r=>JSON.parse(r.proposals).map(p=>({giorno:r.day,misura:p.measure,valore_allora:p.value,valore_ora:metrics[p.measure]??null,azione:p.action})));
 // Without the tuning tables, which the hourly self-care creates, the review does the rest of its work.
 const trials=await trialChoices(db,now).catch(()=>({open:[],past:[]})),choose=trials.open.length>0;
 const tech=await techSnapshot(db);
 const task="AION è un sistema di agenti che cerca lavori pagati e pool crypto gratuite, a costo zero. Qui sotto ci sono le sue misure di oggi e le proposte dei giorni scorsi. "+
  "Trova al massimo 3 debolezze che le misure dimostrano e proponi per ognuna un miglioramento tecnico concreto. Vietato proporre spese, abbonamenti, depositi, account nuovi o aggirare controlli. "+
  "Non ripetere una proposta passata se la sua misura è migliorata. Ogni proposta usa una misura diversa e ne copia nome e valore esatti. "+
  (choose?"Scegli anche la prossima prova tra quelle in prove_possibili, copiandone regolazione e valore esatti: quella che, viste le misure e le prove concluse, ha più probabilità di aiutare.":"")+"\n"+
  JSON.stringify({significato:Object.fromEntries(Object.keys(metrics).map(k=>[k,MEASURES[k]])),misure:metrics,proposte_passate:before.slice(0,6),
   // Fixed words and addresses only: what a page says never reaches the review.
   ...(tech.finds?.length?{servizi_gratuiti_trovati:tech.finds.slice(0,6).map(f=>({sito:f.host,uso:f.use,serve_un_conto:f.verdict==="account"}))}:{}),
   ...(tech.catalog?.some(m=>!m.retires)?{modelli_nuovi_gia_collegati:tech.catalog.filter(m=>!m.retires).slice(0,6).map(m=>({modello:m.id,compito:m.task}))}:{}),
   ...(tech.open?.length?{modelli_aperti_per_lo_studio:tech.open.slice(0,12).map(m=>({modello:m.id,compito:m.task,licenza:m.license==="other"?"propria, da leggere":m.license}))}:{}),
   ...(choose?{prove_possibili:trials.open.map(x=>({regolazione:x.knob,valore:x.value,significato:KNOBS[x.knob].label,unita:KNOBS[x.knob].unit})),
    prove_concluse:trials.past.map(x=>({regolazione:x.knob,valore:x.value,prima:x.previous,esito:outcomes[x.outcome]}))}:{})})+
  '\nRispondi solo con JSON: {"proposte":[{"misura":"nome","valore":numero,"direzione":"su" oppure "giu","problema":"cosa non va","azione":"cosa cambiare","verifica":"come capire se ha funzionato"}]'+
  (choose?',"prossima_prova":{"regolazione":"nome","valore":valore,"perche":"motivo in una frase"}':"")+'}';
 let r;try{r=await work(task,ready.providers,{scores:await roleScores(db),left:ready.left,cascade:true})}catch{r=null}
 const answer=parseObject(r?.final),{kept,dropped}=acceptProposals(answer,metrics),used=[...new Set((r?.trace??[]).filter(x=>x.status==="ok").map(x=>x.provider.split(":")[0]))];
 // Without a second engine's check, the review is tried again later in the day.
 const checked=secondOpinion(r),status=checked&&kept.length?"done":"failed";
 await db.prepare("UPDATE system_reviews SET status=?,proposals=?,dropped=?,engines=? WHERE day=?").bind(status,JSON.stringify(kept),dropped,JSON.stringify(used),day).run();
 const trial=checked?acceptTrial(answer,trials.open):null;
 if(trial)await saveWish(db,trial,used,now);
 return {status,proposals:kept.length,dropped,engines:used,trial};
}
export async function reviewsSnapshot(db,facts){
 try{
  const rows=(await db.prepare("SELECT * FROM system_reviews ORDER BY day DESC LIMIT 5").all()).results??[],current=measures(facts);
  return rows.map(r=>({day:r.day,status:r.status,dropped:r.dropped,engines:JSON.parse(r.engines),
   proposals:JSON.parse(r.proposals).map(p=>({...p,label:MEASURES[p.measure]??p.measure,now:current[p.measure]??null}))}));
 }catch{return []}
}

