import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {DatabaseSync} from "node:sqlite";
import {aioncSiteCheck,burnData,sha256,CONTRACT} from "../src/aionc-check.mjs";
const shop=fs.readFileSync(new URL("./site-check-sample.html",import.meta.url),"utf8");
const buyer="0x"+"cd".repeat(20),tx="0x"+"12".repeat(32),code="0x"+"34".repeat(32),t=1_800_000_000_000,buyers=[await sha256(buyer)],good=await burnData(code);
function setup(){
 const db=new DatabaseSync(":memory:");
 const prepare=sql=>{let v=[];return {bind(...x){v=x;return this},async run(){return {meta:{changes:Number(db.prepare(sql).run(...v).changes)}}},async first(){return db.prepare(sql).get(...v)??null}}};
 return {db,env:{DB:{prepare}}};
}
const html=body=>()=>new Response(body,{headers:{"Content-Type":"text/html"}});
function net({sent={},receipt={status:"0x1"},page=html(shop)}={}){
 const reads=[];
 return Object.assign(async(url,init)=>{
  if(String(url)==="https://sepolia.base.org"){
   const {method}=JSON.parse(init.body);
   return Response.json({result:method==="eth_getTransactionByHash"?sent&&{from:buyer,to:CONTRACT,input:good,...sent}:receipt});
  }
  reads.push(String(url));return page();
 },{reads});
}
const call=async(env,fetcher,body={},now=()=>t)=>{const r=await aioncSiteCheck({env,request:new Request("https://aion.example/api/aionc-check",{method:"POST",body:JSON.stringify({tx,code,url:"shop.example",...body})})},{fetcher,now,buyers});return {status:r.status,...await r.json()}};
test("a burned AIONC gives the report, and asking again gives the same one without reading again",async()=>{
 const {env,db}=setup(),f=net(),first=await call(env,f);
 assert.equal(first.status,200);assert.ok(first.total>0);assert.equal(first.url,"https://shop.example/");
 const again=await call(env,f,{url:"other.example"});
 assert.equal(again.url,first.url);assert.equal(again.repeated,true);assert.equal(f.reads.length,1);
 assert.equal(db.prepare("SELECT count(*) n FROM aionc_checks").get().n,1);
});
test("two requests at the same moment read one page",async()=>{
 let open;const wait=new Promise(done=>open=done),{env}=setup(),f=net({page:()=>wait.then(html(shop))});
 const both=[call(env,f),call(env,f)],early=await Promise.race(both);open();
 assert.equal(early.error,"busy");assert.deepEqual((await Promise.all(both)).map(x=>x.status).sort(),[200,409]);assert.equal(f.reads.length,1);
});
test("wrong payments give nothing",async()=>{
 for(const [name,options,body] of [
  ["other contract",{sent:{to:buyer}}],["other amount",{sent:{input:good.replace("5f5e100","5f5e0ff")}}],["transfer",{sent:{input:good.replace("42966c68","a9059cbb")}}],
  ["wallet outside the trial",{sent:{from:"0x"+"ef".repeat(20)}}],["refused by the network",{receipt:{status:"0x0"}}],["someone else's code",{},{code:"0x"+"35".repeat(32)}]
 ]){const {env}=setup(),f=net(options),r=await call(env,f,body);assert.equal(r.status,402,name);assert.equal(f.reads.length,0,name)}
 const {env}=setup();assert.equal((await call(env,net(),{tx:"0x12"})).status,400);
});
test("a payment not yet confirmed waits",async()=>{
 for(const options of [{sent:null},{receipt:null}]){const {env}=setup(),r=await call(env,net(options));assert.equal(r.status,409);assert.equal(r.error,"payment_pending")}
});
test("a page that cannot be read leaves the payment valid, up to ten tries",async()=>{
 const {env}=setup();
 const bad=await call(env,net({page:()=>new Response("",{status:500})}));
 assert.equal(bad.error,"page_unavailable");assert.equal(bad.paymentStillValid,true);
 assert.equal((await call(env,net({page:html("<html><body><div id=app></div></body></html>")}))).error,"page_needs_scripts");
 assert.equal((await call(env,net())).status,200);
 const other=setup().env;for(let i=0;i<10;i++)await call(other,net({page:()=>new Response("",{status:500})}));
 const f=net();assert.equal((await call(other,f)).status,429);assert.equal(f.reads.length,0);
});
test("an interrupted check can be asked again after a minute",async()=>{
 const {env,db}=setup();await call(env,net({page:()=>new Response("",{status:500})}));
 db.exec(`UPDATE aionc_checks SET busy_until=${t+60000}`);
 assert.equal((await call(env,net())).error,"busy");
 assert.equal((await call(env,net(),{},()=>t+60001)).status,200);
});
