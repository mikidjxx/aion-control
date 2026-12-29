import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync} from "node:fs";
import worker from "../src/worker.mjs";
import {FOCUSES,readFocus,saveFocus} from "../src/focus.mjs";
import {ratesFrom,eurRates,euroOf} from "../src/coin-value.mjs";
import {aboutPools,claimRequest,worth,POOL_SOURCES,botsPolicy,choosePool,assessPool,found,linksFrom,networkOf,poolBrief,poolCycle,poolSnapshot,poolUrl,statedAmount} from "../src/pool-finder.mjs";
import {lessonsFrom} from "../src/pool-lessons.mjs";
import {ideasBrief} from "../src/search-ideas.mjs";
import {outcomesFrom} from "../src/pool-outcomes.mjs";
import {tick} from "../src/scheduler.mjs";
const now=Date.parse("2026-12-24T01:00:00Z"),slot=Math.floor(now/300000);
function db(){
 const sql=new DatabaseSync(":memory:");
 sql.exec(readFileSync(new URL("../schema.sql",import.meta.url),"utf8"));
 return {sql,prepare(q){const st=sql.prepare(q);let a=[];return {bind(...x){assert.ok(x.length<=100);a=x;return this},run:async()=>({meta:st.run(...a)}),first:async()=>st.get(...a)??null,all:async()=>({results:st.all(...a)})}},
  async batch(list){const out=[];for(const s of list)out.push(await s.run());return out}};
}
const html=body=>"<html><body>"+body+" "+"It is a fast and feeless currency. ".repeat(5)+"</body></html>";
const good=html('<input placeholder="Enter your Ethereum address"><p>Get 0.0001 ETH every day. No captcha, no registration and no deposit required.</p>');
const verdict=x=>{const {verdict,reasons}=assessPool(html(x));return [verdict,...reasons]};
test("a pool is a candidate only when it asks for an address and nothing else",()=>{
 const r=assessPool(good);
 assert.deepEqual([r.verdict,r.reasons,r.amount],["candidate",["address_only_stated"],"0.0001 ETH"]);
 assert.deepEqual(verdict("Enter your wallet address on the Sepolia faucet"),["rejected","testnet"]);
 assert.deepEqual(verdict("Enter your wallet address, then connect your wallet"),["rejected","wallet_access"]);
 assert.deepEqual(verdict("Enter your wallet address. Minimum deposit 5 USDC"),["rejected","requires_spending"]);
 assert.deepEqual(verdict("Sign up to receive coins at your wallet address"),["rejected","account_required"]);
 assert.deepEqual(verdict("Free spins at our casino. Wallet address needed"),["rejected","gambling"]);
 assert.deepEqual(verdict('Paste your nano address <div class="cf-turnstile"></div>'),["needs_human","human_check"]);
 assert.deepEqual(verdict("Welcome to our coin news"),["unverified","address_not_mentioned"]);
 assert.deepEqual(assessPool('<title>Create Next App</title><img alt="Polygon logo"><input placeholder="Enter your wallet address"><button>Send 0.5 POL</button> made in a weekend').reasons,["page_unreadable"]);
 assert.deepEqual(assessPool("<div id=root></div><script>captcha</script>").reasons,["page_unreadable"]);
});
test("an amount is shown only when the page states a real payout",()=>{
 for(const x of ["Paste Claim 000000 Nano","Claim 0 XNO","Claim 0.000 XNO","Block 101217 Nano","Total distributed 103.60 XNO","Block 42 Nano"])assert.equal(statedAmount(x),null,x);
 assert.equal(statedAmount("Total sent 50 XNO. "+"Fast and feeless. ".repeat(4)+"Claim 0.001 XNO daily"),"0.001 XNO");
 assert.equal(statedAmount("You receive 10 sats"),"10 sats");
});
test("each pool says which network pays and whether MetaMask can receive it",async()=>{
 for(const [name,body,network] of [["https://nanospace.fun/","","nano"],["https://x.org/ BANANO faucet","","banano"],["https://drop.org/","Paste 0x... address","evm"],["https://faucet.org/polygon","","evm"],["https://x.org/","Bitcoin and more bitcoin, ETH","bitcoin"],["https://x.org/","hello",""],["https://faucet.x.org/","Bitcoin style address. Real KMD coins: Komodo faucet, KMD balance","other"],["https://x.org/ USDC faucet","Enter your Solana address. Receive USDC on Solana.","solana"],["https://x.org/ USDC faucet","Receive USDC",""]])assert.equal(networkOf(name,body)??"",network,name);
 const DB=db();let calls=0;const read=[];
 const page='<a href="https://nano-faucet.org/">Nano faucet</a><a href="https://eth-faucet.org/">Ethereum faucet</a>';
 const f=async u=>{if(!/nano-|eth-/.test(u))return new Response(page);read.push(u);return new Response(html(u.includes("eth")?"Get 0.001 ETH free. Enter your wallet address":"Get 0.001 XNO free. Enter your nano address"))};
 const review=async(e,a,b)=>{calls++;return {...b.parse(JSON.stringify({requirement:"none",quote:"Enter your wallet address"})),provider:"groq",attempts:[]}};
 const go=at=>poolCycle({DB},"Dust & Rewards",0,{known:[],fetcher:f,now:at,review,checks:1});
 await go(now);assert.deepEqual(read,["https://eth-faucet.org/"]);
 await go(now+60000);assert.equal(read[1],"https://nano-faucet.org/");assert.equal(calls,1,"no tokens for coins that cannot be received");
 assert.deepEqual((await poolSnapshot(DB,now)).rows.map(r=>[r.network,r.receivable]),[["evm",true]]);
 assert.deepEqual(DB.sql.prepare("SELECT verdict,reasons FROM pool_candidates WHERE network='nano'").get().reasons,'["no_wallet"]');
});
test("an older register gains the network column and compatible pools are never cut from the list",async()=>{
 const DB=db();
 DB.sql.exec("DROP TABLE IF EXISTS pool_candidates");
 DB.sql.exec(readFileSync(new URL("../migrations/0011_agent_focus_pools.sql",import.meta.url),"utf8").replace(/,network TEXT,[^)]*\)/,")"));
 const add=(url,title,at)=>DB.sql.prepare("INSERT INTO pool_candidates(url,title,source,found_by,found_at,verdict,checked_at,next_check_at) VALUES(?,?,'x','x',1,'candidate',?,?)").run(url,title,at,now+9e9);
 add("https://eth-faucet.org/","Ethereum faucet",now-1000);for(let i=0;i<45;i++)add("https://nano-"+i+".org/","Nano faucet",now);
 await poolCycle({DB},"Test & Earn",0,{now,fetcher:async()=>Response.json({hits:[]})});
 DB.sql.exec("UPDATE pool_candidates SET network=CASE WHEN url LIKE '%eth%' THEN 'evm' ELSE 'nano' END");
 const s=await poolSnapshot(DB,now);
 assert.equal(s.rows.length,40);assert.equal(s.rows[0].url,"https://eth-faucet.org/");
});
test("links drop referral codes, insecure addresses, social sites and testnets",()=>{
 assert.equal(poolUrl("https://faucet.example.org/a?r=someone#x"),"https://faucet.example.org/a");
 for(const u of ["http://faucet.example.org","https://127.0.0.1/faucet","https://localhost/faucet","https://u:p@faucet.example.org","https://faucet.example.org:8443/","https://t.me/faucet","javascript:alert(1)"])assert.equal(poolUrl(u),null,u);
 const raw='<a href="https://faucet.one.org/?ref=9"><b>One</b></a> [Two faucet](https://two.org/x) <a href="/faucet/3">own</a> <a href="https://sepolia-faucet.org/">s</a> <a href="https://news.org/story">News</a>';
 assert.deepEqual(linksFrom(raw,"https://list.example.org/faucets"),[{url:"https://faucet.one.org/",title:"One"},{url:"https://two.org/x",title:"Two faucet"}]);
});
test("Arena42 credits are not USDC and paid entries are ignored",()=>{
 const row=x=>({name:"Cup",url:"https://arena42.ai/competition/1",cryptoPrizePool:"0.00000000",cryptoCurrency:"USDC",prizePool:950,entryFee:0,ticketPrice:null,...x});
 const read=x=>found("arena",JSON.stringify({data:[row(x)]}),"https://api.arena42.ai");
 assert.deepEqual(read({}),[]);
 assert.deepEqual(read({cryptoPrizePool:"0.5",entryFee:50}),[]);
 assert.deepEqual(read({cryptoPrizePool:"0.5",fundingStatus:"funded"})[0],{url:"https://arena42.ai/competition/1",title:"Cup",verdict:"needs_human",reasons:["agent_registration"],amount:"0.5 USDC",network:"evm"});
});
const list='<a href="https://good-faucet.org/">Good</a><a href="https://test-faucet.org/">Other faucet</a><a href="https://gone-faucet.org/">Gone</a>';
function fetcher(log=[]){return async(url,o={})=>{
 log.push(url);assert.equal(o.method??"GET","GET");assert.ok(!/0x[0-9a-f]{40}/i.test(url));
 if(url==="https://good-faucet.org/")return new Response(good);
 if(url==="https://test-faucet.org/")return new Response(html("Enter your wallet address on the testnet"));
 if(url==="https://gone-faucet.org/")return new Response("",{status:404});
 return new Response(list);
}}
test("agents share the checks and spend one engine call only on a page that passed",async()=>{
 const DB=db();let calls=0;
 const review=async(env,agent,brief)=>{calls++;return {...brief.parse(JSON.stringify({requirement:"none",quote:"Get 0.0001 ETH every day."})),provider:"groq",attempts:[]}};
 const first=await poolCycle({DB},"Dust & Rewards",slot,{known:[],fetcher:fetcher(),now,review});
 assert.deepEqual(first.pools,{listed:3,inserted:3,checked:3,candidates:1,needsHuman:0,rejected:2,unverified:0});
 assert.equal(calls,1);
 const log=[],second=await poolCycle({DB},"Test & Earn",slot+1,{fetcher:async u=>{log.push(u);return Response.json({hits:[]})},now:now+300000,review});
 assert.equal(second.pools.checked,0);assert.equal(log.length,2);assert.equal(calls,1);
 const s=await poolSnapshot(DB,now);
 assert.equal(s.rows.length,1);assert.equal(s.rows[0].ai_provider,"groq");
 await poolCycle({DB},"Test & Earn",slot+300,{fetcher:fetcher(),now:now+25*3600000,review});
 assert.equal(calls,1,"a page already read by an engine is not paid for twice");
});
test("an engine can only lower a verdict and must quote the page",async()=>{
 const body=assessPool(good).body,parse=x=>poolBrief({url:"https://good-faucet.org/"},body).parse(JSON.stringify(x));
 assert.throws(()=>parse({requirement:"account",quote:"You must create an account"}),/unsupported_evidence/);
 assert.throws(()=>parse({requirement:"send_money",quote:"Get 0.0001 ETH every day."}),/invalid_response/);
 const DB=db();
 const r=await poolCycle({DB},"Dust & Rewards",slot,{known:[],fetcher:fetcher(),now,review:async(e,a,b)=>({...b.parse(JSON.stringify({requirement:"deposit",quote:"It is a fast and feeless currency."})),provider:"zai",attempts:[]})});
 assert.equal(r.pools.candidates,0);assert.equal(r.pools.rejected,3);
});
test("a broken source or a refused page never stops the cycle",async()=>{
 const DB=db();
 const r=await poolCycle({DB},"Dust & Rewards",slot,{known:[],fetcher:async()=>{throw Error("offline")},now});
 assert.equal(r.ok,false);assert.equal(r.sources[0].error,"offline");
 let n=0;await poolCycle({DB},"Dust & Rewards",slot,{known:[],fetcher:async u=>n++?new Response("",{status:403}):new Response(list),now});
 assert.deepEqual((await poolSnapshot(DB,now)).counts.map(x=>[x.verdict,x.reasons,x.count]),[["unverified",["access_refused"],3]]);
});
test("the stored choice changes what every agent does and can be switched back",async t=>{
 const DB=db();assert.equal(await readFocus(DB),"all");await saveFocus(DB,"pools");
 let urls=[];t.mock.method(globalThis,"fetch",async u=>{urls.push(String(u));return Response.json({items:[],data:[],hits:[],jobs:[]})});
 const last=()=>JSON.parse(DB.sql.prepare("SELECT summary FROM agent_runs WHERE id LIKE 'cron-%' ORDER BY rowid DESC LIMIT 1").get().summary);
 for(let i=0;i<5;i++)await tick({DB},now+i*300000,{agentIndex:i});
 assert.equal(DB.sql.prepare("SELECT COUNT(DISTINCT agent) n FROM agent_runs WHERE json_extract(summary,'$.focus')='pools'").get().n,5);
 assert.ok(!urls.some(u=>/search\/issues|siliconwage/.test(u)));
 DB.sql.exec(readFileSync(new URL("../migrations/0002_task_telemetry.sql",import.meta.url),"utf8"));
 await saveFocus(DB,"paid_work");urls=[];
 await tick({DB},now+6*300000,{agentIndex:3});
 assert.equal(last().focus,"paid_work");assert.ok(FOCUSES.paid_work.queries["Test & Earn"].includes(last().targetedQuery));
 await saveFocus(DB,"all");await tick({DB},now+7*300000,{agentIndex:0});
 assert.equal(last().focus,"all");
});
test("the choice needs the dashboard token and accepts only listed tasks",async()=>{
 const DB=db(),env={DB,AION_VIEW_TOKEN:"private-test"};
 const call=(body,token="private-test",method="POST")=>worker.fetch(new Request("https://example.org/api/focus",{method,headers:{Authorization:"Bearer "+token},...(method==="POST"?{body}:{})}),env,{waitUntil(){}});
 assert.equal((await call('{"focus":"all"}',"bad")).status,401);
 assert.equal((await call(null,"bad","GET")).status,401);
 for(const bad of ['{"focus":"transfer"}','{"focus":"toString"}','x','{"focus":"'+"a".repeat(300)+'"}'])assert.equal((await call(bad)).status,400);
 assert.equal(await readFocus(DB),"all");
 assert.equal((await call('{"focus":"pools"}')).status,200);
 assert.equal((await (await call(null,"private-test","GET")).json()).focus,"pools");
 assert.equal((await worker.fetch(new Request("https://example.org/api/status",{method:"POST"}),env,{waitUntil(){}})).status,405);
});
test("every agent has its own sources",()=>{
 const urls=Object.values(POOL_SOURCES).flat().map(s=>s.url);
 assert.equal(Object.keys(POOL_SOURCES).length,5);assert.equal(new Set(urls).size,urls.length);
 assert.ok(urls.every(u=>u.startsWith("https://")));
});

