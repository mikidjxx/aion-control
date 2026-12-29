// AION improves its own settings: it tries one new value at a time, measures it on its real runs and keeps it only if
// it is clearly better. Only the settings and values listed here can ever change, and none of them touches spending,
// permissions, deliveries, quotas or Master's addresses.
export const KNOBS=Object.freeze({
 review_timeout:{label:"Attesa massima per la risposta di un motore",unit:"secondi",values:[45,30,20],measure:"engines"},
 answer_size:{label:"Lunghezza massima della risposta di un motore",unit:"token",values:[1500,1000],measure:"engines"},
 second_reader:{label:"Chi legge la seconda pagina dubbia",unit:null,values:["a turno","il migliore"],measure:"engines"},
 exploration:{label:"Spazio dato alle ricerche poco provate",unit:null,values:[1.5,.75,.4],measure:"searches"}
});
const MEASURES={
 // Seconds spent waiting for engines in a run. A run may ask for two readings, so all useful answers count: there must be as many as before.
 engines:{label:"secondi di attesa per ciclo",better:"down",least:100,
  sql:`SELECT started_at,(SELECT SUM(json_extract(value,'$.elapsedMs'))/1000.0 FROM json_each(s,'$.optional.freeReason.attempts')) x,
   (SELECT SUM(json_extract(value,'$.status')='advice') FROM json_each(s,'$.optional.freeReason.attempts')) served`},
 // New offers recorded by one search for paid work.
 searches:{label:"offerte nuove per ricerca",better:"up",least:60,
  sql:`SELECT started_at,CASE WHEN id NOT LIKE '%-pools-%' THEN COALESCE(json_extract(s,'$.optional.learning.feedback.newLeads'),0) END x,1 served`}
};
export const SELF_SCHEMA=[
 "CREATE TABLE IF NOT EXISTS self_tuning(id INTEGER PRIMARY KEY CHECK(id=1),body TEXT NOT NULL,updated_at INTEGER NOT NULL)",
 `CREATE TABLE IF NOT EXISTS self_experiments(id TEXT PRIMARY KEY,knob TEXT NOT NULL,value TEXT NOT NULL,previous TEXT NOT NULL,
  started_at INTEGER NOT NULL,ended_at INTEGER,outcome TEXT NOT NULL CHECK(outcome IN ('running','adopted','kept','stopped')),result TEXT)`,
 // The next trial the daily review asked for. It has its own row, so that the review never touches a trial in progress.
 "CREATE TABLE IF NOT EXISTS self_wish(id INTEGER PRIMARY KEY CHECK(id=1),knob TEXT NOT NULL,value TEXT NOT NULL,why TEXT NOT NULL,engines TEXT NOT NULL,asked_at INTEGER NOT NULL)"
];
const hour=3600000,day=24*hour,again=14*day;
// Hours alternate, and swap on the next day, so that both values meet the same times of day.
export const armAt=time=>(Math.floor(time/hour)+Math.floor(time/day))%2?"trial":"control";
export const startState=()=>({values:Object.fromEntries(Object.entries(KNOBS).map(([k,x])=>[k,x.values[0]])),trial:null,tested:{}});
// Anything unknown in the database falls back to the starting value.
export function readState(body){
 const state=startState();let saved;try{saved=JSON.parse(body)}catch{return state}
 for(const [k,x] of Object.entries(KNOBS))if(x.values.includes(saved?.values?.[k]))state.values[k]=saved.values[k];
 const t=saved?.trial;if(t&&Object.hasOwn(KNOBS,t.knob)&&KNOBS[t.knob].values.includes(t.value)&&Number.isFinite(t.since))state.trial=t;
 for(const [k,at] of Object.entries(saved?.tested??{}))if(Number.isFinite(at))state.tested[k]=at;
 return state;
}
export function settingsAt(state,now){
 return state.trial&&armAt(now)==="trial"?{...state.values,[state.trial.knob]:state.trial.value}:{...state.values};
}
const mean=a=>a.reduce((n,x)=>n+x,0)/a.length;
const spread=(a,m)=>a.length>1?a.reduce((n,x)=>n+(x-m)**2,0)/(a.length-1)/a.length:0;
const score=(a,b,noise)=>noise>0?(a-b)/Math.sqrt(noise):a===b?0:a>b?9:-9;
// The verdict after a day, or earlier only when the new value does clear harm.
export function judge(rows,measure,age){
 const m=MEASURES[measure],arms={trial:[],control:[]};
 for(const r of rows)if(r.x!=null)arms[armAt(Date.parse(r.started_at))].push(r);
 const {trial:t,control:c}=arms,size=Math.min(t.length,c.length),result={trial:{runs:t.length},control:{runs:c.length}};
 if(size<30)return {outcome:age>=3*day?"kept":null,reason:"too_few_runs",result};
 const xt=t.map(r=>r.x),xc=c.map(r=>r.x),mt=mean(xt),mc=mean(xc),st=mean(t.map(r=>r.served)),sc=mean(c.map(r=>r.served));
 Object.assign(result.trial,{mean:mt,served:st});Object.assign(result.control,{mean:mc,served:sc});
 const sign=m.better==="down"?-1:1,gain=sign*score(mt,mc,spread(xt,mt)+spread(xc,mc));
 const serving=score(st,sc,spread(t.map(r=>r.served),st)+spread(c.map(r=>r.served),sc));
 if(gain<-3||serving<-3)return {outcome:"stopped",reason:"worse",result};
 if(age<day||size<m.least)return {outcome:age>=3*day?"kept":null,reason:"too_few_runs",result};
 const clear=gain>1.96&&sign*(mt-mc)>=.1*Math.abs(mc)&&st>=.97*sc;
 return {outcome:clear?"adopted":"kept",reason:clear?"better":"no_clear_gain",result};
}
// Every listed value that is not in use, on trial or tried in the last two weeks.
export const openTrials=(state,now)=>Object.entries(KNOBS).flatMap(([knob,x])=>x.values.filter(value=>value!==state.values[knob]&&
 !(state.trial?.knob===knob&&state.trial.value===value)&&!(now-state.tested[knob+":"+value]<again)).map(value=>({knob,value})));
