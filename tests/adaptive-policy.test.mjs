import test from "node:test";
import assert from "node:assert/strict";
import {specialize} from "../src/adaptive-policy.mjs";
import {selectJobs} from "../src/silicon-wage.mjs";
test("reliable source ranks ahead of repeated failures",()=>{
 const history=Array.from({length:10},()=>({summary:JSON.stringify({sources:[{source:"githubissues",ok:false},{source:"github",ok:true}]})}));
 assert.equal(specialize("Crypto Work",["githubissues","github"],history)[0],"github");
});
test("dynamic jobs filter unsafe IDs and unrelated work",()=>{
 const jobs=selectJobs([{name:"Silicon Wage",data:{jobs:[{id:"J08",title:"Identify 20 companies (round 4)"},{id:"../bad",title:"Identify 20 companies"},{id:"other",title:"Unrelated"}]}}]);
 assert.deepEqual(jobs,["J08","P5B04DDEB"]);
});