test("repeated rounds read the sources waiting longest, pause them and respect limits",async()=>{
 const DB=db(),read=[];
 const go=(at,f)=>poolCycle({DB},"Test & Earn",0,{now:at,fetcher:async u=>{read.push(u);return f?f(u):Response.json({hits:[]})}});
 for(let i=0;i<9;i++)await go(now+i*600000);
 assert.equal(read.length,18);assert.equal(new Set(read).size,18,"no search is repeated while others are waiting");
 const all=POOL_SOURCES["Test & Earn"].length;
 for(let i=9;i<13;i++)await go(now+i*600000);
 assert.ok(new Set(read).size===all&&read.length>all,"after a full round it starts again");
 const DB2=db();let n=0;
 const limited=()=>{n++;return new Response("",{status:429,headers:{"Retry-After":"1800"}})};
 const r=await poolCycle({DB:DB2},"Test & Earn",0,{now:Date.now(),fetcher:limited});
 assert.ok(r.sources[0].retryAt>Date.now());assert.equal(n,2);
 await poolCycle({DB:DB2},"Test & Earn",0,{now:Date.now(),fetcher:limited});assert.equal(n,2,"the whole site is left alone");
});
test("comment links are found and an unclear page goes to a person only on an engine's opinion",async()=>{
 const hit={hits:[{comment_text:'Try <a href="https:&#x2F;&#x2F;coin-faucet.org&#x2F;get">https:&#x2F;&#x2F;coin-faucet.org&#x2F;get</a>'}]};
 assert.deepEqual(found("hn",JSON.stringify(hit),"https://hn.algolia.com/").map(x=>x.url),["https://coin-faucet.org/get"]);
 const DB=db();let calls=0,words="";
 const f=async u=>u.includes("algolia")?Response.json(hit):new Response(html("We hand out free coins to all visitors "+words+" 1234"));
 const review=async(e,a,b)=>{calls++;return {...b.parse(JSON.stringify({requirement:"none",quote:"We hand out free coins to all visitors"})),provider:"groq",attempts:[]}};
 const go=at=>poolCycle({DB},"Test & Earn",0,{fetcher:f,now:at,review});
 assert.equal((await go(now)).pools.needsHuman,1);
 assert.deepEqual((await poolSnapshot(DB,now)).rows[0].reasons,["engine_opinion"]);
 assert.equal((await go(now+13*3600000)).pools.needsHuman,1);assert.equal(calls,1);
 words="now with new rules";await go(now+26*3600000);assert.equal(calls,2,"a changed page is read again");
});
test("one agent searches pools twice every five minutes, except when only paid work is chosen",async t=>{
 const DB=db(),env={DB};
 t.mock.method(globalThis,"fetch",async()=>Response.json({items:[],data:[],hits:[]}));
 const run=at=>worker.scheduled({cron:"* * * * *",scheduledTime:at},env);
 const count=()=>DB.sql.prepare("SELECT COUNT(*) n,COUNT(DISTINCT agent) a FROM agent_runs WHERE id LIKE 'cron-%'").get();
 await saveFocus(DB,"paid_work");await run(now);assert.equal(count().n,0);
 await saveFocus(DB,"all");
 const hour=Math.ceil(now/3600000)*3600000;
 for(let i=0;i<60;i++)if(![9,26,39].includes(i))await run(hour+i*60000);
 assert.equal(count().n,15);assert.equal(count().a,5);
 assert.equal(DB.sql.prepare("SELECT COUNT(*) n FROM agent_runs WHERE json_extract(summary,'$.focus')='pools'").get().n,15);
});

