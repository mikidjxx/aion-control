import {test} from "node:test";
import assert from "node:assert/strict";
import {cycle} from "./engine.mjs";
test("empty cycle",async()=>assert.equal((await cycle()).status,"no_eligible_job"));
const job={id:"a",source:"example",authorized:true,automationAllowed:true,cost:0,rewardUsd:1,minutes:1,description:"public task",publicDataReviewed:true};
const providers=["a","b"].map(id=>({id,enabled:true,zeroCostVerified:true,capabilities:["analysis"],complete:async()=> "advisory fixture"}));
test("integrated advisory cycle",async()=>{const r=await cycle({jobs:[job],providers});assert.equal(r.status,"reviewed_proposal");assert.equal(r.executionAuthorized,false);});
test("no disclosure without review",async()=>assert.equal((await cycle({jobs:[{...job,publicDataReviewed:false}],providers})).status,"needs_data_review"));
