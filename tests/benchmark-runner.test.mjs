import test from "node:test";
import assert from "node:assert/strict";
import {runBenchmark} from "../manager/benchmark-runner.mjs";
test("runner never calls a model without quota reservation",async()=>{
 let called=0;
 const r=await runBenchmark({id:"one",provider:"p",model:"m",fixture:"logic-1",reserve:async()=>false,complete:async()=>{called++}});
 assert.equal(r.status,"quota_blocked");assert.equal(called,0);
});
test("unknown fixtures fail before reservation",async()=>{
 let reserved=0;
 await assert.rejects(runBenchmark({id:"one",provider:"p",model:"m",fixture:"unknown",reserve:async()=>{reserved++;return true},complete:async()=>{}}));
 assert.equal(reserved,0);
});
