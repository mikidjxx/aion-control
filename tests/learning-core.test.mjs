import test from "node:test";import assert from "node:assert/strict";import {learn} from "../src/learning-core.mjs";
const row=(q,n)=>({summary:JSON.stringify({targetedQuery:q,publicLeads:{inserted:n},sources:[{ok:true}]})});
test("explores unseen query",()=>assert.equal(learn(["a","b"],[row("a",5)]).query,"b"));
test("prefers higher yield at equal trials",()=>assert.equal(learn(["a","b"],[row("a",5),row("b",0)]).query,"a"));
test("reward bounded and no spending authorization",()=>{const r=learn(["a"],[row("a",999)]);assert.equal(r.ranking[0].reward,1);assert.equal(r.spendAuthorized,false);assert.equal(r.profitLearning,false)});
