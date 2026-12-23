import test from "node:test";
import assert from "node:assert/strict";
import {eligibility,settlementCandidate} from "../src/revenue-gate.mjs";
const policy={platform:"test",verifiedByOwner:true,automationAllowed:true};
const task={id:"test-1",platform:"test",currency:"USDC",rewardMinor:100,upfrontCostMinor:0,requiresHumanIdentity:false};
test("eligible authorized zero-cost task",()=>assert.equal(eligibility(task,policy).eligible,true));
test("reject unknown or positive costs",()=>{for(const cost of [undefined,1,-1])assert.equal(eligibility({...task,upfrontCostMinor:cost},policy).eligible,false)});
test("reject missing permission",()=>assert.equal(eligibility(task,{}).eligible,false));
test("receipt alone never credits income",()=>assert.equal(settlementCandidate(task,{transactionHash:"example"}).credited,false));
