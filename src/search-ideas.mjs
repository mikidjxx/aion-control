import {routeAgentReview} from "./agent-review-router.mjs";
// When few pages are waiting, an engine without a published daily limit proposes new searches. It sees which of
// its earlier ones found something. An idea is only words to search for: the pages found get the usual checks.
export const IDEAS_SCHEMA=`CREATE TABLE IF NOT EXISTS pool_ideas(
 query TEXT PRIMARY KEY,engine TEXT NOT NULL,created_at INTEGER NOT NULL,read_at INTEGER,found INTEGER) WITHOUT ROWID`;
// One batch counts as one query, so the caller's own tables can be created with this one.
export async function ideasSchema(db,others=[]){
 await db.batch([...others,IDEAS_SCHEMA].map(sql=>db.prepare(sql)));
 await db.prepare("CREATE INDEX IF NOT EXISTS pool_ideas_read ON pool_ideas(read_at,created_at)").run();
}
// Reserved while read, so that two agents never search for the same words.
export const takeIdeas=async(db,limit,now)=>limit<1?[]:((await db.prepare(`UPDATE pool_ideas SET read_at=? WHERE query IN
 (SELECT query FROM pool_ideas WHERE read_at IS NULL ORDER BY created_at LIMIT ?) RETURNING query`).bind(now,limit).all()).results??[]).map(r=>r.query);
export const saveFound=(db,rows)=>db.prepare("UPDATE pool_ideas SET found=json_extract(j.value,'$.found') FROM json_each(?) j WHERE pool_ideas.query=json_extract(j.value,'$.query')").bind(JSON.stringify(rows)).run();
export function ideasBrief(past,lessons={done:[],discarded:[]},learned={queries:[],obstacles:[]}){
 const results=new Map(learned.queries.map(q=>[q.query,q]));
 return {items:[{}],memory:"studio",about:"Distribuzioni gratuite di criptovalute a un indirizzo pubblico, senza registrazione, che ammettono richieste automatiche",messages:[
  {role:"system",content:"Proponi ricerche, due in inglese e una in un'altra lingua diffusa, per trovare pagine che danno criptovalute gratis chiedendo soltanto un indirizzo pubblico Ethereum o compatibile, Solana, Bitcoin, Tron o Dogecoin: faucet su mainnet, estrazioni gratuite, premi, distribuzioni. Cerca due cose: premi ed estrazioni da almeno 5 euro a persona, e faucet anche piccoli che un programma può usare da solo, senza captcha. Escludi testnet, casinò, depositi e registrazioni. Le ricerche girano su un motore di ricerca web: usa da 3 a 8 parole precise. Cambia parole, rete e tipo di pagina rispetto alle ricerche già fatte e segui la direzione di quelle con pagine utili: contano le utili, non le trovate. Scegli parole che evitino gli ostacoli più frequenti. Impara dalle scelte della persona: cerca pagine simili a quelle eseguite ed evita siti, reti e motivi di quelle scartate (no_wallet: non ha quel wallet, too_small: paga troppo poco, untrusted: non si fida, broken: non funziona, low_value: chiede il tempo di una persona e paga poco, value_unknown: chiede il tempo di una persona e non dice quanto paga). Una delle tre ricerche riguarda sempre servizi che ammettono espressamente richieste automatiche (API pubblica o bot ammessi) e pagano direttamente a un indirizzo. Rispondi con un solo oggetto JSON: {\"queries\":[tre ricerche nuove]}."},
  {role:"user",content:JSON.stringify({gia_fatte:past.map(r=>{const x=results.get(r.query);return {ricerca:r.query,trovate:r.found??0,...(x?{controllate:x.judged,utili:x.good,...(x.why?{ostacolo:x.why}:{})}:{})}}),ostacoli_frequenti:learned.obstacles.map(x=>x.reason),eseguite:lessons.done,scartate:lessons.discarded})}],
  parse(value){
   let x;try{x=JSON.parse(String(value).trim().replace(/^\x60{3}(?:json)?\s*/i,"").replace(/\s*\x60{3}$/,""))}catch{throw Error("invalid_response")}
   const known=new Set(past.map(r=>r.query));
   const queries=[...new Set((Array.isArray(x?.queries)?x.queries:[]).filter(q=>typeof q==="string").map(q=>q.toLowerCase().replace(/\s+/g," ").trim()))]
    .filter(q=>/^[\p{L}\p{N}][\p{L}\p{M}\p{N} -]{4,79}$/u.test(q)&&q.includes(" ")&&!/testnet|devnet|goerli|sepolia|holesky|amoy|test tokens?|casino|bet\b/.test(q)&&!known.has(q)).slice(0,3);
   if(!queries.length)throw Error("invalid_response");
   return {status:"advice",queries,advice:"Nuove ricerche: "+queries.join(" · "),authorizedAction:false,credited:false};
  }};
}
export async function proposeSearches(env,agent,now,{review=routeAgentReview,enough=6,lessons,learned}={}){
 const db=env.DB,none=status=>({status,attempts:[],authorizedAction:false});
 if((await db.prepare("SELECT COUNT(*) n FROM pool_ideas WHERE read_at IS NULL").first()).n>=enough)return none("enough_ideas");
 const past=(await db.prepare("SELECT query,found FROM pool_ideas WHERE read_at IS NOT NULL ORDER BY read_at DESC LIMIT 40").all()).results??[];
 const r=await review(env,agent,ideasBrief(past,lessons,learned),{steady:"only",turn:Math.floor(now/60000),remember:false});
 if(r.status!=="advice")return r;
 await db.batch([db.prepare("INSERT OR IGNORE INTO pool_ideas(query,engine,created_at) SELECT value,?,? FROM json_each(?)").bind(r.provider,now,JSON.stringify(r.queries)),
  db.prepare("DELETE FROM pool_ideas WHERE read_at<?").bind(now-3*86400000)]);
 return r;
}
