import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {onRequestPost} from "../functions/api/minimum.js";
import {filterReason,readMinimum,readMinimums,worthIt} from "../src/opportunity-value.mjs";
const row=(minor,currency="USD",decimals=2,reasons=["account_needed"])=>({reward_minor:minor,currency,currency_decimals:decimals,reasons});
test("an offer passes only with a known value above the minimum and a sure payment",()=>{
 assert.equal(filterReason(row(66000),20),null);
 assert.equal(filterReason(row(10000,"USD",6),20),"too_small"); // One cent on Taskmarket, not a hundred dollars.
 assert.equal(filterReason(row(20,"EUR",0),20),null);
 assert.equal(filterReason(row(null,null,null),20),"value_unknown");
 assert.equal(filterReason(row(66000,"FLAPJAX"),20),"value_unknown");
 assert.equal(filterReason(row(100000,"USD",2,["payer_not_confirmed"]),20),"payment_unsure");
 assert.equal(filterReason(row(100000,"USD",2,["reward_not_fixed"]),20),"payment_unsure");
 assert.equal(filterReason(row(10000,"USD",2,["prize_contest","requires_person"]),20),"requires_person");
 for(const x of [{amount:"x",currency:"USD"},{amount:null,currency:"EUR"},{amount:0,currency:"EUR"},{amount:5,currency:"constructor"}])assert.equal(worthIt(x,0).reason,"value_unknown",JSON.stringify(x));
 assert.deepEqual(worthIt({amount:10,currency:"DOGE"},1,{DOGE:.2}),{ok:true,eur:2,reason:null});
});
test("Master's minimum is saved per kind and nothing else can be written",async()=>{
 const d=database(),env={DB:d,AION_VIEW_TOKEN:"t"},post=(body,token="t")=>onRequestPost({env,request:new Request("https://x/api/minimum",{method:"POST",headers:{Authorization:"Bearer "+token},body:JSON.stringify(body)})});
 d.sql.exec("DROP TABLE value_minimums");
 assert.deepEqual(await readMinimums(d),{jobs:20,pools:5});
 assert.equal((await post({kind:"jobs",eur:100},"no")).status,401);
 for(const x of [{kind:"jobs",eur:3},{kind:"jobs",eur:"50"},{kind:"toString",eur:50},null])assert.equal((await post(x)).status,400);
 assert.equal((await post({kind:"jobs",eur:100})).status,200);
 assert.equal(await readMinimum(d),100);assert.equal(await readMinimum(d,"pools"),5);
});

