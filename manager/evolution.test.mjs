import {test} from "node:test";
import assert from "node:assert/strict";
import {evaluate,diagnose,proposal} from "./evolution.mjs";
import {route} from "./router.mjs";
const b={accuracy:.8,completion:.7,costUsd:0,latencyMs:1000,violations:0};
test("accept measurable improvement for review only",()=>{
 const p=proposal({id:"1",problem:"latency",change:"cache",baseline:b,candidate:{...b,latencyMs:900},evidence:["benchmark fixture"]});
 assert.equal(p.assessment.eligible,true);assert.equal(p.deploymentAuthorized,false);
});
test("reject regressions and invalid metrics",()=>{
 for(const c of [{...b,accuracy:.7},{...b,costUsd:1},{...b,violations:1},{...b,latencyMs:NaN},b])assert.equal(evaluate(b,c).eligible,false);
});
test("diagnose observed failures",()=>assert.deepEqual(diagnose([{failure:"timeout"},{failure:"timeout"},{failure:"rejected"}]),[{failure:"timeout",count:2},{failure:"rejected",count:1}]));
test("router respects capability and verified cost",()=>{
 const p={id:"a",enabled:true,zeroCostVerified:true,capabilities:["analysis"]};
 assert.equal(route([p,{...p,id:"b",zeroCostVerified:false}],{capability:"analysis"}).length,1);
 assert.equal(route([p],{capability:"vision"}).length,0);
});