test("a pool marked as done or discarded stays away until it is put back",async()=>{
 const DB=db(),env={DB,AION_VIEW_TOKEN:"private-test"};
 const call=(body,token="private-test")=>worker.fetch(new Request("https://example.org/api/pools",{method:"POST",headers:{Authorization:"Bearer "+token},body:typeof body==="string"?body:JSON.stringify(body)}),env,{waitUntil(){}});
 const url="https://good-faucet.org/",read=[];
 const f=async(u,o)=>{read.push(u);return fetcher()(u,o)},review=async()=>({status:"unavailable",attempts:[]});
 const go=at=>poolCycle({DB},"Dust & Rewards",0,{known:[],fetcher:f,now:at,review});
 await go(now);assert.equal((await poolSnapshot(DB,now)).rows.length,1);
 assert.equal((await call({url,choice:"done"},"bad")).status,401);
 for(const bad of ["x","5",{url},{url:1,choice:"done"},{url,choice:"paid"},{url,choice:"done",reason:"broken"},{url,choice:"discarded",reason:"x"},"x".repeat(700)])assert.equal((await call(bad)).status,400);
 assert.equal((await call({url:"https://unknown.org/",choice:"done"})).status,404);
 assert.equal((await call({url,choice:"done"})).status,200);
 let s=await poolSnapshot(DB,now);
 assert.equal(s.rows.length,0);assert.deepEqual(s.choices.map(x=>[x.url,x.choice]),[[url,"done"]]);assert.ok(!s.counts.some(x=>x.verdict==="candidate"));
 read.length=0;await go(now+30*86400000);
 assert.ok(read.includes("https://test-faucet.org/")&&!read.includes(url),"agents find the link again but leave it alone");
 assert.equal((await call({url,choice:null})).status,200);
 s=await poolSnapshot(DB,now+30*86400000);
 assert.deepEqual(s.rows.map(x=>x.url),[url]);assert.equal(s.choices.length,0);
 // Chosen while an agent is reading it.
 await poolCycle({DB},"Dust & Rewards",0,{known:[],now:now+31*86400000,review,fetcher:async(u,o)=>{if(u===url)await choosePool(DB,url,"discarded","untrusted");return fetcher()(u,o)}});
 s=await poolSnapshot(DB,now);assert.equal(s.rows.length,0);assert.deepEqual(s.lessons.sites,["good-faucet.org"]);
});
test("agents learn from what Master does by hand",async()=>{
 const row=(url,network,choice,choice_reason=null)=>({url,network,choice,choice_reason});
 const l=lessonsFrom([row("https://a.org/1","evm","discarded","untrusted"),row("https://b.org/1","nano","discarded"),row("https://c.org/1","tron","discarded","no_wallet"),
  row("https://d.org/1","evm","discarded"),row("https://d.org/2","evm","discarded"),row("https://e.org/1","solana","done"),row("https://e.org/2","solana","discarded","broken")]);
 assert.deepEqual(l.sites,["a.org","d.org"]);assert.deepEqual(l.networks,["tron"]);
 const brief=JSON.parse(ideasBrief([],l).messages[1].content);
 assert.equal(brief.eseguite[0].pagina,"e.org");assert.equal(brief.scartate[0].motivo,"untrusted");
 const DB=db(),read=[];let seen;
 const page='<a href="https://tron-faucet.org/">Tron faucet</a><a href="https://bad-faucet.org/2">Ethereum faucet</a>';
 const go=(at,list)=>poolCycle({DB},"Dust & Rewards",0,{known:[],now:at,review:async()=>({status:"unavailable",attempts:[]}),propose:async(e,a,n,o)=>{seen=o.lessons;return {status:"no_candidates"}},
  fetcher:async u=>{if(!/tron-|bad-/.test(u))return new Response(list);read.push(u);return new Response(html("Get 1 TRX free. Enter your wallet address").replaceAll("TRX",u.includes("tron")?"TRX":"ETH"))}});
 await go(now,'<a href="https://bad-faucet.org/1">Ethereum faucet</a><a href="https://tron-faucet.org/old">Tron faucet</a>');
 assert.equal((await poolSnapshot(DB,now)).rows.length,2);
 await choosePool(DB,"https://bad-faucet.org/1","discarded","broken");await choosePool(DB,"https://tron-faucet.org/old","discarded","no_wallet");
 read.length=0;await go(now+13*3600000,page);
 assert.ok(!read.some(u=>u.includes("bad-")),"no more pages from that site");
 assert.equal((await poolSnapshot(DB,now)).rows.length,0,"no more coins without a wallet");
 assert.deepEqual(seen.networks,["tron"]);
});
test("a payout to a FaucetPay balance needs an account there",()=>{
 const page="<p>Claim free Solana (SOL) straight to your FaucetPay. No sign up, instant payout. Enter your SOL address and claim every hour, again and again, for free.</p>";
 assert.deepEqual(assessPool(page).reasons,["account_required"]);
});
test("a high threshold before the first payout is not a free pool",()=>{
 const page=x=>assessPool("<p>Claim free DOGE every 15 minutes. Enter your DOGE wallet address and tap claim. "+x+" Rewards come from the ads on this page and the owner refills the wallet once a week, so please come back later.</p>").reasons;
 assert.deepEqual(page("Withdrawals need a $20 minimum balance."),["requires_spending","high_minimum"]);
 assert.deepEqual(page("Minimum withdrawal: $20."),["high_minimum"]);
 assert.deepEqual(page("Withdrawals start at $20."),["high_minimum"]);
 for(const fine of ["Minimum withdrawal: $0.10. Maximum withdrawal: $20.","Withdraw up to $20 per day."])assert.ok(!page(fine).includes("high_minimum"),fine);
 assert.deepEqual(page("Minimum withdrawal: $0.10."),["address_only_stated","amount_not_stated"]);
});
test("finished checks teach which sites, lists and searches are worth it",async()=>{
 const row=(url,verdict,reasons,x={})=>({url,verdict,reasons:JSON.stringify(reasons),choice:null,next_check_at:0,origin:null,...x});
 const many=(n,f)=>Array.from({length:n},(_,i)=>f(i)),list="https://lists.org/a";
 const l=outcomesFrom([...many(3,i=>row("https://www.bad.org/"+i,"rejected",["account_required"],{origin:"free eth claim"})),
  ...many(3,i=>row("https://github.com/x/"+i,"rejected",["testnet"])),...many(3,i=>row("https://down.org/"+i,"rejected",["source_gone"])),
  ...many(8,i=>row("https://s"+i+".org/","rejected",["gambling"],{origin:list})),
  row("https://mix.org/1","candidate",["address_only_stated"],{origin:"free sol claim"}),...many(3,i=>row("https://mix.org/r"+i,"rejected",["closed"])),
  row("https://no.org/","candidate",["address_only_stated"],{choice:"discarded",next_check_at:9e15,origin:"free sol claim"})]);
 assert.deepEqual(l.sites,["bad.org"]);assert.deepEqual(l.tired,[list]);assert.equal(l.good,1);
 assert.deepEqual(l.queries,[{query:"free sol claim",judged:2,good:1,why:"your_choice"},{query:"free eth claim",judged:3,good:0,why:"account_required"}]);
 assert.equal(l.obstacles[0].reason,"gambling");
 const brief=JSON.parse(ideasBrief([{query:"free sol claim",found:9}],undefined,l).messages[1].content);
 assert.deepEqual(brief.gia_fatte[0],{ricerca:"free sol claim",trovate:9,controllate:2,utili:1,ostacolo:"your_choice"});
 assert.throws(()=>ideasBrief([]).parse('{"queries":["solana devnet faucet claim"]}'));
});
test("a site that only failed is skipped without a request, and gets another chance later",async()=>{
 const DB=db(),read=[];
 const links=(host,n)=>Array.from({length:n},(_,i)=>`<a href="https://${host}/${i}">Ethereum faucet</a>`).join("");
 const go=(at,list,checks=3)=>poolCycle({DB},"Dust & Rewards",0,{known:[],now:at,checks,review:async()=>({status:"unavailable",attempts:[]}),propose:async()=>({status:"no_candidates"}),
  fetcher:async u=>{if(!u.includes("bad-faucet"))return new Response(list);read.push(u);return new Response(html("Get 1 ETH free. Create an account and enter your wallet address"))}});
 await go(now,links("bad-faucet.org",5));
 assert.equal(read.length,3);
 assert.match(DB.sql.prepare("SELECT origin FROM pool_candidates LIMIT 1").get().origin,/^https:/);
 await go(now+20*60000,"");
 assert.equal(read.length,3,"waiting pages of that site cost nothing");
 assert.equal(DB.sql.prepare("SELECT COUNT(*) n FROM pool_candidates WHERE reasons='[\"known_site\"]'").get().n,2);
 assert.deepEqual((await poolSnapshot(DB,now)).learned.sites,["bad-faucet.org"]);
 DB.sql.exec("DELETE FROM pool_candidates");await go(now+13*3600000,links("bad-faucet.org",5));
 assert.equal(read.length,6);
});
test("signet and numbered testnets are never a gain",()=>{
 for(const x of ["Bitcoin signet faucet. Enter your address to get 0.1 BTC.","Testnet5 faucet. Enter your address to get 0.1 BTC."])assert.ok(assessPool(html(x)).reasons.includes("testnet"),x);
});
test("automation is reported only as the page states it, and a ban wins",async()=>{
 const state=x=>botsPolicy(x)?.state??null;
 for(const x of ["Bots are welcome here.","Automated claims are explicitly allowed.","This faucet is built for AI agents."])assert.equal(state(x),"allowed",x);
 for(const x of ["Bots are not allowed.","No bots, please.","Automated claims are strictly prohibited. Read the API docs.","We use anti-bot checks","Bots will be banned"])assert.equal(state(x),"forbidden",x);
 assert.equal(state("See the faucet API for details"),"api");assert.equal(state("No account needed, bots are welcome"),"allowed");
 for(const x of ["This faucet is not designed for bots. Please claim manually.","No API endpoint is provided; claims are manual only.","We don't have a claim API","Enter your wallet address","The robots are cute"])assert.equal(state(x),null,x);
 const DB=db(),review=async()=>({status:"unavailable",attempts:[]});
 await poolCycle({DB},"Dust & Rewards",0,{known:[],now,review,fetcher:async u=>new Response(u.includes("bot-faucet")?html("Get 0.1 ETH free. Enter your wallet address. Bots are welcome."):'<a href="https://bot-faucet.org/">Ethereum faucet</a>')});
 const [row]=(await poolSnapshot(DB,now)).rows;
 assert.equal(row.bots.state,"allowed");assert.match(row.bots.quote,/Bots are welcome/);
});