const same=(a,b)=>a.knob===b?.knob&&String(a.value)===String(b?.value);
// The daily review's choice comes first, as long as it is still one of the open trials. Otherwise the list goes on in order.
function next(state,now,wish){
 const open=openTrials(state,now),asked=open.find(x=>same(x,wish)),pick=asked??open[0];
 return pick?{...pick,since:Math.ceil(now/hour)*hour,by:asked?"review":"list"}:null;
}
// What the review needs to choose: the open trials and how the finished ones went.
export async function trialChoices(db,now=Date.now()){
 const [saved,list]=await db.batch([db.prepare("SELECT body FROM self_tuning WHERE id=1"),db.prepare("SELECT knob,value,previous,outcome,result FROM self_experiments WHERE ended_at IS NOT NULL ORDER BY ended_at DESC LIMIT 6")]);
 return {open:openTrials(readState(saved.results?.[0]?.body),now),past:list.results??[]};
}
export async function saveWish(db,{knob,value,why},engines,now=Date.now()){
 await db.prepare("INSERT INTO self_wish VALUES(1,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET knob=excluded.knob,value=excluded.value,why=excluded.why,engines=excluded.engines,asked_at=excluded.asked_at")
  .bind(knob,String(value),why,JSON.stringify(engines),now).run();
}
export async function tuneRound(db,now=Date.now()){
 const row=await db.prepare("SELECT body FROM self_tuning WHERE id=1").first(),state=readState(row?.body),writes=[];
 let done=null;
 if(state.trial){
  const {knob,value,since,by="list"}=state.trial,measure=KNOBS[knob].measure;
  const rows=(await db.prepare(`${MEASURES[measure].sql} FROM (SELECT id,started_at,CASE WHEN json_valid(summary) THEN summary ELSE '{}' END s FROM agent_runs
   WHERE started_at>=? AND id LIKE 'cron-%' AND status='research_complete')`).bind(new Date(since).toISOString()).all()).results??[];
  const verdict=judge(rows,measure,now-since);
  if(!verdict.outcome)return {status:"running",knob,value,...verdict.result};
  done={knob,value,previous:state.values[knob],...verdict};
  if(verdict.outcome==="adopted"){state.tested[knob+":"+state.values[knob]]=now;state.values[knob]=value}
  state.tested[knob+":"+value]=now;state.trial=null;
  writes.push(db.prepare("UPDATE self_experiments SET ended_at=?,outcome=?,result=? WHERE id=?")
   .bind(now,verdict.outcome,JSON.stringify({reason:verdict.reason,by,...verdict.result}),knob+":"+value+":"+since));
 }
 state.trial=next(state,now,await db.prepare("SELECT knob,value FROM self_wish WHERE id=1").first());
 if(state.trial){
  const {knob,value,since}=state.trial;
  writes.push(db.prepare("INSERT OR IGNORE INTO self_experiments(id,knob,value,previous,started_at,outcome) VALUES(?,?,?,?,?,'running')")
   .bind(knob+":"+value+":"+since,knob,String(value),String(state.values[knob]),since));
 }
 if(writes.length||!row){
  writes.push(db.prepare("INSERT INTO self_tuning VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET body=excluded.body,updated_at=excluded.updated_at").bind(JSON.stringify(state),now));
  await db.batch(writes);
 }
 return {status:done?done.outcome:state.trial?"started":"idle",...(done??state.trial??{})};
}
export async function tuningSnapshot(db){
 const [saved,list,asked]=await db.batch([db.prepare("SELECT body FROM self_tuning WHERE id=1"),db.prepare("SELECT * FROM self_experiments ORDER BY started_at DESC LIMIT 8"),db.prepare("SELECT * FROM self_wish WHERE id=1")]);
 const state=readState(saved.results?.[0]?.body),w=asked.results?.[0],waiting=w&&openTrials(state,Date.now()).some(x=>same(x,w));
 return {wish:waiting?{label:KNOBS[w.knob].label,unit:KNOBS[w.knob].unit,value:w.value,why:w.why,engines:JSON.parse(w.engines),asked_at:w.asked_at}:null,
  values:Object.entries(KNOBS).map(([k,x])=>({label:x.label,unit:x.unit,value:state.values[k],start:x.values[0]})),
  experiments:(list.results??[]).map(r=>({label:KNOBS[r.knob]?.label??r.knob,unit:KNOBS[r.knob]?.unit??null,value:r.value,previous:r.previous,started_at:r.started_at,ended_at:r.ended_at,outcome:r.outcome,
   by:(r.result?JSON.parse(r.result).by:r.outcome==="running"?state.trial?.by:null)??"list",measure:MEASURES[KNOBS[r.knob]?.measure]?.label??null,result:r.result?JSON.parse(r.result):null}))};
}

