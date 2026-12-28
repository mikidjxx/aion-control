import test from "node:test";
import assert from "node:assert/strict";
import {benchmarkWeights,benchmarkScore,rankBenchmarks} from "../manager/benchmark-score.mjs";
const scores=n=>Object.fromEntries(Object.keys(benchmarkWeights).map(k=>[k,n]));
test("benchmark weights and aggregation",()=>{
 assert.equal(Object.values(benchmarkWeights).reduce((a,b)=>a+b,0),100);
 assert.equal(benchmarkScore(scores(80)),80);
 assert.equal(benchmarkScore({...scores(0),reasoning:100}),20);
});
test("reject missing and invalid measurements",()=>{
 assert.equal(benchmarkScore({}),null);
 assert.equal(benchmarkScore({...scores(80),speed:NaN}),null);
 assert.equal(benchmarkScore({...scores(80),speed:101}),null);
});
test("rank only complete measurements",()=>{
 assert.deepEqual(rankBenchmarks([{provider:"a",scores:scores(50)},{provider:"b",scores:scores(90)},{provider:"c",scores:{}}]),[{provider:"b",score:90},{provider:"a",score:50}]);
});
