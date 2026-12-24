import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {DatabaseSync} from "node:sqlite";
import {paidSiteCheck,confirmSales,requirements,PRICE} from "../src/paid-api.mjs";
const shop=fs.readFileSync(new URL("./site-check-sample.html",import.meta.url),"utf8"),schema=fs.readFileSync(new URL("../migrations/0001_initial.sql",import.meta.url),"utf8");
const me="0x"+"ab".repeat(20),buyer="0x"+"cd".repeat(20),tx="0x"+"12".repeat(32),t=1_800_000_000_000;
function setup(over={}){
 const db=new DatabaseSync(":memory:");db.exec("PRAGMA foreign_keys=ON");db.exec(schema);
 const prepare=sql=>{let v=[];return {bind(...x){v=x;return this},async run(){return {meta:{changes:Number(db.prepare(sql).run(...v).changes)}}},async first(){return db.prepare(sql).get(...v)??null},async all(){return {results:db.prepare(sql).all(...v)}}}};
 return {db,env:{AION_PAID_API:"true",AION_EVM_ADDRESS:me,DB:{prepare,async batch(x){for(const s of x)await s.run()}},...over}};
}
const sign=(env,change={},auth={})=>{const want=requirements(env);return btoa(JSON.stringify({x402Version:2,accepted:{...want,...change},payload:{signature:"0x1234",authorization:{from:buyer,to:me,value:PRICE,validAfter:"0",validBefore:String(t/1000+90),nonce:"0x"+"34".repeat(32),...auth}}}))};
const call=(env,fetcher,signature,url="shop.example")=>paidSiteCheck({env,request:new Request("https://aion.example/api/site-check?url="+url,{headers:signature?{"PAYMENT-SIGNATURE":signature}:{}})},{fetcher,now:()=>t});
function net({verify={isValid:true},settle={success:true,transaction:tx},page=()=>new Response(shop,{headers:{"Content-Type":"text/html"}}),paid=PRICE}={}){
 const calls=[],answer=v=>{if(v instanceof Error)throw v;return Response.json(v)};
 return Object.assign(async(url,init)=>{
  const u=String(url);calls.push(u);
  if(u.endsWith("/verify"))return answer(verify);
  if(u.endsWith("/settle"))return answer(Array.isArray(settle)?settle.shift():settle);
  if(u.includes("publicnode"))return Response.json({result:{status:"0x1",logs:[{address:"0x833589fcd6edb6e08f4c7c32d4f71b54bda02913",topics:["0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef","0x"+buyer.slice(2).padStart(64,"0"),"0x"+me.slice(2).padStart(64,"0")],data:"0x"+Number(paid).toString(16)}]}});
  return page();
 },{calls});
}
test("nothing is offered, and the address is not shown, while the service is off",async()=>{
 const {env}=setup({AION_PAID_API:"false"}),r=await call(env,net());
 assert.equal(r.status,404);assert.doesNotMatch(await r.text(),/0x/);
});
test("a call without payment gets the price and starts no work",async()=>{
 const {env}=setup(),f=net(),r=await call(env,f);
 assert.equal(r.status,402);
 const offer=JSON.parse(atob(r.headers.get("PAYMENT-REQUIRED")));
 assert.equal(offer.x402Version,2);assert.deepEqual(offer.accepts,[requirements(env)]);assert.deepEqual(f.calls,[]);
});
test("a paid call delivers the check, and becomes income only after the transfer is seen",async()=>{
 const {env,db}=setup(),r=await call(env,net(),sign(env)),body=await r.json();
 assert.equal(r.status,200);assert.equal(body.total,13);assert.equal(JSON.parse(atob(r.headers.get("PAYMENT-RESPONSE"))).transaction,tx);
 const income=()=>db.prepare("SELECT count(*) n,sum(amount_minor) s FROM payments").get();
 assert.equal(income().n,0);
 assert.equal(await confirmSales(env,{fetcher:net({paid:0}),now:t+61000}),0);assert.equal(income().n,0);
 db.exec("UPDATE api_sales SET status='settled'");
 assert.equal(await confirmSales(env,{fetcher:net(),now:t+200000}),20000);
 assert.equal(income().n,1);assert.equal(income().s,20000);
 assert.equal(await confirmSales(env,{fetcher:net(),now:t+400000}),0);
});
test("a payment for another price, address, token or time never reaches the facilitator",async()=>{
 const {env}=setup(),other="0x"+"ef".repeat(20);
 for(const s of [sign(env,{amount:"1"}),sign(env,{payTo:other}),sign(env,{asset:other}),sign(env,{network:"eip155:84532"}),sign(env,{},{to:other}),sign(env,{},{value:"1"}),sign(env,{},{validBefore:String(t/1000+5)}),"rubbish"]){
  const f=net();assert.equal((await call(env,f,s)).status,402);assert.deepEqual(f.calls,[]);
 }
});
test("a refused payment starts no work, and an unreadable page is not charged",async()=>{
 const {env}=setup(),refused=net({verify:{isValid:false,invalidReason:"insufficient_funds"}});
 assert.equal((await call(env,refused,sign(env))).status,402);assert.equal(refused.calls.length,1);
 const blocked=net({page:()=>new Response("",{status:403})}),r=await call(env,blocked,sign(env));
 assert.equal(r.status,422);assert.equal((await r.json()).charged,false);assert.ok(!blocked.calls.some(u=>u.endsWith("/settle")));
});
test("one authorization buys one check",async()=>{
 const {env}=setup();
 const got=await Promise.all([call(env,net(),sign(env)),call(env,net(),sign(env))]);
 assert.deepEqual(got.map(r=>r.status).sort(),[200,409]);
});
test("a pending payment is asked once more, and no result leaves without a payment",async()=>{
 const pending={success:false,errorReason:"settlement_pending",transaction:tx};
 const a=setup();assert.equal((await call(a.env,net({settle:[pending,{success:true,transaction:tx}]}),sign(a.env))).status,200);
 const b=setup(),late=await call(b.env,net({settle:pending}),sign(b.env));
 assert.equal(late.status,502);assert.ok(!("findings" in await late.json()));assert.equal(b.db.prepare("SELECT status FROM api_sales").get().status,"settled");
 const c=setup();assert.equal((await call(c.env,net({settle:new Error("down")}),sign(c.env))).status,502);assert.equal(c.db.prepare("SELECT status FROM api_sales").get().status,"settling");
 const d=setup();assert.equal((await call(d.env,net({settle:{success:false,errorReason:"insufficient_funds",transaction:""}}),sign(d.env))).status,402);
});
