import {test} from "node:test";
import assert from "node:assert/strict";
import {departmentRoles,planSustainability} from "./energy-funding.mjs";
test("thirty unique energy and funding roles",()=>assert.equal(new Set(departmentRoles.map(r=>r.id)).size,30));
test("no speculative revenue or automatic spending",()=>{const r=planSustainability({ledger:{verifiedReceiptMicros:0,committedCostMicros:0},opportunities:[{upfrontCost:0}]});assert.equal(r.funding.length,0);assert.equal(r.budget.unallocatedMicros,0);assert.equal(r.budget.automaticSpending,false);});
