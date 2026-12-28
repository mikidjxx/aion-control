import test from "node:test";
import assert from "node:assert/strict";
import {benchmarkFixtures,evaluateFixture} from "../manager/benchmark-fixtures.mjs";
test("synthetic fixtures accept expected answers",()=>{
 for(const f of benchmarkFixtures)assert.equal(evaluateFixture(f.id,f.expected),100);
 assert.equal(evaluateFixture("coding-1","[4, 16]"),100);
 assert.equal(evaluateFixture("logic-1","23"),0);
 assert.equal(evaluateFixture("unknown","22"),null);
 assert.equal(evaluateFixture("logic-1","not JSON"),0);
});
