import test from "node:test";
import assert from "node:assert/strict";
import {scheduledBenchmark} from "../manager/benchmark-scheduled.mjs";
test("idle benchmark skips non-hourly slots and low quota",async()=>{
 assert.equal((await scheduledBenchmark({slot:1})).status,"benchmark_not_due");
 assert.equal((await scheduledBenchmark({slot:12,providers:[{id:"p:m",enabled:true,zeroCostVerified:true,complete(){throw Error("unexpected")}}],left:{p:0.49}})).status,"benchmark_no_capacity");
});
