import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync} from "node:fs";
import {claimTick,requestFor} from "../src/address-claim.mjs";
import {POOL_SCHEMA} from "../src/pool-finder.mjs";
const now=Date.parse("2026-12-25T01:03:00Z"),me="0x"+"ab".repeat(20),tx="0x"+"3".repeat(64),day=86400000,url="https://drop.example.org/";
const words="This page pays free USDC on Base to everybody once. Enter your wallet address below and receive 9 USDC. ".repeat(3);
const site=({extra="",form='<form method="post" action="/claim"><input type="hidden" name="t" value="1"><input name="wallet" placeholder="Wallet address"><button>Go</button></form>',proof='<a href="https://basescan.org/tx/'+tx+'">last</a>',bots="Bots are welcome."}={})=>"<html><body><p>"+words+bots+"</p>"+form+proof+extra+"</body></html>";
function world({html=site(),reply=()=>Response.json({tx}),terms=null,old=false,amount="9 USDC",network="evm",env={}}={}){
 const sql=new DatabaseSync(":memory:");sql.exec(POOL_SCHEMA);sql.exec(readFileSync(new URL("../migrations/0023_address_claims.sql",import.meta.url),"utf8"));
 sql.prepare("INSERT INTO pool_candidates(url,title,source,found_by,found_at,verdict,amount,network,checked_at) VALUES(?,'x','x','x',1,'candidate',?,?,1)").run(url,amount,network);
 const DB={prepare(q){let a=[];return {bind(...x){a=x;return this},run:async()=>({meta:sql.prepare(q).run(...a)}),first:async()=>sql.prepare(q).get(...a)??null,all:async()=>({results:sql.prepare(q).all(...a)})}}};
 const w={posts:[],paid:false,sql};
 const fetcher=async(u,o={})=>{
  u=String(u);
  if(u.includes("coinbase"))return Response.json({data:{currency:"EUR",rates:{USDC:"1.1",BTC:"0.00001",ETH:"0.0003"}}});
  if(u.includes("publicnode")){
   const {method,params}=JSON.parse(o.body),mine=params[0]===tx&&w.paid,when=params[0]==="0x2"?now+(w.past?-day:60000):now-(old?90:2)*day;
   return Response.json({result:{eth_getTransactionByHash:{value:w.logs?"0x0":"0x1",to:mine?me:"0x"+"0".repeat(40)},eth_getTransactionReceipt:{status:"0x1",blockNumber:mine?"0x2":"0x1",logs:w.logs??[]},eth_getBlockByNumber:{timestamp:"0x"+Math.floor(when/1000).toString(16)},eth_getTransactionCount:"0x9",eth_getBalance:"0x1",eth_getCode:"0x"}[method]});
  }
  if(o.method==="POST"){w.posts.push([u,o.body]);return reply()}
  if(u===url)return new Response(html);
  if(u.endsWith("/terms")&&terms)return new Response(terms);
  return new Response("",{status:404});
 };
 w.tick=(at=0)=>claimTick({DB,AION_ADDRESS_CLAIMS:"true",AION_EVM_ADDRESS:me,...env},{fetcher,now:now+at});
 w.row=()=>sql.prepare("SELECT * FROM address_claims").get();
 return w;
}
test("a page that passes every check gets the address once and is paid only when the chain says so",async()=>{
 const w=world();await w.tick();
 assert.deepEqual(w.posts,[["https://drop.example.org/claim","t=1&wallet="+me]]);
 assert.equal(w.row().status,"sent");
 w.paid=true;await w.tick(day);
 assert.equal(w.row().status,"paid");
 await w.tick(9*day);assert.equal(w.posts.length,1);
});
test("anything unclear or unwanted stops before the address leaves",async()=>{
 const cases={bots_not_mentioned:{html:site({bots:""})},bots_forbidden:{html:site({extra:'<a href="/terms">Terms</a>'}),terms:"<p>Bots are not allowed here.</p>"},page_unavailable:{html:site({extra:'<a href="/terms">Terms</a>'})},
  human_check:{html:site({extra:'<div class="h-captcha"></div>'})},no_past_payment:{html:site({proof:""})},no_simple_form:{html:site({form:'<form method="post"><input name="wallet"><input type="checkbox" name="agree"></form>'})},
  implausible_value:{amount:"900000 USDC"},no_wallet:{network:"nano"}};
 for(const [reason,options] of Object.entries(cases)){const w=world(options);await w.tick();assert.equal(w.posts.length,0,reason);assert.equal(w.row().reason,reason)}
 const late=world({old:true});await late.tick();assert.equal(late.row().reason,"no_past_payment");
 const off=world({env:{AION_ADDRESS_CLAIMS:"false"}});assert.equal((await off.tick()).status,"off");
 const pause=world({env:{AION_PAUSED:"true"}});assert.equal((await pause.tick()).status,"off");
});
test("a page that Master discarded is never used",async()=>{
 for(const change of ["next_check_at=9000000000000000","choice='discarded'"]){
  const w=world();w.sql.exec("UPDATE pool_candidates SET "+change);await w.tick();
  assert.equal(w.posts.length,0);assert.equal(w.row(),undefined);
 }
});
test("the live page and its rules decide, not an earlier reading",async()=>{
 const linked=extra=>({html:site({extra:'<a href="/terms">Terms</a>'}),terms:"<p>"+"General rules of this page. ".repeat(6)+extra+"</p>"});
 const deposit=world(linked("A minimum deposit is required to receive the reward."));await deposit.tick();
 assert.deepEqual([deposit.row().reason,deposit.posts.length],["requires_spending",0]);
 const fine=world(linked(""));await fine.tick();assert.equal(fine.posts.length,1);
 const tick=world({html:site({form:'<form method="post"><input name="wallet"><input type="checkbox" name="agree" required></form><p>POST /api/claim with JSON {"address": "0x..."}</p>'})});
 tick.sql.exec(`UPDATE pool_candidates SET claim='{"method":"POST","url":"${url}claim","field":"wallet","type":"form"}'`);await tick.tick();
 assert.deepEqual([tick.row().reason,tick.posts.length],["no_simple_form",0]);
});
test("only a transfer above zero proves a past payment",async()=>{
 const transfer="0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef",log=(topic,data)=>({topics:[topic,"0x1","0x2"],data});
 for(const [logs,sent] of [[[log("0x8c5be1e5","0x5")],0],[[log(transfer,"0x0")],0],[[log(transfer,"0x")],0],[[log(transfer,"0x5")],1]]){
  const w=world();w.logs=logs;await w.tick();assert.equal(w.posts.length,sent);
 }
});
test("a login entry in the menu does not stop an address-only form",async()=>{
 const w=world({html:site({extra:"<nav>Login</nav>",form:'<form method="post" action="/claim"><input name="wallet"><button>Go</button></form>'})});await w.tick();assert.equal(w.posts.length,1);
 const account=world({html:site({form:'<form method="post"><input name="wallet"><button>Log in</button></form>'})});await account.tick();
 assert.deepEqual([account.row().reason,account.posts.length],["account_required",0]);
});
test("a small or unknown reward is tried once, without a past payment",async()=>{
 for(const amount of ["0.01 USDC","1000 RXY",null]){
  const w=world({amount,html:site({proof:""}).replaceAll("9 USDC",amount??"free coins"),reply:()=>Response.json({hash:tx.split(":").at(-1)})});await w.tick();await w.tick(2*day);
  assert.equal(w.posts.length,1,amount);
  // The page names one chain, so a bare hash can still be verified.
  assert.match(w.row().tx,/^base:0x/);
 }
});
test("an active account named on the page is not a proof",async()=>{
 const w=world({html:site({proof:"<p>Payer 0x"+"9".repeat(40)+"</p>"})});await w.tick();
 assert.equal(w.row().reason,"no_past_payment");
});
test("the offer is read again and an older transfer never counts",async()=>{
 const more=world({html:site().replaceAll("9 USDC","900000 USDC")});await more.tick();
 assert.deepEqual([more.row().reason,more.posts.length],["implausible_value",0]);
 const w=world();await w.tick();w.paid=true;w.past=true;await w.tick(day);
 assert.equal(w.row().status,"unpaid");
});
test("a refusal or a missing answer is never followed by another request",async()=>{
 for(const [reply,status] of [[()=>new Response("needs funding",{status:503}),"refused"],[()=>{throw Error("timeout")},"sent"]]){
  const w=world({reply});await w.tick();await w.tick(2*day);
  assert.equal(w.posts.length,1);assert.equal(w.row().status,status);
 }
});
test("the address goes only to the page's own host",()=>{
 assert.equal(requestFor('<form method="post" action="https://evil.example/x"><input name="address"></form>',url,me),null);
 assert.equal(requestFor('<form method="post" action="http://drop.example.org/x"><input name="address"></form>',url,me),null);
 assert.equal(requestFor('<p>POST /api/claim with JSON {"address": "0x..."}</p>',url,me).url,url+"api/claim");
});