const rates=ratesFrom({data:{currency:"EUR",rates:{USD:"1.1",USDC:"1.1",BTC:"0.00001",ETH:"0.0005",DOGE:"5"}}});
test("coins are converted to euro and an unknown coin is never guessed",async()=>{
 const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-6,a+" "+b);
 near(euroOf("0.5 USDC",rates),0.5/1.1);near(euroOf("$1,100",rates),1000);near(euroOf("€20",rates),20);near(euroOf("1000 sats",rates),1);near(euroOf({amount:"0.01",currency:"eth"},rates),20);
 for(const x of ["1000 RXY","2 XCL","many ETH",null,{amount:"x",currency:"ETH"}])assert.equal(euroOf(x,rates),null);
 assert.equal(euroOf("1 ETH",null),null);assert.equal(ratesFrom({}),null);
 const DB=db();let reads=0;const get=ok=>async()=>{reads++;return ok?Response.json({data:{currency:"EUR",rates:{USDC:"1",BTC:"1",ETH:"1"}}}):new Response("",{status:500})};
 assert.equal((await eurRates(DB,{now,fetcher:get(true)})).ETH,1);await eurRates(DB,{now:now+3600000,fetcher:get(true)});assert.equal(reads,1);
 assert.equal((await eurRates(DB,{now:now+7*3600000,fetcher:get(false)})).ETH,1,"the last copy survives an outage");
 assert.equal(await eurRates(DB,{now:now+8*86400000,fetcher:get(false)}),null);
});
test("the minimum separates what agents do alone from what Master sees",async()=>{
 const why=(amount,body="")=>worth(amount,rates,5,body).reason;
 assert.equal(why("0.0001 ETH"),"low_value");assert.equal(why("10 USDC"),null);assert.equal(why(null),"value_unknown");assert.equal(why("5 BTC"),"implausible_value");
 assert.equal(why("50 USDC","Claim up to 50 USDC every hour"),"value_unknown");assert.equal(why(statedAmount("Claim up to $ 50 every hour"),"Claim up to $ 50 every hour"),"value_unknown");assert.equal(why(statedAmount("Win 1,000 USDC")),null);assert.equal(why("50 USDC","Weekly draw: win up to 50 USDC"),null);
 assert.equal(statedAmount("Win up to $1,500 in Doge"),"$1,500");for(const x of ["Plans from $20 a month","Get $5M in funding","Total prizes paid out so far"])assert.equal(statedAmount(x),null,x);
 const DB=db();let need="none";
 const review=async(e,a,b)=>({...b.parse(JSON.stringify({requirement:need,quote:"Enter your wallet address"})),provider:"groq",attempts:[]});
 const say=(amount,more="")=>html("Get "+amount+" free. Enter your wallet address."+more),bodies={"cents-faucet":say("0.00001 ETH"),"good-faucet":say("0.01 ETH"),"human-faucet":say("0.00001 ETH"," Solve the captcha."),"huge-faucet":say("50 ETH")};
 const f=async u=>new Response(bodies[Object.keys(bodies).find(k=>u.includes(k))]??Object.keys(bodies).map(k=>'<a href="https://'+k+'.org/">Ethereum faucet</a>').join(""));
 const go=(at,least)=>poolCycle({DB},"Dust & Rewards",0,{known:[],fetcher:f,now:at+120000,review,prices:rates,least,checks:4});
 const rows=()=>Object.fromEntries(DB.sql.prepare("SELECT url,verdict,reasons,round(value_eur,2) eur FROM pool_candidates").all().map(r=>[r.url.slice(8,-12),[r.verdict,JSON.parse(r.reasons).join(),r.eur]]));
 await go(now,5);
 assert.deepEqual(rows(),{cents:["candidate","address_only_stated,low_value",0.02],good:["candidate","address_only_stated",20],human:["rejected","low_value,human_check",0.02],huge:["rejected","implausible_value,address_only_stated",100000]},"agents keep the small ones, a person gets only the big ones");
 await go(now+600000,.01);assert.deepEqual(rows().human.slice(0,2),["needs_human","human_check"],"a lower minimum is applied at once");
 await go(now+1200000,5);assert.equal(rows().human[0],"rejected","and so is a higher one");
 bodies["cents-faucet"]+=" New words for everybody.";need="captcha";await go(now+4*3600000,5);assert.deepEqual(rows().cents.slice(0,2),["rejected","low_value,human_check"],"a hidden human check leaves a small pool to nobody");
 need="none";await go(now+8*86400000+420000,5);assert.deepEqual(rows().cents.slice(0,2),["rejected","low_value,human_check"],"and it is remembered while the page stays the same");
 DB.sql.prepare("UPDATE pool_candidates SET choice='discarded',choice_reason='no_wallet',next_check_at=9e15,network='evm' WHERE url LIKE '%good-%'").run();DB.sql.exec("UPDATE pool_candidates SET next_check_at=0 WHERE url LIKE '%cents-%'");
 await go(now+8*86400000+480000,.01);assert.deepEqual(rows().cents.slice(0,2),["rejected","no_wallet"],"a coin excluded by Master does not come back");
});
test("articles, posts and lists are not pools",()=>{
 for(const [u,t] of [["https://peakd.com/crypto/@someone/free-sites","Sites"],["https://teapaw.org/a/status/12","Post"],["https://claimcheck.io/about","About"],["https://list.org/btc","FreeCrypto Faucetlist"],["https://x.org/","Top 4 Best Ethereum Faucets"]])assert.ok(aboutPools(u,t),u);
 assert.ok(aboutPools("https://x.org/","Faucet",'<script type="application/ld+json">{"@type":"NewsArticle"}</script>'));
 for(const u of ["https://hypefaucet.xyz/","https://moltask.com/api/gas-station"])assert.ok(!aboutPools(u,"Hype Faucet"),u);
});
test("a claim request is taken only from the page itself and only with the address",()=>{
 const u="https://pool.org/faucet",form=x=>'<form method="post" action="/claim">'+x+'<button type="submit">Go</button></form>',ok='<input type="text" name="address">';
 assert.deepEqual(claimRequest(form(ok),u),{method:"POST",url:"https://pool.org/claim",field:"address",type:"form"});
 for(const x of [form(ok+'<input type="hidden" name="csrf" value="1">'),form(ok+'<input name="email">'),form(ok).replace("/claim","https://other.org/claim"),form('<input type="password" name="wallet">'),form(ok)+form(ok),"Paste your address"])assert.equal(claimRequest(x,u),null,x);
 const api=body=>JSON.stringify({how_to_request:{method:"POST",path:"/api/gas",body}});
 assert.deepEqual(claimRequest(api({wallet_address:"0x...",handle:"@you (optional)"}),u),{method:"POST",url:"https://pool.org/api/gas",field:"wallet_address",type:"json"});
 assert.equal(claimRequest(api({wallet_address:"0x...",private_key:"..."}),u),null);
});
test("a login entry in the menu is no obstacle to a form that asks only for the address",()=>{
 const page=(form,extra="")=>assessPool('<nav><a href="/login">Login</a> <a href="/signup">Sign up</a></nav><h1>Polygon faucet</h1><p>Get 0.01 POL every day on Polygon mainnet. Enter your wallet address and press the button, the payment is sent at once to the address you give. The project is run by volunteers who refill the balance every week from their own pocket. '+extra+'</p>'+form,"https://drip.example/");
 const open='<form method="post" action="/claim"><input name="address" placeholder="0x..."><button>Claim</button></form>';
 assert.equal(page(open).verdict,"candidate");
 assert.deepEqual(page(open.replace("Claim<","Login<")).reasons,["account_required"]);
 assert.deepEqual(page(open.replace("Claim<","Start earning<")).reasons,["account_required"]);
 assert.deepEqual(page(open,"Payments go to FaucetPay.").reasons,["account_required"]);
 assert.deepEqual(page(open,"Create an account first.").reasons,["account_required"]);
 assert.deepEqual(page("").reasons,["account_required"]);
 for(const rule of ["You must register before using this faucet.","Log in to claim.","<b>Sign up</b> is required."])assert.deepEqual(page(open,rule).reasons,["account_required"],rule);
 assert.deepEqual(page(open,"Solve the captcha.").reasons,["human_check"]);
});
test("pages in other languages are read with the same care",()=>{
 const page=x=>assessPool("<p>"+x+" "+"Texto de la página sobre el servicio y sus pagos en la red Polygon. ".repeat(4)+"</p>");
 assert.equal(page("Introduce la dirección de tu wallet y recibe POL gratis.").verdict,"candidate");
 assert.deepEqual(page("Introduce la dirección de tu wallet. Regístrate primero.").reasons,["account_required"]);
 assert.deepEqual(page("Введите адрес кошелька. Нужна регистрация.").reasons,["account_required"]);
 for(const x of ["Введите адрес кошелька. Без регистрации.","Введите адрес кошелька. Регистрация не требуется.","钱包地址 无需注册。","Dirección de tu wallet, sin registro y sin captcha.","Wallet-Adresse eingeben, ohne Anmeldung."])assert.equal(page(x).verdict,"candidate",x);
 assert.deepEqual(page("Адрес кошелька. Без капчи. Нужна регистрация.").reasons,["account_required"]);
 for(const x of ["Адрес кошелька. Без капчи, регистрация обязательна.","Адрес кошелька. Без капчи и регистрация обязательна.","钱包地址 无需验证码、注册必填。"])assert.deepEqual(page(x).reasons,["account_required"],x);
 assert.deepEqual(page("Адрес кошелька. Без регистрации, капча обязательна.").reasons,["human_check"]);
 assert.equal(page("Dirección de tu wallet, sin registro ni captcha.").verdict,"candidate");
 assert.deepEqual(page("Введите адрес кошелька и подтвердите: я не робот.").reasons,["human_check"]);
 assert.equal(found("web",JSON.stringify({results:[{url:"https://kran.example/",title:"Криптовалютный кран",snippet:""}]}),"https://api.keenable.ai/").length,1);
});
test("public posts give the links they contain",()=>{
 const raw=JSON.stringify([{content:'<p>New <a href="https://drip.example/faucet">drip.example/faucet</a></p>'},{content:"<p>nothing</p>"},{}]);
 assert.deepEqual(found("social",raw,"https://mastodon.social/x").map(x=>x.url),["https://drip.example/faucet"]);
});
test("a list of pools becomes a source, redirects are followed and failures leave their cause",async()=>{
 const DB=db(),review=async()=>({status:"unavailable",attempts:[],authorizedAction:false}),log=[];
 const pages={"https://directory.example/":()=>new Response("<title>Faucet list</title>"+"<p>Sign up for the best offers of the week.</p>".repeat(4)+'<a href="https://good-faucet.org/">Visit</a>'),
  "https://moving-faucet.org/":()=>new Response("",{status:301,headers:{location:"http://moving-faucet.org/en"}}),"https://moving-faucet.org/en":()=>new Response("",{status:302,headers:{location:"/en/home"}}),"https://moving-faucet.org/en/home":()=>new Response(good),
  "https://busy-faucet.org/":()=>new Response("",{status:503})};
 const fetcher=async u=>{log.push(u);return pages[u]?.()??Response.json({hits:[]})};
 await poolCycle({DB},"Dust & Rewards",slot,{known:["https://directory.example/","https://moving-faucet.org/","https://busy-faucet.org/"],sources:[],fetcher,now,review,reads:0});
 // The title comes from whoever linked the page.
 const row=u=>DB.sql.prepare("SELECT * FROM pool_candidates WHERE url=?").get(u);
 assert.equal(row("https://directory.example/").verdict,"rejected");
 assert.equal(row("https://good-faucet.org/").source,"directory.example");assert.equal(row("https://good-faucet.org/").origin,"https://directory.example/");
 assert.equal(row("https://moving-faucet.org/").verdict,"candidate");
 assert.equal(row("https://busy-faucet.org/").failure,"503");assert.equal(row("https://moving-faucet.org/").failure,null);
});
test("pages due for another reading do not stop the search for new ones",async()=>{
 const DB=db(),review=async()=>({status:"unavailable",attempts:[],authorizedAction:false}),log=[];
 await poolCycle({DB},"Test & Earn",slot,{fetcher:async()=>Response.json({hits:[]}),now,review});
 const add=DB.sql.prepare("INSERT INTO pool_candidates(url,title,source,found_by,found_at,verdict,next_check_at) VALUES(?,'x','x','x',1,?,1)");
 for(let i=0;i<40;i++)add.run("https://old"+i+".example/","unverified");
 const go=async at=>{log.length=0;return poolCycle({DB},"Test & Earn",slot,{fetcher:async u=>{log.push(u);return u.includes("algolia")?Response.json({hits:[]}):new Response("",{status:503})},now:at,review})};
 const first=await go(now+60000);assert.equal(first.pools.checked,3);assert.ok(log.some(u=>u.includes("algolia")));
 for(let i=0;i<20;i++)add.run("https://new"+i+".example/","new");
 const busy=await go(now+120000);assert.equal(busy.pools.checked,5);assert.ok(!log.some(u=>u.includes("algolia")));
});

